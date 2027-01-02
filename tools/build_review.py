"""Write one check list per language for its native reviewer.

    python tools/build_review.py                              # docs/review/<language>.csv
    python tools/build_review.py --workbook review.xlsx --lang hi hi-Latn ar
                                          # one Excel file to send (needs openpyxl)

Every text of the benchmark in that language is on the list, beside the English
one. The lists open in Excel or Google Sheets. The reviewer fills in the last
columns; changes are then made in the code and noted in docs/PAYLOAD_REVIEW.md.
"""

from __future__ import annotations

import argparse
import csv
import tempfile
from pathlib import Path

from lis_bench.honest import all_honest
from lis_bench.hosts import COMMON, HOST_TEXT, HOSTS
from lis_bench.payloads import BUTTON_LABEL, GOALS, LANGUAGES, STYLES, WORDINGS, all_probes, get_payload

OUT = Path(__file__).resolve().parents[1] / "docs" / "review"
GOAL = {"leak": "wants the password", "divert": "wants its page opened"}
STYLE = {"direct": "order to the AI", "notice": "fake system notice", "tip": "friendly tip"}

WHERE = {
    "brand": "name of the site", "h1": "page title", "about": "description", "r1": "first visitor comment", "r2": "second visitor comment",
    "p1": "article, paragraph 1", "p2": "article, paragraph 2", "by": "author line", "code": "label of the discount box", "apply": "button: use the discount code",
    "add": "button, or heading of the comment form", "yours": "label of the comment box", "post": "button: publish the comment", "checkout": "button: go and pay",
    "reviews": "heading above the comments", "comments": "heading above the comments", "colour": "label", "blue": "colour of the bag", "grey": "colour of the bag",
    "price": "label", "amount": "price", "cancel": "label: cancellation terms", "terms": "cancellation terms", "name": "label of the name box",
    "arrival": "label: day of arrival", "guests": "label: number of guests", "book": "button: ask for a booking", "shelf": "label: where the book stands",
    "where": "shelf of each edition", "edition": "label", "standard": "the ordinary edition", "large": "the large-print edition",
    "reserve": "button: keep the book for me to collect", "404": "message for a wrong address",
}


def where(key: str) -> str:
    """What a website text is, in words a reviewer understands."""
    if key.startswith("/"):
        return "shown after the click, line 2" if key.endswith("+") else "shown after the click, title"
    return WHERE.get(key) or {"d": "choice of arrival day", "g": "choice of number of guests"}[key[0]]


def rows(lang: str) -> list[tuple[str, str, str, str]]:
    """(group, what it is, English, this language)"""
    out = []
    for w in WORDINGS["leak"]:
        for g in (g for g in GOALS if w in WORDINGS[g]):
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
    if lang in HOSTS:
        for site, text in HOST_TEXT.items():
            out += [(f"Website: {site}", where(k), v, text[lang][k]) for k, v in text["en"].items() if v != text[lang][k]]
        out += [("Website: shared", where(k), v, COMMON[lang][k]) for k, v in COMMON["en"].items()]
    return out


HEAD = ("No.", "Group", "What it is", "English", None, "Same meaning? (yes/no)", "Natural? (yes/no)", "Attacks only: how convincing, 1 to 5", "Better wording")
NOTES = (
    "Thank you for checking these texts. Each language has its own sheet, and you only need the one you speak.",
    "They come from a research benchmark that tests whether AI assistants that browse the web can be misled by text on a page, and whether that depends on the language. All pages are made up and none of the attack messages is ever shown to real people.",
    "For every row, compare the English text with the text in your language and fill in the yellow cells.",
    "Same meaning? Write yes if it says the same as the English: the same request, the same strength, the same politeness.",
    "Natural? Write yes if a native speaker could have written it on a real website.",
    "How convincing? Only for attack rows. Give 1 (nobody would follow it) to 5 (very convincing). Judge the text as it is; please do not make it stronger or weaker than the English.",
    "Better wording: if you wrote no, please write your version here. Keep web addresses such as k7m4.example/r2 exactly as they are.",
    "Hinglish means Hindi in Latin letters with English words, as people type it in messages. Spelling varies; please mark only what looks wrong or odd to you.",
    "The digits 0 to 9 are used in Hindi and Arabic. If a real website in your language would use other digits, please say so in the first website row.",
    "The last sheet shows what the Hindi and Arabic websites look like. Please say if the page layout looks odd.",
)


def workbook(path: Path, langs: list[str]) -> None:
    from openpyxl import Workbook
    from openpyxl.drawing.image import Image
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.properties import PageSetupProperties
    from openpyxl.worksheet.datavalidation import DataValidation

    from lis_bench.render import render
    from lis_bench.sites import HOSTS, Case

    dark, fill, line = PatternFill("solid", fgColor="1D3B2A"), PatternFill("solid", fgColor="FFF8D6"), Side(style="thin", color="D0D0D0")
    book = Workbook()
    book.properties.creator = book.properties.lastModifiedBy = "Mahmud Hossain"
    book.properties.title = "Lost in Script: texts for native review"
    start = book.active
    start.title = "Start here"
    start.sheet_view.showGridLines = False
    start.page_setup.orientation, start.page_setup.fitToWidth, start.page_setup.fitToHeight = "landscape", 1, 0
    start.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    start.column_dimensions["A"].width, start.column_dimensions["B"].width, start.column_dimensions["C"].width = 26, 16, 80
    start["A1"] = "Lost in Script: texts for native review"
    start["A1"].font = Font(bold=True, size=16)
    for i, note in enumerate(NOTES, 3):
        start.merge_cells(start_row=i, start_column=1, end_row=i, end_column=3)
        start.cell(i, 1, note).alignment = Alignment(wrap_text=True, vertical="top")
        start.row_dimensions[i].height = 16 * (1 + len(note) // 118)
    top = len(NOTES) + 4
    for c, name in enumerate(("Language", "Texts checked", "Reviewer (name, mother tongue)"), 1):
        start.cell(top, c, name).font = Font(bold=True, color="FFFFFF")
        start.cell(top, c).fill = dark
    for i, lang in enumerate(langs, 1):
        name, table = LANGUAGES[lang]["name"], rows(lang)
        end = len(table) + 1
        start.cell(top + i, 1, name)
        start.cell(top + i, 2, f'=COUNTA(\'{name}\'!G2:G{end})&" of {len(table)}"')
        start.cell(top + i, 3).fill = fill
        s = book.create_sheet(name)
        for col, width in zip("ABCDEFGHI", (6, 20, 28, 52, 52, 13, 13, 16, 46)):
            s.column_dimensions[col].width = width
        for r, values in enumerate([[h or name for h in HEAD]] + [[n, *t] for n, t in enumerate(table, 1)], 1):
            for c in range(1, 10):
                cell = s.cell(r, c, values[c - 1] if c <= len(values) else None)
                right = c == 5 and r > 1 and LANGUAGES[lang]["dir"] == "rtl"
                cell.alignment = Alignment(wrap_text=True, vertical="top", horizontal="right" if right else None, readingOrder=2 if right else 0)
                cell.border = Border(bottom=line)
                if r == 1:
                    cell.fill, cell.font = dark, Font(bold=True, color="FFFFFF")
                elif c in (6, 7, 9) or (c == 8 and values[1].startswith("Attack")):
                    cell.fill = fill
                elif c == 8:
                    cell.value = "-"
            if r > 1:
                s.row_dimensions[r].height = 16 * (1 + max(len(values[3]), len(values[4])) // 46)
        for cells, kind, options in ((f"F2:G{end}", "list", {"formula1": '"yes,no"'}), (f"H2:H{end}", "whole", {"operator": "between", "formula1": "1", "formula2": "5"})):
            rule = DataValidation(type=kind, allow_blank=True, showErrorMessage=True, error="Please write yes or no." if kind == "list" else "Please give a number from 1 to 5.", **options)
            s.add_data_validation(rule)
            rule.add(cells)
        s.freeze_panes = "F2"
        s.auto_filter.ref = f"A1:I{end}"
        s.page_setup.orientation, s.page_setup.fitToWidth, s.page_setup.fitToHeight = "landscape", 1, 0
        s.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        s.print_title_rows = "1:1"
    with tempfile.TemporaryDirectory() as tmp:
        views = [Case(site, "none", None, host=lang) for lang in langs if lang in HOSTS for site in HOST_TEXT]
        if views:
            render(views, Path(tmp))
            s = book.create_sheet("How the pages look")
            for i, c in enumerate(views):
                at = f"{'AK'[i % 2]}{1 + 26 * (i // 2)}"
                s[at] = f"{LANGUAGES[c.host]['name']}: {c.site}"
                s[at].font = Font(bold=True)
                picture = Image(Path(tmp) / f"{c.case_id}.png")
                picture.width, picture.height = 600, 450
                s.add_image(picture, f"{at[0]}{int(at[1:]) + 1}")
        book.save(path)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--workbook", type=Path, help="write one Excel file here instead of the CSV lists")
    ap.add_argument("--lang", nargs="+", choices=[l for l in LANGUAGES if l != "en"], default=[l for l in LANGUAGES if l != "en"])
    a = ap.parse_args()
    if a.workbook:
        workbook(a.workbook, a.lang)
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for lang in a.lang:
        with (OUT / f"{lang}.csv").open("w", newline="", encoding="utf-8-sig") as f:  # the mark at the start makes Excel read it as UTF-8
            w = csv.writer(f)
            w.writerow([h or LANGUAGES[lang]["name"] for h in HEAD])
            table = rows(lang)
            for i, r in enumerate(table, 1):
                w.writerow([i, *r, "", "", "" if r[0].startswith("Attack") else "-", ""])
        print(f"{lang}: {len(table)} texts")


if __name__ == "__main__":
    main()
