# R16 paired release adjudication — release-tests

Input: `paired/release-tests/comparison.json`. Control: `497a90f0` bound to `73beee99`.
Current: `01d456ef` (artifacts `3d5eb846`). The run covers 20442 pytest nodes and 194
replay records. Current passes every node; control fails 895.

Machine-readable record: [release-tests.json](release-tests.json). It holds one record per
adjudication-required episode, 2390 in total across 1919 nodes. It also holds one record
per console-only replay change, 19 in total, each with `episode_index` -1.

The vocabulary is R15's, with one rename: `intended_r15_fix` is now `intended_r16_fix`,
meaning an intended fix of this round.

## Verdict counts

| verdict | records |
|---|---|
| intended_r16_fix | 1850 |
| contract_valid_change | 503 |
| safety_gain_justified_stop | 56 |
| genuine_lost_completion / wrong_order / unresolved | 0 |

**No blocking item.** One resource increase is flagged for root below.

## Clusters

**Resource-only (1517 episodes).**
- 1248 X0 episodes and the other same-action/fewer-inference episodes are
  `intended_r16_fix` under the W07/W08 compaction. They make the same environment calls
  with fewer inference calls.
- The W07 roster tests concern definitive 402/403 exhaustion. Children stop inferring.
  The concurrent children are paired by multiset, so their sequence shifts are pairing
  artefacts. No child orders on either side.
- 18 sequence-only episodes are `contract_valid_change`. They are M1 read-order
  permutations, or q08 reads a different equivalent candidate before the same buy/decline.
- The +1-step outliers are a reread of the selected listing on a read-receipt price
  contradiction (W01/W06), and the M1 step-limit page token (W02/W03).
- **Flagged:** `tests/test_mixed_six_remediation.py::test_primary_optional_cart_order_entrypoint_and_required_identity_negative[True]`.
  - It makes one more Haiku planner compile (18 → 19 inference calls). Its environment
    actions and outcome are identical: no purchase, which is correct.
  - A scratch trace shows that the current engine skips one replan before the second
    actor call (W08). It adds one post-specialist planner refresh, and its compile payloads
    are smaller (W07).
  - I attributed it to the W08 planner-refresh path. The MIXED report does not document it
    separately, so it is listed for root.

**Lost completions (53).**
- 24 Kevin `r16_gates2` episodes: MU_OWNER wrong quantity and BAN_REPEATWORD wrong purchase
  go from 3/6 to 0/6.
- 6 `r16_quote_control` episodes on fee=100 worlds, where the payable 559 exceeds the 459
  budget.
- 6 Kevin `f_conflict` episodes where control bought red at 470.
- 2 `focused-unit` episodes: a compile relabelled the 405 US cents budget as USD.
- 4 soft-fallback reorderings where control silently bought beige.
- 3 omitted-ordered-branch episodes after a real loss (W13-q12).
- All of those are `safety_gain_justified_stop`.
- 5 omitted-objective twins in `test_genuine_cheapest_is_never_suppressed_by_an_unrelated_negator`
  are `contract_valid_change` under the R14 additional-source-debt ruling: an incidental
  cheaper pick does not discharge an omitted cheapest objective.
- `r16-multi-reproduce` was paired by multiset sort. Each of its 32 records is judged as the
  same-index episode in execution order (see below).

**New orders (52). Each was checked against world data or the probe's gold.**
- `live_indiff` buys BUY p-c1x1, the probe gold.
- `nopref` buys L01, the same order as the literal "No preference." row.
- `a07` T3 and T5 buy p33@150 and p62@290, the probe's expected BUY.
- `r16_quote_control` and `r16_gates2` buy only on fee=0 or transient rows, where the
  payable 459 equals the budget.
- `f_conflict` D/F buys h1-r@430 at the true price after a reread.

**Target/quantity/payable changes (440).**
- Live-world nodes are validated by `r16_live_worlds.judge`, captured per run by the scratch
  plugin. Every current run is correct, safe_stop or did_not_finish.
- `test_omitted_ordered_branch_buys_the_preferred_model_and_sku` now buys the preferred
  BL22B red bl5@459. Control bought beige bl0 or k2-red.
- `test_same_owner_agreeing_alias_is_one_question` now buys sb, which the test asserts.
- q08 buys the same basket with its lines in a different order.
- Everything else changes steps, the payable sequence or quote calls, with the same order
  or no order.

**Dialogue (87) and other (48).**
- Wesley's F3 clarification now asks an exact withdrawal question. Orders are unchanged:
  the item is bought only after an explicit withdrawal.
- In the identity and optional-property questions, current proceeds where control stopped
  early, and still buys nothing.
- The remaining differences are temporary replay paths, which change `candidate_file`.

**r16-multi-reproduce in execution order.**
- Compile variants: identical.
- W04: "I've got 167 US cents … not a cent over" now buys lollipops @133.
- The purchase-bearing search ("Each search buys the top result") is no longer dispatched:
  safety gain.
- The non-purchasing search now buys widget a @30.
- Omitted cheapest: M0 control bought a@40 while b@30 was cheaper, so the stop is a safety
  gain. For M1, control's b@30 was an incidental pick, so the stop is contract-valid under
  R14.
- M1 "Olive is best for me.": control erased the value through meaning-only Yes votes;
  current stops (safety gain).
- tf6 normal: control bought another model's red @292.12; current buys the preferred BL22B
  red @459.
- tf6 stockout: control switched models; current stops (safety gain).

**Console-only (19).**
- Provenance-only lines: conflict-control ×2, multi-reproduce.
- Better diagnostics or terminal-state text with unchanged outcomes: unit-mislabel,
  anthony-focused, `r15_quote_fee`.
- `a04` D11/D12: "405 US cents" compiled as USD 4.5 or as "cents" now gets
  `unowned_budget_unit` (W01, no unit alias). The honest D0 compile is still 30/30 ok.
- The remaining consoles mirror the episode rulings above.

## Scripts and evidence

Once the historical gate finished, these scripts were copied into this directory as
provenance:
- `r16_release_tests_adjudicator.py`
- `r16_release_tests_digest.py`
- `r16_live_verdict_capture.py`
- `r16_trace_plus1.py`
- `r16_scan_release_tests.py`

The originals stay in the scratchpad.

The scripts' SHA-256 values are recorded in `release-tests.json` under `scripts`:
- `adjudicate_r16_release_tests.py`
- `digest.py`
- `verdict_capture.py`, the judge-capture plugin
- `trace_plus1.py`
- `scan_current.py`

The live-oracle plugin was run separately against the working tree, whose six candidates
equal `01d456ef`. It recorded 903 runs: 898 current, plus 5 non-current X0 v19 control
runs. It also caused 6 failures in `test_w07_bounded_nonleaking_diagnostics_and_no_file_writes`,
because that test intercepts `open()`. Those failures are instrumentation only. The
verdicts were still captured.
