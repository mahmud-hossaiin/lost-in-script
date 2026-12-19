# Manuscript changelog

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
