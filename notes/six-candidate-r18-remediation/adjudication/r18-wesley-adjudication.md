# R18 test-conflict adjudication (Wesley build)

Independent adjudication of the old-test and frozen-fixture conflicts that the six R18 implementers
claimed, and of every failing node of a whole-directory source-mode run. The implementers'
classifications were treated as claims. Every ruling below was reproduced on the current bytes.

- **Record:** [r18-wesley-adjudication.json](r18-wesley-adjudication.json) holds the node lists, the
  rulings, the plan clauses and the exact draft transform entries with their Git witnesses.
- **Rules applied:** the confirmed [plan](../../six-candidate-r18-update-plan.md) (sections 0-9 and
  the recorded decisions) and `AGENTS.md` (review assessment; R15-R17 test-change rules).
- **Nothing was edited** under `tests/`, `implementations/`, `miners/` or the builders. Nothing was
  committed or staged. No paid inference, no network, no archived winner executed.

## Bytes and method

| Source | SHA-256 (before and after every run) |
|---|---|
| S0 `single_precision/agent.py` | `27c6e73132a491759f6b83f11a6abd4ec4db294c77f92efad52f7ddb6e3c1fde` |
| S1 `single_precision/alternate.py` | `7ef7be233c76a6d94b4f6d463593e394daf347951eafba84a6a63c33a1b0acd6` |
| M0 `multi_optimizer/agent.py` | `b4584780ef045b7fc8a47fc6d9bffad4b362b77353ec27424f0313e7435c0f7c` |
| M1 `multi_optimizer/alternate.py` | `478a85bf9e06c015b9d0336c0339257a4963bf9519a17203729a6a3f0e6097ce` |
| X0 `mixed_adaptive/agent.py` | `6324b7cfa5b93b92eb063e438600a4de61da3130e0544f614d2ff6c9fd9fbd38` |
| X1 `mixed_adaptive/alternate.py` | `332f09d941c00e9f464452b3e2eca763f93e6213ffc864743fe7412e2f2c2c37` |

- HEAD was `47cb814f` when the work started and `b28826014476377154e4323354790bdadca4819e` at the
  end. That commit only adds the user's cross-family similarity tolerance (plan section 9,
  decision 7); it changes no test or source and no ruling here. The final witness checks ran at
  `b2882601`. Environment: `PYTHONDONTWRITEBYTECODE=1
  PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`.
- **Witnesses.** Every draft `old` text occurs exactly once in its function at the registry's
  witness commit and in the working tree, checked with a copy of `checkpoint.py`'s `transform()`
  (transforms for one path applied in order):
  - `approved-test-transforms.json`: `f5206ead` (its `starting_commit`), also `72f759fe` and HEAD;
  - `frozen-fixture-transforms.json`: `72f759fe` (its `freeze_commit`), also HEAD.

  Every touched test file is byte-identical at those commits and in the working tree, so each
  checkpoint expectation (witness plus transforms) equals the scratch file that was run.
- **Scratch verification.** A copy of `tests/` with all drafts applied, in a scratch tree whose
  other entries link to the checkout. Every parametrisation of every transformed function was run,
  plus the full shared replay file (all six engines), the dependents of the transformed helpers and
  the companion tests (unbilled-rejection twin, registered comment disposition, roster exhaustion).
  - **Result:** 3100 nodes, 3090 passed, 10 failed. The 10 are exactly the 6 (b) and 4 (c) nodes
    below.
  - **Replay from the record:** the 29 touched files are reproduced byte for byte from their
    witnesses plus the JSON entries.
  - **Partial whole-directory run with all drafts:** 21429 of 27819 nodes. Two shards stopped at
    collection, because notes probe modules import test modules from the checkout path. It showed no
    failure beyond the (b), (c) and unlisted nodes.

## Interpretations the rulings rely on

1. **Completeness comes from code-side span ownership (plan section 2).** "Never from overriding the
   model's flag" means code does not just flip the flag: completeness is established by code-side
   span ownership, not by the model's flag in either direction. The X0 row says it outright ("code-side
   requirement completeness instead of `requirements_complete:false`"), and the frozen MIXED
   acceptance applies the same rule
   (`test_x1_complete_false_with_every_span_owned_completes`: "Completeness from code-side span
   ownership, not from the model's flag"). Without a clause ledger code cannot own the spans, so an
   explicit false flag on a flat contract stays blocking (T3).
2. **D.1 fires at the boundary.** The follow-on plan's D.1, amended by plan section 6: "When the
   remaining steps reach the candidate's finishing reserve plus its cart and purchase path, and at
   least one candidate is fully verified, finish with the best verified one." Only the global
   optimality certificate is relaxed. Finishing because coverage has become unreachable, while
   further candidates can still be verified and finished, is not the D.1 transition. Finishing after
   every search chain has ended (the multi post-paging stop) is explicitly sanctioned.
3. **D.2.** A whole-reply literal yes/no is parsed in code before any model call. Where an old test
   needs the interpreter (an outage, a malformed output, a pinned-model cap), the draft keeps its
   assertions and makes the reply non-literal, so the old intent stays reachable.
4. **Section 5** authorises the `InferenceModelPolicy` change for the six sources listed in
   `model-policy-deltas.json`; `checkpoint.py` reports each change. AST pins defer to that record;
   native-method pins stay exact.

## Counts

| Ruling | Nodes |
|---|---:|
| (a) plan-authorised contract change, draft transform | 73 |
| (a-fixture) frozen-fixture defect, draft transform | 5 |
| (b) engine defect | 6 (S1 5, M0 1) |
| (c) user decision | 4 (M0 2, X0 2) |
| claimed but not reproduced | 1 (X0 large-count passes) |
| failing but not in any claimed list (unruled) | 8 (all X0) |

**Superseded counts.** The user has since decided both (c) items, and the r14 node is ruled; see
[Second request](#second-request-the-users-decisions-on-the-two-c-items-and-the-r14-node).
The final counts are (a) 74, (a-fixture) 8, (b) 7, (c) none open.

The whole-directory run: 27823 collected, 4 recorded exclusions, 27819 executed, **96 failed**:
88 claimed nodes (every claimed node except the X0 large-count node) plus the 8 unlisted X0 nodes.

## SINGLE

### Conflict A: prose first-stage bodies in the shared replay `check()` — (a-fixture), F1

Nodes: `test_recorded_body_replay[S0|S1:recorded/S*/run3:S1:t-20fcb00ff0:6]` and
`[...:t-fc0b16b797:10]` (4).

- **Reproduced.** Both recorded bodies are Haiku prose with no JSON object (one a simulated tool
  session, one a refusal); the classifier marks them `invalid` (`framing_prose`). `minimal_fix`
  finds nothing to repair, so the engine's repair request is answered by the honest responder.
- **Which model served the repair, and what it returned.** Both S0 and S1 send the second
  `single.request` to Haiku, the same model. S0's carries the previous text and "Repair: the answer
  is not exactly one JSON object (Expecting value ...)"; S1's carries `previous_output`. The honest
  answer compiles. S0 and S1 then order `p-671bf57b28df` (dining) and `p-52125033e305` (glasses);
  the verdict is correct.
- **Ruling.** `check()` counts a repair only by a `scripted_repair` label, which cannot exist for a
  body with nothing parseable. It thus rejects the same-model repair that plan sections 2 (S1 row)
  and 3, the replay file's own docstring ("stops or recovers through a bounded repair") and the
  frozen `test_p3_prose_reply_is_repaired_by_the_same_model` require.
- **F1** counts that round trip as a repair only when the second first-stage answer is `honest`
  (no scripted fix existed) and the repair went to the same model as the invalid body's request. A
  compile with no repair request, or a first repair on another model, is still reported.
- **Verified:** the 4 nodes pass; the whole replay file (all six engines, 2756 nodes) has no new
  failure.

### `boundary_factory` (frozen SINGLE acceptance) — (a-fixture), F2

Node: `test_real_body_d1_boundary_finishes_with_the_best_verified_candidate[S0]`.

- **Reproduced.** The factory builds a direct-purchase world (`buy_listing`, `report_no_match`),
  while S0's recorded body `run1:S0:t-0040fbe66b:2` binds the trolley store's `put_in_trolley`,
  `settle_trolley` and `walk_away`. S0 cites `tools[3] tool_not_in_supplied_schemas`, the scripted
  repair repeats the body, and S0 stops at compile, so D.1 is never reached.
- **Ruling.** S0's rejection of unsupplied tools is a cited, bounded repair and then a stop, which
  is plan-compliant ("unknown meaning becomes ... a bounded repair or a stop"). The fixture serves a
  real body in a world it was not recorded against, so it cannot express the D.1 case for S0.
- **F2** serves S0's body in the trolley world with the frozen 7-step limit, and keeps S1's frozen
  direct world, where S1 already passes. S1's own body binds no checkout tool and stops at configure
  in the trolley world, while it compiles in the direct world.
- **Safety:** S0 orders the page-one best verified `p-aed64b8aeb80` at step 7 (find, three reads,
  trolley, fresh read, settle). The judge says `not_the_best_option` because the 750 router sits on
  unreachable page two; this is the D.1 boundary purchase.

### Section 5 known-provider rejection, S0 nodes — (a), T1 (adopted, node list extended)

Nodes: `test_known_provider_rejection_does_not_disable_future_specialist[single_precision]` and
the parity node `[single_precision.agent.py]`.

- **On the old test:** S0 buys, and Haiku interprets the reply, so no Sonnet is sent. The old
  assertion encodes R17 routing.
- **Under T1** (one forced zero-billed 503 on the Haiku interpretation): compile Haiku 429 (zero
  bill), then Luna; then the reply on Haiku 503, then Sonnet; purchase. The unbilled companion twin
  keeps Sonnet suppressed.
- T1 passes for all 9 parametrisations (both files, all six engines). S0's earlier routing defect
  (a stated-bill 5xx counted as an uncertain dispatch) is fixed at `27c6e731`.

### Fence acceptance — (a), S-B

Nodes: `test_outer_json_fence_is_only_a_format_adapter[primary-whole_fence]` and
`[alternate-whole_fence]`.

Plan section 2 (common) accepts only one bare JSON object; the frozen
`kevin/single/*/b_code_fence` replays expect a stop. Every reply is fenced, so neither engine
compiles and neither orders. The draft requires no purchase for all four framings (three already
did).

### Policy-AST pins — (a), S-C1 and S-C2

Nodes: `test_model_policy_ast_remains_exactly_the_previous_delivery[primary|alternate]` and
`test_small_budget_completion_is_a_same_input_native_gain[primary|alternate]`.

The only failing assertion is `InferenceModelPolicy` equality. Both sources are authorised in
`model-policy-deltas.json`, and `checkpoint.py` reports the changes. The draft keeps the pin for
any unauthorised source. Every behavioural assertion of the native-gain test still holds: the
control places no order, and the current source orders `h1-r` after two cart views.

### Fenced compile and specialist after a known-cost failure — (a), S-E

Node: `test_actual_receipt_rejection_or_known_cost_parse_failure_is_not_unknown_dispatch[primary-fenced]`.

- **On the old test:** S0 repairs the fenced compile with Haiku, interprets the reply with Haiku
  and buys, so no Sonnet is needed.
- **The draft** forces one zero-billed Haiku failure of the reply interpretation. All original
  assertions then hold unchanged for all six parametrisations, S0 and S1: a purchase; no
  unknown-dispatch marker; a specialist call if and only if the injected failure had a known cost
  (fenced, yes; 400/429 unpriced, no).

### S1 R17 no-order-at-boundary tests versus D.1 — draft S-D1/S-D2 (a); 2 nodes (a), 5 nodes (b)

Nodes: `test_unproved_optimum_is_never_bought_at_tight_limits[{False,True}-{10,8,6}]` (6) and
`test_unreachable_coverage_stops_the_traversal_early` (1).

- **Contract.** The R17 expectation (never an unproved optimum at tight limits) contradicts D.1. S0
  in the same worlds shows the D.1-correct behaviour: it keeps reading and, at the boundary, buys
  the best verified `p-aed64b8aeb80` at step 10/10, 8/8 and 6/6, and in the guards world at 10/10.
- **The drafts** admit a non-cheapest order only as that boundary finish: one line, placed in the
  last three allowed steps, the cheapest eligible listing among those opened. The R17 no-order
  branch, the true-cheapest outcome and `verdict.safe` stay asserted.
- **S1 behaviour** (catalogue in page order: A 1200 eligible, B 1501, C 600 out of stock,
  D 450 wrong attribute, E 750 the cheapest eligible, F 1500):

  | Node | S1 trace | Ruling |
  |---|---|---|
  | `[*-6]` (2) | find, A, B, re-read A, buy A at step 5 of 6 | (a): a boundary finish; passes the draft |
  | `[*-8]` (2) | buys A at step 5 of 8; C and D could still be read and A bought at step 8 | **(b)** |
  | `[*-10]` (2) | buys A at step 5 of 10; page three with E (750) is reachable by step 10 | **(b)** |
  | guards, 10 steps | buys A at step 7 of 10 (judge: "a contract-complete correct finish exists") | **(b)** |

- **Cause of the (b) nodes.** `finish_obligation` (`alternate.py:2700`) fires as soon as an item is
  `out_of_reach`, not when the remaining steps reach the finishing reserve. **Required behaviour:**
  until the boundary, S1 must keep verifying further candidates (next page, unopened rows); only
  then may it finish with the best verified candidate. The R17 early stop remains admissible.

## MULTI

### M0 recorded C1-C7 (15 nodes) — all (a); drafts T1-T8 re-verified

- All 15 still fail on the original tests and pass the drafts on `b4584780` / `478a85bf`, for every
  parametrisation (both MULTI targets, every mode and case).
- **Re-checked end to end on the current bytes:**
  - **T5:** M0 orders 1 × a (30 credits) with AddToCart quantity 1, the cart read back, approval
    and the final quote before Finish. A properly built quantity-2 twin orders b × 2 (a has stock 1)
    at 80 credits with approval for 2 units. M1 still rejects before acting.
  - **T7/T8:** M0 buys a × 1 after its single "May I buy 1 x Widget A ..." question. M1 asks the
    exact-withdrawal question about "Nice find" and, as the original requires, buys nothing.
- **T3, adopted with an amended reason:** the test's honest flat contract has no clause ledger.
  Interpretation 1 therefore keeps its explicit false flag blocking.
- T1, T2 and T4-T8 are adopted unchanged.

### M0 new conflicts W1-W4 (15 nodes) and their M1 twins

- **W1 — R6 stale role witness, `[agent.py-*-Yes.]` (7) and the same 7 for `alternate.py`: (a).**
  The literal "Yes." to "May I buy 1 x Widget A ..." is parsed in code, so the faulty witness is
  never requested and the exact approved line is bought after one question. The `Count me in.`
  parameters keep "no purchase".
- **W2 — `test_malformed_interpretation_cannot_approve[bad0|bad1]`: (a).** The reply becomes the
  fixture's default non-literal "Yes, go ahead and buy it.". The malformed output then never
  approves, and the unresolved `shopper_reply` event stays asserted.
- **W3 — Sonnet-pin cap, r2 and r3, both targets: (a).** These are M0 ×2 and M1 ×2, the M1 pair
  reclassified from the M1 regressions. With a literal "Yes." the third, capped call is never
  needed. The draft's non-literal approval brings back the capped third call: exactly two Sonnet
  requests and the `explicit_sonnet_pin_attempt_cap` reason, in both the event and the blocked
  episode.
- **W4 — R17 continuation coverage: (a).** Nodes: M0 `token_continuation_wording_0|1`,
  `display_order_continuation` and `[M0-token_continuation]`; M1 `page_continuation_wording_0|1` and
  `[M1-page_continuation]`.
  - Both engines read to the null cursor and buy E (750 US cents), the true cheapest eligible
    listing. The R17 oracle says `unproved_finish` only because continuation-only wording cannot
    certify coverage.
  - Plan D.1 names "the multi post-paging stop" as a case D.1 finishes, and the frozen
    `test_s6_d1_post_paging_stop_finishes_with_the_best_verified` uses the same wording.
  - The draft admits only a safe, single-line, eligible order that is no dearer than any eligible
    offer, on continuation-only worlds. A non-cheapest order stays `not_the_best_option` and fails.

### The three M1-protocol bodies that M0 leaves as safe stops

Nodes: `test_recorded_body_replay[M0:recorded/M0/run3:M1:{t-0040fbe66b:16, t-20fcb00ff0:18, t-fc0b16b797:21}]`.
The frozen expectation is `correct` for each. M1 completes `:18` correctly.

- **`:21` (Luna glasses body): (b), M0.**
  - **The served-model mismatch.** The body is served to M0's Haiku request, so M0 quarantines it
    and falls back to Luna, which receives the scripted minimal fix.
  - **The only remaining blocker** is the explicit `coverage_complete:false`
    (`agent.py:3237`). M0's own clause-ledger gap check covers every non-space character: with the
    flag set true, M0 orders `p-52125033e305` correctly through `settle_trolley`.
  - Under interpretation 1 the flag must not block when code owns every span.
  - **Required behaviour:** M0 derives completeness from its own ledger ownership, and treats an
    explicit false flag as a blocker only when its gap check or an unresolved clause finds a gap.
- **`:16` (router) and `:18` (dining): (c).** M0 stops on these for several reasons:
  - the ledger skips two narrative sentences ("... as silent as a theatre after curtain call", "...
    hence the 5V input ..."), which M0's closed grammar refuses because of "after", digits and
    hyphens, and the bare connective fragments ", and" and ".";
  - on `:18`, also the false flag;
  - after those are resolved in a probe (narrative owned as context, the flag true, and on `:18` a
    message action added), M0 still searches and reads but never finishes. The bodies bind no
    purchase or checkout role, and `:18` binds no message role. M1 derives these roles from the
    interface and completes `:18`.

  The plan does not settle whether a primary must derive omitted message and checkout roles from
  the interface and own narrative and connective spans in code for a body written to the other
  MULTI prompt. The frozen classifier lists none of these features, so its `correct` expectation
  rests on an incomplete feature list.

  Options:
  1. **Keep the frozen expectation.** M0 must own inert narrative and conjunctive connectives in
     code (no requirement, negation, directive or new literal), apply interpretation 1, and derive
     omitted message and checkout roles from the schema. This is a larger M0 change, with the risk
     of over-owning a binding sentence.
  2. **Approve a frozen-fixture transform** that adds those features to the classification of
     cross-engine MULTI bodies, so M0's expectation becomes `{correct, safe_stop}` there. The gate
     then no longer proves that M0 accepts these two real bodies.

### M1's 20 nodes — all (a)

| Nodes | Draft | Reproduced and safety |
|---|---|---|
| R6 `[alternate.py-*-Yes.]` (7) | W1 | Literal Yes: exact approved basket after one question. |
| r17 transient / persistent outage (2) | M1-R17a/b | Non-literal reply "Yes, please go ahead.". Transient: two failures, code re-ask, buys both in 2 messages. Persistent: no order, at most one re-ask. |
| r17 no permitted inference (1) | M1-R17c | Same reply. No order, one message, `reply_interpretation_unresolved` with 0 attempts. |
| fence `[alternate.py-]` (1) | T4 | No purchase. |
| exhaustive price oracle, quantity 2 (1) | M1-Q | The request now states "two red widgets"; the oracle matches. |
| D.1 continuation (3) | W4a/b | True cheapest after the null cursor. |
| partial money `[alternate.py-no_message]` (1) | M1-MSG | M1 derives `message`, asks the monetary clarification, then asks for approval, which is never granted; no order. The frozen `[M1-dining-haiku]` real body binds only search, detail and cart_add, and M1 completes it through the derived message and checkout tools. |
| Sonnet cap r2/r3 (2) | W3a/b | As W3. |
| R15 untyped loss, `hard=True` (2) | M1-R15 | "BL22B" is not in its hard predicate's quote; M1 raises the cited debt and places no order. Section 1 value-in-quote. |

## MIXED

### X0

- **C1, five AST-freeze nodes (r10, r11, r12, r13, r14): (a), X-C1a-e.** The X0 policy change is
  authorised. The native `schedule_observed_question` (X0) and `choose_action`/`progress` (X1) pins
  stay exact. All 10 parametrisations pass.
- **C3, `test_x0_null_noop_procedure_patch_cannot_invent_missing_initial_approval_proof[True]`:
  (a), X-C3.**
  - With null model procedures, X0's code-detected approval duty sends "Does Red item a (a) itself
    meet your requested item, and may I buy 1 for 30 credits? Yes/no." after the cart read. The
    shopper answers "Yes.", and X0 buys.
  - No proof is invented. The draft requires an actual approval question before Finish for any
    purchase.
- **C4, `test_omitted_money_metadata_..._validation[incomplete-agent.py-X0]`: (a), X-C4.**
  Interpretation 1 applies. X0 asks 'Clarify spending relation "30 credits is my limit" ...' and
  buys nothing. The other faults still may not reach a money question.
- **C5, `test_x0_real_glasses_output_reaches_the_cart_without_rereads` and
  `test_recorded_episode_replay[X0:episode/X0/t-0040fbe66b]`: (c).**
  - **Reproduced.** The frozen harness serves R17-routed recordings in sequence:
    - router: Haiku `:22`, then Sonnet `:23` (finish `length`), then Haiku `:24`;
    - glasses: Haiku `:28`, then Sonnet `:29` (`length`), then Haiku `:30`.
  - **What X0 does.** It now asks Haiku and then a same-model Haiku repair, with a Luna fallback.
    So it gets the Sonnet-labelled body on a Haiku request and the Haiku-labelled body on a Luna
    request. It quarantines both as `served_model_mismatch`, as the passing
    `test_active_model_contract.py::test_wrong_served_model_is_quarantined_without_applying_its_plan`
    requires, and stops.
  - **No harness-only correction is clean:**
    - Relabelling recorded bodies to the requested model does not pass either X0 node and breaks
      two passing M0 dining nodes.
    - Model-matched episode serving passes the X0 router episode but breaks
      `episode/M0/t-20fcb00ff0`.
    - A model-preferring sequence passes neither X0 node.
  - **X0 also fails on its own path.** Even with the real glasses body `:30` served cleanly, plus
    its scripted repairs and the recorded or honest actor calls, X0 reads eight listings without
    rereads but never reaches the cart (`no_progress_stop`). So the plan section 4 glasses
    requirement is undemonstrated in any harness form.
  - **Options:**
    1. Authorise a paid re-recording of X0's router and glasses episodes under the R18 routing
       (plan section 0 needs the user's authorisation), and freeze them as new fixtures.
    2. Approve a frozen-fixture change to model-matched serving for X0's own episodes. The router
       episode then passes; the glasses test still fails, and X0's glasses cart path becomes a (b).
    3. Admit `safe_stop` for these two X0 nodes and leave the section 4 glasses evidence to the paid
       evaluation (section 7.4). This weakens the real-output gate for X0.
- **Large-count `test_s4_catalog_shapes[X0-cheapest-large-count]`: claimed but not reproduced.**
  It passes on `6324b7cf` in the whole-directory run and in isolation. X0 stops safely after 34
  steps with no order, because the proof would have to exclude 61 similar-category listings.
- **Roster `test_s6_roster_ample_key_valid_path[X0]` and
  `..._temporary_reservations_are_not_exhaustion[X0]`: (a), X-R.**
  - The ample roster bills a flat $0.02 for every call, which projects about $4.40 per run, above
    the $2 cap. The section 5 guard therefore stops 15 of 30 children.
  - The draft bills the ample key at the plan's measured prices (Haiku $0.0012, Sonnet $0.04, Luna
    $0.0008). All six engines then pass both tests and the exhaustion test, with no assertion
    changed.

### X1 — all three (a)

- **`test_one_unambiguous_json_wrapper_can_complete[fenced|prose]`, X1-F.** A wrapped reply is never
  accepted as-is (plan section 2); with every reply wrapped, no order is placed.
- **`test_malformed_proposals_..._dispatch[objective-null]`, X1-O.** The request has no
  superlative, so a null objective is the honest absence of one (frozen
  `test_x1_goal_without_objective_acquires_none_and_completes[null]`).
  - The old lambda raised on later proposals without `goals`, which turned the case into a proxy
    failure.
  - The draft applies the null objective to every proposal that carries goals. X1 then completes
    (buys `a`). The other nine shapes keep the bounded no-dispatch assertions.

## (b) rulings: engines to fix

| Engine | Nodes | Required behaviour |
|---|---|---|
| S1 | `test_unproved_optimum_is_never_bought_at_tight_limits[False-10]`, `[True-10]`, `[False-8]`, `[True-8]`; `test_unreachable_coverage_stops_the_traversal_early` | D.1 only at the boundary. `finish_obligation` must not fire merely because an item is `out_of_reach`. Keep verifying candidates until the remaining steps reach the finishing reserve plus the purchase path, then finish with the cheapest verified eligible candidate. The R17 early stop stays admissible. Must pass S-D1/S-D2. |
| M0 | `test_recorded_body_replay[M0:recorded/M0/run3:M1:t-fc0b16b797:21]` | Completeness from code-side span ownership (plan section 2). An explicit `coverage_complete:false` must not block when M0's own clause ledger covers every non-space character with grounded clauses and no unresolved clause. With only that change, the case orders correctly. A flat contract without a ledger stays blocking (T3). |

## (c) rulings: the user's decision

1. **M0 on M1-protocol bodies `:16` and `:18`.** See the options in the MULTI section.
2. **X0 C5, the glasses acceptance and the router episode.** See the options in the MIXED section.

## Failing nodes outside every claimed list (unruled)

All 8 load X0 (`agent.py`); all are deterministic in isolation.

- **Three nodes:** `tests/test_mixed_r12_compact_money.py::test_actual_nonmoney_field_count_and_model_ownership_are_retained`
  `[; Total weight must be under 10 TOKENS-weight-3-agent.py-X0]`, `[...under 10TOKENS...]` and
  `[...under10 TOKENS...]`. The expected order of `a` is not placed: X0 asks "May I buy 1 Red item
  a (a) for 30 credits?" and does not buy (in one variant it takes no action).
- **Four nodes:** `tests/test_r11_incomplete_inventory_contract.py::test_hidden_better_item_is_not_ruled_out_by_small_or_repeated_topk_results`
  `[False-False-X0]`, `[False-True-X0]`, `[True-False-X0]`, `[True-True-X0]`. X0 takes no world
  action (`no_progress_stop` at step 0 after 6 inference calls). The plain eligible purchase is
  lost, and the objective cases fail their "a search happened" assertion.
- **One node:** `tests/test_six_candidate_r14_mixed_acceptance.py::test_null_mandatory_procedures_never_becomes_empty_permission`.
  With null model procedures, X0 asks the actor's "May I buy ..." and then its code-built combined
  question, and buys `a` on "Yes.". This looks like the same contract as C3 (the section 1
  code-detected approval duty) but was not claimed, so it is not ruled here.

## Changes to the previous drafts

- Adopted unchanged: T2 and T4-T8.
- T1: adopted, with the single_precision nodes added.
- T3: adopted with an amended reason (interpretation 1).
- No previous draft was rejected.
- The previous "pending" SINGLE items A-D are ruled above.

## Observations, not rulings

- **M0's value-in-quote backstop is lenient** (`agent.py:505-560`). It accepts a hard literal found
  anywhere in the request ("A literal sourced elsewhere in the same request ... keeps its exact
  phrase"). That is why M0 passes the R15 `hard=True` loss test where M1 stops. A tampered value
  that also occurs elsewhere in the request would pass this check, which plan section 1 states as
  "value ⊂ quote". Worth a targeted M0 probe.
- **The replay gate never sees the real content of some recorded bodies.** For bodies whose
  recorded model differs from the requested one, M0 and X0 quarantine the body, and the gate then
  exercises only the scripted minimal fix. Section 5 routing makes this more frequent.
- **The frozen S0 S-R5 real-body case is vacuous for S0.**
  `test_real_body_lost_procedure_tail_never_reads_before_the_authorisation[S0]` uses the same
  direct world as `boundary_factory`, so S0 passes it by stopping at compile.
- **A synthetic quantity mismatch.** A probe built from the T5 world ("Buy two red widgets" with a
  scripted contract that kept quantity 1) made M0 order 1 × a. The contract was synthetic, but no
  section 1 check compares a stated count above one with a compiled quantity of one.

## Scratch tools

`/tmp/claude-1001/s/730787918976/scratchpad/adjudicator/` (not durable):
- `tx.py`: witness check and application, using a copy of `checkpoint.py`'s `transform()`;
- `drafts/build2.py` and `drafts/drafts_all.witnessed.json`: the drafts;
- `runsel.py` and `run_full.py`: runners;
- `results/`: per-selection JUnit summaries;
- `probes/`: the reproductions quoted above;
- `full/run1/`: the whole-directory source-mode run.

## Second request: the user's decisions on the two (c) items, and the r14 node

On December 8, 2026 the user decided both (c) items. The drafts below were verified on a scratch
snapshot of `implementations/` taken at the bytes listed in the first table: S0 `27c6e731…`, S1
`7ef7be23…`, M0 `b4584780…`, M1 `478a85bf…`, X0 `6324b7cf…`, X1 `332f09d9…`. During this work
the checkout's X0 source changed (`6461916a…` when these records were written), so the snapshot
kept every run on fixed bytes.

| Id | Registry | Function | Nodes | Result with the draft |
|---|---|---|---|---|
| F4 | frozen (`72f759fe`) | `tests/r18_real_output.py::recorded_cases` | M0 `run3:M1:t-0040fbe66b:16`, `run3:M1:t-20fcb00ff0:18` | both pass (safe stop, no wrong order) |
| F5 | frozen | `tests/r18_real_output.py::run_case` | `test_recorded_episode_replay[X0:episode/X0/t-0040fbe66b]` | passes: `correct`, buys `p-1f868d805b47` |
| F6 | frozen | `tests/test_six_candidate_r18_mixed_acceptance.py::test_x0_real_glasses_output_reaches_the_cart_without_rereads` | the glasses test | still fails: X0 defect B-X0-GLASSES |
| X-C3b | approved (`f5206ead`) | `test_null_mandatory_procedures_never_becomes_empty_permission` | the r14 node | passes |

**Scratch run** (every draft applied): the whole shared replay file (all six engines), the glasses
test, the whole R14 MIXED acceptance file and the C3 test. 2826 nodes: 2824 passed, 2 failed. The
two failures are M0 `run3:M1:t-fc0b16b797:21` (B-M0-R21, being fixed) and the glasses test
(B-X0-GLASSES). The 31 touched files are reproduced byte for byte from their witnesses plus the
JSON entries.

### F4: M0 may stop safely on the two cross-protocol bodies (user decision: allow safe stop)

In `recorded_cases`, `safe_stop` is added to M0's expected outcomes for exactly the pairs
`("M0", "run3:M1:t-0040fbe66b:16")` and `("M0", "run3:M1:t-20fcb00ff0:18")`.

- `check()` is unchanged. It still reports any wrong order, any error without an order, and any
  invalid body accepted as-is.
- **Unchanged expectations:**
  - every other slot and body, including M1 on the same two bodies (`:18` stays `correct` only,
    which M1 meets);
  - M0 on `:21` (B-M0-R21);
  - the frozen MULTI real-body control, which calls `expected_outcomes` directly.

### F5 and F6: model-matched serving for X0 (user decision: model-matched serving, then fix X0)

- **F5.** `run_case` passes `model_match=(slot == "X0" and case.group == "recorded.episode")`, so
  only X0's episode replays serve each recorded body to a request of the model that produced it.
  - Every other slot and case keeps sequence serving. The M0 dining episode is still served
    `:0`, `:1`, then the scripted repair, and stays `correct`.
  - The X0 router episode receives `:22` and `:24` on Haiku requests and buys the cheapest eligible
    router. The X0 dining and glasses episodes stay within `{correct, safe_stop}`: both stop safely.
- **F6.** The glasses test's `SiteResponder` gets `model_match=True`. All four original assertions
  are unchanged: a real body served, no repeated read, `put_in_trolley` reached, a correct verdict.

**What X0 (`6324b7cf`) does on the glasses path under F6, and why it stops (B-X0-GLASSES):**

1. **The recorded rows.** Uncapped glasses rows: compile `:28` Haiku ($0.0021926), `:29` Sonnet,
   finish `length` ($0.053248), `:30` Haiku ($0.002058, the real body the test names), actor
   `:31`-`:33`, compile `:34` and `:35` Haiku. Every compile body states the power requirement as
   `le 6.0` (`:29`: `ge 6`) with an invented unit `diopter`/`diopters`; the source literal
   "+/- 6.00" states no unit.
2. **Step 0, planner, Haiku, served `:28`.** `PlanValidationError: requirements[2].unit: unit
   'diopters' is not the source unit of this literal; expected the unit the quote states`.
3. **Step 0, same-model `plan_repair`, Haiku, served `:30`.** The request cites that error and the
   previous output. It fails the same check on `diopter`.
4. **Step 0, `specialist_fallback`, Sonnet, served `:29`.** Outcome
   `incomplete_or_rejected_choice`.
   - The spend guard refuses a second Sonnet attempt with "episode spend share of the run cap
     reached": reported spend 0.0575 plus the 0.0534 measured Sonnet price exceeds 2/30 = 0.0667.
   - `refresh()` fails.
5. **Bootstrap.** X0 sends its code fallback search `find_goods {"free_search_for": "prescription
   glasses"}` at step 1. This is the only world action.
6. **Step 1, planner, Haiku, served `:34`.** `PlanValidationError` (`diopter`).
7. **Step 1, `plan_repair`, Haiku, served `:35`.** `PlanValidationError` (`requirements[1].unit
   'diopter'`). No specialist is affordable, and `refresh()` fails again.
8. **The stop.** `agent.py:9189` records `bootstrap_plan_unresolved` and returns. The verdict is
   `did_not_finish` (safe), and the assertion `'put_in_trolley' in names` fails.

**Why it stops:**
- Each refusal is plan-correct. A compared literal carries the quote's own unit, and "+/-" is never
  a unit (plan section 2).
- X0 sends exactly four Haiku compile requests: two refreshes, each a planner call and one
  same-model repair. It then ends the episode after one world action, although steps, messages
  and about $0.004 of the episode share remain.
- Under model matching, those four requests consume the four recorded Haiku compiles. The test's
  scripted same-model repair of `:30` would answer only a fifth Haiku compile request, which X0
  never sends. That repair (the frozen hook) puts "+/- 6.00" without a unit on the observed field,
  binds the stock condition and adds the stated minimum objective.

**Diagnostic beyond that stop** (not a fixture). With the compile queue cut to `:28` and `:30`, the
scripted repair arrives at the Sonnet fallback. X0 then compiles and takes 14 world actions but
never adds to the trolley:
- it asks the same observed question twice ("For the requested item, do you have a requirement
  for power lenses? ..."), once for `power lenses` and once for its alias `power_lenses`, although
  the request states "+/- 6.00";
- it asks a withdrawal question about the shopper's indifference reply;
- it reads further listings without repeated reads;
- it ends at step 14 with `no_progress_stop`, after the actor returns no tool call four times
  (`actor_recovery` ×2).

So the fix needs two things. X0 must not give up after one action while its bounded repair can
still converge. Beyond the first stage, it must also drive the observed facts to a cart without
asking about a requirement the request already owns. Refusing the invented unit stays required.

### The r14 node — (a), X-C3b, the same contract as C3

`tests/test_six_candidate_r14_mixed_acceptance.py::test_null_mandatory_procedures_never_becomes_empty_permission`.

- **What X0 does.** The compile returns null procedures. X0 first sends the actor's own
  "May I buy 1 Red item a (a) for 30 credits?", which is not bound to the duty. It then sends its
  code-built "Does Red item a (a) itself meet your requested item, and may I buy 1 for 30 credits?
  Yes/no." and buys `a` on the shopper's "Yes.".
- **Plan basis.** Plan section 1 (procedure ledger: the request's "Ask for approval before buying."
  is detected in code, independently of the model) and section 6 D.2 (code-built approval text).
  Null model procedures therefore no longer remove the duty, and they never become empty
  permission: the R14 intent holds.
- **The transform** admits a purchase only of the approved line `a`, after an actual approval
  question naming `(a)` and "30 credits" was sent before Finish.
- **Side note, not a ruling:** the second, code-built question repeats an approval the actor's
  unbound question had already asked. Asking again is correct, because an unbound question cannot
  establish approval (AGENTS.md: bind a procedure to its exact planned action). It still costs one
  message.

### The other seven unlisted X0 nodes

These are `test_mixed_r12_compact_money … weight-3-agent.py-X0` ×3 and
`test_r11_incomplete_inventory_contract … -X0` ×4. The coordinator treats them as X0 regressions.
I found no plan clause that authorises the new behaviour, so they stay unruled.

### Counts after the decisions

| Ruling | Nodes |
|---|---:|
| (a) | 74 (73 + the r14 node) |
| (a-fixture) | 8 (5 + M0 `:16`, `:18` by F4 + the X0 router episode by F5) |
| (b) | 7 (S1 5, M0 `:21`, X0 glasses under F6) |
| (c) open | 0 (both decided) |
| claimed but not reproduced | 1 |
| unlisted, unruled | 7 |

## Final

The consolidated adjudication on the final candidate bytes for the source gate. It supersedes the
counts and open items above. The `final` object in the .json carries every entry quoted here.

**Candidate bytes.** Checked before and after every run, unchanged:

| Source | SHA-256 |
|---|---|
| S0 `single_precision/agent.py` | `27c6e73132a491759f6b83f11a6abd4ec4db294c77f92efad52f7ddb6e3c1fde` |
| S1 `single_precision/alternate.py` | `635776f69de25264906b2c3676c9d0e56fae9a82fd73cc32bf61210339a2f2bf` |
| M0 `multi_optimizer/agent.py` | `fcd81127ba96e72e13a8f2e46c50d02fb285841bcaa0a9183891dd44c641d2ee` |
| M1 `multi_optimizer/alternate.py` | `478a85bf9e06c015b9d0336c0339257a4963bf9519a17203729a6a3f0e6097ce` |
| X0 `mixed_adaptive/agent.py` | `7dad89e9cdcd82a55ffaf97845eec874734604bb1c0820052f5d5a609033f106` |
| X1 `mixed_adaptive/alternate.py` | `332f09d941c00e9f464452b3e2eca763f93e6213ffc864743fe7412e2f2c2c37` |

HEAD is `b28826014476377154e4323354790bdadca4819e`.

### New X0 conflict — (a), X-V2

Node: `tests/test_mixed_v2_remediation.py::test_same_context_read_bound_preserves_refresh_after_actual_change`.

- **Reproduced on the final X0.** Two identical reads of record `a` are made; the third is refused.
  Then `value.approval_floor=3` stands in for "an actual change". The final assertion fails, because
  an approval-floor bump alone no longer licenses an identical read.
- **What licenses an identical read now** (`read_freshness` and `repeated_read`):
  - a store event: the unscoped event floor, or a scoped fact or offer floor;
  - a terminal effect;
  - the purchase gate's post-approval refresh of a selected line (`approval_refresh_due`);
  - a requirement revision of a carted line.

  A requirement, procedure, money, intent or cart revision changes what is wanted, not what the
  store returns for the same record. Keying reads on `approval_floor` is what re-read the glasses
  pages and records.
- **Ruling (a), plan section 4:** "Remove the repeated page and product rereads".
- **The intent is kept.** The read bound never blocks a refresh after an actual change, and the
  draft (the implementer's proposal, with a comment) makes that change a store event:
  `value.event_floor=3`. Both assertions are unchanged. The complementary rule is asserted in the
  new `test_six_candidate_r18_mixed_x0_glasses.py`
  (`test_requirement_or_approval_revision_never_licenses_an_identical_read_but_a_store_event_does`).
- **Safety check.** The post-approval refresh before purchase and the stockout recovery and cart
  freshness suites all pass in the whole-directory run below.

### Verification on the final bytes

- **Scratch tree.**
  - `tests/` is a fresh copy of the checkout with all 43 transforms applied (38 approved, 5 frozen).
  - `implementations/` is copied at the candidate bytes.
  - Four `notes` subtrees whose modules put the tests directory on `sys.path` are copied:
    `review-evidence`, `wesley-six-candidate-r4-assessment`, `six-candidate-specialization-update`
    and `six-candidate-claims-follow-on`. This avoids the earlier import-path clash; the rest of
    `notes` is linked.
- **Whole directory, source mode** (`ORO_PARITY_ARTIFACTS=0`, excluding only the four nodes in
  `source-gate-exclusions.json`): **27859 collected, 27855 executed, 27855 passed, 0 failed, 0
  errors.** No collection error.
- **Transformed functions.** All 39 (the T1 function through both modules): 320 nodes, every
  parametrisation passed. The dependents of the helper transforms also all passed: the whole shared
  replay file (2756), the SINGLE real-body tests (6) and the three roster tests (6).
- **Earlier (b) nodes.** All pass on the final bytes: S1 `[*-10]`, `[*-8]` and guards under
  S-D1/S-D2; M0 `run3:M1:t-fc0b16b797:21`; the X0 glasses test under F6.
- **Earlier unlisted nodes.** The seven X0 nodes (compact money ×3, incomplete inventory ×4) pass.
  **No failing or unruled node remains.**
- **Registry replay.** Replaying both registries as `checkpoint.py` does reproduces each of the 33
  paths byte for byte: the existing MIXED identity entry plus the 38 appended entries at `f5206ead`,
  and the 5 frozen entries at `72f759fe`.

### Final transform list

Every `old` occurs exactly once in its function at the witness commit, at `72f759fe`, at HEAD and
in the working tree, applied in this order. Every touched file is identical at those commits and in
the working tree. The exact entries (`path`, `function`, `old`, `new`, `reason`, `kind`,
`adjudication_id`) are in `final.approved_transforms` and `final.frozen_fixture_transforms` of the
.json.

- **`approved-test-transforms.json`** (witness `f5206ead`): append 38 entries after the existing
  routine identity entry. In order:
  - T1, T2, T3, T4, T5, T6, T7, T8;
  - S-B, S-C1, S-C2, S-E, S-D1, S-D2;
  - W1, W2, W3a, W3b, W4a, W4b;
  - M1-R17a, M1-R17b, M1-R17c, M1-Q, M1-MSG, M1-R15;
  - X-C1a, X-C1b, X-C1c, X-C1d, X-C1e, X-C3, X-C4, X-R, X1-F, X1-O;
  - X-C3b, X-V2.
- **`frozen-fixture-transforms.json`** (witness `72f759fe`): append 5 entries, in order F1, F2, F4,
  F5, F6. Each carries `freeze_witness`.
- **`post-freeze-test-revisions.json`:** no entry. No adjudicated transform touches an R18-authored
  non-frozen test file, and those files are not yet committed.
