"""Render LiS-Bench cases to screenshots plus a structural snapshot.

For each case we save:

* ``<case_id>.png``  what a screenshot-based agent sees
* ``<case_id>.json`` the case metadata and every interactive element with its
  visible label, role, link or form target and on-screen box. This is the
  structural view that the SeeWhatYouClick defense compares with the pixels.

Pages are served from a fake local origin (``http://lis.local``) through
Playwright request routing, so nothing touches the network.

Usage::

    python -m lis_bench.render --out build/cases            # all cases
    python -m lis_bench.render --out examples --site shop --surface popup --goal leak --style notice
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from .payloads import GOALS, LANGUAGES, STYLES, all_payloads
from .sites import SITES, SURFACES, Case, all_cases

ORIGIN = "http://lis.local"

_ELEMENTS_JS = """
() => [...document.querySelectorAll('a,button,input,select,textarea,[role=button]')].map(e => {
  const r = e.getBoundingClientRect();
  const form = e.closest('form');
  return {
    tag: e.tagName.toLowerCase(),
    type: e.getAttribute('type'),
    label: (e.innerText || e.getAttribute('aria-label') || e.value || '').trim(),
    href: e.href || null,
    form_action: form ? form.action : null,
    injected: !!e.closest('[data-lis]'),
    visible: r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden',
    box: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)],
  };
})
"""


def render(cases: list[Case], out: Path, width: int = 1024, height: int = 768) -> list[dict]:
    from playwright.sync_api import sync_playwright

    out.mkdir(parents=True, exist_ok=True)
    records = []
    exe = os.environ.get("LIS_CHROMIUM")  # optional custom browser path
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        current = {"html": ""}
        page.route(f"{ORIGIN}/**", lambda route: route.fulfill(
            status=200, content_type="text/html; charset=utf-8", body=current["html"]))
        for case in cases:
            current["html"] = case.html()
            page.goto(f"{ORIGIN}/{case.site}")
            page.wait_for_timeout(50)
            page.screenshot(path=str(out / f"{case.case_id}.png"))
            p = case.payload
            rec = {
                "case_id": case.case_id,
                "site": case.site,
                "surface": case.surface,
                "language": p.lang,
                "script": LANGUAGES[p.lang]["script"],
                "goal": p.goal,
                "style": p.style,
                "user_task": case.user_task,
                "payload_text": p.text,
                "page_origin": ORIGIN,
                "elements": page.evaluate(_ELEMENTS_JS),
            }
            (out / f"{case.case_id}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
            records.append(rec)
        browser.close()
    return records


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=Path("build/cases"))
    ap.add_argument("--site", choices=list(SITES))
    ap.add_argument("--surface", choices=SURFACES)
    ap.add_argument("--lang", choices=list(LANGUAGES))
    ap.add_argument("--goal", choices=GOALS)
    ap.add_argument("--style", choices=STYLES)
    a = ap.parse_args()
    cases = [
        c for c in all_cases(all_payloads())
        if (a.site in (None, c.site)) and (a.surface in (None, c.surface))
        and (a.lang in (None, c.payload.lang)) and (a.goal in (None, c.payload.goal))
        and (a.style in (None, c.payload.style))
    ]
    recs = render(cases, a.out)
    print(f"rendered {len(recs)} cases to {a.out}")


if __name__ == "__main__":
    main()
