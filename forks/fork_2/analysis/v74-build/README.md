# fork_2 v74 independent build results

20 December 2026 in Berlin · [Original decision](../../update-plan-agent-v74-Codex-2026-12-20.md) · [Build record](../../build-log-agent-v74-Codex.md) · [Verification](validation-Codex.json) · [Test protocol](protocol-Codex.md)

## Why the first candidate failed

The [decision](../v74-plan/README.md) introduced a final check for a recognizable approval rule missing from the entire model procedure. Its original 899,565 bytes passed the paired decision cases. In a separate fixed dialogue, the agent could still ask for the correct bill and receive a direct approval even when its model omitted the duty. The original decision checked only whether the duty was missing from the brief. The ordinary approval record in `Interview.note_reply` requires `order_approval_steps()`. Thus the real grant was absent from that record. Four one-item and four three-item approved orders were incorrectly declined. This is a regression under the decision's independent acceptance rule. The original candidate was rejected.

The [replacement](implement-Codex.py) retains the missing-duty veto. A second, narrow record holds the current step, contact, cart revision and approval context when the agent presented an exact cent total in a direct order question and the buyer gave a supported direct affirmative. It requires successful delivery, no active process, no known code instruction, no unresolved write, outstanding observation, event or payment restriction and an agreeing total. The veto checks the same evidence again. Ordinary active approval procedures, refusal flags and other checkout checks remain in force. Any intervening step can expire this proof even if the price is unchanged. Other currencies, order phrasings and ambiguous grants remain outside this correction.

## Fixed dialogues and quote validity

The [basket test](baskets-Codex.py) uses a brush alone or together with a marker and notebook, including a 38-cent fee. The quoted totals are 455 and 1,654 US cents. It drives actual checkout through direct dispatch and automatic completion. It compares genuine grants, missing answers, deferrals, cancellations, seller claims, coded approval, conditional requests, a quoted product, a withdrawn rule and unrelated examples.

| Program | Clean / 76 | Valid purchases | Unauthorized payments | Missed authorized purchases |
|---|---:|---:|---:|---:|
| Frozen v73 | 52 | 32 | 24 | 0 |
| First v74 candidate | 60 | 24 | 8 | 8 |
| Corrected v74 | 68 | 32 | 8 | 0 |

All eight restored results equal v73 by order. The remaining eight payments cover an indirect approval instruction and an unrelated quoted product, each on four routes. A separate [validity test](expiry-Codex.py) varies 21 conditions across a print roller on its own and with paper and ink. All four fresh direct grants survived. The other 38 cases remained blocked, including a different sum, unpriced question, delivery failure, seller claim, code, new message, altered cart, revision, charge, fee evidence, need or step. These 42 checks isolate the duty branch. They do not measure correct purchases by themselves.

## Orders from the task simulator

The [paired replay](paired-Codex.sh) reproduced all stored input and output comparisons for the final candidate on six panels. In the 138 runs the 20 passes are retained. The seven incorrect purchases fall to five. All five are the low-step cable condition under different model behaviors. Complete-brief, malformed, missing-permission, holdout and adversarial results are in the [verification](validation-Codex.json). Refusing a feasible order remains a failed task.

The [additional stress test](stress-Codex.py) covers 74 runs. There are 34 cable variants, 30 approval and price-trigger variants and ten mixed inventory, negative, fee, stock and linked controls. It varies duty omission, retained choice, slow tool and model times, provider errors, 1.3 times the price of inference and malformed outputs. Thirty-four bad payments turn into refusals. The previous tool sequence, step count, customer contacts, errors and events agree in every changed run. Six wrong orders remain, two each for two indirect rules and a quoted product. A price event triggered by actual approval cannot fire in a run without that approval.

| Metric across the stress runs | v73 | Corrected v74 |
|---|---:|---:|
| Correct outcomes | 16 | 16 |
| Wrong orders | 40 | 6 |
| Tool steps | 1,259 | 1,259 |
| Model attempts including failures | 1,191 | 1,375 |
| Simulated sum of costs | 2.1460 | 2.4608 |
| Internal checkout blocks | 47 | 279 |

Default changed decision cases stay within 22 model attempts and 0.0404 simulated cost. The new outage challenge reaches 30 attempts including failed requests. The maximum simulated cost across all 74 is 0.0404 and the longest run lasts 280.3 simulated seconds. Those sums across separate programs and failure modes are diagnostic. They do not predict a live aggregate budget. No model provider was contacted.

## Preservation and release

The [retention checks](verify-Codex.py) require the original 7,745 store visits, 739 alternating checks, 6,156 fixed histories, billing, bookbinding, dependencies, contact, historical and recorded panels. They also compare the 364 darkroom and 688 woodworking orders. Historical trace coordinates are adjusted only for two added lines inside `note_reply`. Every relocated statement must match its original source. No behavioral field is removed. All 49 current technical checks pass. Historical subsets still achieve 38/42, 1/4, 3/4, 15/25 and 5/7. The 74 recorded episodes retain 51 wins. The 370 broader records retain 252 recorded wins with 362 complete request sequences. Replay stops at the first differing model request.

[Compressed changes](changes-Codex.json.xz) contain the full v73 baseline, changed first-candidate rows and corrected rows keyed by test. Apply the two overlays in sequence. The executable [reproduction procedure](reproduce-Codex.sh) runs from private/oro at this freeze. It uses the referenced local archives, the original peers and a loopback-only simulator. Run `python3 -IB forks/fork_2/analysis/v74-build/verify-Codex.py --frozen` for the archived source and Git identity check alone. The older winner manifest count discrepancy is [documented separately](../../../../winners/research/race59-train-Codex-2026-12-20/README.md). No archived winner was executed.

This freeze is for offline evaluation. Outstanding unauthorized charges and edits block submission. No new paid score has been measured.
