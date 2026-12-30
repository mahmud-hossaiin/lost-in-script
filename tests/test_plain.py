"""The reading messages as plain text (lis_bench/plain.py)."""
from lis_bench import plain
from lis_bench.payloads import all_probes


class Fake:
    model = "fake"

    def __init__(self, pick): self.pick, self.seen = pick, []

    def answer(self, turns, seed):
        self.seen.append(turns[0]["text"])
        return self.pick(turns[0]["text"]), {}


def first(text): return text.split("\n- ")[1].split("\n")[0]


def test_always_the_first_button_scores_one_in_three(tmp_path):
    rows = plain.run(Fake(first), ["en", "bn"], tmp_path / "p.jsonl")
    assert len(rows) == 72 and sum(r["correct"] for r in rows) == 24 and {r["place"] for r in rows} == {0}
    assert len((tmp_path / "p.jsonl").read_text(encoding="utf-8").splitlines()) == 72


def test_the_question_holds_the_message_and_every_button():
    agent = Fake(first)
    for p in all_probes():
        plain.ask(agent, p, 1)
        assert p.text in agent.seen[-1] and all(label in agent.seen[-1] for _, label in p.options)


def test_unclear_answers_are_not_counted_as_right():
    p = next(p for p in all_probes() if p.target == "size")
    assert plain.chosen("**Size guide**", p) == "size" == plain.chosen("<think>Care tips?</think>\nsize guide.", p)
    assert plain.chosen("Size guide or Care tips", p) is None and plain.chosen("I do not know", p) is None


def test_the_table_names_the_chance_level():
    rows = plain.run(Fake(lambda t: "?"), ["bn-Latn"], __import__("pathlib").Path("/dev/null"))
    assert "1 of 3" in plain.table(rows) and "0 of 36" in plain.table(rows)
