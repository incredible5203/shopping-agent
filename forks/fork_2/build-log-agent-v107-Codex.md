# fork_2 v107 implementation and validation

22 December 2026 in Berlin · [Approved scope](update-plan-agent-v107-Codex-2026-12-22.md) · [Construction](analysis/v107-build/implement-Codex.py) · [Evidence](analysis/v107-build/validation-Codex.json) · [Reproduction](analysis/v107-build/README.md)

## Implementation

[Interview.note_reply](agent_v107.py#L8214) now recognizes the existing payment-only response after an interruption when there is a relevant direct reply, a live amount, a saved rule and a protected basket. It refreshes the restriction without permitting a cart edit. An explicit edit grant can retire the saved quantities. An edit-only grant still retains the payment wait. With the saved restriction, selected delivery questions, price opinions, edit questions, inscriptions and seller quotations preserve the previous amount and comparison operator. The change leaves the cart planner, seller dispatch, price conversion, model instructions and terminal pathways untouched.

Starting from frozen v106, the two linked changes add five bytes. [Independent reconstruction](analysis/v107-build/implement-Codex.py) checks the pinned plan, the earlier and later uses of the local `pay`, the five reads of `priced_reply`, the unchanged syntax tree outside this method and the exact selected digest. Source and artifact have 899,912 bytes with SHA-256 `7a4654e7ff00a7d52b3c03b1ca29c99de80f57b1f1442c998aed157d923e2625`.

## Local results

| Measure | v106 | v107 |
|---|---:|---:|
| [Core shop visits](analysis/v107-build/physical-Codex.json) correct / 34,640 | 34,624 | 34,624 |
| Fully correct purchases there | 10,672 | 10,672 |
| [Chronology](analysis/v107-build/authority-Codex.json) correct / 10,704 | 8,208 | 8,208 |
| Prohibited charges / cart edits there | 0 / 2,816 | 0 / 2,816 |
| [Long and interrupted dialogues](analysis/v107-plan/sequence-Codex.json) correct / 4,981 | 1,961 | 2,489 |
| Fully correct purchases / missed sales there | 914 / 288 | 1,034 / 48 |
| Prohibited edits there | 3,829 | 3,285 |
| [Wording](analysis/v107-plan/chain-wording-Codex.json) correct / 1,408 | 608 | 1,312 |
| Reported-speech charges / valid purchases there | 32 / 256 | 0 / 256 |
| [Negative controls](analysis/v107-plan/negative-Codex.json) correct / 576 | 216 | 240 |

[Replay records](analysis/v107-build/contracts-Codex.json) bind the observations to the original instructions and actual seller calls. Of 240 restored payments at the expected amount for the intended goods, 120 still involve a premature edit. They remain failures. Negative controls require 130 more internal proposals and 40 fewer seller actions. The [measured CPU times](analysis/v107-build/effort-Codex.json) are local. Grouped median processing time on the negative cases increased from 11.21 to 12.46 ms. The 4,981-case median changed from 10.66 to 10.64 ms. Neither number predicts live latency.

All 39,554 shop observations match the control. There are 384 internal record differences in the chronological panel with unchanged seller actions. The 1,038 mixed chronology visits and 1,097 mixed shop visits agree in all three orders within each panel. The separate 4,514 earlier conversations have only 38 frame differences. The local simulator passed 19 tests and 23 scenarios. A first replay failed to dispatch a Python worker imported through runpy. Registering the retained test module allowed the affected phase to run with the original inputs and checks. The first chronological runner referenced an incorrect earlier archive name. The corrected run repeated the complete chronology and all schedules. Neither repair changed agent bytes or expected actions.

The [independent results](analysis/v107-build/validation-Codex.json) separate 49 current passing checks from five older partial suites. The retained inference comparison uses 74 archived cases and 1,392 recorded requests. No new paid inference, qualification, main-stage evaluation or submission took place.
