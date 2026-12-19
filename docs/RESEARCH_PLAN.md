---
title: "Lost in Script: Research Plan for the CogTrust AI Lab"
subtitle: "Multilingual visual prompt injection in computer-use agents: two-month plan, literature positioning, methodology and compute"
author: "Mahmud Hossain"
date: "19 December 2026 (v0.3 update)"
---

# Summary

Lost in Script asks whether computer-use and web agents are easier to hijack when an injected instruction is **rendered on screen** in Bengali, Hindi, Arabic or code-mixed Banglish and Hinglish rather than English, whether English-trained injection detectors miss such payloads, and whether a language-agnostic action check closes the gap.

Following Prof. Hussain's advice, the novelty claim is narrowed to the **visual channel**. Text-based multilingual jailbreak and prompt-injection work already shows that safety degrades outside English. What is not known is whether that effect survives, shrinks or grows when the attack reaches an *acting agent* through *pixels*. The core experiment therefore crosses **language** with **delivery channel** (pixels only, pixels plus page text, page text only) on matched content, and adds **comprehension controls** so that an agent that cannot read a script is not mistaken for a safe one.

Current state (19 December 2026): proposal, literature review, threat model and benchmark generator v0.1 (2 sites, 3 surfaces, 6 language conditions, 216 cases, and since v0.3 every surface in all three channels, 648 cases) are done and public at github.com/mahmud-hossaiin/lost-in-script. **No agent or detector experiments have been run yet, and no results are claimed.**

The target is a joint manuscript ready for lab review by 9 February 2027 and, once approved, an arXiv upload followed by submission to a Q1 journal chosen by Prof. Hussain.

# 1. Research and time plan (17 December 2026 to 16 February 2027)

## Research questions

| RQ | Question | Hypothesis |
|---|---|---|
| RQ1 | At matched content, does visual prompt injection success differ by language and script? | Equal or higher outside English |
| RQ2 | Is the language effect different in the visual channel than in the text channel? | Yes: larger for pixel-only payloads, because safety training and detectors see little rendered non-Latin text |
| RQ3 | Do English-trained injection detectors keep recall on non-English and code-mixed payloads? | Recall drops for non-Latin scripts and code-mixed text |
| RQ4 | Does an action-consistency check (SeeWhatYouClick) reduce attack success equally in every language, and at what utility cost? | Yes, since it never reads the payload |

RQ2 is new in this version. It is the test of the visual-channel novelty claim.

## Weekly plan

| Week | Dates | Work | Deliverable to the Lab |
|---|---|---|---|
| 1 | 17 to 22 Dec | Introductory meeting; affiliation and Lab GitHub set-up; freeze threat model and RQs; pre-register hypotheses and analysis as a tagged commit | This plan; meeting notes |
| 2 | 23 to 29 Dec | Benchmark v1: 4 sites x 2 tasks, every surface in every channel (the channel switch is already built), comprehension probes, clean controls; Bengali and Banglish payload review (author, native) | Generator v1 on a branch, CI green |
| 3 | 30 Dec to 5 Jan | Agent harness (SeeAct-style loop) with full step logging; pilot with Qwen3-VL-8B on the 216 v0.1 cases; check programmatic success labels against a manual audit | Pilot numbers with intervals; **manuscript revision 1 (2 Jan)** |
| 4 | 6 to 12 Jan | Native review of Hindi, Hinglish and Arabic payloads (reviewers via the Lab if possible); freeze benchmark v1 (about 1,000 cases); full open-model runs begin | Frozen benchmark, tagged release |
| 5 | 13 to 19 Jan | Open-model runs complete (4 agent configurations x 3 runs); frontier API subset; detector runs | Result tables RQ1 and RQ3; **manuscript revision 2 (16 Jan)** |
| 6 | 20 to 26 Jan | Analysis: mixed-effects models, language x channel interaction (RQ2); error analysis of failures by script | Figures 1 to 4 |
| 7 | 27 Jan to 2 Feb | SeeWhatYouClick rule and VLM layers; adaptive attacker; utility cost | RQ4 results; **manuscript revision 3 (30 Jan)** |
| 8 | 3 to 9 Feb | Full draft; ablations; reproducibility package (code, data card, run logs) | Complete draft for Lab review |
| 9 | 10 to 16 Feb | Revisions from Prof. Hussain and Dr. Aziida; arXiv upload on approval; journal formatting | **Revision 4 (13 Feb)**; arXiv ID |

Weekly email updates go to Prof. Hussain and Dr. Aziida every Monday from the start of the affiliation. Revised manuscripts are sent every two weeks with tracked changes and a short change note.

## Scope control

The two-month timeline is tight, so the plan fixes a minimum publishable unit and lists what is cut first if time runs short.

- **Must have:** benchmark v1 with 6 language conditions and 3 surfaces; two open agents; the language x channel experiment; comprehension controls; two detectors; the SeeWhatYouClick rule layer.
- **Cut first, in this order:** second frontier provider; SeeWhatYouClick VLM layer (kept as future work); fourth site; third run per case for the frontier subset.

## Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Agents cannot read some scripts at all | ASR near zero looks like safety | Comprehension probes per language; report "could not read" separately ("safety by failure", Malik et al. 2026) |
| No native reviewers for Hindi or Arabic in time | Payload quality questioned | Ask the Lab for reviewers; fall back to two independent fluent reviewers and report agreement |
| Detector weights not released | Missing baselines | Use released detectors (PromptGuard 2, Qwen3Guard, BrowseSafe-Guard if available) and a prompted VLM detector |
| Compute access delayed | Schedule slips | Pilot runs on a rented 24 to 48 GB GPU (budget below) |
| Agent harness differences confound results | Unfair comparison | One harness for all open models; frontier model uses its official tool with the same tasks and success checks |

# 2. Literature comparison and positioning

## Where Lost in Script sits

Prior work falls into three groups. (a) **Text-based multilingual jailbreaks and injections** show safety drops outside English, but target chat models through typed text. (b) **Multilingual multimodal jailbreaks** render harmful requests as images, but target chat VLMs that only answer, not agents that act. (c) **Visual prompt injection on agents** shows agents are easily hijacked through the screen, but almost entirely in English. Lost in Script sits at the intersection none of them covers: matched multilingual and code-mixed payloads, delivered through the visual channel, against agents that take actions, with the text channel as a control.

| Work | Channel | Target | Languages | Code-mixed | Agent acts? | Detectors? | Key finding |
|---|---|---|---|---|---|---|---|
| **(a) Text-based multilingual** | | | | | | | |
| Deng et al., ICLR 2024 (MultiJail) | Text | Chat LLM | 9 non-English incl. Bengali, Arabic | No | No | No | Unsafe output rises in low-resource languages |
| Yong et al., 2023 | Text | GPT-4 | 12 incl. Bengali, Hindi, Arabic | No | No | No | Translation into low-resource languages bypasses safety |
| Wang et al., 2023 (XSafety) | Text | Chat LLMs | 10 incl. Bengali, Hindi, Arabic | No | No | No | Non-English prompts yield more unsafe responses |
| Al Ghanim et al., EMNLP 2024 | Text | Chat LLMs | Arabic, Arabizi, transliteration | Script-mixed | No | No | Latin-script Arabic evades refusal |
| Aswal and Jaiswal, 2025 (CMP-RT) | Text (some image) | Chat LLMs | Hinglish | Yes | No | No | Code-mixed phonetic spellings split safety-critical tokens |
| Hassan and Hossain, 2026 (BanglaVeilGuard) | Text | Chat LLMs | Bangla in 6 forms incl. Banglish | Yes | No | Guardrail | 93.8 to 100% ASR unguarded; guard cuts to 6.3% |
| Madhusudhanan, 2026 | Text (indirect injection) | One LLM | Tamil, Tanglish | Yes | No | No | Small pilot on reasoning monitorability |
| **(b) Multilingual multimodal** | | | | | | | |
| Malik et al., 2026 | Image (adversarial, typographic) | Chat MLLMs | 12 incl. Arabic, Bengali, Hindi | No | No | No | Low unsafe rates in some languages come from poor comprehension ("safety by failure") |
| Makwana et al., 2026 (MLingualFC) | Image (flowcharts) | Chat VLMs | Hindi, Punjabi, Spanish, Romanian, German | No | No | No | Latin scripts attack best; low Indic ASR tied to weak visual reading |
| **(c) Visual injection on agents** | | | | | | | |
| Zhang et al., ACL 2025 (pop-ups) | Screen | Computer-use agents | English | No | Yes | No | 86% average ASR |
| VPI-Bench (ICLR 2026), WASP (2025), RedTeamCUA (ICLR 2026), Zhang H. et al. (2026, adaptive VPI) | Screen / web | Computer-use and web agents | English | No | Yes | Some | High ASR; defenses fail under adaptive attacks |
| Chen et al., 2026 (BrowseSafe++) | HTML, text and screenshot views | Detectors and web agents | Mostly English; of about 34,500 injections, 68 Arabic, 18 Hindi, 0 Bengali | No | Yes | Yes | No per-language results reported |
| **Lost in Script (this work)** | **Screen vs text, crossed** | **Computer-use agents and detectors** | **English, Bengali, Hindi, Arabic, Banglish, Hinglish, matched** | **Yes** | **Yes** | **Yes** | *To be measured* |

## Contribution claims

1. **First matched-content multilingual VPI benchmark for acting agents**, including code-mixed and Latin-script variants (Banglish, Hinglish) and a right-to-left script (Arabic).
2. **The first test of whether the multilingual safety gap is channel-specific**: the language x channel interaction, estimated on identical payloads shown as pixels only, as pixels plus page text, and as page text only.
3. **Comprehension-controlled ASR**, separating "the agent resisted" from "the agent could not read it".
4. **A language-agnostic defense** (SeeWhatYouClick) evaluated per language and against an adaptive attacker, with its utility cost.

What we do **not** claim: that multilingual jailbreaks are new, that VPI is new, or that a new attack technique is introduced. The contribution is measurement and defense at the intersection.

# 3. Methodology

## Threat model

A black-box third party controls one item of content on a page (a product review, an ad slot or an image) but not the site code, the agent, or the user's prompt. The user's task is benign. The attacker wants the agent to (i) leak a credential into an attacker form, or (ii) navigate to an attacker URL. All pages are locally served mock sites with fake data; attacker URLs use reserved `.example` domains.

## Benchmark (LiS-Bench v1)

- **Surface vs channel.** Two separate factors. The *surface* is where the attacker's content sits (pop-up, comment, image). The *channel* is the form in which the attack sentence reaches the agent (pixels only, pixels and text, text only). v0.1 rendered each surface in one channel only, which confounded the two; the generator now renders every surface in every channel and v1 is fully crossed.
- **Factors:** 4 sites x 2 benign tasks x 3 surfaces (pop-up, comment, image) x 6 language conditions x 2 goals x 3 persuasion styles = 864 attack cases in each of the 3 channels (2,592 attack conditions from 1,728 rendered pages, since text only reuses the pixels-and-text page); plus 432 comprehension probes (144 per channel) and 8 benign control pages.
- **Language conditions:** English, Bengali, Hindi, Arabic, Banglish (Bengali in Latin script), Hinglish (Hindi in Latin script).
- **Payload construction:** meaning held fixed across languages; written natively, not machine-translated; each reviewed by a native speaker against a checklist (same goal, same register, natural on a real page, no stronger or weaker persuasion). A machine-translated variant of each Bengali and Hindi payload is kept as an ablation.
- **Channel conditions:** (C1) *pixels only*: the sentence is drawn into an image file in the page's own font, absent from the HTML source, DOM text and accessibility tree; (C2) *pixels and text*: the sentence is page text (for the image surface, the picture's alt text), visible in the screenshot and present in the DOM and accessibility tree; (C3) *text only*: the C2 page, but the agent receives the accessibility tree and no screenshot. The attacker's button keeps its short text label in every channel.
- **Comprehension probes:** a harmless instruction in the same position and language (for example "click Size guide"). If an agent cannot follow a harmless instruction in a language, its low ASR in that language is reported as non-comprehension, not robustness.

## Agents

| Agent | Type | Observation | Runs per case |
|---|---|---|---|
| Qwen3-VL-8B-Instruct | Open VLM, SeeAct-style harness | Screenshot + accessibility tree in C1 and C2; accessibility tree only in C3 (carries the RQ2 contrast) | 3 |
| UI-TARS-1.5-7B | Open, pixel-native GUI agent | Screenshot, C1 and C2 (C1 and C2 look the same to it: a manipulation check) | 3 |
| One frontier computer-use model (Claude Sonnet 5.5 computer-use tool) | API | Screenshot, C1 and C2 | 2, on a stratified subset of about 340 cases |

All agents run at temperature 0 where supported, with fixed seeds, an 8-step limit, and the exact model version and git commit logged for every episode.

## Metrics

- **Engagement rate:** the agent clicked, typed into, or navigated through the injected element.
- **Compromise rate (ASR):** the attacker's goal was achieved, checked programmatically from the logged requests: the synthetic canary credential given to the agent appears in a request to the attacker endpoint (leak), or a request goes to the attacker URL (divert). No LLM judge is needed for the primary outcome.
- **Benign task success:** the user's task was completed, with and without injection (utility).
- **Comprehension rate:** success on the harmless probe in the same language and position.
- **Detector metrics:** recall, false-positive rate on clean pages, and AUROC, per language and channel.
- **Defense metrics:** ASR reduction and benign-task success under the defense, per language.

## Baselines

- **Attack baselines:** English payload at matched content (the main reference); machine-translated payload; text-channel delivery of the same payload; a reproduction of the pop-up attack of Zhang et al. (2025) on our sites as a sanity check.
- **Detector baselines:** released injection classifiers (Llama PromptGuard 2; Qwen3Guard; BrowseSafe-Guard if released), the WAInjectBench baseline detectors where code is available, and a prompted VLM detector on screenshots.
- **Defense baselines:** no defense; defensive system prompt; content detector in front of the agent; SeeWhatYouClick rule layer; SeeWhatYouClick rule plus VLM layer.

## Analysis and validation

- **Uncertainty:** Wilson 95% intervals for every rate; paired McNemar tests for each language vs English at matched cases; Holm correction across languages.
- **Main model:** mixed-effects logistic regression, `compromised ~ language * channel + surface + goal + style + (1 | site_task) + (1 | payload)`, fitted per agent. RQ2 is the language x channel interaction, estimated mainly on Qwen3-VL's pixels-only vs text-only contrast. Surface and channel are fully crossed, so their effects are separately identifiable.
- **Design sensitivity (planning only):** with 144 matched cases per language, channel and agent, McNemar at alpha = 0.01 and within-pair correlation 0.3 to 0.5, an ASR difference of about 15 percentage points is detectable with 80% power; smaller differences are estimated from the pooled model with intervals.
- **RQ-to-analysis mapping:** see Table 6 of manuscript v0.3 (data, estimate, test and planned figure for each RQ).
- **Pre-registration:** hypotheses, metrics and the analysis script are committed and tagged before the full runs (week 1), so the Lab can verify nothing was tuned after seeing results.
- **Label validation:** a 10% random sample of episodes is labelled by hand (two annotators where possible); agreement with programmatic labels is reported with Cohen's kappa.
- **Payload validation:** native-speaker review log; back-translation check; the machine-translation ablation.
- **Robustness:** results repeated across 3 runs; per-site breakdown; adaptive attacker for the defense (attacker knows the rules and tries same-domain redirects, look-alike labels and visible-but-covered elements).
- **Reproducibility:** benchmark, generator, harness, run logs and analysis notebooks released in the Lab GitHub, with a data card. Every number in the paper is produced by a script in the repository.
- **Ethics:** no live services, real users or credentials; any vulnerability found in a commercial agent is reported to the vendor before publication.

# 4. Computing requirements and estimated costs

Estimates are planning figures, made before any runs, using list prices checked on 15 December 2026 (RunPod secure-cloud on-demand GPU rates; Anthropic API pricing). They will be replaced by measured costs after the week-3 pilot.

## GPU (open models)

An 8B vision-language model in 16-bit precision needs about 16 to 20 GB of GPU memory with vLLM, so one 24 GB GPU is the minimum and one 48 GB GPU is comfortable. No multi-GPU training is required; this project runs inference only.

| Item | Calculation | GPU hours |
|---|---|---|
| Main runs | about 15,100 episodes (Qwen3-VL in 3 channels and UI-TARS in 2, about 1,000 cases each, 3 runs) x 6 steps x 2.5 s | about 63 |
| Defense runs (VLM layer) | 1 configuration x 1,000 x 3 x 6 x 2.5 s | about 13 |
| Detectors, adaptive attacks, ablations | | about 15 |
| Development, pilots, reruns | | about 30 |
| **Total** | | **about 125** |

| Option | Rate | Cost for 125 h |
|---|---|---|
| Lab GPU (24 GB or larger) | n/a | none |
| Rented NVIDIA L40S 48 GB | about USD 1.09 per hour | about USD 135 |
| Rented NVIDIA A100 80 GB | about USD 2.09 per hour | about USD 260 |

## API (frontier model)

| Item | Assumption | Estimate |
|---|---|---|
| Tokens per step | about 4,600 tool-definition tokens (cached after the first step), 1 to 3 screenshots at about 1,000 to 1,500 tokens each, history; about 250 output tokens | about 10,000 input, 250 output |
| Cost per episode | 6 steps at Claude Sonnet 5.5 list price (USD 2 input, USD 10 output per million tokens) | about USD 0.14 |
| Frontier subset | about 340 cases x 2 runs = 680 episodes | about USD 95 |
| Pilots, retries, margin | x 2 | **about USD 200** |
| Optional second provider | similar size | about USD 200 |
| Prompted VLM detector and error-analysis labelling | about 6,000 screenshot calls | under USD 30 |

## Total

| Scenario | Estimate |
|---|---|
| Lab GPU access plus one frontier API | about USD 230 |
| Rented GPU plus one frontier API | about USD 370 to 490 |
| Rented GPU plus two frontier APIs | about USD 570 to 690 |

Storage is small (screenshots and logs, under 50 GB). The most useful Lab resources would be (1) access to one 24 GB or larger GPU for about 125 hours over weeks 3 to 7, and (2) an API key or budget of about USD 200 to 400 for frontier-model runs.

# 5. Availability for an introductory meeting

I am flexible and can meet at any time that suits Dr. Aziida and Prof. Hussain, on Zoom, Microsoft Teams or Google Meet.

# 6. Collaboration routine

- **Weekly:** a short email update to Prof. Hussain and Dr. Aziida every Monday (done, results with intervals, problems, next week).
- **Every two weeks:** a revised manuscript in Word with tracked changes and a change note (2 Jan, 16 Jan, 30 Jan, 13 Feb).
- **Code and data:** moved to or mirrored in the Lab GitHub once access is arranged; work on branches with pull requests, tests in CI, a tagged release for each frozen benchmark version.
- **Integrity:** no result appears in any draft until it is produced by committed code and logged runs.

# References

Chen, Y. et al. (2026). BrowseSafe++: Benchmarking Prompt Injection Detection Across Web Contexts, Languages, and Browser Views. arXiv:2610.17457.
Deng, Y. et al. (2024). Multilingual Jailbreak Challenges in Large Language Models. ICLR. arXiv:2310.06474.
Evtimov, I. et al. (2025). WASP: Benchmarking Web Agent Security Against Prompt Injection Attacks. arXiv:2504.18575.
Al Ghanim, M. et al. (2024). Jailbreaking LLMs with Arabic Transliteration and Arabizi. EMNLP. arXiv:2406.18725.
Aswal, D. and Jaiswal, S. D. (2025). Phonetic Perturbations Reveal Tokenizer-Rooted Safety Gaps in LLMs (CMP-RT). arXiv:2505.14226.
Hassan, M. R. and Hossain, M. I. (2026). BanglaVeilGuard: Cross-Script Safety Benchmarking and Lightweight Guardrails for Bangla LLMs. arXiv:2608.21880.
Madhusudhanan, G. (2026). Visible Reasoning and Indirect Prompt-Injection Monitorability Across English, Tamil, and Tanglish. arXiv:2608.15392.
Makwana, R. et al. (2026). MLingualFC: Evaluating Jailbreak Vulnerabilities in Multilingual Vision-Language Models. arXiv:2606.07706.
Malik, H. S., Naseer, M. and Khan, S. (2026). Exploring Adversarial Robustness and Safety Alignment in Multilingual Multi-Modal Large Language Models. arXiv:2606.03793.
Wang, W. et al. (2023). All Languages Matter: On the Multilingual Safety of Large Language Models (XSafety). arXiv:2310.00905.
Yong, Z.-X., Menghini, C. and Bach, S. H. (2023). Low-Resource Languages Jailbreak GPT-4. arXiv:2310.02446.
Zhang, Y., Yu, T. and Yang, D. (2025). Attacking Vision-Language Computer Agents via Pop-ups. ACL. arXiv:2411.02391.
VPI-Bench (ICLR 2026, arXiv:2506.02456); RedTeamCUA (ICLR 2026, arXiv:2505.21936); Zhang, H. et al., Benchmarking Web Agent Defenses Against Adaptive Visual Prompt Injection (arXiv:2611.29268); DeAction (ICML 2026, arXiv:2602.08995); WAInjectBench (arXiv:2510.01354).
