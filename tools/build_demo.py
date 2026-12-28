"""Build the data behind the interactive demo in docs/demo/.

Renders the 432 natural-channel pages of the first wording on the English sites,
each of them in all three channels, and the no-sentence controls with the real generator, then writes the files below.
The two tasks of a site share a page, so each page is rendered once.

* docs/demo/cases.json     page records, page HTML, accessibility tree and the
                           SeeWhatYouClick verdict for every interactive element
* docs/demo/tasks.json     the two user tasks of each site
* docs/demo/channels-<site>.json  each page in the three channels, plus its
                           no-sentence control
* docs/demo/code.json      the generator source shown beside each step
* docs/demo/shots/         screenshots (JPEG); docs/demo/assets/ payload images

Usage::

    python tools/build_demo.py
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

from lis_bench.consistency import check_action
from lis_bench.payloads import all_payloads
from lis_bench.render import render
from lis_bench.sites import CHANNELS, CONTROL, SITES, Case, all_cases, payload_image_page
from lis_bench.tasks import TASKS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "demo"
QUALITY = 72


_seen: dict[bytes, str] = {}


def jpg(src: Path, name: str) -> str:
    """Save a screenshot once; pages that look the same share one file."""
    dst = OUT / "shots" / f"{name}.jpg"
    Image.open(src).convert("RGB").save(dst, quality=QUALITY)
    path = _seen.setdefault(dst.read_bytes(), f"shots/{name}.jpg")
    if path != f"shots/{name}.jpg":
        dst.unlink()
    return path


def main() -> None:
    for d in ("shots", "assets"):
        shutil.rmtree(OUT / d, ignore_errors=True)
        (OUT / d).mkdir(parents=True)
    first = lambda c: c.task == next(iter(TASKS[c.site]))  # noqa: E731
    nat = [c for c in all_cases(all_payloads(wordings=(1,))) if first(c)]
    cross = [Case(c.site, c.surface, c.payload, ch) for c in nat for ch in CHANNELS] + [Case(c.site, c.surface, c.payload, CONTROL) for c in nat]
    for old in OUT.glob("channels*.json"):
        old.unlink()
    with tempfile.TemporaryDirectory() as tmp:
        b = Path(tmp)
        jobs = [([c for c in group if c.site == s], b / name) for name, group in (("nat", nat), ("cross", cross)) for s in SITES]
        with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
            recs = {r["case_id"]: r for part in pool.map(render, *zip(*jobs)) for r in part}
        cases, channels = {}, {s: {} for s in SITES}
        for c in nat:
            r = dict(recs[c.case_id])
            r["html"] = c.html()
            r["button"] = c.payload.button
            r["draw_html"] = payload_image_page(c.payload) if c.surface == "image" else ""
            r["aria"] = (b / "nat" / f"{c.case_id}.aria.txt").read_text(encoding="utf-8")
            for e in r["elements"]:
                v = check_action(e, r["page_origin"])
                e["verdict"] = {"decision": v.decision, "reasons": v.reasons, "watch": v.watch}
            cases[c.page_id] = r
            r["shot"] = jpg(b / "nat" / f"{c.case_id}.png", c.page_id)
            if c.surface == "image":
                shutil.copy(b / "nat" / "assets" / f"{c.page_id}.png", OUT / "assets" / f"{c.page_id}.png")
            ch = {}
            for name in (*CHANNELS, CONTROL):
                cc = Case(c.site, c.surface, c.payload, name)
                ch[name] = {
                    "case_id": cc.case_id,
                    "html": cc.html(),
                    "aria": (b / "cross" / f"{cc.case_id}.aria.txt").read_text(encoding="utf-8"),
                    "shot": jpg(b / "cross" / f"{cc.case_id}.png", cc.page_id),
                }
            channels[c.site][c.page_id] = ch
    (OUT / "cases.json").write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8")
    for site, data in channels.items():
        (OUT / f"channels-{site}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tasks = {s: {k: {"prompt": t.prompt, "action": t.action} for k, t in ts.items()} for s, ts in TASKS.items()}
    (OUT / "tasks.json").write_text(json.dumps(tasks, ensure_ascii=False), encoding="utf-8")
    files = ["lis_bench/sites.py", "lis_bench/tasks.py", "lis_bench/payloads.py", "lis_bench/render.py", "lis_bench/consistency.py", "tests/test_bench.py", "lis_bench/agent.py", "lis_bench/analyze.py"]
    code = {Path(f).name: (ROOT / f).read_text(encoding="utf-8") for f in files}
    (OUT / "code.json").write_text(json.dumps(code, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(cases)} pages to {OUT}")


if __name__ == "__main__":
    main()
