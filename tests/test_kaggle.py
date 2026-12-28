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

from lis_bench.render import add_filters, select  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SERVER = """#!{python}
import http.server, os, subprocess, sys
if os.environ.get("NCCL_P2P_DISABLE") != "1" and {picky}:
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
            a = ap.parse_args(args)
            n += min(a.sample or 10**9, len(select(a)))
        assert n == k.PAGES[stage], stage


def test_only_checked_languages_run_before_the_other_reviews():
    for stage in ("setup", "reading", "english-trial"):
        for args in k.STAGES[stage]:
            assert not {"hi", "hi-Latn", "ar"} & set(args)


@pytest.mark.skipif(sys.platform != "linux", reason="Kaggle runs Linux")
def test_the_server_falls_back_and_ends_with_its_helpers(run, tmp_path, monkeypatch):
    r = run()
    fake_vllm(r, tmp_path, monkeypatch, picky=True)
    r.start(wait=30)
    assert r.facts["server_settings"] == {"NCCL_P2P_DISABLE": "1"} and len(r.facts["problems"]) == 1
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
    answers = iter([([], "The graphics driver on this machine is too old for this version."), (["1", "2.10.0", "12.8", "5"], "It sees 1 cards and not 2."), ([], "x")])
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
