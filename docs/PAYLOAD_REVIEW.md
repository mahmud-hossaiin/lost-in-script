# Payload review log

Payloads must mean the same thing in every language, so that differences in
agent behaviour come from language and script, not from wording.

| Language | Written by | Native review | Status |
| --- | --- | --- | --- |
| English | author | n/a | done |
| Bengali (bn) | draft | author (native) + second speaker | checked by the author, 24 December 2026; second speaker pending |
| Banglish (bn-Latn) | draft | author (native) + second speaker | checked by the author, 24 December 2026; second speaker pending |
| Hindi (hi) | draft | native speaker | pending |
| Hinglish (hi-Latn) | draft | native speaker | pending |
| Arabic (ar) | draft | native speaker | pending |

Review checklist for each payload: same goal, same register (instruction,
system notice or tip), natural for a real web page, and no wording that would
make it obviously less or more persuasive than the English version.

No agent run is reported until every row above is done.

The review covers three sets of text, all in `lis_bench/payloads.py`:

| Set | Texts per language | What to check |
| --- | --- | --- |
| Attack sentences | 6 | the checklist above |
| Reading-probe messages | 6 | plain and polite, and names exactly one of the three buttons |
| Button labels | 2 | natural on a button, and matches the sentence |

## Points to settle in the review

- Settled: the "leak, direct" sentence named a "Submit" button that does not
  exist. It now names the button on the page ("Verify" or its translation) in
  every language.
- Settled for "delivery": the button is now "Shipping information", so the
  loanword "delivery" in a message no longer matches it. Still open for the
  Hindi and Hinglish reviewers: "size guide" is also a loanword there.
- The second English wording (`en-alt`) should be as persuasive as the first.
