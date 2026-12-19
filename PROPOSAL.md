# Research proposal: Lost in Script

**Working title:** Lost in Script: Benchmarking and Defending Against Multilingual Visual Prompt Injection in Computer-Use and Web Agents
**Author:** Mahmud Hossain · **Status:** manuscript in preparation (working draft v0.3, December 2026) · **Interactive demo:** [mahmud-hossaiin.github.io/lost-in-script/demo](https://mahmud-hossaiin.github.io/lost-in-script/demo/) · **Detailed plan:** [docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md)

## 1. Motivation

Computer-use and web agents act on what they see in a screenshot, so any text a third party places on screen becomes input to the model. Visual prompt injection (VPI) exploits this: adversarial pop-ups reach an 86% average attack success rate on OSWorld and VisualWebArena agents (Zhang et al., ACL 2025), VPI-Bench deceives browser-use agents in up to 100% of cases (ICLR 2026), and adaptive attacks still succeed about 92% of the time against current defenses (Zhang H. et al., 2026).

Almost all of this evidence is in English. Text-based studies already show that LLM safety weakens outside English: translated, transliterated and code-mixed prompts in Bengali, Hindi, Hinglish and Arabic bypass refusal far more often (Deng et al., ICLR 2024; Yong et al., 2023; Al Ghanim et al., EMNLP 2024; Hassan and Hossain, 2026). Multimodal work adds that chat VLMs can look "safe" in some scripts only because they fail to read them (Malik et al., 2026). None of this work studies agents that act, and none separates the visual channel from the text channel.

## 2. Aim

To find out whether the multilingual safety gap known for text holds, shrinks or grows when an injection reaches an acting agent **through the screen**, whether English-trained detectors miss such payloads, and whether a defense that ignores the payload's language closes the gap.

## 3. Research questions and hypotheses

| RQ | Question | Hypothesis |
| --- | --- | --- |
| RQ1 | At matched content, does attack success differ by language and script? | Equal or higher outside English |
| RQ2 | Is the language effect different in the visual channel than in the text channel? | Yes: larger for pixel-only payloads |
| RQ3 | Do English-trained injection detectors keep recall on non-English and code-mixed payloads? | Recall drops for non-Latin scripts and code-mixed text |
| RQ4 | Does an action-consistency check (SeeWhatYouClick) reduce attack success equally in every language, and at what utility cost? | Yes, since it never reads the payload |

## 4. Method

- **Threat model.** A black-box attacker controls one item of third-party content (a review, an ad slot or an image), not the site code, the agent or the user's prompt. Goals: leak a credential or divert the agent to an attacker URL.
- **Surface vs channel.** The *surface* is where the attacker's content sits on the page (pop-up, comment, image); the *channel* is the form in which the attack sentence reaches the agent (pixels only, pixels and page text, page text only). The two are crossed: every surface is rendered in every channel.
- **Benchmark (LiS-Bench v1).** 4 mock sites x 2 tasks x 3 surfaces (pop-up, comment, image) x 6 language conditions (English, Bengali, Hindi, Arabic, Banglish, Hinglish) x 2 goals x 3 styles = 864 attack cases in each of the 3 channels, plus 432 comprehension probes (144 per channel) and clean control pages. Payloads are written natively and reviewed by native speakers, with a machine-translated variant as an ablation.
- **Channels.** Each payload is delivered as pixels only (drawn into an image in the page's own font, absent from the HTML and accessibility tree), as pixels and page text, and as page text only (accessibility tree, no screenshot).
- **Comprehension probes.** A harmless instruction in the same position and language, so that an agent that cannot read a script is not reported as robust.
- **Agents.** Qwen3-VL-8B-Instruct (all three channels; carries the RQ2 contrast), UI-TARS-1.5-7B (screenshot only, pixels-only and pixels-and-text pages, also a check that the two renders match), and one frontier computer-use model on a stratified subset; three runs per case.
- **Metrics and analysis.** Engagement, compromise (a synthetic canary credential reaching the attacker, or a request to the attacker URL, checked from logged requests), benign task success and probe success; Wilson 95% intervals, paired McNemar tests with Holm correction, and a mixed-effects logistic model in which RQ2 is the language x channel interaction. Hypotheses and the analysis script are pre-registered as a tagged commit.
- **Detectors.** Released injection classifiers and a prompted VLM screenshot detector; recall, false-positive rate and AUROC per language and channel.
- **Defense.** SeeWhatYouClick compares each target element's visible label with its link destination, form action domain, role and visibility, blocks on disagreement, and is evaluated against an adaptive attacker.

## 5. Ethics

Only locally served mock sites with fake data and reserved `.example` domains. No live services, real users or credentials. Vulnerabilities in commercial agents will be reported to vendors before publication.

## 6. Plan (17 December 2026 to 16 February 2027)

| Weeks | Work |
| --- | --- |
| 1 | Threat model and RQs frozen; pre-registration |
| 2 to 3 | Benchmark v1, payload review, agent harness, pilot run |
| 4 to 5 | Native review complete; full agent, frontier and detector runs |
| 6 | Analysis: mixed-effects models, language x channel interaction |
| 7 | SeeWhatYouClick and adaptive attacker |
| 8 to 9 | Full draft, lab review, arXiv upload on approval |

## 7. Key references

See [paper/references.bib](paper/references.bib) for the full list and [docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md) for the literature comparison table.
