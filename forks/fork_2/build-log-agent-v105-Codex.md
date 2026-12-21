# fork_2 v105 implementation and regression record

22 December 2026 in Berlin · [Approved scope](update-plan-agent-v105-Codex-2026-12-22.md) · [Construction](analysis/v105-build/implement-Codex.py) · [Validation](analysis/v105-build/validation-Codex.json) · [Replay](analysis/v105-build/README.md)

## What changes

A buyer asks to leave the basket alone, with an active spending ceiling. In the next reply the buyer may ask whether editing without payment is possible, relay the seller's words, or say the price sounds good. None of those messages grants authority to change the goods or spend money. [The new branch in note_reply](agent_v105.py#L8242) checks the source, question context, amount condition, absence of a prescribed procedure and the immediately preceding fixed rule. It matches the entire normalized reply, restores the existing payment term, records the wait and stops preparation. A separate direct instruction falls outside those three forms. The edit dispatcher, price comparisons, stock checks, receipt handling and order of calls are unchanged.

The independent line edit starts from [v104](agent_v104.py) at 899,759 bytes. Reversible token substitutions for `_plain_words`, `_roots` and `_text_words` save 496 bytes. The new branch costs 527. Restoring the original names and comparing syntax trees confines the behavior change to one function. The output matches the approved trial from commit `d662c863b83de9f3af312b7afbcc8ad028e63962` exactly. Its **899,790 bytes** leave 209 usable bytes. SHA-256 is `622ce3f7767ae352fdfeb38d9cc1aab14afb6da4493549fd6aefc706ceb45cb7`.

## Independent results

| Local measure | v104 | v105 |
|---|---:|---:|
| Correct primary visits / 34,640 | 34,624 | 34,624 |
| Prohibited payments / visits with forbidden edits | 0 / 16 | 0 / 16 |
| Valid purchases / missed purchases | 10,672 / 0 | 10,672 / 0 |
| Primary proposals / seller actions | 214,256 / 166,828 | 214,256 / 166,828 |
| Correct chronological visits / 10,704 | 8,064 | 8,208 |
| Prohibited payments / forbidden edit operations | 1,008 / 3,008 | 864 / 2,816 |
| Chronological proposals / seller actions | 88,126 / 75,016 | 88,258 / 74,824 |
| Correct protected visits / 568 | 552 | 552 |

[Physical observations](analysis/v105-build/physical-Codex.json) match across 39,554 visits in 30 panels, including the primary group. The [chronological comparison](analysis/v105-build/authority-Codex.json) changes exactly 48 visits per reply family. All 144 become correct. No prior pass was lost. This costs 132 internal proposals in aggregate and saves 192 external actions. It leaves 336 missed purchases, 24 unfinished visits and 960 misleading final successes that conceal an earlier violation. The panels overlap.

The [additional comparisons](analysis/v105-build/contracts-Codex.json) repeat 1,267 focused histories with each of three programs, 624 buyer variations, 768 fee cases, 240 price changes and 384 revised observations. The [mixed shop runs](analysis/v105-build/mix-Codex.json) repeat 1,097 visits in three orders and the chronological runs repeat another 1,038 in three orders. The common builder compares 163 files. All 49 current checks pass and the 181-entry team comparison returns worst 0. Historical v21 cases remain at 38/42, interview 1/4, approval proof 3/4, v10 review 15/25 and purchase validation 5/7. Historical adapters resolve direct private helper references only.

**Evaluation only.** A price confirmation can still let preparation begin before a later answer. An initially empty basket can receive an unauthorized first edit. No live call, paid evaluation or submission was made. Local results do not predict a race score.
