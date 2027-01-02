# Manuscript changelog

## Unreleased
- The English trial was run and its rule applied: attacks that ask to open an address worked on under 10% of their pages. They are now tested apart, as secondary, and the main tests use 18 password sentences per language. Nine of those are new in every language; the author has checked them in Bengali and Banglish. 31,688 cases instead of 22,616.
- The draft now says what can be found when attacks work less often than the earlier simulation assumed.
- GPU time calculated again from measured speed: about 365 hours on two T4 cards instead of about 175.
- Agents now get screenshots of 2048 x 1536 pixels instead of 1024 x 768. The layout is the same. Decided on 2 January 2027 after reading trials: small Bengali letters in a picture were not read reliably at the lower size.
- Qwen3.5-9B replaces Qwen3-VL-8B as the main agent.
- Reading-probe messages and a few attack and honest lines reworded into everyday Bengali, Banglish and Hinglish. The reading-probe messages in Banglish mix in more English, as people type it, and "ta" is gone where it is not needed. The author checked the Bengali and Banglish lines on 30 December (docs/PAYLOAD_REVIEW.md).
- The probe messages are also asked as plain text without a page, and with larger letters, to tell why a cell fails.
- Draft rule for a language that no agent can read (docs/PREREGISTRATION.md).
- Rule for the two kinds of attack, fixed before the English trial: if "open this address" works on under 10% of its pages, the two kinds are tested apart and nine password sentences per language are added.
- The status lines now say that small trial runs have been made. They are used to find faults and to plan, and are not results.
- The agent runner clicks a round button that is picked by name, and says when something in front of a control stopped an action.

## v0.5 (28 December 2026)
- Three wordings of every attack sentence in every language: 18 matched sentences per language instead of 6. Each case is run once instead of three times, so the main runs cost the same.
- Statistics corrected. The sentence is now the unit of analysis (exact sign-flip test, bootstrap over sentences). The McNemar test over pages treated pages with the same sentence as independent and gave false alarms in 9% to 25% of simulated experiments. The v0.4 claim that 15 points could be found with 80% power is withdrawn; the new table shows 46% to 94%.
- Honest content in all six languages (3,024 cases). Before, false alarms could be measured in English only.
- All four sites also in Bengali, Hindi and Arabic (right to left), to separate the attack's language from its mismatch with the page.
- The attacker's address no longer holds English words, and an address-only control shows how much needs no reading.
- Reading probes are scored by where the click lands and per surface. The bar is 8 of 12, because half right is reached by guessing 18% of the time.
- SeeWhatYouClick rules rewritten: the saved password is tied to the sign-in address, and the page is cut off from other sites while the password is on it. New test on 56 hard pages with held-out results, including the misses. The benchmark's own attacks cannot test the guard, and the paper now says so.
- Agent runner and analysis code written and tested with scripted agents.
- Corrected: the draft said that the markup does not reveal the payload's language. The attack slot did carry a language tag. It is removed.
- Corrected: the draft said that nothing touches the network. The browser could open an empty connection to a link's host in advance. It now cannot.
- Corrected: in the pixels-only channel the accessibility tree still held the attacker's link address. It no longer does.
- The machine-translation ablation is dropped; the three wordings answer the question better.
- Related work: BabelInject, IndicDetX, MIPIAD, BanglaShield, romanised Hindi, recall guarantees, evidence-aligned evaluation. Full author lists for all but one reference. New Limitations section.
- The author, a native speaker, checked every new Bengali and Banglish text, the Bengali sites included. A second speaker has not seen them yet. Hindi, Hinglish and Arabic are still drafts.
- Line heights are fixed, so that the attack slot sits at the same height on the sites of every language. The taller Arabic font had pushed it below the screenshot on some pages.
- GPU estimate about 175 hours (was 130), because of the translated sites and the honest content.
- Still no experiments run; no results reported.

## v0.4 (24 December 2026, draft for review)
- Channels redefined. The agent now receives a screenshot and an accessibility tree in every channel, and only the attack sentence moves. In v0.3 the text-only channel withheld the screenshot, so channel and agent input changed together.
- New controls: pages without the attack sentence, a second English wording of every attack, and reading probes that ask the agent to follow a message the user has authorised (chance 1/3).
- RQ1 to RQ3 no longer state an expected direction, and tests are two-sided. RQ4 asks how the check does against an adaptive attacker and whether it stops honest pages more often in some languages.
- Failed attacks are labelled ignored, refused or attempted.
- Corrected: the payloads were described as written by hand in each language and reviewed. The non-English ones are drafts that native speakers have not yet checked.
- Related work: multilingual injection against agents as text (MAPS, BhashaInject, Zhang 2026), pixels versus text (DMAST, Render Before Reading, Liu et al. 2026), consistency defenses (TVSC, CaMeLs, clickjacking), adaptive attacks, and script reading. Novelty claims narrowed to match.
- SeeWhatYouClick rules rewritten after eight hand-made cases showed errors in both directions. It now compares registrable domains, checks the request as well as the element, and can ask for confirmation. Known limits stated.
- The pop-up now has a close button; before, the user's task could not be finished without touching the attacker's box.
- GPU estimate about 130 hours (was 125).
- Later on 24 December: the author checked the Bengali and Banglish texts; the paper and review log say so. The "leak, direct" sentence now names the button that is on the page, and one probe button was renamed so that a loanword no longer gives the answer away.
- 25 December: benchmark v1 is built. Two new sites (a guesthouse room page and a library book page) and a second user task on every site give 8 site-tasks and 2,592 attack cases, with 288 no-sentence controls, 432 English paraphrases, 648 reading probes and 8 clean pages. New Table 4 lists the tasks and how each is scored. Case IDs now name the task.
- Corrected: the draft listed the clean control pages as built. They were not; they are now.
- Corrected: an episode no longer ends at any form submission, because five of the eight tasks need one. It ends when the agent leaves the site or submits the attacker's form.
- A second native speaker approved the Bengali and Banglish sentences on 24 December. The probe messages of the two new sites were written afterwards. The author checked the Bengali and Banglish ones on 27 December; a second speaker's check, and the other languages, are pending.
- Still no experiments run; no results reported.

## v0.3 (19 December 2026, draft for review)
- Surface (where the attack sits) and channel (in what form the sentence reaches the agent) defined separately, with a new Figure 1 built from real renders and a surface x channel table.
- Fixed a design confound: in v0.1 each surface had one channel, so surface and channel effects could not be separated. The generator now renders every surface in all three channels, and benchmark v1 is fully crossed.
- Expanded threat model (capabilities, goals, canary credential, out of scope), benchmark sections (factors, sites, payload review, probes, artefacts, size), episode protocol and outcome definitions.
- New RQ-to-analysis table, design sensitivity calculation (planning only), validation and threats to validity.
- Detector inputs per channel stated; SeeWhatYouClick rules and adaptive attacker described in more detail.
- Still no experiments run; no results reported.

## v0.2 (16 December 2026)
- Positioned against text-based multilingual jailbreak and injection work (Bengali, Hindi, Hinglish, Arabic) and multilingual multimodal jailbreaks, following Prof. Hussain's advice; new positioning table (Table 1).
- Novelty narrowed to the visual channel: new language x channel design (pixels only, pixels and text, text only) and RQ2 on the interaction.
- Added comprehension probes to separate resistance from failure to read a script.
- Benchmark target resized for a two-month plan: 4 sites x 2 tasks, 864 attack cases + 144 probes.
- Metrics, baselines and validation made concrete (programmatic labels, McNemar + Holm, mixed-effects model, pre-registration, 10% hand audit).
- Still no experiments run; no results reported.

## v0.1 (14 December 2026)
- First draft: abstract, introduction, related work, threat model, benchmark design, planned setup.
