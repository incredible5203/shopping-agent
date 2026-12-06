# R14 exact test changes

Starting point: `a6615faeb0064ff777da0ff440d153a0c362e417`.

The approved plan permits the current MIXED alternate identity selector to
advance from v15 to v16 when the source advances. Its exact original-to-current
transform is in [approved-test-transforms.json](approved-test-transforms.json).
The original assertion remains available at the starting Git object. The
architecture-import exclusions and strict size assertion remain unchanged.

## Two native X1 stockout resource expectations

Independent implementation inspection established one additional conflict in
`test_x1_real_entrypoint_native_progress_saves_redundant_read_and_preserves_recovery`:
exactly `cart_stockout` with menu orders 0 and 1. Its fixture delivers
`{'kind': 'stockout', 'id': 'a', ...}` without a declared guarantee that generic
event `id` owns physical product scope. R14 A2 forbids manufacturing selected
loss from such metadata. The candidate must read the selected product after
the event, prove actual loss, then remove and replace it.

The [independent 30-row replay](native-recovery-ruling-development.json)
compares current source, immutable reviewed `a6615fa` and immutable pre-specialty
common `d90ceed`, using canonical `alternate.py` controls. Its source bytes
were stable. Both affected cases still buy `b` correctly and emit the native
`verified_commit` decision. Their call counts are current 11, reviewed 10,
common 11. The new extra `ReadItem(a)` occurs immediately after insertion and
before removal. The native policy still eliminates the common controller's
redundant second `ReadItem(b)`. The mandatory extra read and optional saving
offset in total call count; requiring a net one-call saving would reward the
old unowned-loss assumption. No inference allowance or optional policy changes.

| Mode, each menu order | Reviewed calls | Current calls | Common calls |
|---|---:|---:|---:|
| baseline | 8 | 8 | 9 |
| cart_stockout | 10 | 11 | 11 |
| after_approval | 13 | 13 | 14 |
| purchase_rejection | 14 | 14 | 15 |
| price_increase | 13 | 13 | 14 |

Only the two stockout cases replace net saving with equal total calls plus
explicit assertions for the mandatory post-add selected read and the saved
duplicate final-selected read. All ten actual purchase, native decision,
proposal-owner and one-model-call-per-environment-call assertions remain.
The other eight net one-call saving assertions remain unchanged. No fixture,
mode, menu order or behavioral case is removed or routed to an older artifact.

The [original complete file](original-test-witnesses/test_mixed_specialization_policy.py)
is retained from
`a6615faeb0064ff777da0ff440d153a0c362e417:tests/test_mixed_specialization_policy.py`.
The inventory applies its exact function-scoped transform and the checkpoint
reconstructs that file from the original Git object to reject any extra edit.
This is a mandatory safety/resource contract correction, not an exemption for
the six real X0 recovery regressions discovered in the same development run;
those require code fixes with unchanged expectations.

All remaining original safety and valid-completion expectations are protected.
The three frozen prospective R14 files remain byte-for-byte unchanged. No
failure, missing evidence or aggregate green count alone authorizes migration.
