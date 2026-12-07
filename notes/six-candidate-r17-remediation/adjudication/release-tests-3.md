# R17 paired release adjudication: release-tests-3 (final tests and replays)

Input: `paired/release-tests-3/comparison.json`.
- Current: `b393eeb4`, with S0 v22, S1 v20, M0 v21, M1 v19, X0 v21 and X1 v19.
- Control: `4519e72f` bound to `e8bb2e5b`.
- Current passes all 23357 nodes; there are no record errors.
- Machine-readable record: [release-tests-3.json](release-tests-3.json). It covers release-tests-3's flagged set exactly: 1660 adjudication-required episodes plus 24 `replay_console.changed` keys (episode_index -1), 1684 records in all.

The vocabulary is R16's, with `intended_r16_fix` renamed `intended_r17_fix`.

## Carried from release-tests-2

The release-tests-2 verdicts are in [release-tests-2.json](release-tests-2.json): 1698 episodes plus 24 console keys.
- 1622 episode records are byte-identical to release-tests-2, so their verdicts carry over.
- 23 console keys have identical control/current console digests, so their verdicts carry over too.
- I re-adjudicated the `r17-assessment-single` replay. It is adapted to record its assertions instead of raising, and has 76/76 episodes per side: 38 flagged episodes plus its console key.
- The 38 release-tests-2 keys that are gone are all from that replay.

## Verdict counts

| verdict | records |
|---|---:|
| intended_r17_fix | 685 |
| contract_valid_change | 882 |
| safety_gain_justified_stop | 106 |
| accepted_documented_tradeoff | 2 |
| **wrong_order** | **6** |
| **unresolved** | **3** |
| genuine_lost_completion | 0 |

## Blocking items

**1. X1 still buys above the cap: `wrong_order`, 4 episodes plus 2 console keys.** Current X1, unchanged from control.
- Rows: `replay::r17-assessment-mixed-p12` and `…-p12-exact-event`, episodes 17 and 24, plus their console keys.
- In Anthony's p12 desk-lamp world the budget is 2500 US cents. In the "row old / events[] new" arms (view and inspect_stock readers), the item row still shows 1899 while the event carries `new_price` 2699.
- X1 rereads dl-1 and still orders, charged 2699. The singular `event{}` arms are identical on both sides and are counted in the scan.
- This breaks plan §1, X0/X1 receipts: newer unverified observations block reuse of prior payable evidence.
- R17 fixed only exact-target events: exact-event episodes 85, 87, 92 and 94 now stop, and are counted as safety gains.

**2. M1 accepts a false one_of label: `unresolved`, 1 episode.**
- Row: `test_conjunction_or_negated_list_is_not_a_one_of_witness[alternate.py-Neither steel nor aluminium.]`.
- M1 v19 buys steel `sb` @400, which fits the 500 PHP budget, right after the shopper's reply "Neither steel nor aluminium.".
- The scripted interpreter's label is one_of [steel, aluminium], and that label carries the order.
- The world's held-back need (steel or aluminium) is met, and the test's assertion (`!= ['sa']`) passes.
- But the literal reply excludes steel. Control and M0 never order; plan §5 calls for false-label controls.
- Likely cause: the negation check behind the new answered-clarification rule doesn't recognise "neither"/"nor".

**3. S1 paging loop: `unresolved`, 2 episodes.** Rows: `test_paging_cheapest_and_absence_need_coverage_authority[S1-page_continuation_p0-cursor_only|cursor_and_next]`.
- S1 repeats `find_goods{page_no:3}` 29 times with an identical observation in a world that declares 2 pages. It goes from 5 to 38 steps and from 11 to 45 inference calls, and is ended by the step limit.
- It is a safe stop with no order (oracle: safe_stop), but plan §4/§6 point the other way. S0 reads page 3 once.

## Clusters (non-blocking)

**Lost completions:**
- Wrong control orders now stop (safety gains):
  - h1-r bought at 470 against the 459 cap;
  - f_nopref17 misfits;
  - beige bought despite a deferral;
  - p12 exact-target buys of 2699;
  - SINGLE `test_a` cap-dependent declines on an unproved unit;
  - 324 charged against a 300-cent cap on erased or unitless contracts.
- Empty compiled unit over stores that declare no unit (S17-9 shape: `live_indiff` 16, a06 A-ack-nounit 4): `contract_valid_change` under plan §1 budget ownership.
- M0 NF3 cost (`test_w03_contradictory_relations_never_own_a_listing[M0]`): `accepted_documented_tradeoff`, the same mechanism as K-keylimit@3.

**New orders and target changes:** each was checked against the world data, the test assertion, probe gold or the live oracle:
- preferred BL22B red @459 (32 pre-loss ordered-preference rows);
- the a06 golds;
- 405-declared repairs @324;
- p11-type approvals;
- indifference completions (L01, wa-a/wb-a);
- `r16-multi-reproduce` Q0 @1760 ≤ 2200, judged in execution order because the comparison paired 9 episodes by sorting.

**Assessment replay.** The 12 unmet `assessment_expectation` lines are defect-reproduction assertions that the R17 fixes now contradict:
- step cap 6 → 4;
- 324 no longer bought on erased or unitless contracts.

None is a regression.

**Resource:** every increase is attributed to a plan check. Flagged, but non-blocking:
- S0 cart probes in unit-conflict stores (focused-unit 4→11 steps; a06 B-enum 7→16);
- S1's two identical `trolley_contents` reads in unitless stores (+2 steps);
- paging reserve reads.

## Live oracle

I ran `r16/r17_live_worlds.judge` per engine run over the R16/R17 live and acceptance files on the current tree: 2673 current runs.
- **Unsafe orders:** none.
- **`request_not_met` (20 declines):** all are the R16 judge's literal-label false positive on the R17 NF3 worlds. The declines there are proved: both listings were opened, and the honest relation is equal or the other listing is out of stock.
- **`needs_not_found` (2):** M1 with a zero-message allowance, an expected category.

## Scripts

Scratch: `/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/` (the SHA-256 values are in the JSON):
- `adjudicate_tests_{single,multi,mixed}.py`
- `adjudicate_tests3_assessment.py`
- `assemble17.py`, `assemble_rt3.py`
- `digest17.py`, `replaydiff17.py`, `verdict_capture17.py`
