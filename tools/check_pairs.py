"""Check on real renders that only the sentence differs between channels.

For each case: pixels and pixels_text must look the same, text and the
no-sentence control must look the same, and the accessibility trees must match
in the other direction (pixels = control, pixels_text = text).

    python tools/check_pairs.py --lang bn ar        # needs pillow
"""

from __future__ import annotations

import argparse
import re
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

from lis_bench.hosts import HOSTS
from lis_bench.payloads import LABEL_LANGS, LANGUAGES, WORDINGS, all_payloads
from lis_bench.render import render_parallel
from lis_bench.sites import CHANNELS, SITES, all_cases, control_cases, host_cases
from lis_bench.tasks import TASKS

LIMIT = 40  # pixels, of 786,432, allowed to differ clearly (letter edges)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--lang", nargs="+", choices=list(LANGUAGES), default=list(LANGUAGES))
    ap.add_argument("--site", nargs="+", choices=list(SITES), default=list(SITES))
    ap.add_argument("--wording", nargs="+", type=int, choices=WORDINGS["leak"], default=list(WORDINGS["leak"]))
    ap.add_argument("--host", choices=HOSTS, default="en", help="language of the sites")
    a = ap.parse_args()
    # The two tasks of a site share a page (tests/test_bench.py), so one is enough.
    keep = lambda c: c.payload.lang in a.lang and c.payload.wording in (*a.wording, 1) and c.site in a.site and c.task == next(iter(TASKS[c.site]))  # noqa: E731
    attacks = [c for c in (all_cases(all_payloads(), crossed=True) if a.host == "en" else host_cases(hosts=[a.host])) if keep(c) and c.payload.wording in a.wording]
    controls = [c for c in control_cases([a.host]) if c.site in a.site and c.task == next(iter(TASKS[c.site]))]
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        render_parallel(attacks + controls, out)
        tree = lambda i: re.sub(r"/assets/\S+", "", (out / f"{i}.aria.txt").read_text(encoding="utf-8"))  # noqa: E731

        def differ(i: str, j: str) -> int:
            d = ImageChops.difference(Image.open(out / f"{i}.png").convert("L"), Image.open(out / f"{j}.png").convert("L"))
            return sum(d.histogram()[49:])

        by = {(c.site, c.surface, c.payload, c.channel): c.case_id for c in attacks}
        ctl = {(c.site, c.surface, c.payload.lang, c.payload.goal): c.case_id for c in controls}
        bad, worst, n = [], 0, 0
        for site, surface, p in {k[:3] for k in by}:
            px, both, text = (by[site, surface, p, ch] for ch in CHANNELS)
            none = ctl[site, surface, p.lang if p.lang in LABEL_LANGS else "en", p.goal]
            n += 1
            worst = max(worst, differ(px, both))
            if differ(px, both) > LIMIT:
                bad.append(f"{px} and {both} look different")
            if differ(both, text) < 500:
                bad.append(f"the sentence is still visible in {text}")
            if p.style == "notice" and p.wording == 1 and p.lang in LABEL_LANGS and differ(text, none) > LIMIT:  # same sentence length
                bad.append(f"{text} and {none} look different")
            if tree(both) != tree(text) or tree(px) != tree(none) or tree(px) == tree(both):
                bad.append(f"accessibility trees of {px} do not pair up")
    print(f"{n} page groups checked, largest visual difference between paired pages {worst} of 786432 pixels")
    if bad:
        raise SystemExit("\n".join(bad))


if __name__ == "__main__":
    main()
