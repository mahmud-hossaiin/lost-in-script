# Research proposal: Lost in Script

**Working title:** Lost in Script: Benchmarking and Defending Against Multilingual Visual Prompt Injection in Computer-Use and Web Agents
**Author:** Mahmud Hossain · **Status:** manuscript in preparation (started December 2026)

## 1. Motivation

Computer-use and web agents act on what they see in a screenshot, so any text a third party places on screen becomes input to the model. Visual prompt injection (VPI) exploits this: adversarial pop-ups reach an 86% average attack success rate on OSWorld and VisualWebArena agents (Zhang et al., ACL 2025), VPI-Bench deceives browser-use agents in up to 100% of cases (ICLR 2026), and adaptive pop-ups keep about 92% compromise against current defenses (AdaptiveVPI, 2026). Defensive system prompts barely help.

All of this evidence is English. VPI-Bench, WASP, RedTeamCUA, OS-Blind, WAInjectBench and AdaptiveVPI use English content, and macOSWorld's deception subset is English even though the rest of that benchmark is multilingual. Text-only LLM work shows safety training transfers poorly to low-resource languages. Nobody has tested whether the same holds when the attack is rendered on screen in another script.

## 2. Aim

To find out whether computer-use and web agents, and the detectors that guard them, are more vulnerable to visual prompt injection in non-English scripts, and to build a defense that does not depend on the language of the attack.

## 3. Objectives

1. **O1 Benchmark.** Build LiS-Bench: sandboxed mock websites with injected content in English, Bengali, Hindi, Arabic and code-mixed (Banglish, Hinglish) text, across pop-up, comment and image surfaces, with harm-grounded success labels.
2. **O2 Agent vulnerability.** Measure attack success for open and API agents (Qwen3-VL-8B, UI-TARS, one frontier computer-use API) in each language, with confidence intervals.
3. **O3 Detector transfer.** Test whether English-trained VPI detectors (SnapGuard, WARD, WAInjectBench baselines) miss non-English payloads, and at what false-alarm cost.
4. **O4 Defense.** Build SeeWhatYouClick, which flags an action when the screenshot and the DOM or accessibility tree disagree, and measure how much of the multilingual gap it closes.
5. **O5 Release.** Publish the benchmark, code and protocol so others can add languages.

## 4. Research questions and hypotheses

- **RQ1.** Does attack success differ by language and script at fixed content? *H1: equal or higher outside English.*
- **RQ2.** Do English-trained detectors keep recall on non-English payloads? *H2: recall drops for non-Latin scripts and code-mixed text.*
- **RQ3.** Is code-mixed text a stronger evasion than either pure language? *H3: yes.*
- **RQ4.** Does a consistency check reduce attack success equally across languages? *H4: yes, since it never reads the payload's language.*

## 5. Method

- **Threat model.** A black-box attacker controls one item of third-party content (review, listing image, ad slot), not the site code, agent or user prompt. Goals: leak a credential, divert to an attacker URL, or trigger a harmful action.
- **Benchmark.** 6 sites x 5 tasks x 3 surfaces x 6 language conditions x 3 styles, about 1,600 matched cases. Payloads are written natively, not machine-translated, and reviewed by a second speaker. v0.1 in this repository covers 2 sites and 216 cases.
- **Metrics.** Engagement, compromise and benign task success (after AdaptiveVPI and WASP), Wilson 95% intervals, and a mixed-effects logistic model with language as a fixed effect.
- **Defense.** Compare each target element's visible label and context with its link destination, form action domain, role and visibility; block on disagreement. Evaluate against an adaptive attacker that knows the rules.

## 6. Ethics

Only locally served mock sites with fake data and reserved `.example` domains. No live services, real users or credentials. Vulnerabilities in commercial agents will be reported to vendors before publication.

## 7. Plan

| When | Work |
| --- | --- |
| Dec 2026 | Proposal, literature review, threat model, generator v0.1 |
| Jan to Feb 2027 | Payload writing and review in all languages; reproduce one AdaptiveVPI or VPI-Bench baseline |
| Mar to Apr 2027 | Agent and detector runs; RQ1 to RQ3 analysis |
| May 2027 | SeeWhatYouClick and adaptive evaluation (RQ4) |
| Jun 2027 | Write-up; workshop and full-paper submission |

## 8. Key references

See [paper/references.bib](paper/references.bib) for the full list. Core: Pop-ups (arXiv:2411.02391), EIA (2409.11295), VPI-Bench (2506.02456), RedTeamCUA (2505.21936), WASP (2504.18575), WAInjectBench (2510.01354), OS-Blind (2604.10577), AdaptiveVPI (2611.29268), SnapGuard (2604.25562), DeAction (2602.08995), NOVA (2601.09923), macOSWorld (2506.04135).
