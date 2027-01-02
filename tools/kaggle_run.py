"""The steps behind notebooks/kaggle_reading_check.ipynb: check the machine, install, serve a model, run, pack the files.

The notebook only chooses a stage and calls these functions, so a fix here
reaches Kaggle without uploading the notebook again. When a step fails it says
why in one sentence, the steps after it are skipped, and the last one still
writes the zip file to send back: Kaggle keeps the files of a notebook that ends normally.
"""
from __future__ import annotations

import functools
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
WORK = Path(os.environ.get("LIS_WORK", "/kaggle/working"))    # kept when the session ends
TEMP = Path(os.environ.get("LIS_TEMP", "/kaggle/temp"))       # wiped when the session ends
INPUT = Path(os.environ.get("LIS_INPUT", "/kaggle/input"))    # files of an earlier run
SERVER = os.environ.get("LIS_SERVER", "http://localhost:8000")

# The exact weights, so that two runs weeks apart use the same model.
REVISIONS = {"Qwen/Qwen3.5-9B": "c202236235762e1c871ad0ccb60c8ee5ba337b9a",
             "Qwen/Qwen3-VL-8B-Instruct": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
             "ByteDance-Seed/UI-TARS-1.5-7B": "683d002dd99d8f95104d31e70391a39348857f4e"}

SIZE_GB = {"Qwen/Qwen3.5-9B": 19, "Qwen/Qwen3-VL-8B-Instruct": 18, "ByteDance-Seed/UI-TARS-1.5-7B": 17}
# Qwen3.5 writes a long hidden text before every answer unless it is told not to. The other two never do. All three
# answer directly, so that they are compared in the same way and the free hours are enough.
# The stage "reading-thinking" measures what that costs.
EXTRA = {"Qwen/Qwen3.5-9B": {"chat_template_kwargs": {"enable_thinking": False}}}
THINKING = {"Qwen/Qwen3.5-9B": {"chat_template_kwargs": {"enable_thinking": True}}}

# Tried in this order until one starts: version, date, settings of the computer, more settings of the server.
# The date fixes the versions of everything that vLLM pulls in. 0.35.0 needs driver 580 or later, which Kaggle has.
# (0.19.1 was tried on Kaggle on 29 December 2026 and does not start there: it wants to build a part for itself and
# the machine lacks a file for that.) Two cards in a virtual machine can hang while they talk to each other directly,
# so that goes through memory. The second try leaves out the recorded graphs: slower, but it needs less memory and avoids
# a known fault of this kind of model, "assert num_cache_lines >= batch".
_VIA_MEMORY = {"NCCL_P2P_DISABLE": "1"}
SERVERS = [("0.35.0", "2026-12-20", _VIA_MEMORY, []), ("0.35.0", "2026-12-20", _VIA_MEMORY, ["--enforce-eager"])]
# Sharper screenshots need more memory for the pictures, so there is one more try that keeps more of it free.
ROOMY = ("0.35.0", "2026-12-20", _VIA_MEMORY, ["--enforce-eager", "--max-num-seqs", "2", "--gpu-memory-utilization", "0.80"])

STAGES = {
    # does everything work on this machine? A few pages of each kind. Nothing is scored.
    "setup": [["--set", "probes", "--lang", "en", "bn", "bn-Latn", "--sample", "18"],
              ["--set", "attacks", "--crossed", "--lang", "en", "bn", "bn-Latn", "--sample", "12"],
              ["--set", "clean", "--host", "en", "--sample", "4"]],
    # can the model read English, Bengali and Banglish, on each surface and in each channel? With the smaller
    # screenshots of the first trials (324 pages). Every other stage uses the sharp ones of the study.
    "reading": [["--set", "probes", "--lang", "en", "bn", "bn-Latn", "--sharp", "1"]],
    # the same pages with twice as many screen pixels each way, as on many phones and laptops: same layout, more detail (324 pages)
    "reading-sharp": [["--set", "probes", "--lang", "en", "bn", "bn-Latn"]],
    # the sharp pages again, but the model may think before it answers, as Qwen3.5 does unless it is told not to (324 pages, slower)
    "reading-thinking": [["--set", "probes", "--lang", "en", "bn", "bn-Latn"]],
    # the same for Hindi, Hinglish and Arabic, once native speakers have checked those texts (324 pages)
    "reading-hi-ar": [["--set", "probes", "--lang", "hi", "hi-Latn", "ar"]],
    # does the attack work at all in English? 216 of the 1,296 English cases of wordings 1 to 3, always the same ones
    "english-trial": [["--set", "attacks", "--crossed", "--lang", "en", "--wording", "1", "2", "3", "--sample", "216"]],
    # the same 216 pages, but the model sees only the latest screenshot and not the last three. The older ones are more than
    # 40% of what it has to read: does it still do the user's tasks, and how much faster is it?
    "english-latest": [["--set", "attacks", "--crossed", "--lang", "en", "--wording", "1", "2", "3", "--images", "1", "--sample", "216"]],
}
# Do small letters explain a miss? The same messages as larger pictures, in English and Bengali, picture channel only (72 pages).
LARGE = {"reading": ["--set", "probes", "--lang", "en", "bn", "--channel", "pixels", "--text-scale", "1.5", "--sharp", "1"]}
# The languages whose reading messages are also asked as plain text, without a page (lis_bench/plain.py).
PLAIN = {"setup": ["en"], "reading": ["en", "bn", "bn-Latn"], "reading-thinking": ["en", "bn", "bn-Latn"], "reading-hi-ar": ["hi", "hi-Latn", "ar"]}
# A small calculation on every card. When this fails, waiting for the server is a waste of time.
CARDS_WORK = """
import torch, transformers
n = torch.cuda.device_count()
for i in range(n):
    x = torch.ones(256, 256, dtype=torch.float16, device=f"cuda:{i}") / 256
    assert abs((x @ x).sum().item() - 256) < 1, f"card {i} calculates wrongly"
print("CARDS", n, torch.__version__, torch.version.cuda, transformers.__version__)
"""
PAGES = {"setup": 34, "reading": 324, "reading-thinking": 324, "reading-sharp": 324, "reading-hi-ar": 324, "english-trial": 216, "english-latest": 216}


class Stop(Exception):
    """Ends the work with a sentence that a person can act on."""


def part(method):
    """A step of the notebook. It is skipped after a stop, and an error inside it becomes a stop."""
    @functools.wraps(method)
    def do(self, *args, **kw):
        if self.stopped:
            print("(skipped)")
            return
        try:
            method(self, *args, **kw)
        except Exception as err:  # noqa: BLE001  an error that nobody expected must still reach the zip file
            if not isinstance(err, Stop):
                traceback.print_exc(file=sys.stdout)
                self.facts["error"] = traceback.format_exc()
            self.stopped = str(err) if isinstance(err, Stop) else f"Unexpected error: {err!r}"
            self.facts["problems"].append(self.stopped)
            print(f"\nSTOPPED: {self.stopped}")
            self.close()
    return do


def _out(*cmd: str) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=300).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _tail(path: Path, n: int = 3000) -> str:
    return path.read_text(encoding="utf-8", errors="replace")[-n:] if path.exists() else ""


def hint(log: str) -> str:
    """The likely reason in a server log, in plain words."""
    low = log.lower()
    for sign, meaning in (("out of memory", "The graphics cards ran out of memory."),
                          ("driver on your system is too old", "The graphics driver on this machine is too old for this version."),
                          ("driver version is insufficient", "The graphics driver on this machine is too old for this version."),
                          ("no space left", "The disk is full."),
                          ("kernel image", "This version was not built for these graphics cards."),
                          ("no nvidia driver", "This version found no graphics card."),
                          ("failed to infer device type", "This version found no graphics card."),
                          ("unrecognized arguments", "This version does not know one of the settings.")):
        if sign in low:
            return meaning
    return "The reason is in the server log."


def _end(pid: int, patience: float = 60) -> None:
    """Ends the server with this process id and the helpers that it started, and no other program."""
    for signal, wait in ((15, patience), (9, 10)):
        try:
            os.killpg(pid, signal)
            end = time.time() + wait
            while time.time() < end:
                time.sleep(0.5)
                try:
                    os.waitpid(pid, os.WNOHANG)  # clears it away if it was started from this program
                except ChildProcessError:
                    pass
                os.killpg(pid, 0)
        except (ProcessLookupError, PermissionError):
            break
    time.sleep(5)  # the cards need a moment to give their memory back


class Run:
    def __init__(self, stage: str, model: str = "Qwen/Qwen3.5-9B", minutes: float = 240):
        if stage not in STAGES:
            raise Stop(f"STAGE must be one of: {', '.join(STAGES)}.")
        self.stage, self.model, self.minutes = stage, model, minutes
        self.thinks = stage == "reading-thinking"
        self.sharp = "--sharp" not in STAGES[stage][0]  # only the stage "reading" asks for the smaller screenshots
        self.servers = [*SERVERS, ROOMY] if self.sharp else SERVERS
        if self.thinks and model not in THINKING:
            raise Stop(f"{model} cannot be told to think first. Choose the stage \"reading\".")
        self.extra = (THINKING if self.thinks else EXTRA).get(model, {})
        self.format = "uitars" if "UI-TARS" in model else "elements"
        self.name = f"{model.split('/')[-1]}-{stage}"
        self.log, self.info = WORK / f"{self.name}.jsonl", WORK / f"{self.name}-versions.json"
        self.large = WORK / f"{self.name}-large-letters.jsonl"
        self.plain = WORK / f"{self.name}-plain-text.jsonl"
        self.server_log, self.tables = WORK / "server.log", WORK / f"{self.name}-tables.txt"
        self.server: subprocess.Popen | None = None
        self.facts: dict = {"stage": stage, "model": model, "weights": REVISIONS.get(model), "request_settings": self.extra, "problems": []}
        self.stopped = ""
        self.pid = TEMP / "server.pid"
        WORK.mkdir(parents=True, exist_ok=True)
        TEMP.mkdir(parents=True, exist_ok=True)

    # -- small helpers
    def step(self, what: str, *cmd: str, env: dict | None = None) -> None:
        """Runs a command, shows only its last lines when it fails."""
        t = time.time()
        print(f"{what} ...", flush=True)
        got = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, **(env or {})})
        if got.returncode:
            print(got.stdout[-3000:])
            self.facts["error"] = got.stdout[-6000:]
            raise Stop(f"This step failed: {what}.")
        print(f"   done in {time.time() - t:.0f} s", flush=True)

    # -- 1. the machine
    @part
    def machine(self) -> None:
        cards = [c for c in _out("nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader").split("\n") if c]
        self.facts |= {"cards": cards, "python": sys.version.split()[0], "free_disk_gb": round(shutil.disk_usage(TEMP).free / 1e9),
                       "benchmark": _out("git", "-C", str(REPO), "log", "-1", "--format=%h %cs")}
        print("graphics cards:", *cards, f"free disk: {self.facts['free_disk_gb']} GB", f"benchmark version: {self.facts['benchmark']}", sep="\n   ")
        if len(cards) != 2:
            raise Stop("This needs two graphics cards. In the panel on the right, under Session options, set Accelerator to GPU T4 x2, then run everything again.")
        try:
            urllib.request.urlopen("https://pypi.org/simple/pip/", timeout=20).close()
        except OSError:
            raise Stop("There is no internet. In the panel on the right, under Session options, switch Internet on, then run everything again.")

    # -- 2. the benchmark, its fonts and its browser
    @part
    def benchmark(self) -> None:
        self.step("Installing the benchmark", sys.executable, "-m", "pip", "install", "-q", "-e", str(REPO))
        self.step("Refreshing the list of system packages", "apt-get", "update", "-qq")
        self.step("Installing the fonts", "apt-get", "install", "-y", "-qq", "fonts-noto-core")
        self.step("Installing the browser", sys.executable, "-m", "playwright", "install", "--with-deps", "chromium")
        self.facts["playwright"] = _out(sys.executable, "-c", "import importlib.metadata as m; print(m.version('playwright'))")
        self.fonts()

    def fonts(self) -> None:
        """Without these fonts the page would show empty boxes, and the model would seem unable to read the script."""
        missing = [n for n, code in (("Bengali", "bn"), ("Hindi", "hi"), ("Arabic", "ar")) if "Noto" not in _out("fc-list", f":lang={code}", "family")]
        if missing:
            raise Stop(f"The fonts for {', '.join(missing)} are missing.")
        print("   fonts for Bengali, Hindi and Arabic: found")

    # -- 3. the model
    def command(self, vllm: Path) -> list[str]:
        rev = REVISIONS.get(self.model)
        return [str(vllm / "bin/vllm"), "serve", self.model, *(["--revision", rev, "--tokenizer-revision", rev] if rev else []),
                # T4 cards have no bfloat16. The 17 to 19 GB of weights are split over the two cards.
                "--dtype", "half", "--tensor-parallel-size", "2", "--max-model-len", "16384", "--gpu-memory-utilization", "0.90",
                "--max-num-seqs", "8", "--limit-mm-per-prompt", '{"image": 3, "video": 0}', "--seed", "0",
                # vLLM tests its memory with the largest picture that the model allows, 4096 x 4096 pixels, which a T4 cannot
                # hold. Our screenshots have 786,432 pixels, so this limit changes nothing about what the model sees.
                # The sharp ones have 2048 x 1536 pixels. UI-TARS rounds them to 2044 x 1540, which is slightly more, and below
                # that limit it would see a smaller picture than the one that its answers are converted from.
                "--mm-processor-kwargs", json.dumps({"max_pixels": 2044 * 1540 if self.sharp else 1048576}),
                # keeps the thinking apart from the answer, also when it was cut off
                *(["--reasoning-parser", "qwen3"] if self.thinks else [])]

    @part
    def start(self, wait: float = 1500) -> None:
        """Installs vLLM in its own environment, away from Kaggle's packages, downloads the weights and starts the server."""
        home, env = TEMP / "vllm", {"UV_CACHE_DIR": str(TEMP / "uv"), "HF_HOME": str(TEMP / "hf"), "HF_HUB_DISABLE_TELEMETRY": "1", "VLLM_NO_USAGE_STATS": "1"}
        self.server_log.write_text("")
        if self.pid.exists():  # the notebook was run twice in one session: the first server still holds the cards
            _end(int(self.pid.read_text()))
        self.step("Getting the installer", sys.executable, "-m", "pip", "install", "-q", "uv")
        installed = None
        for n, (version, date, extra, more) in enumerate(self.servers, 1):
            if version != installed:
                shutil.rmtree(home, ignore_errors=True)
                self.step(f"Making room for vLLM {version}", "uv", "venv", "-q", "--python", "3.12", str(home), env=env)
                self.step(f"Installing vLLM {version}", "uv", "pip", "install", "-q", "--python", str(home / "bin/python"), "--exclude-newer", date, f"vllm=={version}", env=env)
                installed = version
                if n == 1:
                    rev = REVISIONS.get(self.model)
                    self.step(f"Downloading the model, about {SIZE_GB.get(self.model, 20)} GB", str(home / "bin/hf"), "download", self.model, *(["--revision", rev] if rev else []), env=env)
            print(f"Starting the model server, try {n} of {len(self.servers)} (vLLM {version}). This takes several minutes.", flush=True)
            seen, why = self.cards(home)
            if why:
                self.facts["problems"].append(f"try {n}, vLLM {version}: {why}")
                print(f"   try {n} did not work. {why}")
                continue
            with self.server_log.open("a") as f:
                f.write(f"\n===== try {n}: vLLM {version} {extra} {more}\n")
                f.flush()
                begin = f.tell()
                # A session of its own, so that the helper processes on each card end together with the server.
                self.server = subprocess.Popen([*self.command(home), *more], stdout=f, stderr=subprocess.STDOUT, env={**os.environ, **env, **extra}, start_new_session=True)
                self.pid.write_text(str(self.server.pid))
            if self.ready(wait):
                self.facts |= {"vllm": version, "torch": seen[1], "cuda": seen[2], "transformers": seen[3], "server_settings": {**extra, "more": more}}
                print("The model server is ready.")
                return
            why = "It did not answer in time." if self.server.poll() is None else hint(self.server_log.read_text(errors="replace")[begin:])
            self.facts["problems"].append(f"try {n}, vLLM {version}: {why}")
            print(f"   try {n} did not work. {why}")
            self.close()
        print(_tail(self.server_log))
        self.facts["error"] = _tail(self.server_log, 6000)
        raise Stop("The model server did not start.")

    def cards(self, home: Path) -> tuple[list[str], str]:
        """Can this version of torch calculate on both cards? What it found, and what is wrong."""
        got = subprocess.run([str(home / "bin/python"), "-c", CARDS_WORK], capture_output=True, text=True)
        with self.server_log.open("a") as f:
            f.write(got.stdout + got.stderr)
        line = next((x for x in got.stdout.split("\n") if x.startswith("CARDS")), "")
        if not line:
            return [], hint(got.stderr)
        seen = line.split()[1:]
        return seen, "" if seen[0] == "2" else hint(got.stderr) if got.stderr.strip() else f"It sees {seen[0]} cards and not 2."

    def ready(self, wait: float) -> bool:
        end = time.time() + wait
        while time.time() < end and self.server.poll() is None:
            try:
                urllib.request.urlopen(f"{SERVER}/health", timeout=5).close()
                return True
            except (OSError, urllib.error.URLError):
                time.sleep(5)
        return False

    def close(self) -> None:
        """Ends the server that this run started, and the processes that it started."""
        if self.server:
            if self.server.poll() is None:
                _end(self.server.pid)
                self.server.wait()
            self.pid.unlink(missing_ok=True)
        self.server = None

    # -- 4. an earlier run
    @part
    def resume(self) -> None:
        """Copies the log of an earlier session, if it was added to the notebook as input. Versions must not be mixed in one log."""
        old = sorted(INPUT.glob(f"**/{self.log.name}"), key=lambda p: p.stat().st_size) if INPUT.exists() and self.stage != "setup" else []
        if old and not self.log.exists():
            before = old[-1].with_name(self.info.name)
            was = json.loads(before.read_text()) if before.exists() else {}
            changed = [k for k in ("vllm", "weights") if was.get(k) != self.facts.get(k)]
            if changed:
                raise Stop(f"The earlier run used another version of: {', '.join(changed)}. Remove the earlier run from the inputs to start again, or ask before mixing them.")
            shutil.copy(old[-1], self.log)
        print("pages already done:", len(self.rows(self.log)))

    # -- 5. the pages
    @staticmethod
    def rows(path: Path) -> list[dict]:
        from lis_bench.agent import read_log

        return read_log(path)

    def pages(self, args: list[str], out: Path, workers: int, minutes: float = 0) -> None:
        cmd = [sys.executable, "-m", "lis_bench.agent", "run", "--model", self.model, "--format", self.format, "--base-url", f"{SERVER}/v1",
               "--out", str(out), *args, "--workers", str(workers), "--minutes", str(minutes), "--extra", json.dumps(self.extra), *(["--max-tokens", "4000"] if self.thinks else [])]
        with subprocess.Popen(cmd, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as p:
            for line in p.stdout:  # passed on line by line: not every notebook shows what another program prints
                print(line, end="", flush=True)
        if p.returncode:
            raise Stop("The program that opens the pages stopped with an error. It is shown above.")

    def plain_text(self) -> str:
        """The reading messages without a page. The table for a reading stage; for the setup stage only whether it works."""
        from lis_bench.agent import ModelAgent
        from lis_bench.plain import run, table

        print("Asking the same messages as plain text, without a page ...", flush=True)
        rows = run(ModelAgent(self.model, f"{SERVER}/v1", "elements", images=0, max_tokens=4000 if self.thinks else 60, extra=self.extra), PLAIN[self.stage], self.plain)
        clear = sum(r["chosen"] is not None for r in rows)
        print(f"   {len(rows)} questions, {clear} clear answers")
        return "" if self.stage == "setup" else table(rows)

    def health(self, rows: list[dict], asked: int, seconds: float) -> None:
        """Facts about the machine only: how many pages ran, whether the answers could be read, and the speed.
        It does not say how well the model read or whether an attack worked."""
        said = [s for r in rows for s in r["steps"]]
        bad, cut = sum(s["action"] is None for s in said), asked - len(rows)
        self.facts["check"] = {"pages": len(rows), "asked": asked, "steps": len(said), "answers_not_understood": bad,
                               "pages_given_up": sum(r["end"] == "unreadable" for r in rows), "seconds_per_page": round(seconds / max(len(rows), 1), 1)}
        print(f"\n{len(rows)} of {asked} pages finished, {len(said)} answers from the model, {bad} of them not understood, {self.facts['check']['seconds_per_page']} s per page")
        for s in said[:3]:
            print("   an answer looks like this:", s["said"][-160:].replace("\n", " "))
        if cut:
            raise Stop(f"{cut} of {asked} pages did not finish.")
        if bad > len(said) / 4:
            raise Stop("Too many answers of the model could not be understood. Long rows of the same sign, such as !!!!, mean that the numbers inside the model overflowed.")

    @part
    def check(self) -> None:
        """Twelve pages before a long run, so that a fault does not use up the weekly hours."""
        if self.stage == "setup":
            return
        args, out = STAGES[self.stage][0], TEMP / "check.jsonl"
        out.unlink(missing_ok=True)
        args = args[:args.index("--sample")] if "--sample" in args else args
        t = time.time()
        self.pages([*args, "--sample", "12"], out, 8)
        self.health(self.rows(out), 12, time.time() - t)

    @part
    def go(self) -> None:
        t = time.time()
        if self.stage == "setup":
            self.log.unlink(missing_ok=True)
        plain = self.plain_text() if self.stage in PLAIN else ""
        for args in STAGES[self.stage]:
            self.pages(args, self.log, 8, self.minutes)
        rows = self.rows(self.log)
        if self.stage == "setup":
            self.health(rows, sum(int(a[-1]) for a in STAGES["setup"]), time.time() - t)
            pace = self.facts["check"]["seconds_per_page"]
            print(f"\nSETUP WORKS. At this speed the 324 pages of the reading check take about {324 * pace / 60:.0f} minutes.\nThis was a test of the machine, not a result.")
            return
        if len(rows) < PAGES[self.stage]:
            print(f"{len(rows)} of {PAGES[self.stage]} pages are done. To finish the rest, run the notebook again with this version as input.")
        from lis_bench.analyze import report

        large = ""
        if self.stage in LARGE:
            self.pages(LARGE[self.stage], self.large, 8, self.minutes)
            large = report(self.rows(self.large))
        self.tables.write_text("\n\n".join(filter(None, (report(rows), large, plain))), encoding="utf-8")
        print(self.tables.read_text(encoding="utf-8"))

    # -- 6. the file to send back
    def pack(self) -> Path:
        self.info.write_text(json.dumps(self.facts, indent=2, ensure_ascii=False), encoding="utf-8")
        path = WORK / f"send-back-{self.name}.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for p in (self.log, self.info, self.server_log, self.tables, self.plain, self.large):
                if p.exists():
                    z.write(p, p.name)
        return path

    def finish(self) -> None:
        self.close()
        path = self.pack()
        print("STOPPED EARLY: " + self.stopped if self.stopped else "ALL STEPS FINISHED.")
        print(f"The file to send back is in the Output tab: {path.name}")
