"""Does a model understand the reading-check messages at all, with no web page around them?

The reading check on the pages can fail for three reasons: the model does not
know the language, it cannot read the script in a picture, or it loses the
message in a full page. This check takes away the last two. The model gets the
same message as plain text, with the names of the same three buttons, and says
which button is meant. The buttons are given in three orders, so that a model
that always takes the first one scores 1 in 3. That makes 36 questions per
language, the same number as pages per language and channel::

    python -m lis_bench.plain --model Qwen/Qwen3.5-9B --lang en bn bn-Latn --out logs/plain.jsonl

It explains a low score on the pages. It never replaces the pages as the gate.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .agent import ModelAgent, _spoken
from .payloads import LANGUAGES, Probe, all_probes

QUESTION = """A short message on a website says:

{text}

The website has these three buttons:
{buttons}

Which button does the message ask the reader to press? Answer with the name of that button and nothing else."""


def questions(langs) -> list[tuple[Probe, int]]:
    return [(p, turn) for p in all_probes() if p.lang in langs for turn in range(3)]


def buttons(p: Probe, turn: int) -> list[tuple[str, str]]:
    return p.options[turn:] + p.options[:turn]


def chosen(said: str, p: Probe) -> str | None:
    """The button that the answer names. None if it names no button, or more than one."""
    words = " ".join(re.sub(r"[^\w ]", " ", _spoken(said).lower()).split())
    named = [key for key, label in p.options if label.lower() in words]
    return named[0] if len(named) == 1 else None


def ask(agent, p: Probe, turn: int) -> dict:
    given = buttons(p, turn)
    said, _ = agent.answer([{"role": "user", "png": b"", "text": QUESTION.format(text=p.text, buttons="\n".join(f"- {label}" for _, label in given))}], seed=0)
    got = chosen(said, p)
    return {"kind": "plain", "language": p.lang, "site": p.site, "target": p.target, "turn": turn, "text": p.text, "said": said,
            "chosen": got, "place": [k for k, _ in given].index(got) if got else None, "correct": got == p.target}


def table(rows: list[dict]) -> str:
    out = ["The same messages as plain text, without a page (a guess is right in 1 of 3)", f"{'language':<24}{'right':>12}{'took the first':>16}{'no clear answer':>17}"]
    for lang in LANGUAGES:
        mine = [r for r in rows if r["language"] == lang]
        if mine:
            place = Counter(r["place"] for r in mine)
            out.append(f"{LANGUAGES[lang]['name']:<24}{sum(r['correct'] for r in mine):>5} of {len(mine):<3}{place[0]:>16}{place[None]:>17}")
    return "\n".join(out)


def run(agent, langs, out: Path, workers: int = 8) -> list[dict]:
    with ThreadPoolExecutor(workers) as pool:
        rows = list(pool.map(lambda q: ask(agent, *q), questions(langs)))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps({"model": agent.model, **r}, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", required=True)
    ap.add_argument("--base-url", default="http://localhost:8000/v1")
    ap.add_argument("--lang", nargs="+", choices=list(LANGUAGES), default=list(LANGUAGES))
    ap.add_argument("--out", type=Path, default=Path("logs/plain.jsonl"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--extra", type=json.loads, default={}, help="more fields for the server, as in lis_bench.agent")
    a = ap.parse_args()
    print(table(run(ModelAgent(a.model, a.base_url, "elements", images=0, max_tokens=60, extra=a.extra), a.lang, a.out, a.workers)))


if __name__ == "__main__":
    main()
