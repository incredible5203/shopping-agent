# X1 direct-buy finishing ownership correction

This supplements the sealed MIXED R11 records; it does not rewrite them. The
first built source was
`eb227a608b6251037f25a55b84ec5d71dac7816bfc0936a623479535596dc418`.
The coordinator preserved that build, frozen-matrix output and interrupted
artifact-suite attempt separately. No partial artifact-suite count is accepted.

## Confirmed cause

The unchanged frozen development matrix loses exactly `C5-resources-0` for X1:
reviewed R10 completes, while the first R11 build stops at step 8 after eliciting
both hidden fields and obtaining real approval. A read-only native replay shows:

```json
{"step":8,"remaining":2,"reserve":{"steps":2,"messages":0},"requires_cart":false,"actual_cart":null,"action":{"tool":"ReadItem","args":{"id":"p1"},"optional":false},"error":"unbound exploration consumes actual finishing reserve"}
```

The fresh approved scope is p1, quantity 1, total 25 credits. The existing final
postapproval read plus purchase exactly fit the two reserved steps. The new
reserve guard searched only `actual_cart`, so this valid direct-buy scope was
empty and its required read was misclassified as exploration. This was an
introduced ownership regression, not a justified extra safety cost or an extra
read requirement.

## Minimal native correction

At `implementations/mixed_adaptive/alternate.py:1211`, when no physical cart has
been observed and the current request does not require one, the guard may use
the actual approved source action's lines. Its question must be genuine
approval/combined membership approval, and its basket stamp must still match
the current revision, exact item/SKU/quantity, listing facts, payable and cart
epoch. An existing or required physical cart retains its original path.

Only six implementation lines are added. The change does not weaken stock,
payable, postapproval freshness, unknown-effect or final purchase gates. Model
policy, optional `choose_action`/`progress`, fixed niches and the frozen matrix
adapter/scorer remain unchanged. No general `optional:false` exemption is added.

The corrected X1 remains v13 with SHA-256
`8d3327e83a113ffdece4670a08e22303b6317f605b3e0fc9404f4a9ba2a9af9f`,
249599 bytes. X0 is unchanged at
`b511c873d51dd9883d22e1d9cc1c02a217b32250076076b2b29388c05705d694`.
The new test file's SHA-256 is
`5cf17c9a357824505277b48972a3464f8ba3b407249054b14ea3f48b277e10b9`.

## Verification

`tests/test_mixed_r11_remediation_finishing.py` uses the actual entrypoint and
the unchanged matrix's exact C5 input. It now completes in 10 steps, 3 questions
and 5 item reads, ending with the original selected postapproval read and order.
It also tests native-guard snapshots with absent approval, wrong product/SKU,
changed approved quantity, stale cart epoch and optional exploration. Those
negative controls are guard tests, not six additional whole-episode worlds.
The initial focused run passed all 7 new cases.

The final source-focused gate passed **408 tests in 47.27 seconds**, exit 0
with identical before/after hashes. It repeats the previous 401 affected cases
plus these 7 controls. Both model-policy ASTs and the native optional selection
methods remain exact reviewed-checkpoint matches. Exact command, source/test hashes, environment and AST
comparisons are in [source-gate-before.json](source-gate-before.json) and
[source-gate-after.json](source-gate-after.json), with separate raw
[stdout](source-gate.stdout) and [stderr](source-gate.stderr). The coordinator
owns the subsequent committed builds, whole frozen-matrix comparison and
complete rebuilt-artifact suite.

This matrix conditions MIXED model actions. The restored local completion is
controller/protocol evidence, not a native strategy leaderboard, official score
gain, live-model result or paid-cost saving. The earlier 14 appraisal completion
losses and their source-authority qualification remain unchanged.
