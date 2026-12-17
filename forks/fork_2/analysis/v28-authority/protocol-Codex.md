# Checkout authority investigation

December 17, 2026 · [Prior trial manifest](../v28-followup/source-Codex.json) · [Earlier residual cases](../v28-followup/audit-Codex.json)

Use the working v28 from `1573798d7` and reconstruct the separate `scr` experiment recorded in `39453b8b5`. Keep frozen v27 unchanged. Every store and inference call in the new probes is local. Stop historical replay on any model mismatch.

## Competing explanations and tests

1. A direct tool or automatic finish may bypass the last check. Trace actual checkout attempts, the return of `purchase_hold`, and the final receipt on both routes, with one and two items. Compare traced outcomes against the uninstrumented runs. A checkout without a corresponding successful check invalidates a reader-only explanation.
2. Missing approval duties may be sufficient for every failure. Keep the same request, question, reply and cart. Vary only the extracted order step, including an explicit approval, and check both unsafe and valid purchases. Adding duties to every request can consume contacts or block a valid restart. An injected duty is a diagnostic control.
3. The request reader can erase or miss an instruction. The dialogue reader can turn unrelated content into permission. A numerical restriction may never qualify as a budget or may be superseded incorrectly. Trace these state transitions separately. Withhold payment at the last decision in a diagnostic copy to test which actions this can still prevent, including whether it can undo a prior edit.
4. Approval, no payment, no editing and waiting for any response have different release conditions. Test identical short answers to a payment question, a request for further instructions and a label question. An ordinary reply can satisfy a response-only request. A negative decision can follow a genuine restart. Include new positive controls and a deliberately overbroad alternative.
5. Test each bounded reader change alone and in combination. Require identical action histories on prior wins. Compare actual orders, receipts, units, cart changes, messages, model attempts, step limits and safe termination on older and new branches. An extra unauthorized charge or edit, a lost legitimate transaction, or unexplained resource increase excludes the responsible change. Include scripted complete loops. Mark oversize research results as ineligible for a build. No score, freeze, paid evaluation or release follows from these experiments.
