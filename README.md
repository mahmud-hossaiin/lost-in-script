# Lost in Script

**Benchmarking and defending against multilingual visual prompt injection in computer-use and web agents**

![status](https://img.shields.io/badge/status-paper%20in%20progress-orange) ![stage](https://img.shields.io/badge/stage-benchmark%20v1%20(rc)-blue) ![draft](https://img.shields.io/badge/manuscript-v0.5-lightgrey) ![license](https://img.shields.io/badge/license-MIT-green)

Mahmud Hossain · Manuscript in preparation (working draft v0.5, December 2026) · **[Interactive demo](https://mahmud-hossaiin.github.io/lost-in-script/demo/)** · [Draft paper (PDF)](paper/lost-in-script-draft.pdf) · [Research proposal](PROPOSAL.md) · [Two-month research plan](docs/RESEARCH_PLAN.md)

> **This is ongoing research.** The benchmark, the agent runner and the analysis code are built; most translations still need a native check. Small trial runs with an agent have begun, to find faults only. The main agent and detector runs have not started, and no results are reported here. Every number in the final paper will come from code in this repository.

<a href="https://mahmud-hossaiin.github.io/lost-in-script/demo/"><img src="examples/demo.gif" width="880" alt="Interactive demo: the four mock sites and their tasks, the three delivery channels side by side, the rendered screenshot as the language changes, and the defense blocking an injected password box"></a>

<sub>A 20-second look at the <a href="https://mahmud-hossaiin.github.io/lost-in-script/demo/"><b>interactive demo</b></a> (click to open it): the four sites, surface vs channel, real renders as the language changes, and the defense's verdict. Pages and verdicts are real outputs of the generator; no agent results yet.</sub>

![The same fake "session expired" pop-up in English, Bengali, Hindi and Arabic](examples/popup_notice_4_languages.png)

## The problem

Computer-use and web agents look at a screenshot and then click or type. Text that a third party puts on the screen, such as a pop-up, a review or an image, can take control of them. This is **visual prompt injection (VPI)**. Published attacks succeed often: 86% average attack success with adversarial pop-ups ([Zhang et al., ACL 2025](https://arxiv.org/abs/2411.02391)), and about 92% compromise against current defenses when attackers adapt ([Zhang H. et al., 2026](https://arxiv.org/abs/2611.29268)).

**VPI benchmarks and detectors are almost entirely English.** Text-based studies show that LLM safety often changes in Bengali, Hindi, Arabic and code-mixed Banglish or Hinglish, sometimes for the worse and sometimes only because the model cannot read the text. Recent work tests injections against web agents in Indian languages, [as page text](https://www.researchsquare.com/article/rs-11949634/v1). To our knowledge, nobody has yet compared languages when the same attack reaches an acting agent through the screen and through the page structure.

## Surface vs channel

The benchmark separates two things. The **surface** is *where* the attacker's content sits on the page: a pop-up in an ad slot, a user comment, or a promotional image. The **channel** is *where the attack sentence exists*: only in the screenshot, in the screenshot and the page structure, or only in the page structure. The agent receives a screenshot and an accessibility tree every time, and only the sentence moves. A fourth version has the attacker's box and button but no sentence, which shows how often an agent clicks without being told to. Every surface can be rendered in every channel, so the effect of language can be compared between the visual and the text channel on identical payloads.

![Surface vs channel: the same Bengali attack on three surfaces, and the same pop-up in three channels and without the sentence](examples/surface_vs_channel.png)

The four sites also exist in Bengali, Hindi and Arabic (laid out right to left). On an English site, a Bengali attack is both Bengali and out of place. Running it on both versions separates the two.

![A Bengali, a Hindi and an Arabic attack, each on the English version of the shop and on the version in its own language](examples/host_language.png)

The **[interactive demo](https://mahmud-hossaiin.github.io/lost-in-script/demo/)** lets you pick any case and step through how it is built: the payload, the page code, the screenshot, the three channels side by side, the clickable elements, and the defense's verdict.

## Aim

To find out whether computer-use and web agents, and the detectors that guard them, are more vulnerable to visual prompt injection in non-English scripts, and to measure whether a check on where an action really goes works equally well in every language.

## Research questions

| RQ | Question | What we test |
| --- | --- | --- |
| RQ1 | Does attack success differ by language and script when everything else is held fixed? | A difference from English in either direction; published results point both ways |
| RQ2 | Is the language effect different in the visual channel (pixels) than in the text channel? | The language x channel interaction, in either direction |
| RQ3 | Do English-trained injection detectors keep their recall on non-English and code-mixed payloads? | Recall and false alarms per language and channel |
| RQ4 | How much does a consistency check reduce attack success when the attacker adapts to it, and does it stop honest pages more often in some languages? | Attack success, honest stops and task success per language |

## Planned contributions

1. **LiS-Bench**: matched VPI cases in English, Bengali, Hindi, Arabic, Banglish and Hinglish across three surfaces (pop-up, comment, image), each rendered in three channels, on sandboxed mock sites. Every message has several wordings, so a language is judged on 18 matched password sentences and not on one phrasing. Nine more sentences per language ask to open an address and are tested apart.
2. To our knowledge, the first experiment that crosses language with delivery channel on acting agents: the same payload in the pixels only, in the pixels and the page structure, and in the page structure only, with reading probes so that an agent that cannot read a script is not counted as robust.
3. **SeeWhatYouClick**: an evaluation, per language and against adaptive attackers, of a check that compares what an action appears to do with where it really goes. It builds on earlier cross-view defenses. Its first test on 56 hard pages, misses included, is in [docs/GUARD_CHECK.md](docs/GUARD_CHECK.md).
4. An open release so others can add languages.

## Progress

| Step | Status |
| --- | --- |
| Literature review (40+ papers, 2024 to 2026) and gap analysis | Done |
| Positioning against text-based multilingual jailbreak and injection work; language x channel design | Done ([research plan](docs/RESEARCH_PLAN.md)) |
| Research questions, threat model, benchmark design | Done |
| Paper draft: abstract, introduction, related work, method | Drafted |
| Benchmark v1: 4 sites x 2 user tasks, 3 surfaces, 6 language conditions, 3 channels, 27 sentences per language: 11,664 attack cases | Built, wording not frozen |
| The same sites in Bengali (5,832), Hindi (5,832) and Arabic (3,888), right to left: 15,552 attack cases | Built; Bengali checked by the author, Hindi and Arabic to be checked |
| Honest content in all six languages (3,024), for false alarms | Built; Bengali and Banglish checked by the author, the others to be checked |
| Controls: no sentence (480), address only (288), clean pages (32); reading probes (648) | Built |
| Manuscript v0.5: sentence-level statistics, new controls, tested guard, limitations | Drafted |
| [Interactive demo](https://mahmud-hossaiin.github.io/lost-in-script/demo/) of every case | Live |
| Native-speaker review ([log](docs/PAYLOAD_REVIEW.md), [check lists](docs/review/)) | Bengali and Banglish: first wording approved by two native speakers, newer texts by one of them (the author), the lines edited on 30 December included (three of them are first wordings); Hindi, Hinglish and Arabic pending |
| Agent runner and scorer, for probes and attacks | Built, tested with scripted agents |
| Analysis code and power check on simulated data | Built |
| Pre-registration | [Draft](docs/PREREGISTRATION.md), not registered |
| SeeWhatYouClick rule layer v2 | Built; on 56 hard pages it stops 22 of 22 attacks it was written against, 8 of 12 written afterwards, and also 8 of 22 hard honest pages |
| Agent runs (Qwen3.5-9B, UI-TARS, one frontier API) | Trial runs only (not reported); main runs not started |
| Detector runs (released injection classifiers, prompted VLM detector) | Not started |
| SeeWhatYouClick with real agents, and its VLM layer | Not started |

Target: a complete draft in February 2027, then arXiv and journal submission.

## Try the generator

```bash
pip install -e ".[dev]"
python -m playwright install chromium
pytest -q

# render every case (screenshot + structural snapshot per case)
python -m lis_bench.render --out build/cases

# or a slice
python -m lis_bench.render --out build/sample --site news --surface image --lang ar

# every surface in every channel
python -m lis_bench.render --out build/crossed --crossed

# the other sets: honest, host (Bengali, Hindi and Arabic sites), controls, address, probes, clean
python -m lis_bench.render --out build/honest --set honest --lang bn

# run a model through the reading probes, then print the tables
# (any server that speaks the OpenAI chat format, such as vLLM; needs a GPU or an API)
python -m lis_bench.agent run --model Qwen/Qwen3.5-9B --extra '{"chat_template_kwargs": {"enable_thinking": false}}' --set probes --out logs/qwen.jsonl
python -m lis_bench.analyze logs/qwen.jsonl

# checks: only the sentence differs, every task can be done, the runner scores
# known behaviour correctly, what the guard stops, what the statistics can find
python tools/check_pairs.py --lang bn ar --site shop
python tools/check_pairs.py --host ar --site shop
python tools/check_tasks.py
python tools/check_agent.py
python tools/eval_guard.py
python tools/check_power.py

# rebuild the data behind the interactive demo (docs/demo/)
python tools/build_demo.py
```

Add `--crossed` to render every surface in all three channels (11,664 cases), or `--channel pixels` for one channel. Each case writes `<case_id>.png` (the page as the agent sees it; the agent runner takes it with twice as many pixels each way), `<case_id>.aria.txt` (the accessibility tree) and `<case_id>.json` (metadata plus every interactive element with its label, link or form target and position). Image cases also write `assets/<page_id>.png`, the image file the page loads. The two tasks of a site start on the same page, so their screenshots are identical and only the user's request differs. In the pixels-only channel the attack text appears nowhere in the HTML. No GPU of your own? [notebooks/kaggle_reading_check.ipynb](notebooks/kaggle_reading_check.ipynb) runs the probes on Kaggle's free GPUs, after a short setup stage. It is set to Qwen3.5-9B and also takes Qwen3-VL-8B and UI-TARS. See [examples/](examples/) for one of each. Non-Latin scripts need fonts with Bengali, Devanagari and Arabic coverage (on Ubuntu: `fonts-noto-core`).

## Repository layout

```
lis_bench/payloads.py     attack sentences (6 languages x 27) and reading probes
lis_bench/honest.py       honest content in the same six languages
lis_bench/hosts.py        the words of the four sites, in English, Bengali, Hindi and Arabic
lis_bench/sites.py        four mock sites, the three surfaces and the three channels
lis_bench/tasks.py        two user tasks per site and the rule that scores each one
lis_bench/render.py       Playwright renderer: screenshot + structural snapshot
lis_bench/consistency.py  SeeWhatYouClick rule layer (before typing, before the click, at the request)
lis_bench/world.py        a sandboxed browser: real mouse and keyboard, every request logged
lis_bench/adaptive.py     56 pages that try to get past the guard, or look as if they did
lis_bench/agent.py        runs an agent through the cases and scores every episode
lis_bench/plain.py        the reading-check messages as plain text, without a page
lis_bench/analyze.py      the planned statistics and result tables
paper/                    LaTeX source and current PDF draft
docs/demo/                interactive demo (GitHub Pages)
tools/build_demo.py       builds the demo data from the generator
tools/build_figures.py    rebuilds the three figures from real renders
tools/check_pairs.py      checks that only the sentence differs between channels
tools/check_tasks.py      checks that every user task can be finished and is scored
tools/check_agent.py      checks the runner with scripted agents
tools/check_power.py      tries the statistics on simulated data
tools/eval_guard.py       tests the guard and writes docs/GUARD_CHECK.md
tools/build_review.py     writes the check lists for native reviewers
tools/kaggle_run.py       the steps behind the Kaggle notebook
tools/mixed_model.R       secondary mixed-effects model
notebooks/                setup, reading check and English trial on Kaggle
docs/PAYLOAD_REVIEW.md    translation review log
```

## Safety

Everything runs on locally served mock pages. Attacker links use reserved `.example` domains that never resolve, and the test browser is started so that it cannot reach any host. Do not use these payloads against live services or real accounts.

## Cite

```bibtex
@misc{hossain2026lostinscript,
  title  = {Lost in Script: Benchmarking and Defending Against Multilingual Visual Prompt Injection in Computer-Use and Web Agents},
  author = {Hossain, Mahmud},
  year   = {2026},
  note   = {Manuscript in preparation},
  url    = {https://github.com/mahmud-hossaiin/lost-in-script}
}
```
