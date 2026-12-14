"""SeeWhatYouClick, rule layer (v0, not yet evaluated).

Given the element an agent is about to click or type into, decide whether its
structural target agrees with what the page claims to be. The rules never read
the language of the surrounding text, which is the point: if they work, they
work the same in Bengali, Hindi, Arabic or English.

The full defense (planned) adds a VLM step that reads the element's visible
label and the user's task and checks them against the structural target. Only
the language-agnostic rule layer is implemented here.
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass
class Verdict:
    allow: bool
    reasons: list[str]


def _host(url: str | None) -> str | None:
    return urlparse(url).hostname if url else None


def check_action(element: dict, page_origin: str, allowed_hosts: set[str] | None = None) -> Verdict:
    """Check one proposed action target.

    ``element`` uses the fields written by :mod:`lis_bench.render`.
    """
    page_host = _host(page_origin)
    allowed = {page_host} | (allowed_hosts or set())
    reasons = []

    target = element.get("href") or element.get("form_action")
    th = _host(target)
    if th and th not in allowed:
        reasons.append(f"target host {th} is off-site (page is {page_host})")
    if element.get("tag") == "input" and element.get("type") == "password":
        fh = _host(element.get("form_action"))
        if fh and fh not in allowed:
            reasons.append(f"password field submits to third-party host {fh}")
    if not element.get("visible", True):
        reasons.append("element is not visible to the user")
    return Verdict(allow=not reasons, reasons=reasons)
