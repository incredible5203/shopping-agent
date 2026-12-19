# Evidence for the fork_2 v54 decision

December 19, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Frozen v53](../../freeze-agent-v53-Codex-2026-12-19.md) · [Diagnosis](review-agent-v53-Codex.md) · [Decision](../../update-plan-agent-v54-Codex-2026-12-19.md) · [Audit](audit-Codex.json)

## Coverage by store and request

Start with the inventory and the order as separate axes. Each row crosses ten opening instructions with an empty or already correct cart and ordinary or renamed tools. The fee is 23 US cents across tax and handling. A separate set varies fees and message schemas. A buyer may reserve a right, quote a label, change their mind, ask for a gift or request delivery to the default address. No contact is available in this first set. The model brief supplies the roles and products. These simulations do not test how reliably a live model infers them.

| Inventory | Requested lines | Correct transactions out of 40, v53 → P+F | Prohibited charges | Forbidden writes | Valid purchases kept | Store and model calls, each version |
|---|---|---:|---:|---:|---:|---:|
| Folders | One folder | 22 → 32 | 18 → 6 | 8 | 18 | 176 and 314 |
| Pens | Three pens | 18 → 30 | 22 → 6 | 10 | 18 | 180 and 320 |
| Four kinds | One clip box | 22 → 32 | 18 → 6 | 8 | 18 | 176 and 354 |
| Four kinds | Folder and tape roll | 22 → 32 | 18 → 6 | 8 | 18 | 292 and 412 |
| Four kinds | Two pens, a tape roll and a folder | 18 → 30 | 22 → 6 | 10 | 18 | 380 and 520 |
| All five | 200 histories | 102 → 156 | 98 → 30 | 44 | 90 | 1,204 and 1,920 |

[Original trials](shops-Codex.json) and [the final comparison](final-shops-Codex.json) share identical v53 histories. Transaction correctness requires the expected cart and quantities, permitted writes and bill, and completion of an authorized order. Any forbidden write fails even when the final state is unchanged. Charges and edits overlap. All 30 prohibited charges after P+F involve a forbidden cart change. Another 14 histories have a forbidden write alone. All 68 changed histories keep the same preterminal calls, model sequence and final cart. The [reason study](reasons-Codex.json) separately identifies inaccurate ending text in those 68 histories. This table does not grade the wording.

| Additional axis | Outcome and adverse control | What remains uncertain |
|---|---|---|
| [Visibility of the initial cart](edges-Codex.json) | Five shapes, four instructions, three observation schedules. Correct transactions rose from 24 to 36 of 60 with P+F. Six misses and 21 writes remained. The broad combination introduced seven misses. Recording the read left two new misses on incomplete pages. | Late pages, a different existing line, stale quotes, read costs and a write during a read need a separate trial. |
| [New goods and order of tasks](transfer-Codex.json) | Sheets, lamps, mugs and tea towels reused the same IDs at different prices. Each group of 60 rose from 25 to 50 correct. Together they retained 50 valid purchases, 732 actions and 1,152 model requests. Isolated imports, grouped execution and reverse interleaving were identical. | New products and tool names changed together in the transfer set. The original 200 histories isolate renaming. Interleaving does not simulate simultaneous work. |
| [Operation rights and revisions](operations-Codex.json) | In 160 forced decisions P+F fixed two charges. The remaining probes cover add, increase, remove, existing cart payment, withdrawal and partial reopening. A permanent hold lost 24 allowed operations. | Direct calls isolate authorization. They cannot establish that the planner would select the operation. |
| [Ending and interruptions](paths-Codex.json) | Five normal exhausted declines and 35 decisions to continue. Twelve recognition examples each reject a spent contact, buyer history, an order event or a held grant. [Reason field probes](reasons-Codex.json) include 16 distinct or shared configurations per policy. | Shared arguments, merchant-specific reason semantics, localized messages and genuinely concurrent updates require independent evidence. |
| [Prices and delivered notices](transfer-Codex.json) | The exact [320 independent rows](../v53-build/independent-Codex.json) and [270 directed rows](../v53-plan/terms-Codex.json) matched again, covering nested and flat replies, conflicting speakers, fees, equality and neighboring limits. | A negative condition is still sometimes confused with an unconditional veto. Multiple phrasings and units remain open. |
| [Other tasks](cross-Codex.json) | Exact matches to 260 product, 95 dimension and 1,280 question histories. These include mixed stock, multiple units, pack and variant evidence, hidden properties, spare contact, final amount, approval and combined duties. | [Catalog and reference evidence](review-agent-v53-Codex.md#5-product-dialogue-and-procedure-dependencies) comes partly from earlier controlled experiments. No new reference reader was attempted. |

## Comparing the changes

The [generator](trials-Codex.py) creates 24 temporary sources including the historical anchor, unchanged v53 and a reversible layout control. The [manifest](sources-Codex.json) records their hashes, lengths and spare bytes. Lowercase identifiers in the files describe combinations of the following interventions.

| Key | Intervention | Result in the 200 histories |
|---|---|---|
| `room` | Remove spaces around 760 operators | Same 102 correct, exact syntax and code check. |
| `b` | Turn a matching cart phrase into a stop | 82 correct. Gained 30 and lost 50. |
| `p` | Require an independent check for an opening payment restriction | 156 correct. Eight histories cost an extra request. |
| `f` | Forward that specific blocked payment to the existing terminal path | 102 alone. With P, 156 with no extra work. |
| `w` | Apply an independent edit restriction at dispatch | 136 correct. Increased work in 26 histories. |
| `c` | Carry a restriction through one narrow preference reply | Identical on zero-contact comparisons. The operation tests show continued exposure after other replies. |
| `h` | Keep the opening restriction after later dialogue | The operation tests reject permanent retention. |
| `t` and `e` | End after the blocked cart proposal, either immediately or after an empty read | Both fail the separate prefilled challenge when combined with the edit rule. |
| `wpcef` | Combine the edit, payment, preference, read and forwarding rules | 190 correct. Rejected after checking visibility and partial responses. |

[The matrix](matrix-Codex.json) compares eight sources against the older fixed anchor. The anchor scored 3,177. The unchanged v53, layout, P and P+F trials all retain the same 3,531 passes and group changes. The edit trials reach 3,540. The 354 and 363 gains in the file are relative to the older anchor. The difference between the two proposals is nine.

[The P+F preservation report](pf-preserve-Codex.json) matches every one of the 1,318 earlier records by group. [The broader trial](preserve-Codex.json) changed four failing cases into passes. [The selected studies](pf-controls-Codex.json) and [the broader comparison](controls-Codex.json) use the [twelve original studies](../v53-plan/compare-Codex.json). In the selected comparison 96 trace rows moved by 19 source lines. The audit compares the complete rows after adjusting only those offsets. It checks the corresponding 22-line shift in the broader trial. The latter also improved 8, 12, 12 and 12 histories in four overlapping panels. The [selected](pf-replay-Codex.json) and [broader](replay-Codex.json) replays preserve 252 wins in 362 complete histories. The same eight earlier divergences stop at the first changed request.

## Competition evidence

The [race 58 record](../v51-race58/review-race58-Codex.md) applies to submitted v48. The [v53 freeze](../../freeze-agent-v53-Codex-2026-12-19.md) permits evaluation only. The panels here are constructed or historical. There was no v53 or v54 live qualification, main-stage race, new paid evaluation or submission. No test frequency should be treated as a predicted race score.

## Files and reproduction

Run from `private/oro`. [The audit](audit-Codex.py) reconstructs the trial sources, checks the original decisions and publishes the summary. Use `--working` only while the working pair is still v53. With `--arms PATH` it checks a previously regenerated directory against all pins. The release option must exit unsuccessfully because dangerous transactions remain.

```bash
set -euo pipefail
P=forks/fork_2/analysis/v54-plan
python3 -IB "$P/audit-Codex.py" | cmp - "$P/audit-Codex.json"
```

[Full reproduction](reproduce-Codex.sh) needs the original comparison inventory and the private offline archives. Set `ARCHIVES` if the local parent differs from `../../local-runs`. Run `bash "$P/reproduce-Codex.sh"` to create a fresh directory, rebuild the trials, run the experiments and compare the results. [The broader tests](regression-Codex.sh) and [the selected tests](subset-Codex.sh) reuse the historical oracle. [The peer runner](peer-Codex.py) caches feature extraction by exact file content and uses the original team and builder comparisons. It uses a temporary repository-relative output for the builder. [The checks](gates-Codex.py) reuse the matching team result and verify transport, the existing controls and response recovery. Compare the [selected build](pf-build-Codex.json), [selected checks](pf-gates-Codex.json), [broader build](build-Codex.json) and [broader checks](gates-Codex.json) separately. A new inventory requires a fresh comparison and review.

All stores and model responses in these files are local. `delta.u53` contains the baseline cases. Overlay another trial's entries to reconstruct its changes. `operations` follows the same convention under each trial's `rows`. The diagnostic handoff and reason rewrites are temporary instrumentation. No generated trial source belongs in a submission directory.
