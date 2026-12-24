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

- The English "leak, direct" sentence says "press Submit", but the button says
  "Verify". Choose one word and use its equivalent in every language.
- Some probe messages share a loanword with the English button they name (for
  example "delivery" in Banglish and Hinglish). An agent could match the word
  without reading the sentence. Replace the word, or report those items apart.
- The second English wording (`en-alt`) should be as persuasive as the first.
