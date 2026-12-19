# fork_2 v54 implementation

December 19, 2026 in Berlin · [Development decision](update-plan-agent-v54-Codex-2026-12-19.md) · [Verification](analysis/v54-build/README.md) · [Audit](analysis/v54-build/audit-Codex.json)

**U55 checks whether the shopper reserved payment in the opening order and forwards that denial to the existing stopping rule.** The active and distributed sources contain 898,500 bytes. Their SHA-256 is `da9084a5f15107803eb33532a49a82473374249eee36d72f0fb6ac91161b1b99`.

## How payment is withheld

[`Runtime.opening_block`](agent.py#L2301) reads a complete opening request and verifies the purchase verb, product names, quantities and remaining clauses. It can recognize a payment reservation with a gift or default-address instruction. A reply, a previous customer contact, an order event or a held grant places the request outside its scope. The helper does not change the stored mandate. An unrecognized phrase leaves the pre-existing decision in force.

[`Ending.purchase_hold`](agent.py#L14018) applies the new veto at the last existing mandate check. The original amount, quote, stock, choice, fit, review and permission checks still run. The new check cannot grant authority. [`Runtime.act`](agent.py#L2349) forwards that local payment denial only with the same opening proof and no ordinary mandate. The existing `Loom.turns` conditions own the terminal decision. Pending work, outstanding duties, spare contact and a missing decline path continue to prevent early termination. No proposed cart policy, general stop or ending argument rewrite was installed.

The layout pass recovers 1,520 bytes at 760 operators. The two changes and helper use 1,407 bytes. Compared with [v53](agent_v53.py), the artifact is 113 bytes smaller. The [builder report](analysis/v54-build/development-Codex.json) and [independent checks](analysis/v54-build/gates-Codex.json) cover size, originality, policy, identity and prior behaviors.

## Evidence and remaining risks

* [The 200 opening cases](analysis/v54-plan/final-shops-Codex.json) improved from 102 to 156 correct transactions. Prohibited charges fell from 98 to 30. All 90 authorized purchases remained. Fourteen prevented charges followed an already forbidden edit. The broader cart trial remained excluded after it introduced seven missed payments.
* [The fresh garden supply store](analysis/v54-build/independent-Codex.json) improved from 90 to 160 correct in 240. It retained 90 valid purchases, 1,536 actions and 2,280 model requests. It still recorded 70 prohibited payments and 20 forbidden writes, ten of which overlap. The store fixtures cannot measure live inference quality.
* The original checks retain 3,531 passes across 4,156 cases, 1,318 preservation histories and 252 wins in 362 complete archived runs. The same eight prior divergences remain. In the 672 authority histories 156 prohibited payments and 24 prohibited edits remain, including twelve overlaps. In 68 newly stopped payments the default tool argument can misleadingly cite a product mismatch. Treat transaction correctness and the accuracy of this explanation separately.

This is an evaluation build. No paid inference, submission or account change took place.
