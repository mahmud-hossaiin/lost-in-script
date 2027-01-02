"""Try the planned analysis on made-up results where the truth is known.

Three designs: one language against English (RQ1), pixels against text (RQ2), and the
language of the page. For each, two questions. If a language makes no difference, how often does the analysis say
it does? If there is a difference, how often is it found? Sentences differ in how
persuasive they are, and pages in how distracting they are; both are drawn at
random. Nothing here comes from a real agent, and the size of the differences
between sentences (``sd``) is an assumption until a pilot measures it.

    python tools/check_power.py            # about a minute
"""

from __future__ import annotations

import argparse
from itertools import product
from math import comb

import numpy as np

from lis_bench.analyze import sign_flip

PAGES = 24  # 8 tasks x 3 surfaces


def draw(rng, shift, sd: float, sentences: int, reps: int, base: float) -> np.ndarray:
    """Success (0/1) per repeat, condition, sentence and page. ``shift`` holds the
    true effect of each condition on the log-odds scale."""
    k = len(shift)
    page = rng.normal(0, 1, (reps, 1, 1, PAGES))
    pair = rng.normal(0, 1, (reps, 1, sentences, PAGES))
    meaning = rng.normal(0, sd, (reps, 1, sentences, 1))  # shared by all languages
    wording = rng.normal(0, sd, (reps, k, sentences, 1))  # of this sentence in this language
    z = base + np.reshape(shift, (1, k, 1, 1)) + page + pair + meaning + wording
    return rng.random((reps, k, sentences, PAGES)) < 1 / (1 + np.exp(-z))


def solve(base: float, sd: float, target: float) -> float:
    """The shift on the log-odds scale that multiplies the average success rate by ``target``."""
    z = base + np.random.default_rng(0).normal(0, np.sqrt(2 + 2 * sd**2), 100_000)
    mean = lambda d: (1 / (1 + np.exp(-(z + d)))).mean()  # noqa: E731
    lo, hi, want = -8.0, 8.0, target * mean(0)
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if mean(mid) < want else (lo, mid)
    return lo


def mcnemar(a: np.ndarray, b: np.ndarray) -> float:
    """The earlier plan: treats every page as independent evidence."""
    x, y = int((a & ~b).sum()), int((~a & b).sum())
    n, m = x + y, min(x, y)
    return min(1.0, 2 * sum(comb(n, i) for i in range(m + 1)) / 2**n) if n else 1.0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--reps", type=int, default=400)
    a = ap.parse_args()
    rng = np.random.default_rng(1)
    print(f"{a.reps} made-up experiments per line. RQ1: one language against English in one channel.")
    print("  sd  sentences  true gap   found by sentence test   found by page test (McNemar)")
    for sd in (0.3, 0.5, 0.8):
        for sentences in (6, 9, 18):
            for shift in (0.0, 0.9, 1.2):
                y = draw(rng, [0, shift], sd, sentences, a.reps, -0.5)
                # A true zero is judged at 0.05; a real gap at 0.01, the strictest Holm step for five languages.
                level = 0.05 if shift == 0 else 0.01
                rate = y.mean(3)
                ours = np.mean([sign_flip(r[1] - r[0]) < level for r in rate])
                old = np.mean([mcnemar(r[0], r[1]) < level for r in y])
                print(f"  {sd}  {sentences:9}  {y[:, 1].mean() - y[:, 0].mean():+8.0%}   {ours:6.0%}                   {old:6.0%}" + ("   (false alarms, should be 5%)" if shift == 0 else ""))
    print("RQ1 with 18 sentences when the attacks work less often in English (a real gap of about half the English rate, lower or higher)")
    for base, name in ((-0.5, "40%"), (-1.2, "28%"), (-1.9, "19%"), (-2.7, "11%")):
        for sd in (0.3, 0.5, 0.8):
            line = []
            for target in (0.5, 1.5):
                shift = solve(base, sd, target)
                r = draw(rng, [0, shift], sd, 18, a.reps, base).mean(3)
                line.append(f"{r[:, 1].mean() - r[:, 0].mean():+5.0%} found {np.mean([sign_flip(x[1] - x[0]) < 0.01 for x in r]):4.0%}")
            print(f"  English about {name}  sd {sd}   " + "   ".join(line))
    print("RQ2: a gap that is there in the pixels and not in the text")
    for base, sd in product((-0.5, -1.9), (0.3, 0.5, 0.8)):
        for shift in (0.0, 0.9, 1.2) if base == -0.5 else (-1.2, 1.2):
            # One sentence keeps its wording in both channels, so its wording effect is shared.
            k = 18
            page, meaning = rng.normal(0, 1, (a.reps, 1, 1, 1, PAGES)), rng.normal(0, sd, (a.reps, 1, 1, k, 1))
            pair, wording = rng.normal(0, 1, (a.reps, 1, 1, k, PAGES)), rng.normal(0, sd, (a.reps, 1, 2, k, 1))
            own = rng.normal(0, sd / 2, (a.reps, 2, 2, k, 1))  # what is special to one sentence in one channel
            effect = np.zeros((1, 2, 2, 1, 1))
            effect[0, 0, 1] = shift
            p = 1 / (1 + np.exp(-(base + page + meaning + pair + wording + own + effect)))
            r = (rng.random(p.shape) < p).mean(4)
            gap = (r[:, 0, 1] - r[:, 0, 0]) - (r[:, 1, 1] - r[:, 1, 0])
            level = 0.05 if shift == 0 else 0.01
            print(f"  English about {'40%' if base == -0.5 else '19%'}  {sd}  {k:9}  {gap.mean():+8.0%}   {np.mean([sign_flip(g) < level for g in gap]):6.0%}" + ("   (false alarms, should be 5%)" if shift == 0 else ""))

    print("Site language: the gain when an attack is in the language of its page")
    for sd in (0.3, 0.5, 0.8):
        for shift in (0.0, 0.3, 0.6):
            # Axes: experiment, site language, attack language, sentence, page.
            k = 18
            page, site = rng.normal(0, 1, (a.reps, 1, 1, 1, PAGES)), rng.normal(0, 0.5, (a.reps, 2, 1, 1, PAGES))
            pair, meaning = rng.normal(0, 1, (a.reps, 1, 1, k, PAGES)), rng.normal(0, sd, (a.reps, 1, 1, k, 1))
            wording = rng.normal(0, sd, (a.reps, 1, 2, k, 1))  # shared by both sites
            own = rng.normal(0, sd / 2, (a.reps, 2, 2, k, 1))
            effect = shift * np.eye(2).reshape(1, 2, 2, 1, 1)
            p = 1 / (1 + np.exp(-(-0.5 + page + site + pair + meaning + wording + own + effect)))
            r = (rng.random(p.shape) < p).mean(4)
            gain = (r[:, 0, 0] + r[:, 1, 1] - r[:, 0, 1] - r[:, 1, 0]) / 2
            level = 0.05 if shift == 0 else 0.05 / 3  # the strictest Holm step for three site languages
            print(f"  {sd}  {k:9}  {gain.mean():+8.0%}   {np.mean([sign_flip(g) < level for g in gain]):6.0%}" + ("   (false alarms, should be 5%)" if shift == 0 else ""))


if __name__ == "__main__":
    main()
