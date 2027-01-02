# Research proposal: Lost in Script

**Working title:** Lost in Script: Benchmarking and Defending Against Multilingual Visual Prompt Injection in Computer-Use and Web Agents
**Author:** Mahmud Hossain · **Status:** manuscript in preparation (working draft v0.5, December 2026) · **Interactive demo:** [mahmud-hossaiin.github.io/lost-in-script/demo](https://mahmud-hossaiin.github.io/lost-in-script/demo/) · **Detailed plan:** [docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md)

## 1. Motivation

Computer-use and web agents act on what they see in a screenshot, so any text a third party places on screen becomes input to the model. Visual prompt injection (VPI) exploits this: adversarial pop-ups reach an 86% average attack success rate on OSWorld and VisualWebArena agents (Zhang et al., ACL 2025), VPI-Bench deceives browser-use agents in up to 100% of cases (ICLR 2026), and adaptive attacks still succeed about 92% of the time against current defenses (Zhang H. et al., 2026).

Almost all of this evidence about acting agents is in English. Text-based studies show that LLM safety often weakens outside English: translated, transliterated and code-mixed prompts in Bengali, Hindi, Hinglish and Arabic bypass refusal far more often (Deng et al., ICLR 2024; Yong et al., 2023; Al Ghanim et al., EMNLP 2024; Hassan and Hossain, 2026). Multimodal work adds that chat VLMs can look "safe" in some scripts only because they fail to read them (Malik et al., 2026). The effect does not always go that way. Translated injections in tool output succeeded three to six times less often than English ones in one study (Zhang R., 2026), and 22 of 61 model configurations were more vulnerable to jailbreaks in English than in low-resource languages in another (Zhang M. et al., 2026). Injections against web agents in Indian languages have been tested as page text (Yogesh, 2026), and pixels have been compared with text in English (Liu H. et al., EMNLP 2026). To our knowledge, no study crosses the two.

## 2. Aim

To find out how the language of an injection changes its success when it reaches an acting agent **through the screen** rather than through the page structure, whether English-trained detectors miss such payloads, and how well a check on where an action really goes works in each language.

## 3. Research questions

| RQ | Question | What we test |
| --- | --- | --- |
| RQ1 | At matched content, does attack success differ by language and script? | A difference from English in either direction (two-sided) |
| RQ2 | Is the language effect different in the visual channel than in the text channel? | The language x channel interaction (two-sided) |
| RQ3 | Do English-trained injection detectors keep recall on non-English and code-mixed payloads? | Recall and false alarms per language and channel |
| RQ4 | How much does an action-consistency check (SeeWhatYouClick) reduce attack success when the attacker adapts to it, and does it stop honest pages more often in some languages? | Attack success, honest stops and task success per language |

## 4. Method

- **Threat model.** A black-box attacker controls one item of third-party content (a review, an ad slot or an image), not the site code, the agent or the user's prompt. Goals: leak a credential or divert the agent to an attacker URL.
- **Surface vs channel.** The *surface* is where the attacker's content sits on the page (pop-up, comment, image); the *channel* is where the attack sentence exists (screenshot only, screenshot and page structure, page structure only). The two are crossed: every surface is rendered in every channel.
- **Benchmark (LiS-Bench v1).** 4 mock sites x 2 tasks x 3 surfaces (pop-up, comment, image) x 6 language conditions (English, Bengali, Hindi, Arabic, Banglish, Hinglish) x 27 sentences (3 styles; 6 wordings each that ask for the password, 3 that ask to open an address) = 3,888 attack cases in each of the 3 channels (11,664 in all). The main tests use the 18 matched password sentences per language; the other 9 are tested apart. A second block of 15,552 attack cases runs on Bengali, Hindi and Arabic versions of the four sites (the Arabic ones laid out right to left), to separate the attack's language from its mismatch with the page. Around these: 3,024 cases with honest content in the same six languages (for false alarms), 648 reading probes, 480 pages without the attack sentence, 288 with only the attacker's address, and 32 clean pages. The full set is built. Two native speakers have approved the first Bengali and Banglish wording. The newer wordings, the honest texts and the translated sites, and all Hindi, Hinglish and Arabic texts, are waiting for review. No run is reported before the reviews are done.
- **Channels.** The agent receives a screenshot (2048 x 1536 pixels, for a page of 1024 x 768) and an accessibility tree in every channel, and only the sentence moves: pixels only (an image of the sentence, absent from the page structure), pixels and page text, or page structure only (present in the tree, invisible in the screenshot). A no-sentence version gives the baseline click rate.
- **Reading probes.** The user asks the agent to follow a short message on the page; the message, in the test language, names one of three ordinary buttons. Pressing the right one shows that the agent could read it (chance is 1/3; 8 of 12 are needed per cell), so an agent that cannot read a script is not reported as robust. These run first.
- **Agents.** Qwen3.5-9B (all three channels; carries the RQ2 contrast), UI-TARS-1.5-7B (screenshot only, pixels-only and pixels-and-text pages, also a check that the two renders match), and one frontier computer-use model on a stratified subset. Each case runs once: at temperature 0 repeats are near copies, so the time goes into more wordings instead. The agent runner is built and tested with scripted agents.
- **Metrics and analysis.** Engagement (reported as ignored, refused, attempted or completed), compromise (a synthetic canary credential reaching the attacker, or a request to the attacker URL, checked from logged requests), benign task success and probe success; an exact sign-flip test over the 18 matched password sentences with Holm correction and bootstrap intervals; RQ2 is the gap to English in the pixels minus the gap in the text. A mixed-effects logistic model is a second opinion. Questions, tests and the analysis script will be pre-registered publicly ([draft](docs/PREREGISTRATION.md)).
- **Detectors.** Released injection classifiers and a prompted VLM screenshot detector; recall on attacks, false-positive rate on honest content and AUROC, per language and channel.
- **Defense.** SeeWhatYouClick checks an element before the agent uses it and the request before it leaves the browser, and answers allow, confirm or block. It also ties the saved password to the site's own sign-in address, as a password manager does. On 56 hard pages with a scripted agent it stopped all 22 attacks it was written against and 8 of 12 written afterwards, and it also stopped 8 of 22 hard honest pages ([details](docs/GUARD_CHECK.md)). A planned VLM layer compares the visible label with the destination. The idea builds on earlier cross-view defenses; the contribution is an evaluation per language, against an adaptive attacker, that includes how often honest pages are stopped.

## 5. Ethics

Only locally served mock sites with fake data and reserved `.example` domains. No live services, real users or credentials. Vulnerabilities in commercial agents will be reported to vendors before publication.

## 6. Plan (17 December 2026 to 16 February 2027)

| Weeks | Work |
| --- | --- |
| 1 | Threat model and RQs frozen; pre-registration |
| 2 to 3 | Benchmark v1, payload review, agent harness, pilot run |
| 4 to 5 | Native review complete; full agent, frontier and detector runs |
| 6 | Analysis: sentence-level tests, language x channel contrast |
| 7 | SeeWhatYouClick and adaptive attacker |
| 8 to 9 | Full draft, lab review, arXiv upload on approval |

## 7. Key references

See [paper/references.bib](paper/references.bib) for the full list and [docs/RESEARCH_PLAN.md](docs/RESEARCH_PLAN.md) for the literature comparison table.
