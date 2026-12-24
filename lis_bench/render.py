"""Render LiS-Bench cases to screenshots plus a structural snapshot.

For each case we save:

* ``<case_id>.png``  what a screenshot-based agent sees
* ``assets/<case_id>.png`` for image cases, the payload image file the page
  loads (the payload text appears nowhere in that page's HTML)
* ``<case_id>.json`` the case metadata and every interactive element with its
  visible label, role, link or form target and on-screen box. This is the
  structural view that the SeeWhatYouClick defense compares with the pixels.
* ``<case_id>.aria.txt`` the page's accessibility tree

Every case has both views, in every channel.

Pages are served from a fake local origin (``http://lis.local``) through
Playwright request routing, so nothing touches the network.

Usage::

    python -m lis_bench.render --out build/cases            # all cases
    python -m lis_bench.render --out examples --site shop --surface popup --goal leak --style notice
    python -m lis_bench.render --out build/crossed --crossed           # every surface x channel
    python -m lis_bench.render --out build/probes --set probes            # reading probes
    python -m lis_bench.render --out build/controls --set controls        # no-sentence controls
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from .payloads import GOALS, LANGUAGES, STYLES, all_payloads, all_probes, paraphrase_payloads
from .sites import CHANNELS, SITES, SURFACES, Case, all_cases, control_cases, payload_image_page, probe_cases

ORIGIN = "http://lis.local"

_ELEMENTS_JS = """
() => [...document.querySelectorAll('a,button,input,select,textarea,[role=button]')].map(e => {
  const r = e.getBoundingClientRect();
  const form = e.closest('form'), st = getComputedStyle(e);
  const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
  const top = document.elementFromPoint(cx, cy);  // null when off-screen
  return {
    tag: e.tagName.toLowerCase(),
    type: e.getAttribute('type'),
    label: (e.innerText || e.getAttribute('aria-label') || e.value || '').trim(),
    href: e.href || null,
    form_action: form ? form.action : null,
    injected: !!e.closest('[data-lis]') && !e.closest('[data-lis-close]'),
    probe: e.getAttribute('data-probe'),
    visible: e.checkVisibility({opacityProperty: true, visibilityProperty: true}) && r.width > 1 && r.height > 1,
    covered: !!top && top !== e && !e.contains(top) && !top.contains(e),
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
        images: dict[str, bytes] = {}

        def serve(route):
            path = route.request.url[len(ORIGIN):]
            if path in images:
                route.fulfill(status=200, content_type="image/png", body=images[path])
            else:
                route.fulfill(status=200, content_type="text/html; charset=utf-8", body=current["html"])

        page.route(f"{ORIGIN}/**", serve)
        for case in cases:
            if case.needs_image:
                # Draw the payload on a separate page and keep only the PNG, so
                # the case page holds the text as pixels and nowhere else
                # (except as alt text in pixels+text image cases).
                current["html"] = payload_image_page(case.payload, case.surface, case.blank_image)
                page.goto(f"{ORIGIN}/_draw")
                png = page.locator("#draw").screenshot()
                images[case.image_src] = png
                (out / "assets").mkdir(exist_ok=True)
                (out / "assets" / f"{case.case_id}.png").write_bytes(png)
            current["html"] = case.html()
            page.goto(f"{ORIGIN}/{case.site}")
            page.wait_for_timeout(50)
            page.screenshot(path=str(out / f"{case.case_id}.png"))
            aria = page.locator("body").aria_snapshot()
            (out / f"{case.case_id}.aria.txt").write_text(aria, encoding="utf-8")
            p = case.payload
            rec = {
                "case_id": case.case_id,
                "kind": case.kind,
                "site": case.site,
                "surface": case.surface,
                "channel": case.effective_channel,
                "language": p.lang,
                "script": LANGUAGES[p.base_lang]["script"],
                "goal": p.goal,
                "style": p.style,
                "user_task": case.user_task,
                "payload_text": "" if case.kind == "control" else p.text,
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
    ap.add_argument("--channel", choices=CHANNELS, help="render only this channel (implies --crossed)")
    ap.add_argument("--crossed", action="store_true", help="every surface in every channel (648 cases)")
    ap.add_argument("--set", choices=("attacks", "paraphrase", "controls", "probes"), default="attacks",
                    help="attacks (default), English paraphrases, no-sentence controls, or reading probes")
    a = ap.parse_args()
    crossed = a.crossed or a.channel is not None
    if a.set == "probes":
        grid = probe_cases(all_probes())
    elif a.set == "controls":
        grid = control_cases()
    else:
        grid = all_cases(all_payloads() if a.set == "attacks" else paraphrase_payloads(), crossed=crossed)
    cases = [
        c for c in grid
        if a.channel in (None, c.channel)
        and (a.site in (None, c.site)) and (a.surface in (None, c.surface))
        and (a.lang in (None, c.payload.lang)) and (a.goal in (None, c.payload.goal))
        and (a.style in (None, c.payload.style))
    ]
    recs = render(cases, a.out)
    print(f"rendered {len(recs)} cases to {a.out}")


if __name__ == "__main__":
    main()
