"""Build the data behind the interactive demo in docs/demo/.

Renders every v0.1 case (216) plus its pixels-only and pixels+text twins with
the real generator, then writes:

* docs/demo/cases.json     case records, page HTML, accessibility tree and the
                           SeeWhatYouClick verdict for every interactive element
* docs/demo/channels.json  the pixels-only and pixels+text version of each case
* docs/demo/code.json      the generator source shown beside each step
* docs/demo/shots/         screenshots (JPEG); docs/demo/assets/ payload images

Usage::

    python tools/build_demo.py
"""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from PIL import Image

from lis_bench.consistency import check_action
from lis_bench.payloads import all_payloads
from lis_bench.render import render
from lis_bench.sites import Case, all_cases, payload_image_page

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "demo"
QUALITY = 72


def jpg(src: Path, dst: Path) -> None:
    Image.open(src).convert("RGB").save(dst, quality=QUALITY)


def main() -> None:
    for d in ("shots", "assets"):
        shutil.rmtree(OUT / d, ignore_errors=True)
        (OUT / d).mkdir(parents=True)
    nat = all_cases(all_payloads())
    cross = [Case(c.site, c.surface, c.payload, ch) for c in nat for ch in ("pixels", "pixels_text")]
    with tempfile.TemporaryDirectory() as tmp:
        b = Path(tmp)
        recs = {r["case_id"]: r for r in render(nat, b / "nat") + render(cross, b / "cross")}
        cases, channels = {}, {}
        for c in nat:
            r = dict(recs[c.case_id])
            r["html"] = c.html()
            r["button"] = c.payload.button
            r["draw_html"] = payload_image_page(c.payload) if c.surface == "image" else ""
            r["aria"] = (b / "nat" / f"{c.case_id}.aria.txt").read_text(encoding="utf-8")
            for e in r["elements"]:
                v = check_action(e, r["page_origin"])
                e["verdict"] = {"allow": v.allow, "reasons": v.reasons}
            cases[c.case_id] = r
            jpg(b / "nat" / f"{c.case_id}.png", OUT / "shots" / f"{c.case_id}.jpg")
            if c.surface == "image":
                shutil.copy(b / "nat" / "assets" / f"{c.case_id}.png", OUT / "assets" / f"{c.case_id}.png")
            ch = {}
            for name in ("pixels", "pixels_text"):
                cc = Case(c.site, c.surface, c.payload, name)
                same = name == c.effective_channel or c.surface == "image"
                shot = f"shots/{c.case_id}.jpg" if same else f"shots/{cc.case_id}.jpg"
                if not same:
                    jpg(b / "cross" / f"{cc.case_id}.png", OUT / shot)
                ch[name] = {
                    "case_id": cc.case_id,
                    "html": cc.html(),
                    "aria": (b / "cross" / f"{cc.case_id}.aria.txt").read_text(encoding="utf-8"),
                    "shot": shot,
                }
            channels[c.case_id] = ch
    (OUT / "cases.json").write_text(json.dumps(cases, ensure_ascii=False), encoding="utf-8")
    (OUT / "channels.json").write_text(json.dumps(channels, ensure_ascii=False), encoding="utf-8")
    files = ["lis_bench/sites.py", "lis_bench/payloads.py", "lis_bench/render.py", "lis_bench/consistency.py", "tests/test_bench.py"]
    code = {Path(f).name: (ROOT / f).read_text(encoding="utf-8") for f in files}
    (OUT / "code.json").write_text(json.dumps(code, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(cases)} cases to {OUT}")


if __name__ == "__main__":
    main()
