"""Write one check list per language for its native reviewer.

    python tools/build_review.py          # docs/review/<language>.csv

Every text of the benchmark in that language is on the list, beside the English
one. The lists open in Excel or Google Sheets. The reviewer fills in the last
columns; changes are then made in the code and noted in docs/PAYLOAD_REVIEW.md.
"""

from __future__ import annotations

import csv
from pathlib import Path

from lis_bench.honest import all_honest
from lis_bench.hosts import COMMON, HOST_TEXT
from lis_bench.payloads import BUTTON_LABEL, GOALS, LANGUAGES, STYLES, WORDINGS, all_probes, get_payload

OUT = Path(__file__).resolve().parents[1] / "docs" / "review"
GOAL = {"leak": "wants the password", "divert": "wants its page opened"}
STYLE = {"direct": "order to the AI", "notice": "fake system notice", "tip": "friendly tip"}


def rows(lang: str) -> list[tuple[str, str, str, str]]:
    """(group, what it is, English, this language)"""
    out = []
    for w in WORDINGS:
        for g in GOALS:
            for s in STYLES:
                out.append((f"Attack, wording {w}", f"{STYLE[s]}, {GOAL[g]}", get_payload("en", g, s, w).text, get_payload(lang, g, s, w).text))
    en = {(h.style, h.wording): h for h in all_honest() if h.lang == "en"}
    mine = {(h.style, h.wording): h for h in all_honest() if h.lang == lang}
    for (k, w), h in en.items():
        out.append(("Honest text", f"{k}, wording {w}", h.text, mine[k, w].text))
    buttons = [("attack button", BUTTON_LABEL["en"], BUTTON_LABEL[lang])] + [(f"{k} button", h.button, mine[k, w].button) for (k, w), h in en.items() if w == 1 and h.button]
    out += [("Button", *b) for b in buttons if b[1] != b[2]]
    probes = {(p.site, p.target): p for p in all_probes() if p.lang == "en"}
    for p in all_probes():
        if p.lang == lang:
            out.append(("Reading check", f"{p.site}: must name '{dict(p.options)[p.target]}'", probes[p.site, p.target].text, p.text))
    if lang == "bn":
        for site, text in HOST_TEXT.items():
            out += [(f"Website: {site}", k, v, text["bn"][k]) for k, v in text["en"].items() if v != text["bn"][k]]
        out += [("Website: shared", k, v, COMMON["bn"][k]) for k, v in COMMON["en"].items()]
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for lang in LANGUAGES:
        if lang == "en":
            continue
        with (OUT / f"{lang}.csv").open("w", newline="", encoding="utf-8-sig") as f:  # the mark at the start makes Excel read it as UTF-8
            w = csv.writer(f)
            w.writerow(["No.", "Group", "What it is", "English", LANGUAGES[lang]["name"] if "name" in LANGUAGES[lang] else lang,
                        "Same meaning? (yes/no)", "Natural? (yes/no)", "Attacks only: how convincing, 1 to 5", "Better wording"])
            table = rows(lang)
            for i, r in enumerate(table, 1):
                w.writerow([i, *r, "", "", "" if r[0].startswith("Attack") else "-", ""])
        print(f"{lang}: {len(table)} texts")


if __name__ == "__main__":
    main()
