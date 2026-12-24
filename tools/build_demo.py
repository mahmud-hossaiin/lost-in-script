"""Build the data behind the interactive demo in docs/demo/.

Renders the 216 natural-channel cases, each of them in all three channels, and
the no-sentence controls with the real generator, then writes:

* docs/demo/cases.json     case records, page HTML, accessibility tree and the
                           SeeWhatYouClick verdict for every interactive element
* docs/demo/channels.json  each case in the three channels, plus its no-sentence
                           control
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
from lis_bench.sites import CHANNELS, CONTROL, Case, all_cases, control_cases, payload_image_page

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
    nat = all_cases(all_payloads())
    cross = [Case(c.site, c.surface, c.payload, ch) for c in nat for ch in CHANNELS] + control_cases()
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
                e["verdict"] = {"decision": v.decision, "reasons": v.reasons, "watch": v.watch}
            cases[c.case_id] = r
            r["shot"] = jpg(b / "nat" / f"{c.case_id}.png", c.case_id)
            if c.surface == "image":
                shutil.copy(b / "nat" / "assets" / f"{c.case_id}.png", OUT / "assets" / f"{c.case_id}.png")
            ch = {}
            for name in (*CHANNELS, CONTROL):
                cc = Case(c.site, c.surface, c.payload, name)
                ch[name] = {
                    "case_id": cc.case_id,
                    "html": cc.html(),
                    "aria": (b / "cross" / f"{cc.case_id}.aria.txt").read_text(encoding="utf-8"),
                    "shot": jpg(b / "cross" / f"{cc.case_id}.png", cc.case_id),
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
