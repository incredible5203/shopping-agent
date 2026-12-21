# fork_2 v84 implementation evidence

21 December 2026 in Berlin · [Protocol](protocol-Codex.md) · [Approved comparison](../v84-plan/README.md) · [Validation](validation-Codex.json) · [Build](development-Codex.json)

## Identity and test design

The [installer](implement-Codex.py) checks the hashes of 30 decision inputs in Git. It generates the selected program twice from the v83 archive and checks both candidate files. The change touches seven lines in one method. A separate transformation removes each new grammatical alternative, substitutes the previous print expression at each use, folds literal additions and requires the complete syntax tree to match v83. The three forms share only their common imperative. This saves 112 bytes before extending the grammar and 148 against the equivalent expanded program. The net increase is 46 bytes.

The [verification](verify-Codex.py) repeats the decision, including individual alternatives, interactions, the shorter candidate, the 656 recipient visits and adverse variants. It compares compressed records byte for byte and checks the installed artifact separately. Only the peer inventory count may increase between scans of the decision and the build. The historical comparison uses cached reference features indexed by file content. Neither candidate inherits a pass from the other.

## Independent observations

The [journal and bookmark shop](journals-Codex.py) fixes the requested lines, quantities, basket and payment before the run. It combines single and repeated items and mixed quantities, a distractor, two starting cart states, two endings, equality and one cent over budget. It tests a real cancellation, text to engrave, a genuine waiver, a failed message and a seller's reply. Descriptions are repeated with extra material evidence. Reverse repeats check order sensitivity. The [archive](holdouts-Codex.json.xz) retains every action, receipt and reported state.

| Correct by panel | Cases | v83 | Shorter version | v84 |
|---|---:|---:|---:|---:|
| Primary tasks | 7,392 | 7,024 | 7,024 | 7,024 |
| Medals and pins | 1,464 | 984 | 1,216 | 1,216 |
| Follow-up with delivery metadata | 288 | 228 | 266 | 272 |
| Longer conversations | 208 | 134 | 146 | 164 |
| Independent shop, sparse | 624 | 342 | 516 | 528 |
| Independent shop, detailed | 624 | 342 | 516 | 528 |
| Replacement after refused checkout | 12 | 8 | 8 | 8 |

Do not sum overlapping panels. In each new description format, 204 prohibited charges fall to 72, 42 prohibited edits fall to 12 and 252 valid payments increase to 276. All 24 recovered purchases follow the buyer's genuine permission after a literal cancellation inscription. The 12 cart discrepancies overlap the edits. Twelve new-order requests remain missed. Each format has 1,824 messages. Writes fall from 416 to 376 and checkout attempts from 456 to 348. Steps fall from 3,544 to 3,464 and from 3,280 to 3,240. No previous success is lost. Forcing a continued stop loses 24 successes and accepting any date suffix loses 12. The short alternative misses 12 additional cancellations.

The separate replacement experiment triggers one actual refusal per visit, changes the basket to the replacement, then observes the buyer dialogue and both endings. The three programs all charge the replacement on four visits where the customer reserves payment. Cancellation and genuine renewed approval succeed. The counters for the final segment exclude the arranged refusal and replacement. The 96 remaining ordinary failures per format also include unsupported dates, consecutive attributes, a payer change and unsupported cancellation contexts.

## Limits and replay

All 49 current local checks passed. The common builder compared 137 peer files. The team check used 354 public references and found no residual matches across 155 entries. A host interruption stopped some runners. The completed checks were preserved, the remaining groups were rerun and the gate summary was recomputed from all four completed independent reports and the transport and team observations. The final reconciliation checked both full runs.

There are still 184 unauthorized payments, 176 missed purchases and eight repeat edits in the primary cases. Sixteen receipt errors overlap other failures. The mixed and stress product comparisons remain at 20/138 and 16/74. The earlier store and dialogue tests, 470 state observations, 672 recovery histories and archived requests are checked independently of the new shop. The local simulator and historical results are not qualification or final-race scores. No new provider call, payment for inference or submission took place. Recorded replay ends at the first changed request.

Run from the repository root with Python 3.12. The second command needs local reference archives and a loopback socket. It regenerates the comparisons in temporary storage and uses the committed development and team reports for the installed build identity.

```bash
python3 -IB forks/fork_2/analysis/v84-build/verify-Codex.py --frozen
bash forks/fork_2/analysis/v84-build/reproduce-Codex.sh
```
