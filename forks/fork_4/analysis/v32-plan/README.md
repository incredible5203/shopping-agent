# Evidence for the fork_4 v32 plan

[Decision and rollback rules](../../update-plan-agent-v32-2026-12-19.md) · [Frozen v31](../../agent_v31.json) · [Edit definitions](trials.json) · [Replay](replay.md) · [Verified results](out/verified.json)

The pinned control is `e5970dc8dc8f0b26adca8960b50f971902fc1752`. Working, distributed and frozen bytes have SHA-256 `11b77db9175d2662b6b2b4f0fd3797d1759094cd284ad70fea11de6a36d672d5`. The selected disposable trial is `MVT`, SHA-256 `9ab10b63e28fc97d7d768b8eb300f5f78a1403dbfa7beb972d9410378910ea99`. No v32 installation, qualification, paid run or submission. Release remains on hold.

## Reading the comparison

Each family reuses the same store and grading within a comparison. The first combined trial `NEVT` and revised `MVT` both cover 103 families and 12,775 observations per trial. Several histories, tests and counterexamples recur. These counts measure test coverage. They cannot establish a live score.

| Prefix | Families | Observations | Origin |
| --- | ---: | ---: | --- |
| `test-` | 21 | 3,661 | Transport, fields, grants, ending and settlement |
| `independent-` | 8 | 694 | Earlier independent counterexamples |
| `matrix-` | 50 | 4,812 | Inherited comparison drivers |
| `fresh-` | 6 | 740 | Earlier store variations |
| `new-` | 6 | 966 | v31 planning controls |
| `physical-` | 5 | 590 | [Independent v31 build stores](../v31-build/README.md) |
| `extra-` | 7 | 1,312 | New catalog, hold, fiber, combined and ownership cases |

1. Begin in [verified.json](out/verified.json). `records` gives control and selected digests. `changed` lists the eight affected families with all task keys, before and after counts. `extra_calls` identifies the 64 increases. `residual` lists the 155 inherited flags in 14 unchanged historical families. `evidence` pins each of the 202 input reports. The first two blocks of [replay.md](replay.md) reproduce this audit from the planning checkout.
2. A screening file such as [extra-visible](out/extra-visible.json) contains `base.rows`. Apply the named arm's `changes` by task key to reconstruct that trial. `before` lists the original values for those keys. `digest` covers the complete result. `narrow-` files isolate M. `chosen-` is the **rejected** first combination, retained for comparison. `final-` is the revised comparison. For example, inspect the [first](out/chosen-extra-visible.json), [narrow](out/narrow-extra-visible.json) and [final](out/final-extra-visible.json) results against the same aligned observations. A stable supported count concealed 12 lost store-correct orders in the first combination.
3. [families.json](out/families.json) groups both passes over the 50 historical families by `chosen-matrix-` and `final-matrix-`, plus 34 `legacy-` records. Unchanged rows are recoverable from the pinned drivers and digests. The [v31 planning archive](../v31-plan/out/families.json) and [physical verification](../v31-build/out/verified.json) supply the reference results. The [separate payment controls](out/final-diagnosis-payment15.json) cover 578 closure and 226 reserve inputs.
4. A changed order transmission, an actual completed store, a supported order and a hidden store verdict are distinct. Inspect `wire`, arguments, shopper wording, remaining contacts, calls and completion. A changed field guard can leave the action unchanged. Tests without an independent verdict measure preservation only. [Payment diagnostics](out/diagnose-contracts.json) retain assertion counts. The ordinary driver still rejects the invalid alternatives.
5. The [call and state index](out/final-audit-index.json) covers the selected methods and fields. Cross-check dynamic dispatch and dictionary updates in the [v31 source](../../agent_v31.py). Inspect [prefix coverage](out/final-audit-coverage.json), [replay boundaries](out/final-check-history.json), [recovery](out/final-audit-recovery.json), [ownership](out/final-audit-owners.json), [question wording](out/final-audit-approval.json) and [contact capacity](out/final-audit-slots.json) separately. Stop reusing model output at divergence. A hypothetical continuation cannot establish what the model would have done.

## Trial labels in this study

| Edits | Purpose |
| --- | --- |
| N, E, X, R | Missing field veto, explicit retention, broader invalid values and blanket missing-row veto. The first combination loses correct purchases. |
| M | Retain an explicit requirement after an unusable reply, with the nonblank comparison for explicit values only. Keep both edits together. |
| V, W, A, Z | Anchored secondary hold, general keyword control, first-question snapshot and removal of the end-duty exception. Select V only. |
| F, H, C, T | Broader material names, added Elastane and two choices of exclusions. Select T with the six ambiguous observed terms excluded. |
| K, P, Q | Carry the settlement veto, hold after capture, or respect an exit prohibition through a global stop. Each fails a preservation check. |
| O, Y, B, D | Local category assignment, tighter assignment and price check, broad question suffix and bounded numeric question repair. All introduce wrong orders on independent stores. |

Each label refers to an exact ordered replacement in [trials.json](trials.json). MVT adds 383 bytes and changes only `Runtime.act`, `CartGate.message_evidence` and `CartLines.basket_ok`. Rebuild and rerun the gates on both physical files before considering a future freeze. Every input inspected here is development evidence. Reserve different tests for the actual implementation.
