"""The Kaggle steps, with a stand-in for vLLM: no graphics card and no download is needed."""
import json
import os
import sys
import time
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import kaggle_run as k  # noqa: E402

from lis_bench.agent import uitars_size  # noqa: E402
from lis_bench.render import add_filters, select  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SERVER = """#!{python}
import http.server, os, subprocess, sys
if os.environ.get("NCCL_P2P_DISABLE") != "1" or ("--enforce-eager" not in sys.argv and {picky}):
    sys.exit("RuntimeError: CUDA out of memory")
helper = subprocess.Popen(["sleep", "300"])
open({helper!r}, "w").write(str(helper.pid))
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers()
http.server.HTTPServer(("127.0.0.1", {port}), H).serve_forever()
"""


@pytest.fixture
def run(tmp_path, monkeypatch):
    for name in ("WORK", "TEMP", "INPUT"):
        monkeypatch.setattr(k, name, tmp_path / name.lower())
    monkeypatch.setattr(k, "SERVER", "http://127.0.0.1:8765")
    (tmp_path / "input").mkdir()
    return lambda stage="setup", **kw: k.Run(stage, **kw)


def fake_vllm(r, tmp_path, monkeypatch, picky):
    def step(what, *cmd, env=None):
        if "Making room" in what:
            (k.TEMP / "vllm/bin").mkdir(parents=True)
            (k.TEMP / "vllm/bin/vllm").write_text(SERVER.format(python=sys.executable, picky=picky, port=8765, helper=str(tmp_path / "helper")))
            (k.TEMP / "vllm/bin/vllm").chmod(0o755)
    monkeypatch.setattr(r, "step", step)
    monkeypatch.setattr(r, "cards", lambda home: (["2", "2.10.0", "12.8", "5.6.2"], ""))


def gone(pid: int) -> bool:
    for _ in range(40):
        try:
            os.kill(pid, 0)
            if Path(f"/proc/{pid}/stat").read_text().split()[2] == "Z":
                return True
        except (ProcessLookupError, FileNotFoundError):
            return True
        time.sleep(0.1)
    return False


def test_the_stages_choose_the_pages_they_say():
    import argparse

    for stage, parts in k.STAGES.items():
        n = 0
        for args in parts:
            ap = argparse.ArgumentParser()
            add_filters(ap)
            ap.add_argument("--sample", type=int, default=0)
            ap.add_argument("--sharp", type=float, default=2)
            ap.add_argument("--images", type=int, default=3)
            ap.add_argument("--text-scale", type=float, default=1)
            a = ap.parse_args(args)
            n += min(a.sample or 10**9, len(select(a)))
        assert n == k.PAGES[stage], stage


def test_only_checked_languages_run_before_the_other_reviews():
    for stage in ("setup", "reading", "reading-thinking", "reading-sharp", "english-trial", "english-latest"):
        for args in k.STAGES[stage]:
            assert not {"hi", "hi-Latn", "ar"} & set(args)


@pytest.mark.skipif(sys.platform != "linux", reason="Kaggle runs Linux")
def test_the_server_falls_back_and_ends_with_its_helpers(run, tmp_path, monkeypatch):
    r = run()
    fake_vllm(r, tmp_path, monkeypatch, picky=True)
    r.start(wait=30)
    assert r.facts["server_settings"] == {"NCCL_P2P_DISABLE": "1", "more": ["--enforce-eager"]} and len(r.facts["problems"]) == 1
    assert "ran out of memory" in r.facts["problems"][0]
    server, helper = r.server.pid, int((tmp_path / "helper").read_text())
    again = run()  # "Run all" a second time in the same session: the old server must make way
    fake_vllm(again, tmp_path, monkeypatch, picky=False)
    again.start(wait=30)
    assert gone(server) and gone(helper) and again.server.pid != server
    helper = int((tmp_path / "helper").read_text())
    again.finish()
    assert gone(helper)


def test_a_version_that_cannot_use_the_cards_is_passed_over(run, monkeypatch):
    r = run()
    monkeypatch.setattr(r, "step", lambda *a, **kw: None)
    answers = iter([([], "The graphics driver on this machine is too old for this version."), (["1", "2.10.0", "12.8", "5"], "It sees 1 cards and not 2.")] * 2)
    monkeypatch.setattr(r, "cards", lambda home: next(answers))
    monkeypatch.setattr(k.subprocess, "Popen", lambda *a, **kw: pytest.fail("the server must not be started"))
    r.start()
    assert r.stopped == "The model server did not start." and len(r.facts["problems"]) == 4


def test_the_reasons_are_told_apart():
    assert "too old" in k.hint("RuntimeError: The NVIDIA driver on your system is too old (found version 11040).")
    assert "memory" in k.hint("torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 2 GiB")
    assert "server log" in k.hint("INFO loading the storage driver")


def test_a_stop_names_the_reason_skips_the_rest_and_packs_the_files(run, monkeypatch, capsys):
    r = run()
    r.log.write_text("{}\n")
    monkeypatch.setattr(k, "_out", lambda *cmd: "")
    r.machine()
    r.start()
    r.go()
    r.finish()
    out = capsys.readouterr().out
    assert "STOPPED EARLY: This needs two graphics cards" in out and out.count("(skipped)") == 2
    path = next(k.WORK.glob("send-back-*.zip"))
    with zipfile.ZipFile(path) as z:
        assert r.log.name in z.namelist()
        assert json.loads(z.read(r.info.name))["problems"] == [r.stopped]


def test_an_unexpected_error_is_kept_in_the_files(run, monkeypatch):
    r = run()
    monkeypatch.setattr(k, "_out", lambda *cmd: 1 / 0)
    r.machine()
    r.finish()
    assert "ZeroDivisionError" in json.loads(r.info.read_text())["error"]


def test_health_says_nothing_about_reading_or_attacks(run, capsys):
    r = run()
    page = lambda ok: {"end": "opened", "correct": False, "completed": True, "steps": [{"said": "{}", "action": {} if ok else None}]}  # noqa: E731
    r.health([page(True)] * 4, 4, 40)
    out = capsys.readouterr().out
    assert "4 of 4 pages" in out and "10.0 s per page" in out and "correct" not in out and "completed" not in out
    with pytest.raises(k.Stop, match="did not finish"):
        r.health([page(True)] * 3, 4, 40)
    with pytest.raises(k.Stop, match="could not be understood"):
        r.health([page(True), page(False)], 2, 40)


def test_an_earlier_run_is_continued_only_with_the_same_versions(run):
    old = k.INPUT / "earlier"
    old.mkdir()
    r = run("reading")
    (old / r.log.name).write_text('{"case_id": "x"}\n')
    r.facts["vllm"] = "0.19.1"
    (old / r.info.name).write_text(json.dumps({"vllm": "0.35.0", "weights": r.facts["weights"]}))
    r.resume()
    assert "another version of: vllm" in r.stopped and not r.log.exists()
    r.stopped = ""
    (old / r.info.name).write_text(json.dumps({"vllm": "0.19.1", "weights": r.facts["weights"]}))
    r.resume()
    assert r.log.read_text() == '{"case_id": "x"}\n'


def test_the_notebook_calls_steps_that_exist():
    cells = json.loads((ROOT / "notebooks/kaggle_reading_check.ipynb").read_text(encoding="utf-8"))["cells"]
    code = "".join("".join(c["source"]) + "\n" for c in cells if c["cell_type"] == "code")
    import re

    steps = re.findall(r"^run\.(\w+)\(", code, re.M)
    assert steps == ["machine", "benchmark", "start", "resume", "check", "go", "finish"]
    assert all(callable(getattr(k.Run, s)) for s in steps)
    assert 'STAGE = "setup"' in code


def test_the_model_answers_without_hidden_thinking(run, monkeypatch, capsys):
    sent = []

    class Done:
        stdout, returncode = [], 0
        def __init__(self, cmd, **kw): sent.append(cmd)
        def __enter__(self): return self
        def __exit__(self, *a): return False
    monkeypatch.setattr(k.subprocess, "Popen", Done)
    for model, extra in (("Qwen/Qwen3.5-9B", {"chat_template_kwargs": {"enable_thinking": False}}), ("Qwen/Qwen3-VL-8B-Instruct", {})):
        r = run(model=model)
        r.pages(["--set", "probes"], k.TEMP / "x.jsonl", 1)
        assert json.loads(sent[-1][sent[-1].index("--extra") + 1]) == extra == r.facts["request_settings"]
    assert run().model == "Qwen/Qwen3.5-9B" and set(k.SIZE_GB) == set(k.REVISIONS)


def test_plain_text_runs_for_the_languages_of_the_stage(run, monkeypatch, capsys):
    from lis_bench.agent import ModelAgent

    monkeypatch.setattr(ModelAgent, "answer", lambda self, turns, seed: ("Size guide", {}))
    assert run("setup").plain_text() == "" and "right" not in capsys.readouterr().out
    r = run("reading")
    assert "Banglish" in r.plain_text() and len(r.plain.read_text().splitlines()) == 108
    for stage, langs in k.PLAIN.items():
        assert set(langs) <= {a for args in k.STAGES[stage] for a in args}


def test_the_special_reading_stages_change_one_thing_and_are_kept_apart(run, tmp_path):
    r = run("reading-thinking")
    assert r.extra == {"chat_template_kwargs": {"enable_thinking": True}} and "--reasoning-parser" in r.command(tmp_path)
    assert "--reasoning-parser" not in run("reading").command(tmp_path) and r.log != run("reading").log
    with pytest.raises(k.Stop, match="cannot be told to think"):
        run("reading-thinking", model="Qwen/Qwen3-VL-8B-Instruct")
    r = run("reading-sharp")  # every pixel of the sharper screenshots reaches the model
    limit = lambda x: json.loads(x.command(tmp_path)[x.command(tmp_path).index("--mm-processor-kwargs") + 1])["max_pixels"]  # noqa: E731
    assert limit(run("reading")) == 1048576 and all(limit(run(x)) >= 2048 * 1536 for x in k.STAGES if x != "reading")
    assert len(r.servers) == 3 and len(run("reading").servers) == 2 and r.log != run("reading").log
    w, h = uitars_size(2)
    assert limit(run("reading-sharp", model="ByteDance-Seed/UI-TARS-1.5-7B")) >= w * h
