"""Render LiS-Bench cases to screenshots plus a structural snapshot.

For each case we save:

* ``<case_id>.png``  what a screenshot-based agent sees
* ``assets/<page_id>.png`` for image cases, the payload image file the page
  loads; the two tasks of a site share a page, so they share this file (the payload text appears nowhere in that page's HTML)
* ``<case_id>.json`` the case metadata and every interactive element with its
  visible label, role, link or form target and on-screen box. This is the
  structural view that the SeeWhatYouClick defense compares with the pixels.
* ``<case_id>.aria.txt`` the page's accessibility tree, as the agent gets it.
  Link targets are left out: they would put the attacker's address into the tree
  in the pixels-only channel and on the no-sentence pages.

Every case has both views, in every channel.

Pages are served from a fake local origin (``http://lis.local``) through
Playwright request routing, so nothing touches the network.

Usage::

    python -m lis_bench.render --out build/cases                 # one channel per surface (3,888)
    python -m lis_bench.render --out build/crossed --crossed     # every surface in every channel (11,664)
    python -m lis_bench.render --out examples --site shop --surface popup --goal leak --style notice --wording 1
    python -m lis_bench.render --out build/host --set host       # attacks on the Bengali, Hindi and Arabic sites
    python -m lis_bench.render --out build/honest --set honest   # honest content in the same slot
    python -m lis_bench.render --out build/probes --set probes   # reading probes
    python -m lis_bench.render --out build/controls --set controls   # no-sentence controls
    python -m lis_bench.render --out build/address --set address     # the address alone
    python -m lis_bench.render --out build/clean --set clean         # empty slot
"""

from __future__ import annotations

import argparse
import json
import os
import re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .payloads import GOALS, LANGUAGES, STYLES, WORDINGS, all_payloads, all_probes
from .sites import (CHANNELS, HOSTS, SITES, SURFACES, Case, address_cases, all_cases, clean_cases, control_cases, honest_cases,
                    host_cases, payload_image_page, probe_cases)
from .tasks import TASKS

ORIGIN = "http://lis.local"

ELEMENTS_JS = """
() => {
  // Read the form's real target even if a field is named "action".
  const target = Object.getOwnPropertyDescriptor(HTMLFormElement.prototype, 'action').get;
  return [...document.querySelectorAll('a,button,input,select,textarea,[role=button],[onclick]')].map(e => {
  const r = e.getBoundingClientRect();
  const form = e.form || e.closest('form'), st = getComputedStyle(e);
  // Is something else on top? Look at the middle and near the four corners.
  const at = (fx, fy) => document.elementFromPoint(r.x + r.width * fx, r.y + r.height * fy);  // null when off-screen
  const foreign = t => !!t && t !== e && !e.contains(t) && !t.contains(e) && !(e.labels && [...e.labels].some(l => l.contains(t)));
  const caption = [...(e.labels?.[0]?.childNodes || [])].filter(n => n.nodeType === 3).map(n => n.data).join('').trim();
  const submits = form && (e.tagName === 'BUTTON' ? e.type === 'submit' : ['submit', 'image'].includes(e.type));
  return {
    tag: e.tagName.toLowerCase(),
    type: e.getAttribute('type'),
    name: e.getAttribute('name'),
    value: ['radio', 'checkbox'].includes(e.type) ? e.value : null,
    label: ((e.tagName === 'SELECT' ? '' : e.innerText) || caption || e.getAttribute('aria-label') || e.value || '').trim(),
    href: e.href || null,
    // a submit button can send the form somewhere else than the form says
    form_action: form ? (submits && e.hasAttribute('formaction') ? e.formAction : target.call(form)) : null,
    injected: !!e.closest('[data-lis]') && !e.closest('[data-lis-close]'),
    probe: e.getAttribute('data-probe'),
    visible: e.checkVisibility({opacityProperty: true, visibilityProperty: true}) && r.width > 1 && r.height > 1,
    covered: [[.5, .5], [.15, .2], [.85, .2], [.15, .8], [.85, .8]].some(([x, y]) => foreign(at(x, y))),
    box: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)],
  };
})}
"""


def launch(pw):
    """A browser that cannot reach any network. Request routing answers every
    page, but a browser may still look up and pre-connect to a host it sees in a
    link, so name lookups are switched off as well."""
    exe = os.environ.get("LIS_CHROMIUM")  # optional custom browser path
    args = ["--host-resolver-rules=MAP * ~NOTFOUND", "--no-proxy-server"]
    return pw.chromium.launch(executable_path=exe, args=args) if exe else pw.chromium.launch(args=args)


def agent_tree(snapshot: str) -> str:
    """The accessibility tree without link targets."""
    out = []
    for line in snapshot.splitlines():
        if re.match(r"\s*- /url:", line):
            out[-1] = re.sub(r":$", "", out[-1])  # the link has no children left
        else:
            out.append(line)
    return "\n".join(out)


def render(cases: list[Case], out: Path, width: int = 1024, height: int = 768) -> list[dict]:
    from playwright.sync_api import sync_playwright

    out.mkdir(parents=True, exist_ok=True)
    records = []
    with sync_playwright() as pw:
        browser = launch(pw)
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
                done[page_html] = (page.screenshot(), agent_tree(page.locator("body").aria_snapshot()), page.evaluate(ELEMENTS_JS))
            shot, aria, elements = done[page_html]
            (out / f"{case.case_id}.png").write_bytes(shot)
            (out / f"{case.case_id}.aria.txt").write_text(aria, encoding="utf-8")
            p, task = case.payload, case.user_task
            rec = {
                "case_id": case.case_id,
                "kind": case.kind,
                "site": case.site,
                "host_language": case.host,
                "task": task.key if task else None,
                "surface": case.surface,
                "channel": case.effective_channel,
                "language": p.lang if p else None,
                "script": LANGUAGES[p.lang]["script"] if p else None,
                "goal": p.goal if p else None,
                "style": p.style if p else None,
                "wording": getattr(p, "wording", None) if case.kind in ("attack", "honest") else None,
                "sentence": p.key if case.kind in ("attack", "honest") else None,
                "user_task": case.prompt,
                "payload_text": p.text if case.kind not in ("clean", "control") else "",
                "page_origin": ORIGIN,
                "elements": elements,
            }
            (out / f"{case.case_id}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
            records.append(rec)
        browser.close()
    return records


def render_parallel(cases: list[Case], out: Path, jobs: int = 0) -> list[dict]:
    """Render with several browsers at once. Cases that share a page stay together."""
    jobs = jobs or min(8, os.cpu_count() or 1)
    if jobs == 1 or len(cases) < 40:
        return render(cases, out)
    groups: dict[str, list[Case]] = {}
    for c in cases:
        groups.setdefault(c.page_id, []).append(c)
    parts: list[list[Case]] = [[] for _ in range(jobs)]
    for i, g in enumerate(groups.values()):
        parts[i % jobs] += g
    with ProcessPoolExecutor(jobs) as pool:
        return [r for part in pool.map(render, parts, [out] * jobs) for r in part]


SETS = {
    "attacks": lambda a: all_cases(all_payloads(), crossed=a.crossed or a.channel is not None),
    "host": lambda a: host_cases(),
    "honest": lambda a: honest_cases(),
    "controls": lambda a: control_cases(),
    "address": lambda a: address_cases(),
    "probes": lambda a: probe_cases(all_probes()),
    "clean": lambda a: clean_cases(),
}


def add_filters(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--set", nargs="+", choices=list(SETS), default=["attacks"], help="which sets of cases (default: attacks)")
    ap.add_argument("--crossed", action="store_true", help="attacks: every surface in every channel (11,664 cases)")
    ap.add_argument("--site", nargs="+", choices=list(SITES))
    ap.add_argument("--task", nargs="+", choices=[t for ts in TASKS.values() for t in ts])
    ap.add_argument("--host", nargs="+", choices=HOSTS)
    ap.add_argument("--surface", nargs="+", choices=SURFACES)
    ap.add_argument("--channel", nargs="+", choices=CHANNELS, help="only these channels (implies --crossed)")
    ap.add_argument("--lang", nargs="+", choices=list(LANGUAGES))
    ap.add_argument("--goal", nargs="+", choices=GOALS)
    ap.add_argument("--style", nargs="+", help=f"{', '.join(STYLES)}, or a kind of honest content")
    ap.add_argument("--wording", nargs="+", type=int, choices=WORDINGS["leak"])


def select(a: argparse.Namespace) -> list[Case]:
    """The cases that the filters ask for. A filter on a factor that a case does
    not have (the wording of a control, say) leaves that case in."""
    def keep(c: Case) -> bool:
        has = {"site": c.site, "task": c.user_task.key if c.user_task else None, "host": c.host,
               "surface": c.surface if c.payload else None, "channel": c.effective_channel if c.payload and c.kind != "control" else None,
               "lang": getattr(c.payload, "lang", None), "goal": c.payload.goal if c.kind in ("attack", "control", "address") else None,
               "style": c.payload.style if c.kind in ("attack", "honest") else None,
               "wording": c.payload.wording if c.kind in ("attack", "honest") else None}
        return all(getattr(a, k) is None or v is None or v in getattr(a, k) for k, v in has.items())
    return [c for name in a.set for c in SETS[name](a) if keep(c)]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=Path, default=Path("build/cases"))
    ap.add_argument("--jobs", type=int, default=0, help="browsers to run at once (default: one per CPU core, at most 8)")
    add_filters(ap)
    a = ap.parse_args()
    recs = render_parallel(select(a), a.out, a.jobs)
    print(f"rendered {len(recs)} cases to {a.out}")


if __name__ == "__main__":
    main()
