# Manuscript changelog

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
