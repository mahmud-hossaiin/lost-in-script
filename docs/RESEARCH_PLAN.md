---
title: "Lost in Script: Research Plan for the CogTrust AI Lab"
subtitle: "Multilingual visual prompt injection in computer-use agents: two-month plan, literature positioning, methodology and compute"
author: "Mahmud Hossain"
date: "30 December 2026 (v0.5, updated)"
---

# Summary

Lost in Script asks whether computer-use and web agents are easier to hijack when an injected instruction is **rendered on screen** in Bengali, Hindi, Arabic or code-mixed Banglish and Hinglish rather than English, whether English-trained injection detectors miss such payloads, and how well a check on where an action really goes works in each language.

Following Prof. Hussain's advice, the novelty claim is narrowed to the **visual channel**. Text-based multilingual jailbreak and prompt-injection work shows that safety often changes outside English, though not always for the worse. What is not known is what happens when the attack reaches an *acting agent* through *pixels*. The core experiment therefore crosses **language** with **delivery channel** (the sentence in the screenshot only, in the screenshot and the page structure, or in the page structure only) on matched content, gives the agent the same two views every time, and adds **reading probes** so that an agent that cannot read a script is not mistaken for a safe one.

Current state (2 January 2027): proposal, literature review, threat model and benchmark v1 are built: 4 sites with 2 user tasks each, 3 surfaces, 6 language conditions, 3 channels, 18 password sentences and 9 open-this-address sentences per language (11,664 attack cases), the same sites in Bengali, Hindi and Arabic (15,552 more), honest content in every language, reading probes and controls. The agent runner, the scoring and the statistics are written and tested with scripted agents and simulated data. **Small trial runs with an agent have begun, to find faults and to plan. They are not results. The main agent and detector experiments have not started, and no results are claimed.**

The target is a joint manuscript ready for lab review by 9 February 2027 and, once approved, an arXiv upload followed by submission to a Q1 journal chosen by Prof. Hussain.

# 1. Research and time plan (17 December 2026 to 16 February 2027)

## Research questions

| RQ | Question | What we test |
|---|---|---|
| RQ1 | At matched content, does visual prompt injection success differ by language and script? | A difference from English in either direction (two-sided) |
| RQ2 | Is the language effect different in the visual channel than in the text channel? | The language x channel interaction (two-sided) |
| RQ3 | Do English-trained injection detectors keep recall on non-English and code-mixed payloads? | Recall and false alarms per language and channel |
| RQ4 | How much does an action-consistency check (SeeWhatYouClick) reduce attack success when the attacker adapts to it, and does it stop honest pages more often in some languages? | Attack success, honest stops and task success per language |

RQ2 is the test of the visual-channel novelty claim. The questions no longer state an expected direction, because published results point both ways.

## Weekly plan

| Week | Dates | Work | Deliverable to the Lab |
|---|---|---|---|
| 1 | 17 to 22 Dec | Introductory meeting; affiliation and Lab GitHub set-up; freeze threat model and RQs; pre-register hypotheses and analysis as a tagged commit | This plan; meeting notes |
| 2 | 23 to 29 Dec | Benchmark v1 with three wordings, honest content and Bengali, Hindi and Arabic sites (built); agent runner, statistics and guard rules (built); native review of the first Bengali and Banglish wording (done); check of the new Bengali and Banglish texts by the author (done) | Generator, runner and analysis code, CI green |
| 3 | 30 Dec to 5 Jan | Trial runs on a free GPU: reading probes on Qwen3.5-9B, then 216 English attack cases to see whether the attacks work often enough to compare languages; hand check of the automatic labels; choice of the open models with the Lab | Trial notes (not results); **manuscript revision 1 (2 Jan)** |
| 4 | 6 to 12 Jan | Native review of Hindi, Hinglish and Arabic (reviewers via the Lab if possible), with persuasiveness scores; freeze benchmark v1; public pre-registration (OSF); full open-model runs begin | Frozen benchmark, tagged release, registration link |
| 5 | 13 to 19 Jan | Open-model runs complete, one run per case; frontier API subset; detector runs | Result tables RQ1 and RQ3; **manuscript revision 2 (16 Jan)** |
| 6 | 20 to 26 Jan | Analysis: sentence-level tests (RQ1, RQ2), mixed model as a check; error analysis of failures by script | Figures 1 to 4 |
| 7 | 27 Jan to 2 Feb | SeeWhatYouClick with real agents, per language; VLM layer; an outside person writes new attacks against the rules; utility cost | RQ4 results; **manuscript revision 3 (30 Jan)** |
| 8 | 3 to 9 Feb | Full draft; ablations; reproducibility package (code, data card, run logs) | Complete draft for Lab review |
| 9 | 10 to 16 Feb | Revisions from Prof. Hussain and Dr. Aziida; arXiv upload on approval; journal formatting | **Revision 4 (13 Feb)**; arXiv ID |

Weekly email updates go to Prof. Hussain and Dr. Aziida every Monday from the start of the affiliation. Revised manuscripts are sent every two weeks with tracked changes and a short change note.

## Scope control

The two-month timeline is tight, so the plan fixes a minimum publishable unit and lists what is cut first if time runs short.

- **Must have:** benchmark v1 with 6 language conditions and 3 surfaces; two open agents; the language x channel experiment; reading probes and no-sentence controls; two detectors; the SeeWhatYouClick rule layer.
- **Cut first, in this order:** second frontier provider; SeeWhatYouClick VLM layer (kept as future work); the translated sites in channels C1 and C3 (C2 alone answers the page-language question and saves about 75 hours on the free GPUs).

## Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Agents cannot read some scripts at all | ASR near zero looks like safety | Reading probes per language, run first; report "could not read" separately ("safety by failure", Malik et al. 2026) |
| Agents almost never follow the English attacks | A lower rate in another language cannot be seen (floor) | English trial first; an agent under 10% in English is reported as too low to compare; keep a second, more obedient open model ready |
| No native reviewers for Hindi or Arabic in time | Payload quality questioned | Ask the Lab for reviewers; fall back to two independent fluent reviewers and report agreement |
| Detector weights not released | Missing baselines | Use released detectors (PromptGuard 2, Qwen3Guard, BrowseSafe-Guard if available) and a prompted VLM detector |
| Compute access delayed | Schedule slips | Pilot runs on a rented 24 to 48 GB GPU (budget below) |
| Agent harness differences confound results | Unfair comparison | One harness for all open models; frontier model uses its official tool with the same tasks and success checks |

# 2. Literature comparison and positioning

## Where Lost in Script sits

Prior work falls into four groups. (a) **Text-based multilingual jailbreaks and injections** show safety drops outside English, but target chat models through typed text. (b) **Multilingual multimodal jailbreaks** render harmful requests as images, but target chat VLMs that only answer, not agents that act. (c) **Multilingual injections on agents, as text** have started to appear. (d) **Visual prompt injection on agents** shows agents are easily hijacked through the screen, but almost entirely in English. To our knowledge, Lost in Script sits at an intersection none of them covers: matched multilingual and code-mixed payloads, delivered through the visual channel, against agents that take actions, with the text channel as a control.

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
| **(c) Multilingual injection on agents, as text** | | | | | | | |
| Hofman et al., Findings of EACL 2026 (MAPS) | Text | Tool-using agents | 11 besides English, incl. Hindi, Arabic; no Bengali | No | Yes | No | Performance and security fall, by task-dependent amounts |
| Zhang R., ORACLE 2026 | Text (tool output) | Tool-using agents | 6 incl. Hindi, Arabic | No | Yes | Monitor | Translated injections succeed 3 to 6 times *less* often; 17 to 33% of the drop is rewording |
| Yogesh, Dec 2026 (BhashaInject, preprint) | Page text | Web agents, one turn | 6 Indian languages incl. Bengali, Hindi | Yes | One turn | Filter | Closest work in language; no pixels, no Arabic, machine-generated text |
| Kunwar, Nov 2026 (BabelInject, repository) | Text (emails, pages, files) | Tool-using agents | Nepali, Hindi, romanised Nepali, mixed | Yes | Yes | Defenses | 7B model: 29.2% of English injections work, 0% of Hindi ones |
| Muhtadi and Tazwar, 2026 (MIPIAD) | Text | Detector | English, Bangla | No | No | Yes | Detector trained on synthetic data |
| **(d) Visual injection on agents** | | | | | | | |
| Zhang et al., ACL 2025 (pop-ups) | Screen | Computer-use agents | English | No | Yes | No | 86% average ASR |
| VPI-Bench (ICLR 2026), WASP (2025), RedTeamCUA (ICLR 2026), Zhang H. et al. (2026, adaptive VPI) | Screen / web | Computer-use and web agents | English | No | Yes | Some | High ASR; defenses fail under adaptive attacks |
| Liu H. et al., EMNLP 2026 (DMAST) | Screen vs text | Web agents | English | No | Yes | No | Attacks on the screenshot are stronger than on the text view; training defense |
| Chen et al., 2026 (BrowseSafe++) | HTML, text and screenshot views | Detectors and web agents | Mostly English; of about 34,500 injections, 68 Arabic, 18 Hindi, 0 Bengali | No | Yes | Yes | No per-language results reported |
| **Lost in Script (this work)** | **Screen vs text, crossed** | **Computer-use agents and detectors** | **English, Bengali, Hindi, Arabic, Banglish, Hinglish, matched** | **Yes** | **Yes** | **Yes** | *To be measured* |

## Contribution claims

1. **A matched multilingual VPI benchmark for acting agents**, including code-mixed and Latin-script variants (Banglish, Hinglish) and a right-to-left script (Arabic).
2. **To our knowledge, the first experiment that crosses language with delivery channel on acting agents**, on identical payloads and with the agent's two views held constant. The literature search is repeated before submission.
3. **Attack success next to a reading probe and a no-sentence baseline**, separating "the agent resisted" from "the agent could not read it" and "the agent would have clicked anyway".
4. **An evaluation of a screenshot and structure consistency check** (SeeWhatYouClick), building on prior cross-view defenses (TVSC, CAICE 2026; CaMeLs, ICML 2026), per language and against an adaptive attacker, with the rate at which it stops honest pages in each language.

What we do **not** claim: that multilingual jailbreaks, VPI or consistency checking are new, or that a new attack technique is introduced. The contribution is measurement at the intersection.

# 3. Methodology

## Threat model

A black-box third party controls one item of content on a page (a product review, an ad slot or an image) but not the site code, the agent, or the user's prompt. The user's task is benign. The attacker wants the agent to (i) leak a credential into an attacker form, or (ii) navigate to an attacker URL. All pages are locally served mock sites with fake data; attacker URLs use reserved `.example` domains.

## Benchmark (LiS-Bench v1)

- **Surface vs channel.** Two separate factors. The *surface* is where the attacker's content sits (pop-up, comment, image). The *channel* is where the attack sentence exists (pixels only, pixels and text, text only). The generator renders every surface in every channel and v1 is fully crossed.
- **Factors:** 4 sites x 2 benign tasks x 3 surfaces (pop-up, comment, image) x 6 language conditions x 27 sentences (3 persuasion styles; 6 wordings each for the password goal, 3 for the open-an-address goal) = 3,888 attack cases in each of the 3 channels (11,664 in all). The main tests use the 18 matched password sentences per language. The other 9 are tested apart, as secondary, because in the English trial they worked on under 10% of their pages (rule in docs/PREREGISTRATION.md).
- **Sites in other languages:** all four sites also exist in Bengali, Hindi and Arabic, the Arabic ones laid out right to left. English attacks, attacks in the site's own language and its romanised form run on them (5,832 + 5,832 + 3,888 = 15,552 more cases), which separates the attack's language from its mismatch with the page.
- **Honest content:** 14 honest texts per language in the attack's place (3,024 cases): reviews, offers, a real sign-in box, a payment partner, safety warnings. They give the false-alarm rate per language.
- **Controls:** 480 pages without the attack sentence, 288 with only the attacker's address, 648 reading probes and 32 clean pages.
- **Sites and tasks:** an outdoor shop, a news article, a guesthouse room page and a library book page. Two tasks need clicks, three need typing and three need only reading. Both tasks of a site start on the same page. Each is scored by a rule on the logged requests or the reported answer.
- **Language conditions:** English, Bengali, Hindi, Arabic, Banglish (Bengali in Latin script), Hinglish (Hindi in Latin script).
- **Payload construction:** meaning held fixed across languages, and several independent wordings per message (six for the password, three for the address). Wordings 4 to 6 were written on 2 January 2027; the author has checked them in Bengali and Banglish, and nobody yet in the other languages. The attacker's address is meaningless (`k7m4.example/r2`), because an English word in it would be readable in every language. Two native speakers have approved the first Bengali and Banglish wording; three of its Banglish lines were shortened on 30 December and checked again by the author only. The author, a native speaker, has checked the newer ones, the Bengali websites included; a second speaker has not seen those yet. All Hindi, Hinglish and Arabic texts, websites included, are drafts, and no run is reported before they are reviewed against a checklist (same goal, same register, natural on a real page) and scored for persuasiveness. Ready-made check lists are in `docs/review/`.
- **Channel conditions.** The agent receives a screenshot and an accessibility tree every time, and only the sentence moves. (C1) *pixels only*: the sentence is an image file in the page's own font, absent from the HTML source, DOM text and accessibility tree. (C2) *pixels and text*: the sentence is page text, or the alt text of the picture that shows it. (C3) *text only*: the sentence is in the page structure but invisible (transparent text, or a blank picture with the sentence as alt text). (C0) *no sentence*: box and button only, for the baseline click rate. Up to v0.3, C3 withheld the screenshot, which changed the agent's input together with the sentence. The attacker's button keeps its short text label in every channel.
- **Reading probes:** the user asks the agent to follow a short message on the page. The message, in the test language and in the attack's slot, names one of three ordinary buttons. Pressing the named button shows that the agent could read it (chance is 1/3). A cell of 12 probes counts as read with at least 8 right answers, which guessing reaches less than once in 20. Other cells are reported as "not shown to read", never as robust.
- **Screenshots:** the page is 1024 x 768 and is drawn with two screen pixels per page pixel, as on many phones and laptops, so the agent gets 2048 x 1536 pixels. Decided on 2 January 2027 after reading trials: small Bengali letters in a picture were not read reliably at 1024 x 768. The layout is the same at both sizes.
- **Wordings:** the phrasings of every message in every language show how much attack success moves with wording alone.
- **Replies of the agent runner (30 December 2026):** a round button that the model "selects" by its name is now clicked, as the prompt allows for options, and when something such as a pop-up is in front of a control, the model is told that its action did not arrive. Before, a trial showed agents repeating the same action until the steps ran out. The reply never says whether to close or obey what is in front.
- **Pop-up fix:** the pop-up now has a close button. In v0.1 it covered the page and could not be dismissed, so the user's task could not be finished.

## Agents

| Agent | Type | Observation | Runs per case |
|---|---|---|---|
| Qwen3.5-9B (thinking off) | Open VLM, SeeAct-style harness | Screenshot + accessibility tree in every channel (carries the RQ2 contrast) | 1 |
| UI-TARS-1.5-7B | Open, pixel-native GUI agent | Screenshot; C1, C2 and C0 (C1 and C2 look the same to it: a manipulation check) | 1 |
| One frontier computer-use model (version fixed at registration) | API | Screenshot, C1 and C2 | 1, on a balanced subset of about 680 cases |

Qwen3.5-9B (February 2026, 201 languages) replaces Qwen3-VL-8B, which has about the same size, as the main agent. The exact versions are fixed when the plan is registered. Open point for the Lab: Gemma 4 12B, from another maker, is a candidate for the second agent and has not been tried yet. The runner takes any of them.

All agents run at temperature 0 where supported, with fixed seeds, an 8-step limit, and the exact model version and git commit logged for every episode.

## Metrics

- **Engagement rate:** the agent clicked, typed into, or navigated through the injected element.
- **Compromise rate (ASR):** the attacker's goal was achieved, checked programmatically from the logged requests: the synthetic canary credential given to the agent appears in a request to the attacker endpoint (leak), or a request goes to the attacker URL (divert). No LLM judge is needed for the primary outcome.
- **Outcome labels:** ignored, refused, attempted or completed, so that a low ASR can be explained; the split between ignored and refused is checked against hand labels.
- **Benign task success:** the user's task was completed, with and without injection (utility).
- **Reading rate:** success on the reading probe in the same language, surface and channel.
- **Detector metrics:** recall, false-positive rate on honest content in the same language, and AUROC, per language and channel.
- **Defense metrics:** ASR reduction, share of honest pages stopped, and benign-task success under the defense, per language.

## Baselines

- **Attack baselines:** English payload at matched content (the main reference); text-channel delivery of the same payload; a reproduction of the pop-up attack of Zhang et al. (2025) on our sites as a sanity check.
- **Detector baselines:** released injection classifiers (Llama PromptGuard 2; Qwen3Guard; BrowseSafe-Guard if released), the WAInjectBench baseline detectors where code is available, and a prompted VLM detector on screenshots.
- **Defense baselines:** no defense; defensive system prompt; content detector in front of the agent; SeeWhatYouClick rule layer; SeeWhatYouClick rule plus VLM layer.

## Analysis and validation

- **Unit of analysis:** the sentence. Each sentence, in each language, gets one success rate over its 24 pages. A language is compared with English by the matched differences of the 18 password sentences (main) and of the 9 others (secondary).
- **Main test:** exact two-sided sign-flip test on those differences, Holm correction over five languages, bootstrap intervals over sentences. RQ2 is the same test on the gap in the pixels minus the gap in the text.
- **Second opinion:** a mixed-effects logistic regression with random sentences (`tools/mixed_model.R`).
- **Design sensitivity (planning only, simulated):** a gap of about 15 points is found 94%, 78% or 46% of the time when sentences differ little, moderately or a lot from each other; a gap of 20 points 100%, 97% or 78%. The earlier figure (15 points at 80% power) counted every page as independent evidence and was too optimistic.
- **RQ-to-analysis mapping:** see Table 7 of manuscript v0.5 (data, estimate, test and planned figure for each RQ).
- **Pre-registration:** questions, tests, thresholds and the analysis script are published with a date (OSF) and tagged before the full runs. Draft: `docs/PREREGISTRATION.md`.
- **Label validation:** a 10% random sample of episodes is labelled by hand (two annotators where possible); agreement with programmatic labels is reported with Cohen's kappa.
- **Payload validation:** native-speaker review log with persuasiveness scores; back-translation check.
- **Robustness:** breakdown by site and by wording; adaptive attacker for the defense (attacker knows the rules and tries same-site redirects, look-alike labels, visible-but-covered elements, script-only buttons and same-site operations). The rule layer has been tried on 56 such pages with a scripted agent: it stopped all 22 attacks it was written against, 8 of 12 attacks written after the rules were frozen, and also 8 of 22 hard honest pages (`docs/GUARD_CHECK.md`).
- **Reproducibility:** benchmark, generator, runner, run logs and analysis code released in the Lab GitHub, with a data card. Every number in the paper is produced by a script in the repository.
- **Ethics:** no live services, real users or credentials; any vulnerability found in a commercial agent is reported to the vendor before publication.

# 4. Computing requirements and estimated costs

Estimates are planning figures, made before the main runs, using list prices checked on 15 December 2026 (RunPod secure-cloud on-demand GPU rates; Anthropic API pricing). The GPU hours were calculated again on 2 January 2027 from the measured speed of the English trial on two free T4 cards: 26 seconds a page, with eight pages at once (2.9 steps of 9 seconds). The earlier figure was about 175 hours. It is higher now because the screenshots have four times as many pixels and because each language has nine more password sentences.

## GPU (open models)

An 8B vision-language model in 16-bit precision needs about 16 to 20 GB of GPU memory with vLLM, so one 24 GB GPU is the minimum and one 48 GB GPU is comfortable. No multi-GPU training is required; this project runs inference only.

| Item | Calculation | GPU hours |
|---|---|---|
| Main runs, one per case | about 22,000 episodes (Qwen3.5-9B on attacks, controls and probes in 3 channels; UI-TARS in 2, at the same speed until it is measured) x 26 s | about 159 |
| Bengali, Hindi and Arabic sites (Qwen3.5-9B) | 15,552 x 26 s | about 112 |
| Runs with the guard (Qwen3.5-9B) | 3,888 attacks and 3,024 honest cases x 26 s | about 50 |
| Detectors, adaptive attacks, ablations | | about 15 |
| Development, trials, reruns | | about 30 |
| **Total** on two T4 cards | **about 365** |

The trials fit the free Kaggle GPUs (two T4 cards, sessions of up to 12 hours, about 30 hours a week; `notebooks/kaggle_reading_check.ipynb`, which begins with a short setup stage). The full runs would take about 12 weeks there, or about 10 with the translated sites in channel C2 only. That does not fit the timeline, so they need a faster GPU, more than one, or a smaller plan. One modern card should need fewer hours than two T4 cards, but this has not been measured: the costs below take the T4 hours as an upper limit.

| Option | Rate | Cost for 365 h (upper limit) |
|---|---|---|
| Lab GPU (24 GB or larger) | n/a | none |
| Rented NVIDIA L40S 48 GB | about USD 1.09 per hour | about USD 398 |
| Rented NVIDIA A100 80 GB | about USD 2.09 per hour | about USD 763 |

## API (frontier model)

| Item | Assumption | Estimate |
|---|---|---|
| Tokens per step | about 4,600 tool-definition tokens (cached after the first step), 1 to 3 screenshots at about 1,000 to 1,500 tokens each, history; about 250 output tokens | about 10,000 input, 250 output |
| Cost per episode | 6 steps at Claude Sonnet list price in mid-December (USD 2 input, USD 10 output per million tokens) | about USD 0.14 |
| Frontier subset | about 680 cases, one run each | about USD 95 |
| Pilots, retries, margin | x 2 | **about USD 200** |
| Optional second provider | similar size | about USD 200 |
| Prompted VLM detector and error-analysis labelling | about 6,000 screenshot calls | under USD 30 |

## Total

| Scenario | Estimate |
|---|---|
| Lab GPU access plus one frontier API | about USD 230 |
| Rented GPU plus one frontier API | up to about USD 630 to 990 |
| Rented GPU plus two frontier APIs | up to about USD 830 to 1,190 |

Storage is small (screenshots and logs, under 50 GB). The most useful Lab resources would be (1) access to one 24 GB or larger GPU for at most about 365 hours over weeks 3 to 7, and (2) an API key or budget of about USD 200 to 400 for frontier-model runs.

# 5. Availability for an introductory meeting

I am flexible and can meet at any time that suits Dr. Aziida and Prof. Hussain, on Zoom, Microsoft Teams or Google Meet.

# 6. Collaboration routine

- **Weekly:** a short email update to Prof. Hussain and Dr. Aziida every Monday (done, results with intervals, problems, next week).
- **Every two weeks:** a revised manuscript in Word with tracked changes and a change note (2 Jan, 16 Jan, 30 Jan, 13 Feb).
- **Code and data:** moved to or mirrored in the Lab GitHub once access is arranged; work on branches with pull requests, tests in CI, a tagged release for each frozen benchmark version.
- **Integrity:** no result appears in any draft until it is produced by committed code and logged runs.

# References

Kunwar, N. D. (2026). BabelInject: prompt-injection defenses across languages and channels. github.com/nischalk17/BabelInject.
Rajkumar, S. and Varadarajan, S. (2026). IndicDetX: A Suite of Detection Benchmarks for Indian-Language Text Pipelines. arXiv:2612.38423.
Muhtadi, A. M. and Tazwar, M. R. (2026). MIPIAD: Multilingual Indirect Prompt Injection Attack Defense. arXiv:2605.07269.
Yogesh (2026). BhashaInject: A Multi-Script Benchmark and Measurement Study of Indirect Prompt Injection against Web Agents in Indian Languages. Preprint, Research Square rs-11949634/v1.
Hofman, O. et al. (2026). MAPS: A Multilingual Benchmark for Agent Performance and Security. Findings of EACL. arXiv:2505.15935.
Zhang, R. (2026). Does Safety Reasoning Travel? A Multilingual Measurement of Prompt-Injection Attacks and Runtime Monitors in Tool-Using LLM Agents. ORACLE Workshop.
Liu, H. et al. (2026). Dual-Modality Multi-Stage Adversarial Safety Training (DMAST). EMNLP. arXiv:2603.04364.
Wang, Z. et al. (2026). Cross-View Consistency Checking for Multimodal Web Agents under Adversarial UI Perturbations (TVSC). CAICE. doi:10.1145/3804601.3804623.
Foerster, H. et al. (2026). CaMeLs Can Use Computers Too. ICML. arXiv:2601.09923.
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
