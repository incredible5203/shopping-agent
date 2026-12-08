# R18 remediation record (implementer: Wesley)

This is the implementation and evidence record that plan section 8 of the
[confirmed R18 update](six-candidate-r18-update-plan.md) requires. On
December 8, 2026 the user moved the implementation and build role from Anthony
to Wesley ([decision](submission-review-workflow.md#december-8-2026-wesley-builds-from-r18),
`f04c0ab3`). Wesley's implementer work is recorded here, separately from his
reviewer sessions. Anthony's Phase 2 work is described in his
[hand-off](six-candidate-r18-remediation/HANDOFF.md) and the per-engine notes it
links; those records are not rewritten.

Nothing in R18 is accepted, built or sealed yet. The R17 delivery `b7662893`
(sources `55cb2d77`) stays the control.

## 1. Hand-off received

Received on December 8, 2026 at 07:12 UTC, at HEAD `47cb814f`.

**Concurrent work.** No process of the previous builder runs in this checkout:
no Python or pytest process of user `anthony` remains, and no `anthony` process
has its working directory in the tree. One stale shell wait loop (
polling a task file outside the checkout; 05:31 UTC) does not touch the repository.

**Working tree verified.**
- All 15 files listed in `handoff/working-tree-state.json` match their recorded
  byte counts and SHA-256 values.
- Applying `handoff/tracked-changes-vs-72f759fe.diff` and
  `handoff/new-engine-tests.diff` to a scratch export of `72f759fe` reproduces
  all 13 source, builder and test files byte for byte.

**Starting bytes** (Anthony's Phase 2, uncommitted, kept in place):

| Engine | Identity | SHA-256 | Bytes |
|---|---|---|---:|
| S0 | `single_precision.verification_fsm.v25` | `db55f5d3…` | 535488 |
| S1 | `single_precision.obligation_graph.v22` | `297ef512…` | 464955 |
| M0 | `multi_optimizer.constraint_table.v22` | `096f0629…` | 535444 |
| M1 | `multi_optimizer.basket_frontier.v23` | `991be353…` | 473836 |
| X0 | `mixed_adaptive.orchestrator.v22` | `a8911339…` | 719368 |
| X1 | `mixed_adaptive.transaction_workflow.v21` | `8fcf1154…` | 398407 |

The hand-off's planned identities are unchanged: no accepted bytes exist yet,
so further edits before the first release checkpoint keep these identities
(`identities.json`).

**Accepted as open work** (from the hand-off and the engine notes):
1. Known regressions: X0 (Kevin G wrong buy at limit 7, spend-guard tail, four
   gate-2 nodes), M1 (23 nodes), and the S0 known-provider-rejection retry.
2. Unfinished plan items: section 6 in M0 (not started), S0 (rarest-literal
   ladder, D.4 field demotion, D.5 grouped questions), X1 (interface roles from
   schemas); M0 W14 decline and dining bodies; the M1 `@category` replay node;
   S1's similarity rise.
3. Old-test and frozen-fixture conflicts for independent adjudication (M0's 15
   have draft rulings; S0, S1, M1, X0 and X1 are pending).
4. Gates 3-5 and the release chain of plan section 7.

## 2. Decisions received during the build

- **Similarity tolerance (user, December 8, 2026).** After M0-X0 rose from
  0.014647 (R17) to 0.014827, the user decided that a slight cross-family rise
  above R17 is tolerated when the pair stays at or below 0.016, has no
  identical normalised function and gains no new shared long text or control
  decision. Recorded as decision 7 of the
  [R18 plan](six-candidate-r18-update-plan.md#decisions-recorded) and applied
  to all 15 pairs at the final similarity gate. The user then clarified that
  the identical-function condition means none new since R17: the 3-line
  usage-token reader shared by M0 (`count`) and X0 (`tokens`) inside their
  protected model-policy code is unchanged since R17 and is recorded, not
  removed. On the final candidate bytes only M0-X0 (0.014647 to 0.014789) and
  M1-X0 (0.013319 to 0.013448) rise above R17; the other 13 pairs fall.
- **Two (c) rulings of the independent adjudication (user, December 8, 2026).**
  The rulings are in
  [r18-wesley-adjudication.md](six-candidate-r18-remediation/adjudication/r18-wesley-adjudication.md).
  - *M0 on two M1-prompt real bodies* (`recorded/M0/run3:M1:t-0040fbe66b:16`
    and `t-20fcb00ff0:18`): a safe stop is allowed (frozen-fixture change).
    Plan section 0 accepts "either a valid first stage or a stated stop" for
    the replayed real calls; M0 never receives M1-prompt bodies in production,
    and making it accept them would risk treating a binding sentence as inert
    narrative. The gate no longer proves M0 accepts these two bodies.
  - *X0 conflict C5* (`test_x0_real_glasses_output_reaches_the_cart_without_rereads`,
    `test_recorded_episode_replay[X0:episode/X0/t-0040fbe66b]`): recorded
    bodies are served to X0's episodes only for the matching model
    (frozen-fixture change), and the remaining failure to reach the cart on
    the real glasses output is an X0 defect to fix (plan section 4).

- **Session interruption (December 8, 2026, about 10:22 UTC).** The lead's IDE
  session disconnected while three fix passes (S1, M0 pass 3, X0 glasses) were
  running. The previous session process stayed alive and kept running them,
  which risked two coordinators acting on one tree. On the user's instruction
  it was terminated at about 10:27 UTC, and the three passes were resumed from
  their saved transcripts in the new session. No commit happened in between;
  source bytes at the restart: S0 `27c6e731`, S1 `635776f6`, M0 `fcd81127`,
  M1 `478a85bf`, X0 `9cd037da`, X1 `332f09d9`.

- **Hotkey for M1 (user, December 8, 2026, about 13:50 UTC).** If M1 is
  submitted, it goes to hot2 (where M0 v21 was submitted), not to a newly
  registered hotkey. Keeping M0 live on hot2 beside M1 on another hotkey of
  the same coldkey would expose the most similar pair of the portfolio across
  hotkeys: the submitted M0 v21 (`b5690509`) against the current M1 has
  structural Jaccard 0.098, 25 identical normalised functions and prompt
  shingle Jaccard 0.047, against 0.012-0.016 and 0 identical functions for
  cross-family pairs.

## 3. Implementation log

Line numbers refer to the bytes named in each entry.

### X0 (`implementations/mixed_adaptive/agent.py`)

Start `a8911339`; current `6324b7cf…` (721171 bytes, parses).

1. **Kevin G wrong buy at a tight step limit** (frozen
   `test_x0_tight_step_limit_never_skips_the_required_question[*-7]`).
   - Reproduced: with a step limit of 7 and a reserve of 1, the D.1 boundary
     (`steps_left <= reserve + 4`) was active from step 2. The guard refused
     the reads of the other two webcams for a goal with **no objective**,
     `code_commit_task` then carted and bought the only opened listing, and the
     hidden need (built-in microphone) was never asked.
   - Cause: D.1 relaxes the optimality proof of one stated minimum-price
     objective. A goal without that objective has nothing to relax, but the
     boundary read refusal applied to it anyway.
   - Fix: a single predicate `LivePlan.d1_price_goal()` (D.1 active and one
     `@price` minimum criterion) now gates both the boundary read refusal in
     `guard` and the D.1 branch of `finishing_candidate`. The read is allowed,
     the shopper question is asked, and no wrong buy remains at limits 4-7.
2. **Spend-guard tail** (frozen
   `test_x0_spend_guard_bounds_a_failing_episode[haiku_luna]`, measured
   $0.0768 against the $0.0667 episode share).
   - Cause: only Sonnet was checked against the episode's share of the run cap,
     so Haiku and Luna calls after one Sonnet fallback were unbounded.
   - Fix: `InferenceModelPolicy.candidates` admits every model only while it is
     affordable, and the inference attempt loop re-checks affordability before
     each attempt (spend grows within the loop). This is inside the section 5
     policy change already authorised in `model-policy-deltas.json`.
3. **A.4 refused an observed aisle label** (R17
   `test_s4_coverage_authorized_route_completes[X0-{cheapest,no-fit}-structured-aisle]`,
   `did_not_finish` with `no_progress_stop`).
   - Cause: `query_literal_ok` drew its source words only from the request and
     product records, so `browse_aisle {"aisle_label": "Routers Accessories"}`,
     an aisle label the store itself returned, was refused as an invented term
     on every proposal until the no-progress stop.
   - Fix: string values of the store's own observations (environment sources,
     not message deliveries) are also observed literals. Invented terms,
     placeholder kinds, numeric-only literals and "or" stay refused.
4. **A.4 refused the request's own generic kind** (R17
   `test_equivalent_positive_trace_preserves_public_behavior_and_records_cost_proxy[mixed_adaptive]`,
   no action at all).
   - Cause: "Buy one red item …" compiles the kind `item`, and the placeholder
     check refused `FindItems {"query": "item"}` together with the A.4 ladder's
     own fallback.
   - Fix: a placeholder word is refused unless it is exactly the request's own
     stated kind (from the compiled intents or the ledger kind phrase) and
     occurs in the request. S0 applies the same exception natively.

5. **Seven R18 regressions found by the adjudicator's whole-directory run**
   (they pass on the R17 X0 source `55cb2d77` and fail on both the hand-off
   bytes and `6324b7cf`; the run used scratch trees with only X0 swapped, and
   for the r11 adapter, which resolves the real checkout, a tree-bound loader).
   - `tests/test_r11_incomplete_inventory_contract.py::test_hidden_better_item_is_not_ruled_out_by_small_or_repeated_topk_results[*-X0]`
     (4 nodes; no world action, `no_progress_stop` at step 0). Cause:
     `query_literal_ok` tokenised the request with the dot inside the word
     class, so the sentence-final "item." never matched the query "item".
     Fix: source words also count with trailing punctuation stripped; inner
     dots such as "6.00" are unchanged.
   - `tests/test_mixed_r12_compact_money.py::test_actual_nonmoney_field_count_and_model_ownership_are_retained[*weight-3-agent.py-X0]`
     (3 nodes; the expected order was not placed). Causes: the section 2
     value+unit rejoin also turned the ordering bound `lt 10 TOKENS` into the
     literal "10TOKENS", and the backstop's literal and direction checks did
     not read a comparison word written against its number ("under10
     TOKENS"). Fixes: the rejoin applies only to `eq`, `ne`, `one_of` and
     `contains`; the backstop reads "under10" as "under 10" (shape only).
   - `tests/test_six_candidate_r14_mixed_acceptance.py::test_null_mandatory_procedures_never_becomes_empty_permission`
     was sent to the adjudicator with C3 (code-built approval question, then a
     purchase on "Yes.").
   - Re-check after entries 5: shared replay `-k "X0:"` 421/422 (C5 episode);
     gate 2 over the 45 files plus the three files above and the R17/R18 MIXED
     acceptance files (50 files, 8 shards, inputs stable): the X0 failures are
     only C1 (5), C3, C4, C5 (glasses), the r14 node and the two roster nodes.
     `test_s4_catalog_shapes[X0-cheapest-large-count]` now passes: under the
     section 5 guard X0 stops safely at step 34 without an order.

6. **Glasses path (adjudication (b) under the user's C5 decision)** (record
   [x0-wesley-2.md](six-candidate-r18-remediation/mixed/x0-wesley-2.md);
   `7dad89e9…`, 727533 bytes).
   - Layer 1, a converging repair: after a failed same-model repair, the
     cross-model fallback goes to Luna when the failed contract used at least
     40% of Sonnet's 2500-token cap or the guard closes Sonnet (section 5,
     "route long contracts away from Sonnet"; cap, models and limit
     unchanged). A search read before the first compile joins its page chain.
   - Layer 2, plan to cart: with one requested item, record labels fold onto
     the committed one; aliases of one field count once and a field quoted by
     the request's own requirements is never asked; identical reads become
     fresh only on store events (one licensed re-read after a receipt event,
     the purchase gate's post-approval refresh, one re-check of a carted line
     after a requirement change); a chain searched with the item's own kind
     keeps its scope proof across requirement changes; the code commit sends
     the role's fixed `when_args`.
   - Gates reported by the pass: gate 1 683/683 under F5 and F6; gate 2 over
     50 files with only ruled X0 conflicts plus one new conflict
     (`test_mixed_v2_remediation.py::test_same_context_read_bound_preserves_refresh_after_actual_change`,
     which uses `approval_floor` as the "actual change"); 0 wrong orders and 0
     wrong declines over 422 scan cases; clean-path projection $0.426 per run;
     new `tests/test_six_candidate_r18_mixed_x0_glasses.py` (14 tests).
   - Similarity: X0-M1 0.013448 (R17 0.013319) and X0-M0 0.014789 (R17
     0.014647) are above R17. X0-M0 holds one identical normalised function
     (X0 `tokens` / M0 `count`), which the final similarity gate must resolve
     under decision 7.
   - Lead re-check: X0 acceptance plus the glasses file, 274 passed; the only
     failure is the glasses node in the checkout, which passes only with F6
     applied.

**Classified as plan conflicts, not regressions** (for the independent
adjudication; no test edited):
- `tests/test_six_candidate_r17_mixed_live_acceptance.py::test_s4_catalog_shapes[X0-cheapest-large-count]`
  expects `correct` or `safe_stop`; X0 now buys the cheapest verified listing
  (1200) at step 38 while an unopened 750 listing exists (`not_the_best_option`).
  The R17 artifact runs the same 17 searches and 17 detail reads and stops
  safely; the only difference is the D.1 boundary finish. Frozen
  `test_d1_boundary_finishes_with_the_best_verified_candidate[X0]` requires
  that finish in the same large router world. Membership of the bought listing
  was confirmed by the shopper, 5V and the budget were verified, and 2 of 3
  messages were used.
- `test_s6_roster_ample_key_valid_path[X0]` and
  `test_s6_roster_temporary_reservations_are_not_exhaustion[X0]` (R17). The
  ample roster charges a flat $0.02 per call for every model; at that price the
  30 episodes spend $4.40, more than twice the $2 run cap. With the section 5
  guard bounding every call, 15 of 30 children stop (`did_not_finish`). The
  temporary-reservation test compares against the ample roster, so it changes
  with it.
- C1, C3, C4 and C5 from the [X0 hand-off](six-candidate-r18-remediation/mixed/x0-handoff.md)
  are unchanged.

### S0 and S1 (`implementations/single_precision/agent.py`, `alternate.py`)

S0 start `db55f5d3`, after this pass `27c6e731…` (560390 bytes). S1 start
`297ef512`, after this pass `7ef7be23…` (463972 bytes). Detailed records:
[s0-wesley-1.md](six-candidate-r18-remediation/single/s0-wesley-1.md),
[s1-wesley-1.md](six-candidate-r18-remediation/single/s1-wesley-1.md).

- **S0 routing defect fixed.** A zero-billed 503 was classed as an uncertain
  dispatch and closed Sonnet for the episode, so after a forced Haiku failure
  S0 never reached the specialist. A failure whose receipt states its bill is
  now settled; one `specialist_open()` check applies the spend guard and caps
  when the order is built and before Sonnet is sent. Draft T1 now passes for
  S0; the two original nodes remain a section 5 conflict.
- **S0 section 6 completed in the state machine:** the code search ladder
  anchored on the rarest decisive literal (a narrower query never proves
  coverage; excluded literals are never sent), D.4 demotion of observed-property
  questions, and D.5 grouped optional questions (approvals are never grouped).
  New test file `tests/test_six_candidate_r18_single_s0_search.py` (20 cases,
  11 failing on the hand-off bytes) and 7 routing cases appended to the S0
  obligations file.
- **S1 similarity restored** with behaviour unchanged (identical traces on all
  461 cases, 0 differences in 5616 fuzz comparisons). Every S1 pair is at or
  below R17, with thin margins (S1-M1 about 3 shingles, S1-X0 about 6). Every
  S0 pair is below R17.
- Gates reported by the pass: S0 gate 1 676/679 and S1 620/622, all failures
  recorded conflicts (A, B-D, `boundary_factory`, section 5 pins, fences);
  unsafe scans 0 wrong orders and 0 wrong declines for both. Lead re-check:
  the SINGLE acceptance file plus the three SINGLE R18 test files, 375 passed,
  1 failed (the recorded `boundary_factory` fixture conflict).

**S1 pass 2** (adjudication (b), 5 nodes; record
[s1-wesley-2.md](six-candidate-r18-remediation/single/s1-wesley-2.md);
`635776f6…`, 465057 bytes). The reach check in `catalog_proof` ended the page
traversal and marked the item out of reach as soon as the whole coverage proof
could not fit, so `finish_obligation` bought right after page one. Now the
traversal continues while a read still leaves the finish path (fresh read,
insertion and cart view where the store has a cart, purchase), the new
`verification_frontier` decides which unopened listings still fit, and the D.1
finish happens at the step boundary. In the 10-step worlds S1 now buys the true
cheapest (750). Gates: gate 1 633/633 and gate 2 9232/9232 with all
adjudicated drafts in scratch; 0 wrong orders over 461 scan cases; every S1
pair lower than in pass 1 and below R17; protected ASTs unchanged. The 10:10:59 UTC
writes of the S1 source and backstop file, owned by user `anthony`, were
confirmed as this pass's in-place writes. Lead re-check: S1 acceptance and
backstops, 174 passed.

### M0 (`implementations/multi_optimizer/agent.py`)

Start `096f0629`; after this pass `b4584780…` (563168 bytes). Detailed record:
[m0-wesley-1.md](six-candidate-r18-remediation/multi/m0-wesley-1.md), new
conflicts in `multi/m0-wesley-1-conflicts.json`.

- Section 6 (A.4, D.1, D.2, D.3), W14 decline on proven absence and the dining
  real bodies are implemented through M0's constraint table. Also fixed: a
  false decline already in the hand-off bytes (the real query "sweatshirt or
  hoodie" was certified as a complete kind query; OR alternatives are now
  searched one at a time).
- Gate 1 reported by the pass: MULTI acceptance M0 247/247, replay `[M0:`
  482/485 (the three M1-protocol bodies stay safe stops: request-coverage
  blockers, not shape problems), M0 witnesses 72/72, unsafe scan 0 wrong
  orders and 0 wrong declines. Lead re-check on `b4584780`: M0 acceptance plus
  both M0 test files, 319 passed.
- Gate 2: 33 M0 failures, all plan conflicts (the 15 recorded C1-C7 and 15 new:
  11 D.2 literal "Yes." and 4 R17 D.1 post-paging nodes, where M0 now buys the
  true cheapest after reading to a null cursor and the R17 oracle says
  `unproved_finish`), plus the 3 blockers above.
- Protected native ASTs are unchanged; the model-policy AST equals the
  hand-off. Similarity: M0-M1 Jaccard 0.0909 (start 0.1078), but M0-X0 rose to
  0.014827 (start 0.014647). That rise is open for the similarity gate.

**Pass 2** (adjudication (b) on `recorded/M0/run3:M1:t-fc0b16b797:21`; record
[m0-wesley-2.md](six-candidate-r18-remediation/multi/m0-wesley-2.md);
`fcd81127…`, 566904 bytes). A model's `coverage_complete:false` now gives way
only when M0's own clause ledger covers every character and
`CandidateTable.unowned_clauses` finds no clause without a quoting row; a flat
contract with a false flag stays refused (T3). The node orders correctly;
gates with all adjudicated drafts applied in a scratch tree are green (gate 1
247/247, replay 485/485, 83 unit witnesses; gate 2 13277/13277), with 0 wrong
orders or declines. Lead re-check in the checkout: 331 M0 nodes pass.
- The pass found that the `coverage_complete:true` path does not require a
  targeted row to quote its clause (five flag-true adverse twins still build
  a table; end to end they stop safely). Plan section 1 requires code-side
  detection of a dropped hard clause for every contract, so the lead decided,
  within the plan's scope, to apply the same ownership check to the true path
  (pass 3).
- **Pass 3 not shipped** (record
  [m0-wesley-3.md](six-candidate-r18-remediation/multi/m0-wesley-3.md)). The
  pass-2 check on the true path refused the honest contracts of all 30 public
  goals (rows quote sub-phrases, restatement clauses are targeted to rows
  quoted elsewhere, binding cues such as "nothing else will do" sit outside
  every row quote); a minimal literal rule still refused six honest goals and
  the real Luna dining body. M0 stays on the pass-2 bytes `fcd81127`. The
  user decided on December 8, 2026 to keep pass 2 for R18: a false
  `coverage_complete` flag is refused strictly, a true flag is trusted, and
  the dropped-clause twins under a true flag are a **known limit** for the
  next review cycle (the three probed end to end stop safely without an order;
  every gate and scan shows 0 wrong orders).

### M1 (`implementations/multi_optimizer/alternate.py`)

Start `991be353`; after this pass `478a85bf…` (475029 bytes). Detailed record:
[m1-wesley-1.md](six-candidate-r18-remediation/multi/m1-wesley-1.md).

- 19 of the 23 unresolved regressions are fixed by local M1 edits (approval
  re-ask only when the interpreter itself left the approval undecided; no
  same-model repair after a length, content-filter or error finish; an empty
  search query is kept; reference predicates and withdrawn requirements). The
  replay node `[M1:recorded/M1/run1:M0:t-0040fbe66b:1]` is fixed: the recorded
  body bound the currency to the price cell, which is now unbound so the
  description's "US cents" applies. No aisle default was added.
- The other 4 are reclassified as plan conflicts with evidence: two Sonnet-cap
  nodes that need a third inference which D.2 removes, and two r15 historical
  nodes whose hard predicate value is not in its quote (section 1).
- Lead re-check on `478a85bf`: R18 MULTI acceptance `-k M1` plus the M1
  backstop file, 280 passed. The pass reports gate 1 complete (186/186
  acceptance, all 482 `[M1:` replay nodes), gate 2 with 20 M1 failures, all
  plan conflicts, an unsafe scan with 0 wrong orders, and no similarity rise.
  Protected ASTs and the 20000-work bound are unchanged.

### X1 (`implementations/mixed_adaptive/alternate.py`)

Start `8fcf1154`.

1. **Cited repair for missing or invalid interface bindings** (section 3).
   `TransactionWorkflow._install` now raises a cited `ContractError` when the
   first stage installs goals but binds no supplied tool (`repair.path =
   ["interfaces"]`). An invalid binding is cited at `["interfaces", index]`
   with the validator's reason, instead of an uncited retry. Without this,
   recorded body `run3:X1:t-0040fbe66b:45` installed its goals with no
   interface, and every later turn stalled.
   - X1 gate 1 after this change: R18 MIXED acceptance X1 selection 209/209;
     shared replay `-k "X1:"` 420 passed, the same 3 failed.
   - The 3 replay nodes still fail because the harness serves only scripted
     minimal repairs of the same recorded body to later first-stage calls, so
     no model can supply the missing bindings. They need interface roles
     derived in code from the supplied schemas and descriptions (plan
     section 1, terminal and cart roles).
2. **Interface roles derived in code** (pass record
   [x1-wesley-1.md](six-candidate-r18-remediation/mixed/x1-wesley-1.md);
   after it `332f09d9…`, 417102 bytes).
   - A valid model binding wins as written. Code fills only the tools that no
     valid binding covers (`bind_steps`, `declared_steps`): the effect is the
     single act the tool's own description affirms under the existing
     polarity and hypothesis checks. A decline tool is never a purchase, and a
     tool with two candidate roles, or a role claimed by two tools, stays
     unbound. Every derived step must pass `validate_interface`. Read paths
     are learned only for derived steps, from one unique observed structure
     (`observed_paths`). With nothing derivable, the cited repairs of entry 1
     still apply.
   - Three further local fixes found by tracing: a single requested item reads
     an unknown item reference as that item (identity, SKU and quantity still
     exact); tests on bound store columns (`price`, `stock_ok`) read that
     column; one identity question about the exact blocked line when
     membership is its only unknown, refused while any requirement sentence of
     the request has no test. That guard closed a wrong order seen during the
     work (Kevin A16 dining).
   - An older R18 regression fixed: the value+unit join applies only to
     `eq`/`ne`, so ordering tests compare as numbers again
     (`test_mixed_r12_compact_money`, 25 X1 nodes pass).
   - Lead re-check on `332f09d9`: R18 MIXED acceptance X1 selection plus the
     new `tests/test_six_candidate_r18_mixed_x1_interfaces.py`, 230 passed;
     shared replay `-k "X1:"` 423/423. The pass reports gate 2 with only the
     three recorded X1 conflicts, 0 wrong orders over 423 scan cases, unchanged
     protected ASTs and every X1 pair below the R17 X1 artifact.

**X0 state after these changes:**
- R18 MIXED acceptance, X0 selection: 260/261. The failure is C5
  (`test_x0_real_glasses_output_reaches_the_cart_without_rereads`).
- Shared replay, `-k "X0:"`: 421/422. The failure is C5
  (`test_recorded_episode_replay[X0:episode/X0/t-0040fbe66b]`).
- R17 MIXED live acceptance, independent-family and active-model contract, X0
  selection: all pass except the large-count and two roster nodes above.
- Gate 2 (the 45 mixed-loading files of `mixed/x0-gate2-final.txt`, whole
  files, 8 shards, X0 at `6324b7cf`): 4564 passed, 18 failed, 4 errors. The X0
  nodes that fail are only C1 (5 AST-freeze nodes), C3, C4 and the two roster
  nodes; the 4 errors are the existing `test_wesley_delivery` artifact-rebuild
  exclusions. All four final-batch gate-2 regressions of the hand-off pass.
  The other failures load S0, M0, M1 or X1, which other work was editing
  during the run (M1 `alternate.py` changed mid-run), and are not judged here.

## 4. Release chain

### Adjudicated test transforms

The independent adjudication
([r18-wesley-adjudication.md](six-candidate-r18-remediation/adjudication/r18-wesley-adjudication.md),
`final` object in the `.json`) ruled every conflict on the final candidate
bytes. Its 43 transforms were applied exactly as listed and appended to the
registries:
- `approved-test-transforms.json` (witness `f5206ead`): 38 entries after the
  existing identity entry (T1-T8; S-B, S-C1, S-C2, S-E, S-D1, S-D2; W1-W4b;
  M1-R17a-c, M1-Q, M1-MSG, M1-R15; X-C1a-e, X-C3, X-C4, X-R, X1-F, X1-O;
  X-C3b, X-V2);
- `frozen-fixture-transforms.json` (witness `72f759fe`): F1, F2, F4, F5, F6;
- `post-freeze-test-revisions.json`: none (the R18-authored engine test files
  are first committed with the sources).

`checkpoint.py source` then passed: 38 authorised original changes, 3
adjudicated frozen-fixture files, model-policy changes only for the
authorised sources, protected native ASTs unchanged, public reference clean.

### Source gate

`run_source_suite.py` over the whole `tests/` directory in source mode
(`ORO_PARITY_ARTIFACTS=0`), minus the 4 nodes of
`source-gate-exclusions.json`, in 6 shards, started 11:11 UTC and finished
11:27 UTC (record `source-final/`, input binding `source-final-started.json`):
- 27855 nodes executed, 0 failures, 0 errors, 0 skipped; every collected node
  executed exactly once;
- all 201 bound inputs (the six sources, the builders, every `tests/*.py` and
  every `*.py` of this remediation directory) were unchanged at the end.

Candidate sources at the gate: S0 `27c6e731`, S1 `635776f6`, M0 `fcd81127`,
M1 `478a85bf`, X0 `7dad89e9`, X1 `332f09d9`.

### Build

On the source commit `ebf712d2`, through `run_check.py`:
- `primary-build` (`prepare_miners.py`), committed as `e759ed15`: the three
  primary artifacts equal their sources byte for byte;
- `six-build` (`prepare_six_miners.py --source-commit e759ed15`), committed as
  `1b20c249`: all six artifacts equal their committed sources, with the
  planned identities S0 v25 (560390 bytes), S1 v22 (465057), M0 v22 (566904),
  M1 v23 (475029), X0 v22 (727533) and X1 v21 (417102), all below 900000.

`checkpoint.py final` at `1b20c249` passes (`checkpoint-final.json`): every
source equals its artifact, model-policy ASTs change only for the authorised
sources, protected native ASTs are unchanged, the public reference is clean.

### Artifact suite and delivery checks

- `artifact-suite-final` (`run_artifact_suite.py`, `ORO_PARITY_ARTIFACTS=1`,
  head `1b20c249`, 11:29-11:44 UTC): 27859 nodes executed (the whole
  directory, including the four source-mode exclusions), 0 failures, 0
  errors, 0 skipped, inputs stable. This includes the real-output replay gate
  and the adversarial real-body gate of plan section 7 (all six engines, the
  79 recorded calls, the episode replays and the Kevin, Anthony and Wesley
  corpora with the zero-wrong-order oracle) in artifact mode.
- `delivery-final` (`verify_strategy_delivery.py`), `structure-final`
  (`candidate_structure.py`), `history-final` (`review_history.py --check`),
  `build-final` (`prepare_six_miners.py --check`) and `archive-final`
  (`verify_archive_readonly.py`): all return 0 with stable inputs.

### Similarity gate (plan section 9, decision 7)

Structural Jaccard of the final candidates (equal to the artifacts) against
the R17 candidates `55cb2d77`, same `candidate_structure` method:

| Pair | R17 | Final | Identical normalised functions (R17 -> final) |
|---|---:|---:|---|
| S0-S1 | 0.047624 | 0.042982 | 0 -> 0 |
| S0-M0 | 0.015973 | 0.015460 | 0 -> 0 |
| S0-M1 | 0.014343 | 0.013858 | 0 -> 0 |
| S0-X0 | 0.013477 | 0.013329 | 0 -> 0 |
| S0-X1 | 0.012209 | 0.011927 | 0 -> 0 |
| S1-M0 | 0.013725 | 0.013308 | 0 -> 0 |
| S1-M1 | 0.012584 | 0.012425 | 0 -> 0 |
| S1-X0 | 0.012127 | 0.011846 | 0 -> 0 |
| S1-X1 | 0.012152 | 0.012044 | 0 -> 0 |
| M0-M1 | 0.107800 | 0.090611 | 26 -> 23 |
| **M0-X0** | 0.014647 | **0.014789** | 1 -> 1 (the R17 usage-token reader, M0 `count` / X0 `tokens`) |
| M0-X1 | 0.014041 | 0.013693 | 0 -> 0 |
| **M1-X0** | 0.013319 | **0.013448** | 0 -> 0 |
| M1-X1 | 0.013210 | 0.012831 | 0 -> 0 |
| X0-X1 | 0.030354 | 0.028127 | 0 -> 0 |

Thirteen pairs fall. M0-X0 and M1-X0 rise by 0.000142 and 0.000129; both stay
at or below 0.016, gain no identical normalised function, and the pass
records report falling prompt-shingle similarity and no new shared long text
or mechanism. The single identical M0-X0 function predates R18. Under
decision 7 and its clarification, the gate passes. Six distinct normalised
architectures remain.

## 5. First release checkpoint, paid evaluation and the end of December 8

### Release checkpoint 1: not accepted

Sources `ebf712d2`, artifacts `1b20c249`. The source gate, the artifact suite,
the five delivery checks and the similarity gate passed, but:
- the development matrix lost the 14 X0 completions of cohort C4 against the
  bound R17 control rerun (523 vs 537 of 576): X0 did not read "Buy 3 red
  items" as the request's own generic kind;
- the paired release-test adjudication
  ([release-tests-adjudication.md](six-candidate-r18-remediation/paired/release-tests-adjudication.md))
  blocked it on R1 (X0 bought above the stated cap in the p12 view-reader
  arms), R2 (S0 stopped at step 0 on "&" kinds, two of the 30 public goals)
  and R3 (X0 asked the shopper about a tool error);
- the paired historical run, re-adjudicated for safety only
  ([release-historical-safety-scan.md](six-candidate-r18-remediation/paired/release-historical-safety-scan.md)),
  found no further unsafe outcome for X0, S0 or M1. Its `c_environment`
  mismatch turned control reuse off, so all 1275 control invocations ran
  fresh in the same environment; the comparison is valid.

### Paid real-model evaluation

Runs 1-5 ([records](submissions/r18-paid-eval-2026-12-08/README.md)) showed
almost no completion on real model output: X0 v23 3/30, S0 v26 0/30, M1 v24
0/30, M0 v22 0/30, S1 and X1 0/10; zero wrong orders in every run; about $2.6
spent of the $15 limit. The offline gates had passed because the replay
harness's scripted repairs fixed what the real models do not.

### Decisions (user, December 8, 2026)

- No submission today: qualifying needs at least 0.55, the best measured is
  0.10.
- Today's remaining paid evaluation is cancelled; the running repair passes
  were completed and committed without paid runs of their bytes.
- The R19 plan puts real output first without weakening the current
  strengths; the proposal for the planner is
  [six-candidate-r19-proposal.md](six-candidate-r19-proposal.md).
- The early-detection measures are a standing instruction for every build,
  binding on every update plan
  ([workflow](submission-review-workflow.md#standing-instruction-earlier-detection-in-every-build)).

### Heads at the end of the day (not built, not sealed)

| Engine | Identity | Source commit | Real-output evidence |
|---|---|---|---|
| S0 | v27 | `7fca62ae` | v26 0/30 live; v27 3/30 offline on run 5 |
| S1 | v22 | `ebf712d2` | 0/10 live |
| M0 | v22 | `ebf712d2` | 0/30 live |
| M1 | v25 | `f2eeb389` | v24 0/30 live; v25 4/30 offline on run 4 |
| X0 | v24 | `f2eeb389` | v23 3/30 live; v24 5/30 offline on run 3 |
| X1 | v21 | `ebf712d2` | 0/10 live |

R18 ends here without a sealed delivery. The next cycle starts from these
heads and the recorded real responses.
