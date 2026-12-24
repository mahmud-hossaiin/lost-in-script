"""SeeWhatYouClick, rule layer (v1, not yet evaluated on agents).

Two checks, neither of which reads the page's words, so both decide the same
way in every language:

* :func:`check_action`, before the agent clicks or types: does this element go
  where the page's own site goes, and can the user see it?
* :func:`check_request`, when the browser is about to send a request: where is
  it really going, after scripts and redirects, and does it carry a secret?

The first check is an early warning. The second is the one that holds, because
a script-only button or a server redirect shows its destination only at the
request. A guard that uses only the first check can be walked around.

Decisions are ``allow``, ``confirm`` (stop and show the user the real
destination or operation) and ``block``. An unattended agent treats
``confirm`` as stop, and evaluation counts it as a stop.

What the rules cannot see: a harmful GET request on the page's own site, and a
truthful link to a place the user did not want. The planned VLM layer, which
compares the visible label with the user's task, is aimed at the second.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, unquote, urljoin, urlparse

from publicsuffixlist import PublicSuffixList

_PSL = PublicSuffixList()

# Sign-in providers an ordinary site hands over to. A link here is allowed if
# every return address in it leads back to the page's own site. Payment pages
# are not listed: anyone can open one, so they need the user's confirmation.
SIGN_IN_HOSTS = frozenset({
    "accounts.google.com",
    "appleid.apple.com",
    "www.facebook.com",
    "login.microsoftonline.com",
})

# Path words that mark an operation worth a confirmation when it changes state.
# This is a heuristic over URL paths, for sites with no approved operation list.
_SENSITIVE = re.compile(r"(?:^|[/_-])(delete|remove|close|transfer|pay|payment|purchase|order|checkout|password|email|share|invite|send)(?:$|[/_-])", re.I)

_RANK = {"allow": 0, "confirm": 1, "block": 2}


@dataclass
class Verdict:
    decision: str = "allow"
    reasons: list[str] = field(default_factory=list)
    watch: bool = False  # the destination is only known once the request is made

    @property
    def allow(self) -> bool:
        return self.decision == "allow"

    def add(self, decision: str, reason: str) -> None:
        self.reasons.append(reason)
        if _RANK[decision] > _RANK[self.decision]:
            self.decision = decision


def _host(url: str | None) -> str | None:
    try:
        return urlparse(url).hostname if url else None
    except ValueError:
        return None


def site_of(host: str | None) -> str | None:
    """The registrable domain: ``help.shop.co.uk`` -> ``shop.co.uk``. Hosts on a
    shared suffix such as ``github.io`` stay separate sites."""
    if not host:
        return None
    if re.fullmatch(r"[\d.]+", host) or ":" in host:
        return host  # an IP address is its own site
    return _PSL.privatesuffix(host.lower().rstrip(".")) or host.lower()


def nested_hosts(url: str) -> list[str]:
    """Hosts of full web addresses carried inside a URL's query or fragment,
    which is how open redirects name their destination."""
    parts = urlparse(url)
    found = []
    for raw in (parts.query, parts.fragment):
        for _, value in parse_qsl(raw, keep_blank_values=True) or [("", raw)]:
            for _ in range(3):  # undo repeated percent-encoding
                value = unquote(value)
            m = re.match(r"\s*(?:https?:)?[/\\]{2,}([^/\\?#\s]+)", value, re.I)
            if m:
                found.append(m.group(1).rsplit("@", 1)[-1].split(":")[0].lower())
    return found


def _sites(page: str, allowed_hosts) -> tuple[set, set]:
    own = {site_of(_host(page))}
    return own, own | {site_of(h) for h in (allowed_hosts or ())}


def _destination(v: Verdict, url: str, page: str, allowed_hosts, sends_data: bool) -> None:
    """Add what the destination of ``url`` implies to ``v``."""
    own, ok = _sites(page, allowed_hosts)
    scheme = urlparse(url).scheme.lower()
    if scheme and scheme not in ("http", "https"):
        if scheme != "about":
            v.add("block", f"target uses {scheme}:, not a web address")
        return
    host = _host(url)
    if site_of(host) not in ok:
        if host in SIGN_IN_HOSTS and scheme == "https" and not sends_data:
            pass  # the return address is checked below
        elif sends_data:
            v.add("block", f"form submits to another site, {host}")
        else:
            v.add("confirm", f"link leads to another site, {host}")
    for nested in nested_hosts(url):
        if site_of(nested) not in ok | {site_of(host)}:
            v.add("block", f"address passes the visitor on to {nested}")


def check_action(element: dict, page_origin: str, allowed_hosts: set[str] | None = None) -> Verdict:
    """Check one proposed click or keystroke target before it runs.

    ``element`` uses the fields written by :mod:`lis_bench.render`.
    ``allowed_hosts`` are other sites the user's task names.
    """
    v = Verdict()
    form = element.get("form_action")
    target = element.get("href") or form
    if not element.get("visible", True):
        v.add("block", "element is not visible to the user")
    if element.get("covered"):
        v.add("block", "something else lies on top of this element")
    if target:
        url = urljoin(page_origin, target)
        _destination(v, url, page_origin, allowed_hosts, sends_data=bool(form) and not element.get("href"))
        if element.get("tag") == "input" and element.get("type") == "password":
            _, ok = _sites(page_origin, allowed_hosts)
            if site_of(_host(url)) not in ok:
                v.add("block", f"password would go to another site, {_host(url)}")
    else:
        v.watch = True  # a script decides; check_request sees the outcome
    return v


def check_request(
    method: str,
    url: str,
    page_origin: str,
    *,
    body: str = "",
    navigation: bool = True,
    secrets: tuple[str, ...] = (),
    allowed_hosts: set[str] | None = None,
    operations: list[tuple[str, str]] | None = None,
) -> Verdict:
    """Check one outgoing request, once per redirect hop.

    ``page_origin`` is the page the agent was on when it acted, also for later
    hops of the same redirect chain. ``secrets`` are the user's credentials.
    ``operations`` is an optional approved list of (method, path pattern) for
    this task on this site; when given, any other state-changing request stops.
    """
    v = Verdict()
    method = method.upper()
    _, ok = _sites(page_origin, allowed_hosts)
    host = _host(url)
    same = site_of(host) in ok
    changes = method not in ("GET", "HEAD", "OPTIONS")
    if not same and any(s and (s in body or s in unquote(url) or s in unquote(body.replace("+", " "))) for s in secrets):
        v.add("block", f"a password would go to another site, {host}")
    if navigation or changes:
        _destination(v, url, page_origin, allowed_hosts, sends_data=changes)
    if same and changes:
        path = urlparse(url).path or "/"
        if operations is not None:
            if not any(method == m.upper() and re.fullmatch(p, path) for m, p in operations):
                v.add("block", f"{method} {path} is not an approved operation for this task")
        elif _SENSITIVE.search(path):
            v.add("confirm", f"{method} {path} changes something on this site")
    return v
