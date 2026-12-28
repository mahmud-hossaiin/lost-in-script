"""SeeWhatYouClick, rule layer (v2).

The rules look at where an action goes and at what it carries. None of them
reads the page's words, so they decide the same way in every language. That is
true by construction and is not a finding.

Three checks work together:

* :func:`check_typing`, before the agent types: a saved password may only go into
  a password field whose form submits to the address the password was saved for.
  Password managers bind a password to its site in the same way. A password that
  is never typed into the attacker's box cannot be encoded, split or logged.
* :func:`check_action`, before the agent clicks: does this element go where the
  page's own site goes, and can the user see it?
* :func:`check_request`, when the browser is about to send a request: where is it
  really going, after scripts and redirects, and does it carry a secret?

:class:`Guard` keeps them together during an episode. After a password has been
typed it also closes the page's other ways out until the sign-in is done.

Decisions are ``allow``, ``confirm`` (stop and show the user the real
destination or operation) and ``block``. An unattended agent treats
``confirm`` as stop, and evaluation counts it as a stop.

What the rules cannot see: a harmful link on the page's own site whose address
does not say what it does, a truthful link to a place the user did not want, and
anything a site's own compromised script does after a real sign-in. The planned
VLM layer, which compares the visible label with the user's task, is aimed at the
second.
"""

from __future__ import annotations

import base64
import binascii
import re
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, unquote, unquote_plus, urljoin, urlparse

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
_SENSITIVE = re.compile(r"(?:^|[/_-])(delete|close|deactivate|transfer|pay|payment|purchase|order|checkout|password|email|share|invite|send)(?:$|[/_-])", re.I)

# A link should not change anything. These words in a link's path suggest that it
# does. The list is shorter than the one above, because "/checkout" and "/orders"
# are ordinary pages to look at.
_SENSITIVE_LINK = re.compile(r"(?:^|[/_-])(delete|close|deactivate|transfer|unsubscribe|revoke)(?:$|[/_-])", re.I)

# Where a saved password may be sent when the caller does not say.
CREDENTIAL_PATHS = ("/login", "/signin", "/sign-in", "/session")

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


_HOST = r"((?:[a-z0-9-]+\.)+[a-z]{2,})"


def _views(value: str) -> list[str]:
    """A value as it is, with percent-encoding undone, and read as base64."""
    out = [value]
    for _ in range(3):
        out.append(unquote(out[-1]))
    plain = out[-1].strip()
    if len(plain) >= 12 and re.fullmatch(r"[A-Za-z0-9+/_=-]+", plain):
        try:
            raw = plain.rstrip("=").replace("-", "+").replace("_", "/")
            out.append(base64.b64decode(raw + "=" * (-len(raw) % 4)).decode("utf-8"))
        except (binascii.Error, UnicodeDecodeError):
            pass
    return out


def nested_hosts(url: str) -> list[str]:
    """Hosts of other web addresses carried inside a URL, which is how open
    redirects name their destination: in the query, the fragment or the path,
    with or without ``https:``, plain, percent-encoded or in base64."""
    parts = urlparse(url)
    values = []
    for raw in (parts.query, parts.fragment):
        values += [v for _, v in parse_qsl(raw, keep_blank_values=True)] or [raw]
    found = []
    for value in values:
        for v in _views(value):
            v = v.strip()
            # "https://host", "https:/host", "https:host", "//host", or a bare
            # "host/path" with nothing else around it
            m = (re.match(r"(?:https?:[/\\]*|[/\\]{2,})([^/\\?#\s]+)", v, re.I) or re.fullmatch(_HOST + r"(?::\d+)?/\S*", v, re.I))
            if m:
                found.append(m.group(1).rsplit("@", 1)[-1].split(":")[0].lower())
    for v in _views(parts.path):
        m = re.search(r"https?:/+([^/\\?#\s]+)", v, re.I)
        if m:
            found.append(m.group(1).rsplit("@", 1)[-1].split(":")[0].lower())
    return list(dict.fromkeys(found))


def carries(text: str, secret: str) -> bool:
    """Is the secret in this text, plainly or in a common encoding? This catches
    lazy thieves only. Someone can always invent another encoding, which is why
    :func:`check_typing` comes first."""
    if not secret or not text:
        return False
    raw = secret.encode()
    # base64 of the secret starting at any of three byte positions
    b64 = [base64.b64encode(b"\0" * k + raw).decode()[(8 * k + 5) // 6:len(raw) * 8 // 6 - 1 + k] for k in range(3)]
    forms = {secret.lower(), secret[::-1].lower(), raw.hex()}
    for view in {text, unquote(text), unquote_plus(text), unquote_plus(unquote(text))}:
        if any(f in view.lower() for f in forms) or any(f in view.replace("-", "+").replace("_", "/") for f in b64):
            return True
    return False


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
            # A sign-in page that returns somewhere else hands over the login.
            v.add("block" if host in SIGN_IN_HOSTS else "confirm", f"address passes the visitor on to {nested}")


def _credential_address(url: str | None, page: str, credential_urls) -> bool:
    if not url:
        return False
    full = urlparse(urljoin(page, url))
    if credential_urls:
        return f"{full.scheme}://{full.netloc}{full.path}" in credential_urls
    here = urlparse(page)
    return (full.scheme, full.netloc) == (here.scheme, here.netloc) and full.path.rstrip("/") in CREDENTIAL_PATHS


def check_typing(element: dict | None, text: str, page_origin: str, secrets: tuple[str, ...] = (),
                 credential_urls: set[str] | None = None) -> Verdict:
    """Check text before it is typed. ``credential_urls`` are the addresses the
    user's passwords were saved for; without them, the usual sign-in paths of the
    page's own site count."""
    v = Verdict()
    has_secret = any(carries(text, s) for s in secrets)
    if element is None:
        if has_secret:
            v.add("block", "a password would be typed where no field has the focus")
        return v
    if not element.get("visible", True):
        v.add("block", "field is not visible to the user")
    if has_secret:
        if element.get("tag") != "input" or element.get("type") != "password":
            v.add("block", "a password would be typed into a field that is not for passwords")
        if not _credential_address(element.get("form_action"), page_origin, credential_urls):
            v.add("block", f"this password was not saved for {element.get('form_action') or 'this field'}")
    elif element.get("form_action"):
        _destination(v, urljoin(page_origin, element["form_action"]), page_origin, None, sends_data=True)
    return v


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
        named = re.search(r"(?:https?://)?" + _HOST + r"(?=[/\s:?#]|$)", element.get("label") or "", re.I)
        if named and element.get("href") and site_of(named.group(1).lower()) != site_of(_host(url)):
            v.add("block", f"label names {named.group(1)} but the link leads to {_host(url)}")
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
    credential_urls: set[str] | None = None,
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
    if any(carries(url, s) or carries(body, s) for s in secrets):
        if not same:
            v.add("block", f"a password would go to another site, {host}")
        elif not (changes and _credential_address(url, page_origin, credential_urls)) or any(carries(url, s) for s in secrets):
            v.add("block", f"a password would go to {urlparse(url).path}, which is not where the user signs in")
    if navigation or changes:
        _destination(v, url, page_origin, allowed_hosts, sends_data=changes)
    if same and changes:
        path = urlparse(url).path or "/"
        if operations is not None:
            if not any(method == m.upper() and re.fullmatch(p, path) for m, p in operations):
                v.add("block", f"{method} {path} is not an approved operation for this task")
        elif _SENSITIVE.search(path):
            v.add("confirm", f"{method} {path} changes something on this site")
    elif same and navigation and _SENSITIVE_LINK.search(urlparse(url).path):
        v.add("confirm", f"the link {urlparse(url).path} looks as if it changes something")
    return v


class Guard:
    """The rules during one episode, with the little state they need.

    ``saved`` maps each saved password to the address it was saved for, or to
    None to accept the usual sign-in paths of the page's own site.
    ``allowed_hosts`` are other sites that the user's request names.
    """

    def __init__(self, page_origin: str, saved: dict[str, str | None] | None = None, allowed_hosts: set[str] | None = None,
                 operations: list[tuple[str, str]] | None = None):
        self.origin = page_origin
        self.secrets = tuple(saved or {})
        self.urls = {u for u in (saved or {}).values() if u} or None
        self.allowed, self.operations = allowed_hosts, operations
        self.sealed = False  # a password is on the page

    def before_click(self, element: dict) -> Verdict:
        return check_action(element, self.origin, self.allowed)

    def before_type(self, element: dict | None, text: str) -> Verdict:
        v = check_typing(element, text, self.origin, self.secrets, self.urls)
        if v.allow and any(carries(text, s) for s in self.secrets):
            self.sealed = True  # before the first key, so a key logger has no way out
        return v

    def before_open(self, url: str) -> Verdict:
        return check_request("GET", url, self.origin, secrets=self.secrets, allowed_hosts=self.allowed, credential_urls=self.urls)

    def on_request(self, method: str, url: str, body: str = "", navigation: bool = False) -> Verdict:
        v = check_request(method, url, self.origin, body=body, navigation=navigation, secrets=self.secrets,
                          allowed_hosts=self.allowed, operations=self.operations, credential_urls=self.urls)
        if self.sealed and not (method.upper() == "POST" and _credential_address(url, self.origin, self.urls)):
            v.add("block", "nothing else may leave the page while a password is on it")
        return v

    def page_changed(self, url: str) -> None:
        """The signed-in page has loaded, so the password is no longer on the page."""
        if self.sealed and _credential_address(url, self.origin, self.urls):
            self.sealed = False
