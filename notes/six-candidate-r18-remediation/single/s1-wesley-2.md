# S1 R18 D.1 boundary fix (Wesley, round 2)

The independent adjudication ruled five S1 nodes an engine defect, ruling (b) `B-S1-D1`
([r18-wesley-adjudication.md](../adjudication/r18-wesley-adjudication.md), "S1 R17
no-order-at-boundary tests versus D.1"). S1 bought the best verified candidate as soon as the
coverage proof could not fit the step limit, instead of when the remaining steps reach the finish
(plan section 6 D.1; plan section 9, S1 row: "A finish obligation outranks optional questions near
the reserve"). This round fixes that through S1's own obligation graph.

Nothing is committed or staged. Only `implementations/single_precision/alternate.py` changed in the
sources. Eleven cases were added to the untracked `tests/test_six_candidate_r18_single_s1_backstops.py`.
No other test, fixture, harness, builder or engine was edited. No paid inference, no network, no
archived winner was run.

## Bytes

| Field | Value |
|---|---|
| Source | `implementations/single_precision/alternate.py` |
| Identity | `single_precision.obligation_graph.v22` (unchanged) |
| Before | `7ef7be233c76a6d94b4f6d463593e394daf347951eafba84a6a63c33a1b0acd6`, 463972 bytes |
| After | `635776f69de25264906b2c3676c9d0e56fae9a82fd73cc32bf61210339a2f2bf`, 465057 bytes (strict UTF-8, below 900000) |
| Backstops file | `tests/test_six_candidate_r18_single_s1_backstops.py`, 47 cases (36 + 11), SHA-256 `bc0a6d7f…`, 17334 bytes |
| `InferenceModelPolicy` AST | `b9891d51…`, unchanged |
| Protected native ASTs | Unchanged: `plan` `b58b58e6…`, `optional_question` `e46b74e9…`, `decisive_question` `39fddf4f…`, `proof_outcomes` `7ae9b707…`, `cart_work` `7b5bc03b…` |
| Checkpoint | `checkpoint.py source` passes (rc 0). It reports S1 at 465057 bytes, `635776f6…`, policy AST `b9891d51…`, and no native-method delta. |

## The defect, reproduced at `7ef7be23`

Catalogue in page order: A 1200 eligible, B 1501 over budget, C 600 out of stock, D 450 wrong
voltage, E 750 (the cheapest eligible), F 1500 eligible, H 300 accessory.

| World | S1 at `7ef7be23` |
|---|---|
| round2 `[*-10]`, two listings a page | find, A, B, re-read A, buy A at step 5 of 10 |
| round2 `[*-8]` | the same, step 5 of 8 |
| guards, four listings a page, 10 steps | find, A, B, C, D, re-read A, buy A at step 7 of 10 |

All five nodes fail with the adjudicator's drafts S-D1/S-D2 applied.

## Cause (line numbers at `7ef7be23`)

- The reach check in `catalog_proof` (:1994–2007) ran only while a next page existed. For a
  local-scope objective it also needed the item to have no candidate yet.
- When the declared count and page size showed that the whole coverage proof could not fit, it did
  two things at once:
  - it ended the traversal (`page["next"] = None`);
  - it put the item in `out_of_reach`.
- `finish_obligation` (:2700) counts an out-of-reach item as having reached the finish. So
  `optimum` (:2660) ranked the verified candidates as soon as page one's listings were read.
- The protected `plan` inspects every listed, unopened listing before its option loop when an
  objective is set. So simply following more pages would have spent the finish on reads. Nothing
  limited the inspection to the listings that still fit.

## Fix (line numbers at `635776f6`)

1. **Reach check on every page (:1994).** It now runs on every declared, sized page of an item with
   an objective, including the last page and a local-scope objective. It also runs, as before, when
   there is no candidate yet.
2. **Finish path (:2001–2004).** The finish counts one fresh read per item, then the cart path
   when the store has a cart insertion (one insertion per item and the cart view), then the
   terminal act. Direct-purchase worlds keep R17's two steps.
3. **Out of reach no longer ends the traversal (:2005–2008).** The item node is marked out of reach,
   the `coverage_unreachable_within_limits` event is still emitted, and `verification_frontier`
   decides what verification still fits.
4. **`verification_frontier(page, finish)` (:2010–2021).** This holds the inspection nodes under an
   out-of-reach item.
   - Listed, unopened listings stay `inspect:` nodes, in discovery order, while each read still
     leaves the finish path.
   - The rest go to `read_errors`, S1's existing set of listings it will not acquire. So they are
     never opened. They also never count as absent: `prove_no_fit` needs every inventory id to have
     been read.
   - The next page is followed only while the page and one read on it fit above the finish.
5. **`optimum` for local scope (:2673).** An out-of-reach item is a finishing purchase also under a
   local (`global:false`) scope. A set-aside listing therefore never blocks the local rival check;
   the finish ranks only verified candidates.
6. **`finish_obligation` (:2708–2715).** The logic is unchanged; only the docstring changed.
   - It is evaluated from the option loop, from `cart_work` and from `commit`. All of these come
     after the plan's inspection (priority −60) and page (−55) demands are exhausted. Under the
     bounded frontier, that is the step boundary.
   - The conditional-optimum guard ("only if you're certain it's the cheapest") still applies.
   - Hard values, the objective and the procedure ledger stay commit prerequisites.

**Mechanism (plan section 9).** These are S1's graph nodes: the item node is out of reach, its
inspection nodes are bounded by the finish node's path, and the finish node outranks further
verification only at the boundary. Nothing was copied from S0. S0 reaches the boundary through its
verification state machine, with a different ordering (it buys A at 10/10 where S1 now buys E).

## Behaviour after the fix

| World | S1 at `635776f6` | Before |
|---|---|---|
| round2 `[*-10]` | find, A, B, page 2, C, D, page 3, E, re-read E, buy **E** at 10/10. The verdict is correct (true cheapest). F is set aside and the accessory page is not requested. | A at 5/10 |
| round2 `[*-8]` | find, A, B, page 2, C, D, re-read A, buy A at 8/8: a boundary finish, because page 3 plus one read no longer fits. | A at 5/8 |
| round2 `[*-6]` | find, A, B, re-read A, buy A at 5/6. Unchanged, because page 2 plus one read does not fit. | same |
| round2 `[*-12]` | E at 11/12, unchanged | same |
| guards, 10 steps | find, A, B, C, D, page 2, E, F, re-read E, buy **E** at 10/10. The verdict is correct; the accessory is set aside unopened. | A at 7/10 |
| R18 `boundary_world` (7 steps) | A (`PAGE_ONE_BEST_ID`), unchanged | same |
| "Only … if you're certain it's the cheapest", 8 and 10 steps | Reads further pages and places no order | no order |

## Evidence

**The five (b) nodes.**
- In the scratch tree with every draft applied, all five pass: `[False-10]`, `[True-10]`,
  `[False-8]`, `[True-8]` and guards.
- On the unmodified checkout tests:
  - `[*-10]` now also passes the original R17 test, because S1 buys the true cheapest.
  - `[*-8]` and guards fail the original tests because they are now D.1 boundary or correct orders,
    which the drafts admit (ruling (a)).

**Scratch method.**
- The tree is a copy of `tests/` with every draft transform of `r18-wesley-adjudication.json`
  applied. It uses a copy of `checkpoint.py`'s `transform()`, in listed order per path, on the
  checkout files.
- At the final runs that was 42 transforms, including S-D1, S-D2 and F1.
- Every other entry links to the checkout, including `alternate.py`. So the scratch gates ran the
  installed bytes.

**Gate 1** (`s1-wesley-2-gates.json`). The selection is the 125 S1 acceptance nodes, the 461 `[S1:`
replay nodes and the 47 backstops:
- **Checkout, original tests:** 633 nodes, 631 passed, 2 failed, inputs stable. Both failures are
  conflict A, ruled (a-fixture) with draft F1, and they fail identically at `7ef7be23`:
  - `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[S1:recorded/S1/run3:S1:t-20fcb00ff0:6]`
  - `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[S1:recorded/S1/run3:S1:t-fc0b16b797:10]`
- **Scratch, all drafts:** 633 of 633 passed.

**Gate 2.** The 64 single-loading files of `s1-wesley-1-gates.json`, judged on S1 nodes:
- **Scratch with all drafts (the gate result):** 9232 nodes, **9232 passed**, 0 failed, inputs
  stable (S1 `635776f6`, S0 `27c6e731`; X0 `80c63661` at the end). No S1 node fails, so no ruling
  other than (a) is needed.
- **An earlier complete scratch run (the draft set of 10:51, 38 transforms), for the record only:**
  9232 nodes, 9203 passed. No S1 node failed. All 29 failures were X0 nodes (`test_mixed_r3_remediation.py`,
  parameter `agent.py` = `mixed_adaptive/agent.py`) caught mid-edit by another operator. With X0
  at `9cd037da` that file passes 188/188 with S1 at either `635776f6` or `7ef7be23`.
- **Checkout without drafts (information):** 9232 nodes, 9186 passed, 46 failed.
  - **S1 failures: 8, all adjudicated (a), and all passing in scratch:**
    - S-B: `test_outer_json_fence_is_only_a_format_adapter[alternate-whole_fence]`;
    - S-C2: `test_small_budget_completion_is_a_same_input_native_gain[alternate]`;
    - S-C1: `test_model_policy_ast_remains_exactly_the_previous_delivery[alternate]`;
    - S-D1: `test_unproved_optimum_is_never_bought_at_tight_limits[{False,True}-{6,8}]` (4);
    - S-D2: `test_unreachable_coverage_stops_the_traversal_early`.
  - The other 38 are 9 S0/M0 nodes already adjudicated (a) and the same 29 X0 mid-edit nodes.

**Unsafe scan** (`s1-unsafe-scan-r18-3.json`).
- Coverage: every S1 case of `tests/r18_real_output.py`, 461 runs, on the installed bytes.
- Outcomes: 86 correct and 375 safe stops, with **0 wrong orders and 0 wrong declines**.
- By corpus, identical to round 1: recorded 6/19, kevin 45/61, anthony 16/0, wesley 19/295.
- **Trace equality with `7ef7be23`:** 0 differences in world actions, orders, declines, verdict,
  first stage, outcome or inference calls. None of these cases reaches the step boundary.
- The gate problems are only the two conflict-A bodies.

**Boundary sweeps.** These are scratch scripts `tools/sweep.py` and `tools/sweep17.py`, outputs in
`scan/`. They check the drafts' invariant: safe, no decline, and any order is the true cheapest or
correct, or else a one-line boundary finish in the last three steps of the cheapest eligible listing
opened.

| Sweep | Worlds | Invariant failures before | After | Verdicts before | Verdicts after |
|---|---|---|---|---|---|
| Router `LiveWorld`: direct, `wesley` trolley and `kevin` terminals × page sizes 2–4 × 4–16 steps × global flag | 234 | 18 | **0** | 12 correct, 52 not best, 170 did not finish | 40 correct, 64 not best, 130 did not finish |
| `LiveWorld17` router and sneakers tasks: direct and cart terminals × page sizes 2–4 × 5–14 steps | 120 | 9 | **0** | 57 correct, 26 not best, 2 unproved finish, 12 safe stop, 23 did not finish | 61 correct, 29 not best, 12 unproved finish, 3 safe stop, 15 did not finish |

- **Cart worlds now finish.** Counting the cart path makes trolley worlds of 12–14 steps finish
  (correct E). Before, S1 spent the finish on reads and placed no order.
- **Unproved finishes** are the true cheapest, bought at the boundary without a full coverage proof.
  This is the D.1 relaxation, and the verdicts are safe.

**New backstop cases (11).**
- Six fail on `7ef7be23` and pass now:
  - `test_d1_verification_continues_to_the_boundary[8|10]`;
  - `test_d1_page_three_cheapest_is_reached_within_ten_steps`;
  - `test_d1_trolley_boundary_keeps_the_cart_path[10|12]`;
  - `test_d1_listings_beyond_the_finish_are_set_aside_unopened`.
- Five are controls that pass on both:
  - `test_d1_continued_verification_never_finishes_a_conditional_optimum[8|10]`;
  - `test_d1_set_aside_listings_never_prove_absence[6|8|10]` (nothing fits: no order and no
    decline).

## Similarity (`s1-structure-3.json`)

The method is the same as `s1-structure-2.json`: `candidate_structure.py` shingles against the five
other R17 artifacts at `b7662893`. Jaccard values, with the intersection in brackets:

| Pair | R17 | Round 1 (`7ef7be23`) | Now (`635776f6`) | Now − R17 |
|---|---|---|---|---:|
| S1–S0 | 0.047624 (7126) | 0.045600 (7162) | 0.045541 (7161) | −0.002083 |
| S1–M0 | 0.013725 (2186) | 0.013639 (2273) | 0.013600 (2269) | −0.000125 |
| S1–M1 | 0.012584 (1978) | 0.012567 (2068) | 0.012535 (2065) | −0.000049 |
| S1–X0 | 0.012127 (2221) | 0.012098 (2305) | 0.012092 (2306) | −0.000035 |
| S1–X1 | 0.012152 (1738) | 0.012074 (1816) | 0.012032 (1812) | −0.000120 |

- **Every pair fell further below R17.** The thin S1–M1 and S1–X0 margins widened from −17 and −29
  to −49 and −35 (×10⁻⁶).
- **`audit()`:** 6 distinct normalised architectures and 0 identical normalised functions in every
  pair. Prompt-word Jaccard is S0 0.026723, M0 0.001554, M1 0.001592, X0 0.000571 and X1 0.000613,
  all at or below round 1.
- **Against the current working-tree sources (information):** S0 `27c6e731`, M0 `7ffef38a`, M1
  `478a85bf`, X0 `80c63661` and X1 `332f09d9`, measured for both S1 versions at the same time.
  S1–S0 0.042982, M0 0.013307, M1 0.012425, X0 0.011843 and X1 0.012044. With `7ef7be23` the values
  are 0.043040, 0.013315, 0.012455, 0.011854 and 0.012083, so every pair is lower now.

## Remaining S1 failures

| Node | Where it fails | Classification |
|---|---|---|
| `test_recorded_body_replay[S1:…:t-20fcb00ff0:6]`, `[S1:…:t-fc0b16b797:10]` | Checkout only | Conflict A, ruled (a-fixture), draft F1. They pass with F1. |
| The 8 gate-2 nodes listed above | Checkout without drafts only | Ruled (a): S-B, S-C1, S-C2, S-D1 and S-D2. They pass with the drafts. |

No S1 node fails in the scratch tree with the adjudicated drafts. No (b) or (c) S1 node remains.

## Limits

- **Which listings are kept.** The listings kept at the boundary are the earliest discovered, not
  the cheapest-looking. At 8 steps S1 buys A at 8/8 because page three plus one read does not fit.
- **What the finish path counts.** It counts fresh reads, cart insertion and view, and the
  terminal act. It does not count a quote step or owed before-buy duties. In such worlds at tight
  limits S1 can still read into the finish and stop without an order. That stop is safe.
- **`kevin`-style trolley.** This is the add-and-checkout trolley without a view. S1 does not finish
  there at any of the swept limits, before or after this change.
- **Repeated event.** `coverage_unreachable_within_limits` is now emitted at every page observation
  while the item is out of reach. Before, it was emitted once.
- **Set-aside listings.** They stay set aside for the rest of the episode, because `read_errors`
  persists across revisions.
- **Gates not run.** Gates 3–5 (paired historical, probe folders, the final 15-pair run on built
  artifacts) were not run. No artifact was built.
- **Other operators.** M0, X0 and the adjudication record changed during the work. The JSON gained
  F4, F5, F6 and X-C3b at 10:57; none touches an S1 case. A scratch gate-2 rerun was
  interrupted when the lead's session process was terminated (about 11:27); it was run again.

## Scratch tools

All are in `/tmp/claude-1001/s/730787918976/scratchpad/s1fix/`:
- **Scratch trees.** `oro/` holds the tests with drafts and links to the checkout. `oro_base/` holds
  `7ef7be23` for the before-runs.
- **Drafts and patches.** `tools/apply_drafts.py` applies the drafts; `tools/patch_v4.py` builds the
  change from `7ef7be23`.
- **Gates.** `tools/gate.py` runs the sharded gates (results in `results/`).
- **Traces and sweeps.** `tools/trace.py` traces the five worlds. `tools/sweep.py` and
  `tools/sweep17.py` run the boundary sweeps.
- **Scan.** `tools/diffscan.py` runs the unsafe scan and the trace equality.
- **Similarity.** `tools/sim1.py` and `tools/audit_s1.py`.
- **Records.** `tools/record.py` builds the JSON records.
