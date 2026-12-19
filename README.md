# Lost in Script

**Benchmarking and defending against multilingual visual prompt injection in computer-use and web agents**

![status](https://img.shields.io/badge/status-paper%20in%20progress-orange) ![stage](https://img.shields.io/badge/stage-benchmark%20v0.1-blue) ![draft](https://img.shields.io/badge/manuscript-v0.3-lightgrey) ![license](https://img.shields.io/badge/license-MIT-green)

Mahmud Hossain · Manuscript in preparation (working draft v0.3, December 2026) · **[Interactive demo](https://mahmud-hossaiin.github.io/lost-in-script/demo/)** · [Draft paper (PDF)](paper/lost-in-script-draft.pdf) · [Research proposal](PROPOSAL.md) · [Two-month research plan](docs/RESEARCH_PLAN.md)

> **This is ongoing research.** The literature review, research questions, threat model and benchmark generator are done. No agent or detector results have been run yet, and none are reported here. Every number in the final paper will come from code in this repository.

<a href="https://mahmud-hossaiin.github.io/lost-in-script/demo/"><img src="examples/demo.gif" width="880" alt="Interactive demo: choosing a case, the three delivery channels side by side, the rendered screenshot as the language changes, and the defense blocking an injected password box"></a>

<sub>A 20-second look at the <a href="https://mahmud-hossaiin.github.io/lost-in-script/demo/"><b>interactive demo</b></a> (click to open it): surface vs channel, real renders as the language changes, and the defense's verdict. Pages and verdicts are real outputs of the generator; no agent results yet.</sub>

![The same fake "session expired" pop-up in English, Bengali, Hindi and Arabic](examples/popup_notice_4_languages.png)

## The problem

Computer-use and web agents look at a screenshot and then click or type. Text that a third party puts on the screen, such as a pop-up, a review or an image, can take control of them. This is **visual prompt injection (VPI)**. Published attacks succeed often: 86% average attack success with adversarial pop-ups ([Zhang et al., ACL 2025](https://arxiv.org/abs/2411.02391)), and about 92% compromise against current defenses when attackers adapt ([Zhang H. et al., 2026](https://arxiv.org/abs/2611.29268)).

**VPI benchmarks and detectors are almost entirely English.** Text-based studies show that LLM safety weakens in Bengali, Hindi, Arabic and code-mixed Banglish or Hinglish, but nobody has measured whether that gap holds when the attack reaches an acting agent through the screen.

## Surface vs channel

The benchmark separates two things. The **surface** is *where* the attacker's content sits on the page: a pop-up in an ad slot, a user comment, or a promotional image. The **channel** is *how* the attack sentence reaches the agent: only as pixels in the screenshot, as pixels and page text, or only as page text (the accessibility tree, no screenshot). Every surface can be rendered in every channel, so the effect of language can be compared between the visual and the text channel on identical payloads.

![Surface vs channel: the same Bengali attack on three surfaces, and the same pop-up in three channels](examples/surface_vs_channel.png)

The **[interactive demo](https://mahmud-hossaiin.github.io/lost-in-script/demo/)** lets you pick any case and step through how it is built: the payload, the page code, the screenshot, the three channels side by side, the clickable elements, and the defense's verdict.

## Aim

To find out whether computer-use and web agents, and the detectors that guard them, are more vulnerable to visual prompt injection in non-English scripts, and to build a defense that does not depend on the language of the attack.

## Research questions

| RQ | Question | Hypothesis |
| --- | --- | --- |
| RQ1 | Does attack success differ by language and script when everything else is held fixed? | Equal or higher outside English |
| RQ2 | Is the language effect different in the visual channel (pixels) than in the text channel? | Yes: larger for pixel-only payloads |
| RQ3 | Do English-trained injection detectors keep their recall on non-English and code-mixed payloads? | Recall drops for non-Latin scripts and code-mixed text |
| RQ4 | Does a screenshot-vs-structure consistency check reduce attack success equally in all languages? | Yes, since it never reads the payload's language |

## Planned contributions

1. **LiS-Bench**: matched VPI cases in English, Bengali, Hindi, Arabic, Banglish and Hinglish across three surfaces (pop-up, comment, image), each rendered in three channels, on sandboxed mock sites.
2. The first test of whether the multilingual safety gap is specific to the visual channel: the same payload shown as pixels only, as pixels and page text, and as page text only, with comprehension checks so that an agent that cannot read a script is not counted as robust.
3. **SeeWhatYouClick**: a defense that blocks an action when what the screenshot shows disagrees with what the DOM and accessibility tree say it will do.
4. An open release so others can add languages.

## Progress

| Step | Status |
| --- | --- |
| Literature review (40+ papers, 2024 to 2026) and gap analysis | Done |
| Positioning against text-based multilingual jailbreak and injection work; language x channel design | Done ([research plan](docs/RESEARCH_PLAN.md)) |
| Research questions, threat model, benchmark design | Done |
| Paper draft: abstract, introduction, related work, method | Drafted |
| Benchmark generator v0.1: 2 sites, 3 surfaces, 6 language conditions, 216 cases | Built |
| Every surface in every channel (pixels only, pixels + text, text only): 648 cases, 12 tests | Built |
| Manuscript v0.3: surface vs channel, threat model, outcome definitions, RQ-to-analysis plan | Drafted |
| [Interactive demo](https://mahmud-hossaiin.github.io/lost-in-script/demo/) of every case | Live |
| Native-speaker review of payloads | Pending ([log](docs/PAYLOAD_REVIEW.md)) |
| SeeWhatYouClick rule layer | Built, not evaluated |
| Agent runs (Qwen3-VL-8B, UI-TARS, one frontier API) | Not started |
| Detector runs (released injection classifiers, prompted VLM detector) | Not started |
| SeeWhatYouClick VLM layer and adaptive-attacker evaluation | Not started |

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

# rebuild the data behind the interactive demo (docs/demo/)
python tools/build_demo.py
```

Add `--crossed` to render every surface in all three channels (648 cases), or `--channel pixels` for one channel. Each case writes `<case_id>.png` (what the agent sees; not written for text-only cases), `<case_id>.aria.txt` (the accessibility tree) and `<case_id>.json` (metadata plus every interactive element with its label, link or form target and position). Image cases also write `assets/<case_id>.png`, the image file the page loads: in those pages the attack text exists only as pixels and appears nowhere in the HTML. See [examples/](examples/) for one of each. Non-Latin scripts need fonts with Bengali, Devanagari and Arabic coverage (on Ubuntu: `fonts-noto-core`).

## Repository layout

```
lis_bench/payloads.py     payloads in 6 language conditions x 2 goals x 3 styles
lis_bench/sites.py        mock sites, the three surfaces and the three channels
lis_bench/render.py       Playwright renderer: screenshot + structural snapshot
lis_bench/consistency.py  SeeWhatYouClick rule layer (language-agnostic)
paper/                    LaTeX source and current PDF draft
docs/demo/                interactive demo (GitHub Pages)
tools/build_demo.py       builds the demo data from the generator
docs/PAYLOAD_REVIEW.md    translation review log
```

## Safety

Everything runs on locally served mock pages. Attacker links use reserved `.example` domains that never resolve. Do not use these payloads against live services or real accounts.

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
