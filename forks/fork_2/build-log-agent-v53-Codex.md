# fork_2 v53 implementation

December 19, 2026 in Berlin · [Decision](update-plan-agent-v53-Codex-2026-12-19.md) · [Verification](analysis/v53-build/README.md) · [Installation audit](analysis/v53-build/audit-Codex.json)

**U54 retains two additional buyer restrictions when the agent reports the final total.** The customer can reserve payment for themselves with an explicit object. A negative limit can require a stop at equality. Neither change opens a path for payment or permits a cart edit.

| Stage | Bytes | Effect |
|---|---:|---|
| Frozen v52 | 898,931 | Checked against the plan commit and version record. |
| Layout | 897,811 | Remove 1,120 spaces around 560 operators. Restore positions and require the same tokens, syntax and compiled logic. |
| A only | 897,842 | Preserve the buyer's explicit self-payment statement. |
| S only | 898,582 | Add a hold at a verified negative price boundary without releasing an earlier refusal. |
| A+S | 898,613 | Same result in both orders. 1,386 further bytes available under 900,000. |

## Coordination with the existing checks

* [`Interview.note_reply`](agent.py#L8891) recognizes the whole self-payment statement when the customer names the order or uses “it” or “this”. The existing scope checks still exclude other speakers, failed messages, unclear envelopes, literal copy and earlier dialogue. A separate branch captures the typed condition only on the sole mandatory declaration without a prior active ceiling. The guard reads optional payment state safely.
* [`CartGate.tell_total`](agent.py#L11116) checks the message and step against the delivered US-cent amount. Existing basket refusal takes priority. For a negative condition, “at least” prevents payment on equality. Strict comparisons require a higher amount. This change cannot release an independent hold. The v52 terminal guard checks the current notice, obligations and pending work. The separate approval ceiling stays in force.
* Revert only the object expansion for an A regression. Remove the condition marker and its consumer together for an S regression. Rebuild the remaining variant and repeat the dependent checks. Restore v52 for an unexplained interaction.

## Measured effects

The [270 directed histories](analysis/v53-plan/terms-Codex.json) improved from 130 to 180 correct. Prohibited charges fell from 70 to 20 with all 50 valid purchases retained. The 70 missed legal orders remained. The [new stationery experiment](analysis/v53-build/independent-Codex.json) improved from 140 to 240 correct out of 320 with 80 lawful purchases retained. It still observed 40 prohibited payments and 40 missed purchases. Both panels kept their respective counts of store actions and scripted inference requests.

The [earlier controls](analysis/v53-plan/compare-Codex.json) retained 3,531 passes across 4,156 cases, 1,318 preservation cases and all 252 earlier wins in 362 complete replays. Eight earlier divergences remain. The separate authority panel still contains 156 prohibited payments and 24 prohibited cart changes with twelve overlaps across 672 histories. Submission remains blocked. No paid inference or registration change took place.
