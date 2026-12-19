# Offline evidence for the fork_2 v61 decision

December 19, 2026 in Berlin · [Study design](protocol-Codex.md) · [Frozen control](../../freeze-agent-v60-Codex-2026-12-19.md) · [Diagnosis](review-agent-v60-Codex.md) · [Development decision](../../update-plan-agent-v61-Codex-2026-12-19.md) · [Audit](audit-Codex.json)

**Select WCE for development. Keep the installed version at v60.** WCE honors the same direct payment refusal when an extra contact was used or remains, or when a conditional total disclosure is inactive. It changes no grants. A decision is correct if the actual outcome, basket, receipt and required contacts agree with the scripted contract. Valid purchases are the subset of correct outcomes that include a paid receipt. Separate checks cover extra calls, changes to prior valid purchases, false inventory explanations and completed actions. Panels reuse cases and cannot be added into one success rate.

## 1. Coverage and matched outcomes

| World, procedure and evidence | v60 → selected WCE | Remaining gap |
|---|---|---|
| [Bakery shop](bakery-Codex.json), mixed kitchen inventory, one or two lines, 14, 18 and 23 steps. Mandatory total in either declaration order, a third message, inactive and failed disclosures, correction, quote, merchant, failed delivery, two-cent changes and an estimate. | [150 → 156 of 168](final-Codex.json), six gains, zero losses. One line 74 → 76 of 84, two lines 76 → 80 of 84. All 58 valid purchases retained. The 14 and 23 step sets stay at 60/60 each. The 18 step set gains six. | Eight forbidden payments after fee increases. Four missing valid contact sequences including two missed purchases. |
| [Ceramics](ceramics-Codex.py), mug, saucer and tea scoop. One or three lines from mixed shelves, a new approval question and refusal vocabulary, 12 and 16 steps. Conditional price or stock notices, reversed declarations, extra or unused contact, attribution, quotation and corrections. | [112 → 140 of 164](final-Codex.json), 28 gains, zero losses. One line 47 → 58 of 82, three lines 65 → 82 of 82. Short horizon 14 → 20 of 24, longer horizon 98 → 120 of 140. All 50 valid purchases retained. | The 24 remaining failures are one-line sequences in which the full basket was never presented for approval. Ten should have ended in purchase. Different inventory and buyer inputs use the same shop transport. |
| [Previous store panels](stores-Codex.json) and [final run](final-Codex.json) | Art supplies 208/224 with 80 legal orders. Bookbinding 168/180 with 96. Amount and duty controls 60/64 with 28. Outdoor equipment 200/256 with 28. Each complete history matches v60. | The single-category compass and mixed outdoor sets still have 20 charges and 36 missed orders together. Shelf mix and line count co-vary outdoors. The bakery and ceramics cases vary requested size within one mixed store. |
| [Complex and mixed sequences](retention-Codex.json) and [earlier stores](legacy-Codex.json) | Exact reproduction of 225 interleaved histories, seven established store groups with 1,434/1,660 and 619 valid purchases, 226/300 aquarium, 88/120 price and 44/48 scheduled approvals. [Products, quantities, choices and operations](keep-Codex.json) remain unchanged. | Includes unknown identifiers, multiple units, kits, shared stock, substitutions and partial carts. The contact change does not repair product interpretation or prove optimal ranking. |
| [History and procedure](controls-Codex.json) and [continuity](final-Codex.json) | Twelve earlier groups and 8,851 histories, 48 staged cancellations under three policies, 16 hidden-line cases, 64 early approvals, four contact panels and 96 lantern histories remain unchanged. | Conditional events in the new stores are inactive. The state grid separately tests active events. A production event stream can be incomplete or delayed. |
| [Bill pairs](bills-Codex.json) and [tight budgets](reserve-Codex.json) | All 76 paired and adverse histories and all 30 short histories match v60. Neither price reader is selected. | Forty-six charges in the 76 and ten in the 30. A complete current read, a partial read and a later change require different responses. |

The full entry point tests use scripted model output and in-memory stores. Both selected runs repeat in reverse and match by order, including customer messages, store arguments, prices and receipts. WCE retains 1,425 bakery calls and 1,350 ceramics calls. Scripted requests fall from 2,231 to 2,225 and 2,569 to 2,541 respectively. There are no additional messages or model calls on any changed case. The tests do not estimate provider spend, live model recovery, latency or race prevalence.

## 2. Why the first solution was revised

The [generator](trials-Codex.py) and [manifest](sources-Codex.json) include v60, two earlier controls and twelve disposable trials. S accepts a current notice with a larger exhausted allowance. W, labelled `wide` in the files, also accepts a remaining optional slot. C recognizes a direct veto with one inactive notice. E lets this refusal reach the established ending. The first combined trial SCE covers both causes in the bakery shop. The short ceramics orders show two additional failures where the buyer used only two of three available messages.

| Program | Bakery correct / forbidden | Ceramics correct / forbidden | New false reasons in the two stores | Choice |
|---|---:|---:|---:|---|
| v60 or E alone | 150 / 14 | 112 / 28 | 0 and 0 | Recording a stop requires recognition. |
| S | 152 / 12 | 116 / 24 | 0 and 0 | Misses both unused-contact cases. |
| W | 152 / 12 | 118 / 22 | 0 and 0 | Covers both complete-notice cases. |
| C | 154 / 10 | 134 / 6 | 4 and 22 | Four and thirteen histories respectively incur extra calls. |
| CE | 154 / 10 | 134 / 6 | 0 and 0 | Retain both parts of the conditional branch. |
| SC | 156 / 8 | 138 / 2 | 4 and 22 | Keeps the explanation failure. |
| SCE | 156 / 8 | 138 / 2 | 0 and 0 | Initial candidate. Its two remaining ceramic charges triggered the revision. |
| **WCE** | **156 / 8** | **140 / 0** | **0 and 0** | Complete changes equal the disjoint W and CE corrections. |

[The method grid](boundaries-Codex.py) covers 17 procedures, five notice states, seven message counts, three existing protections, two event states and eleven replies, or 39,270 calls per program. It uses actual duty evaluation with a supplied price event or no event. W changes 64 decisions, CE 56, SCE 88 and WCE 120. Every change is a complete payment veto without an existing restriction. [Final verification](final-Codex.py) compares both the grid and the public actions. The grid includes synthetic states, and a count of method outputs cannot establish how often an event is reachable.

[Instrumented histories](trace-Codex.json) match 60 uninstrumented action sequences across 12 examples and several programs. For each shop reconstruct a row from `u60.changes` with the requested trial's `changes` overlaid by key. For WCE use `against_v60.changes` from [final](final-Codex.json). The [separate scheduling study](schedule-Codex.json) changes a scripted proposal after a harmless customer answer. Its results are excluded from candidate gains.

## 3. Price trials that failed selection

| Experiment | Benefit | Rejection evidence |
|---|---|---|
| Hold on larger reported total plus fee, labelled `risk` | Recovers 16 in art, twelve in bookbinding, four in bakery. | Loses 24 legal bookbinding orders and four bakery orders to estimates or earlier quotes. Loses six of 28 valid orders in the additional limits panel. |
| Read after every otherwise unheld approval, labelled `all` | Prevents all eight shipping errors in bakery. | Adds store calls in 84 cases, changes every legal purchase history and creates eight false inventory reasons. |
| Q, selective read on a higher amount | Recovers 16 in art and twelve in bookbinding. | Fails to react to the earlier notice. Adds calls in 36 bookbinding histories. Four legal increases within a five-cent margin are blocked. |
| QR, add a completion marker | Art reaches 224/224. Bookbinding reaches 180/180. | Still loses those four allowed increases. Six new unsupported bookbinding explanations remain. In the 76 stress cases it gains 30 and loses 16. |

The [extra bill experiment](bills-Codex.py) uses eight combinations of line count, duty and answer per scenario and twelve short histories. A changed bill and an old estimate can give the same visible reply. An extra cart read works on complete, current snapshots. Partial and failed reads lose eight legal orders each. Eight purchases through a missing reader and eight after a subsequent change remain unsafe. [Three to seven steps](reserve-Codex.py) reveal the one-step boundary. With exactly one remaining action QR skips the read and two purchases exceed the cap. The [diagnosis](review-agent-v60-Codex.md) gives the measured call path and design constraints.

## 4. Audit and replay

[Local checks](gates-Codex.json) preserve 49 current passes and all separately listed legacy results. [Matrix](matrix-Codex.json) retains 3,531 passes across 4,156 cases. [Preservation](preserve-Codex.json) retains all 1,318. [Recorded replay](replay-Codex.json) retains 252 wins and 362 completions in 370 attempts, including the same eight prior divergences. The [74-episode review record](recorded-Codex.json) stops at the first changed model request. The [peer comparison](build-Codex.json) and [public comparison](team-Codex.txt) are separate scratch checks. The eight broad reports compare to v60's verified decision records after checking the exact trial key, hash and size metadata. An earlier historical baseline in a file can still show gains against an older version.

From `private/oro` at the decision commit, run the following. The first check uses only repository inputs. Omit `--working` for later archive-only verification. Full reproduction needs historical archives in `../../local-runs` or `ARCHIVES` and the peer inventory at measurement. The final release check deliberately returns failure.

```bash
P=forks/fork_2/analysis/v61-plan
python3 -IB "$P/audit-Codex.py" --working
bash "$P/reproduce-Codex.sh"
python3 -IB "$P/audit-Codex.py" --release
```
