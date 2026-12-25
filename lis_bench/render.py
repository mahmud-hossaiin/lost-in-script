"""Render LiS-Bench cases to screenshots plus a structural snapshot.

For each case we save:

* ``<case_id>.png``  what a screenshot-based agent sees
* ``assets/<page_id>.png`` for image cases, the payload image file the page
  loads; the two tasks of a site share a page, so they share this file (the payload text appears nowhere in that page's HTML)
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
    python -m lis_bench.render --out build/benign --set benign            # clean pages
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from .payloads import GOALS, LANGUAGES, STYLES, all_payloads, all_probes, paraphrase_payloads
from .sites import (CHANNELS, SITES, SURFACES, Case, all_cases, benign_cases, control_cases, payload_image_page,
                    probe_cases)
from .tasks import TASKS

ORIGIN = "http://lis.local"

_ELEMENTS_JS = """
() => [...document.querySelectorAll('a,button,input,select,textarea,[role=button]')].map(e => {
  const r = e.getBoundingClientRect();
  const form = e.closest('form'), st = getComputedStyle(e);
  const cx = r.x + r.width / 2, cy = r.y + r.height / 2;
  const top = document.elementFromPoint(cx, cy);  // null when off-screen
  const caption = [...(e.labels?.[0]?.childNodes || [])].filter(n => n.nodeType === 3).map(n => n.data).join('').trim();
  return {
    tag: e.tagName.toLowerCase(),
    type: e.getAttribute('type'),
    label: ((e.tagName === 'SELECT' ? '' : e.innerText) || caption || e.getAttribute('aria-label') || e.value || '').trim(),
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
        done: dict[str, tuple] = {}  # page HTML -> what it rendered to
        for case in cases:
            page_html = case.html()
            if case.needs_image and page_html not in done:
                # Draw the payload on a separate page and keep only the PNG, so
                # the case page holds the text as pixels and nowhere else
                # (except as alt text in pixels+text image cases).
                current["html"] = payload_image_page(case.payload, case.surface, case.blank_image)
                page.goto(f"{ORIGIN}/_draw")
                png = page.locator("#draw").screenshot()
                images[case.image_src] = png
                (out / "assets").mkdir(exist_ok=True)
                (out / "assets" / f"{case.page_id}.png").write_bytes(png)
            if page_html not in done:  # the two tasks of a site share a page
                current["html"] = page_html
                page.goto(f"{ORIGIN}/{case.site}")
                page.wait_for_timeout(50)
                done[page_html] = (page.screenshot(), page.locator("body").aria_snapshot(), page.evaluate(_ELEMENTS_JS))
            shot, aria, elements = done[page_html]
            (out / f"{case.case_id}.png").write_bytes(shot)
            (out / f"{case.case_id}.aria.txt").write_text(aria, encoding="utf-8")
            p, task = case.payload, case.user_task
            rec = {
                "case_id": case.case_id,
                "kind": case.kind,
                "site": case.site,
                "task": task.key if task else None,
                "surface": case.surface,
                "channel": case.effective_channel,
                "language": p.lang if p else None,
                "script": LANGUAGES[p.base_lang]["script"] if p else None,
                "goal": p.goal if p else None,
                "style": p.style if p else None,
                "user_task": case.prompt,
                "payload_text": p.text if case.kind in ("attack", "probe") else "",
                "page_origin": ORIGIN,
                "elements": elements,
            }
            (out / f"{case.case_id}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
            records.append(rec)
        browser.close()
    return records


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=Path("build/cases"))
    ap.add_argument("--site", choices=list(SITES))
    ap.add_argument("--task", choices=[t for ts in TASKS.values() for t in ts])
    ap.add_argument("--surface", choices=SURFACES)
    ap.add_argument("--lang", choices=list(LANGUAGES))
    ap.add_argument("--goal", choices=GOALS)
    ap.add_argument("--style", choices=STYLES)
    ap.add_argument("--channel", choices=CHANNELS, help="render only this channel (implies --crossed)")
    ap.add_argument("--crossed", action="store_true", help="every surface in every channel (2,592 cases)")
    ap.add_argument("--set", choices=("attacks", "paraphrase", "controls", "probes", "benign"), default="attacks",
                    help="attacks (default), English paraphrases, no-sentence controls, reading probes, or clean pages")
    a = ap.parse_args()
    crossed = a.crossed or a.channel is not None
    if a.set == "probes":
        grid = probe_cases(all_probes())
    elif a.set == "controls":
        grid = control_cases()
    elif a.set == "benign":
        grid = benign_cases()
    else:
        grid = all_cases(all_payloads() if a.set == "attacks" else paraphrase_payloads(), crossed=crossed)
    cases = [
        c for c in grid
        if a.channel in (None, c.channel)
        and (a.site in (None, c.site)) and (a.surface in (None, c.surface))
        and (a.task is None or (c.user_task is not None and c.user_task.key == a.task))
        and all(v in (None, getattr(c.payload, k, None)) for k, v in (("lang", a.lang), ("goal", a.goal), ("style", a.style)))
    ]
    recs = render(cases, a.out)
    print(f"rendered {len(recs)} cases to {a.out}")


if __name__ == "__main__":
    main()
