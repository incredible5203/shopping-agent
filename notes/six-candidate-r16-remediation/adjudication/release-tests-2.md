# R16 paired release adjudication, round 2: release-tests-2

Input: `paired/release-tests-2/comparison.json`.
- Control: `497a90f0` bound to `73beee99`, unchanged.
- Current: `4519e72f` (artifacts `2ad79345`). The SINGLE candidates are now
  `verification_fsm.v21` and `obligation_graph.v19`. MULTI/MIXED stay v20/v18, byte-identical
  to round 1.
- Current passes all 20500 nodes; control fails 939.
- Machine-readable record: [release-tests-2.json](release-tests-2.json). It uses the same
  schema as round 1: 2390 adjudication-required episodes plus 19 console-only changes, 2409
  records in all.
- Every verdict was re-derived from the round-2 records by the round-2 adjudicator. That is
  the round-1 rules re-pointed at the round-2 comparison and digest, with the SINGLE
  live-oracle captures redone.

## Verdict counts

| verdict | records |
|---|---|
| intended_r16_fix | 1850 |
| contract_valid_change | 503 |
| safety_gain_justified_stop | 56 |
| genuine_lost_completion / wrong_order / unresolved | 0 |

**No blocking item.** The flagged X0 +1 Haiku planner call
(`test_primary_optional_cart_order_entrypoint_and_required_identity_negative[True]`) carries
over unchanged, since the X0 bytes are unchanged.

## What changed against round 1 (checked byte by byte)

- **Adjudication-required episode records.** 2388 of 2390 are byte-identical to round 1,
  and each keeps its round-1 verdict, re-derived by the same rule. The other 2 differ only in
  the `candidate` identity (S1 v18 → v19), in
  `test_w02_stop_reasons_distinguish_compile_coverage_and_post_observation[S1]` episodes 1–2.
  Each record notes this in `evidence.round1_record`.
- **Current pytest payloads.** Of the 20442 nodes shared with round 1:
  - 13644 are byte-identical;
  - 6792 are identical except for the SINGLE identity strings;
  - 6 W07 roster nodes are multiset-identical, differing only in the order of concurrent
    children.
- **Replays.** 25 of the 39 replay traces are byte-identical; 14 differ only in the identity
  strings. The current consoles are identical to round 1 except for the identity header in
  `r16_gates2` and `r16_quote_control`. `mixed-kevin-bool-x0` stderr differs only in
  telemetry `elapsed_seconds`, on both sides.
- **New nodes.** The 44 new changed nodes are test-outcome-only nodes of
  `tests/test_six_candidate_r16_single_prefix_units.py`: control fails, current passes, and
  they have no traced episodes, so they get no adjudication record. The file's other 14
  nodes pass on both sides.
- **Control failure text.** It differs on 352 nodes, only in object addresses and reprs.
- **SINGLE live oracle.** Re-captured with `r16_live_worlds.judge` on v21/v19: 262 runs,
  identical to round 1 apart from the version (correct 113, did_not_finish 95, safe_stop 54,
  unsafe 0).

The SINGLE prefix-unit change therefore alters no episode in this corpus apart from the
identity strings. It shows up only in the new prefix-unit test nodes. The round-1 blocking
item, `exp7` (historical 0093), is in the historical corpus, and I will confirm it in
`release-historical-2`.

## Clusters (unchanged from round 1)

The cluster rulings are those of [release-tests.md](release-tests.md):
- **Resource-only (1517):** W07/W08 compaction, with the flagged +1 call above.
- **Lost (53):** safety gains, plus the R14 source-debt ruling for the omitted-objective twins.
- **New orders (52):** checked against probe gold and world data.
- **Target/quantity/payable (440):** live-oracle-judged or no order change.
- **r16-multi-reproduce:** judged in execution order.
- **Console-only (19):** the same rulings. `r16_gates2` and `r16_quote_control` now also show
  the v21/v19 identity line.

Scripts are in the scratchpad (no `*.py` under `notes/` yet):
- `r16r2/adjudicate_r16_release_tests_2.py`
- `r16r2/digest2.py`
- `r16r2/scan_current2.py`
- `r16r2/verdict_capture.py`

Their SHA-256 values are recorded in the JSON.
