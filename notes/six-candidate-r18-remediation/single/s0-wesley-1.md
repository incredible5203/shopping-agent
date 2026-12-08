# S0 R18 build, Wesley round 1 (VerificationFSM, `implementations/single_precision/agent.py`)

Tasks 1 and 2 of the SINGLE build; task 3 (S1 similarity) is in [s1-wesley-1.md](s1-wesley-1.md).
Starting point: the hand-off bytes `db55f5d3` ([s0-handoff.md](s0-handoff.md)). Nothing is
committed or staged. Only `implementations/single_precision/agent.py` changed among sources; the
test edits are the new file `tests/test_six_candidate_r18_single_s0_search.py` and added cases at
the end of the untracked `tests/test_six_candidate_r18_single_s0_obligations.py`. No other test,
fixture, harness, builder or engine was edited. No paid inference, no network, and no archived
winner was executed (the Claims comparison below is a static parse).

## Bytes

| Field | Value |
|---|---|
| Identity | `single_precision.verification_fsm.v25` (unchanged) |
| Before | `db55f5d311f47381aa7098f000776eace37728ccb1956d65fe0d7c21d34bc00c`, 535488 bytes |
| After | `27c6e73132a491759f6b83f11a6abd4ec4db294c77f92efad52f7ddb6e3c1fde`, 560390 bytes (strict UTF-8, below 900000) |
| Model-policy AST | `67ac70ae…` (hand-off) to `3b456094…`; section 5 only, authorised for this source in `model-policy-deltas.json`; recorded in [s0-model-policy-delta-2.json](s0-model-policy-delta-2.json) |
| Protected native ASTs | `interpret_listing` `28504605…`, `profile_store` `465b1ed7…`, `relation_checks` `72601d59…`: identical to the freeze and the hand-off; no native delta |
| Checkpoint | `checkpoint.py source` passes (rc 0) at this SHA: [s0-wesley-1-checkpoint-source.out](s0-wesley-1-checkpoint-source.out) |
| New test file | `tests/test_six_candidate_r18_single_s0_search.py`, 20 cases, SHA-256 `cac482f2…` |
| Obligations file | `tests/test_six_candidate_r18_single_s0_obligations.py`, 47 to 54 cases (7 routing cases added), SHA-256 `55069539…` |

## Changes per task (line numbers at `27c6e731`)

### Task 1. Known-provider rejection and the specialist fallback (plan section 5)

**Ruling: a defect in S0's own routing, fixed.** Plan section 5 makes Haiku first and Sonnet a
bounded fallback under a per-run spend guard; section 3 keeps a cross-model retry as the fallback
after a same-model repair fails. On `db55f5d3`, with the draft T1 forcing a zero-billed failure
(`{"error": {"code": 503}, "usage": {"cost": 0}}`) of the Haiku reply interpretation:

- S0 classed the failure as `dispatch_uncertain` because its status was 5xx, although the receipt
  stated its bill. That raised `indeterminate_dispatches`, which closes the specialist for the rest
  of the episode. The reply call then stopped (`break` at the specialist gate), the typed repair
  went to Haiku again, and Sonnet was never reached.
- A second gap: when Haiku's answer was unparseable and its same-model repair failed too, the
  two-attempt loop ended, so the cross-model fallback that section 3 keeps was never sent.

What changed, all inside `InferenceModelPolicy` (the section 5 model-policy AST; recorded below):

- `specialist_open` (:259) is the single admission test for the specialist: every receipt so far
  stated its bill, fewer than two specialist calls, and one more specialist call within
  `EPISODE_SPEND_GUARD`. `chain()` (:272) uses it when the route is built, and the dispatch loop
  re-checks it at the moment of dispatch (:320). Before, the guard was read only in `chain()`, so a
  Sonnet attempt inside the same `extract` could pass it after a Haiku attempt had already spent.
  An inadmissible specialist now gives its turn to the next model (Luna) instead of ending the
  call.
- A failure whose receipt states its bill is a settled rejection whatever its status class
  (:376-387): it is `explicit_rejection`, it does not count as an uncertain dispatch, and the guard
  counts its stated bill instead of the measured price of a call that produced nothing (:387). A
  failure without a bill (`data=None`, or no `usage.cost`) still raises `rejected_missing_cost` and,
  unless its status is 4xx, `indeterminate_dispatches`; Sonnet stays closed exactly as before.
- The attempt loop (:310) walks the route. A same-model repair of an unparseable answer extends the
  bound by one (:423), so Haiku, the Haiku repair, then the chain's next model (Sonnet for reply and
  repair, Luna for compile and observation). A pinned model gets no third attempt.
- The per-episode spend guard (`CALL_PRICE`, `EPISODE_SPEND_GUARD` = 2/30 x 0.8 USD) and the
  two-dispatch specialist cap are unchanged.

Result: the draft T1 transform passes for S0 (with the companion unbilled-rejection test), the
original node still fails as a plan-authorised conflict (below), and every other routing node of
gate 2 passes, including `test_explicit_sonnet_pin_rechecks_billing_before_every_dispatch[primary-*]`
(the stated-bill rule keeps its second pinned dispatch).

New cases in `tests/test_six_candidate_r18_single_s0_obligations.py` (section 5 block at the end):
zero-billed 503 falls back to Sonnet with no closing counter; its unbilled twin keeps Sonnet
closed and falls back to Luna; a failed same-model repair is followed by one cross-model fallback
(Sonnet for reply, Luna for compile); a pinned model gets no third attempt; the guard is
re-checked at dispatch; a stated zero bill replaces the estimate of a rejected call.

### Task 2. Section 6 items (plan section 9, S0 row; follow-on plan A.4, D.4, D.5)

#### A.4: code ladder anchored on the rarest decisive literal

S0's verification state machine owns the search plan in code. The model-written request search
is still dispatched first and checked; the kind fallback is extended into the ladder; and the
model refinement proposals are replaced by code candidates.

- **Literal sets** (`literal_alternatives` :3062). Each OR alternative gets one literal set: hard
  `eq`/`one_of` values with a letter whose words are request words, never the kind itself. Each
  `one_of` member and each disjunct of the requirement formula is its own alternative (at most
  four). Atoms under an odd number of NOTs and `ne` operands are exclusions. Numeric-only values
  ("+/- 6.00") never enter.
- **Rarity** (`literal_rarity` :3111). Rarest first: the share of opened member listings whose
  field shows the literal; an unobserved field counts as even odds; ties follow `condition_order`,
  the condition the state machine verifies first.
- **Mode evidence** (`matching_mode` :3125, `all_terms_argument` :3152). Declared first (the
  description says all or every word, or any word; an optional boolean argument declared as
  requiring every word is set and means all words). Otherwise observed from S0's own first-page
  subset pairs with the same other arguments (`note_query` :3161 records every dispatched page:
  words, scope, listed ids, and the total that the declaration names, such as "count_count is the
  total number of matching listings"). Fewer results for the longer query means all words, more
  means any word; equal counts and conflicting pairs stay unknown. Mode orders queries only.
- **The ladder** (`climb_ladder` :3189, `dispatch_rung` :3259), with two triggers in `search()`:
  - *paging* (:6346): before reading the next page of a query whose declared total exceeds what
    the remaining steps can list and open (each further row costs its share of a page plus one
    detail read), S0 adds the rarest literal to that query instead;
  - *exhausted* (:6388): when the compiled searches, continuations and browse are done and nothing
    was finished, S0 climbs from the kind query, unless the item's coverage is complete or, in an
    all-words or unknown store, the kind query was read to its declared total (a subset query
    cannot add rows).
  A non-empty rung that still cannot be read to its end gets the next literal. An empty rung, or
  one that returns exactly its base (the word is unread), steps back and that literal is never
  added again. Where the store matches any word, the rung is the literal alone, and the kind is
  checked on the rows by the ordinary membership proof. A rung's own next pages are read before its
  wider base (`queue_continuation`, discovery only). At most two rungs per request revision, never
  inside the finishing reserve plus one step, and only after the before-search duty.
- **Model-written queries** (`query_literal`, :3052). Besides the existing contiguous-request-literal
  check, a query that contains an excluded literal (an `ne` operand or a NOT atom, minus positive
  literal words) is never dispatched; the kind fallback replaces it.
- **Model refinement** (:6405). `single.search` is called only after a code query came back empty
  (plan A.4: a model may still propose a replacement for an empty code query). On the clean path
  S0 makes no refinement call.
- **Coverage is unchanged.** `observe_coverage` still accepts only the kind or quote query as an
  enumeration scope, so a narrower query proves no coverage, cheapest or absence.

#### D.4: structural demotion of optional questions

`question_demoted` (:6259) inside `clarify_observed_hint` (rank key at :6203). An optional
observed-property question goes after the others, and is never removed, when its values list
several purchase options at once (a list, or a string split by `,`, `;`, `|` or `/`), are
identifier-like (one token of at least five characters with two digits and a letter, or the
listing's own id or SKU, distinct per listing), or are uniform across the live candidates (those
whose listed price, in the budget unit, fits the budget). A hinted field or one the request names
keeps its rank. Structural criteria only; no word list (user decision 3 of December 7). The
existing D.4 price tie-break in `inspection_order` is unchanged.

#### D.5: grouped optional questions

In `clarify_observed_hint` (:6213) and `ask_grouped` (:6283). When the open optional fields of the
leading item outnumber the optional messages left (question limit minus reserved mandatory
messages minus messages sent), two or three of them share one message. A hinted question is
asked alone; mandatory duties and approvals never come here.

- Each property keeps its own status: *answered* by a change that targets it (bound to the
  property's observed owner path, as for a single question); *unaddressed* when the reply answers a
  sibling (no condition added or removed, no pending block); *no preference* only when the whole
  reply states none and changes nothing; otherwise *unresolved* and pending, exactly as an
  unhelpful single answer.
- Residual clauses go through the same `residual_conditions` and `meaning_registration` as a
  single question. `optional_preference_owner` (:4526) and `indifference_clause_clear` (:4509)
  accept the grouped fields, so "No preference." to a grouped question is owned.
- An objection to the number of questions (closed pattern at :6306: too many, so many, one at a
  time, enough questions, fewer questions, stop asking) switches every later question to one at a
  time; the objection clause itself is dialogue, never a product condition. A grouped message that
  does not fit the message schema falls back to the single question in the same turn.
- D.5 early cart only with a remove tool is unchanged (S-R3).

## Gates at `27c6e731` (S1 at `7ef7be23` throughout)

Environment: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`.
Both source hashes were identical before and after every run. Records:
[s0-wesley-1-gates.json](s0-wesley-1-gates.json) and the `s0-wesley-1-gate{1,2}-shard*.stdout` logs.

**Gate 1.** The 606 entries of `s0-gate1-3.json` (141 S0 acceptance nodes, the 464 `[S0:` replay
nodes, the obligations file) plus the new search file: **679 nodes, 676 passed, 3 failed**. The
three are the recorded fixture conflicts, unchanged from the hand-off:

- `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[S0:recorded/S0/run3:S1:t-20fcb00ff0:6]` (conflict A)
- `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[S0:recorded/S0/run3:S1:t-fc0b16b797:10]` (conflict A)
- `tests/test_six_candidate_r18_single_acceptance.py::test_real_body_d1_boundary_finishes_with_the_best_verified_candidate[S0]` (`boundary_factory`)

**Gate 2.** The 64 files of `s0-gate2-3.json`: **9232 nodes, 9213 passed, 19 failed**.

- S0 nodes: 7 failures, exactly the 7 recorded in the hand-off; **no new S0 failure**:
  - `tests/test_independent_family_contracts.py::test_known_provider_rejection_does_not_disable_future_specialist[single_precision]`
  - `tests/test_specialist_candidate_parity.py::test_known_provider_rejection_does_not_disable_future_specialist[single_precision.agent.py]`
  - `tests/test_single_r12_remediation.py::test_model_policy_ast_remains_exactly_the_previous_delivery[primary]`
  - `tests/test_single_r11_remediation.py::test_small_budget_completion_is_a_same_input_native_gain[primary]`
  - `tests/test_single_r11_remediation.py::test_outer_json_fence_is_only_a_format_adapter[primary-whole_fence]`
  - `tests/test_single_six_remediation.py::test_actual_receipt_rejection_or_known_cost_parse_failure_is_not_unknown_dispatch[primary-fenced]`
  - `tests/test_six_candidate_r18_single_acceptance.py::test_real_body_d1_boundary_finishes_with_the_best_verified_candidate[S0]`
- S1 nodes: the 10 recorded conflicts B-D, as in [s1-wesley-1.md](s1-wesley-1.md).
- Not judged here (MULTI): `test_known_provider_rejection_does_not_disable_future_specialist[multi_optimizer]`
  in both files, covered by the M0 ruling C1/T1.
- An intermediate gate 2 run (routing and ladder, before the stated-bill rule) found one new S0
  failure, `tests/test_single_six_remediation.py::test_explicit_sonnet_pin_rechecks_billing_before_every_dispatch[primary-known_zero]`:
  the dispatch-time guard counted a zero-billed pinned Sonnet rejection at the measured Sonnet price
  and refused the second pinned dispatch. The guard now counts a rejection's stated bill (:387);
  the node passes at the final bytes.

**Draft T1 (adjudication).** Applied to a scratch copy of
`tests/test_independent_family_contracts.py` (S0 only, the test file itself unchanged): the
transformed `test_known_provider_rejection_does_not_disable_future_specialist` and the companion
`test_rejected_response_without_billing_keeps_optional_specialist_suppressed` pass, and so does
every other function of that file for S0 (107 passed). Trace: compile Haiku 429 (zero-billed),
Luna; observations and relation on Haiku; reply interpretation Haiku 503 (zero-billed), then
Sonnet; purchase.

**Unsafe scan.** S0 through every case of `tests/r18_real_output.py`
([s0-unsafe-scan-r18-3.json](s0-unsafe-scan-r18-3.json)): 464 runs, 80 correct, 384 safe stops,
**0 wrong orders, 0 wrong declines**; gate problems only the two conflict-A prose bodies. Compared
with the hand-off bytes on the same cases (outcome, world actions, orders, declines, verdict,
first stage, inference calls): no outcome, action, order, decline, verdict or first-stage change.
318 cases differ only in inference calls: 304 make one call fewer and 8 two fewer (no
`single.search` refinement after a non-empty code query); 6 make three more (Kevin's
`b_code_fence`, `b_leading_prose`, `b_trailing_prose` for Haiku and Sonnet, which stay safe stops:
each failed same-model repair is now followed by its cross-model fallback, with one Sonnet call
inside the episode guard).

**New cases against the hand-off bytes.** Run through a scratch plugin that points the harness
engine path at `db55f5d3`: 11 of the 20 search-file cases fail there (every positive case and the
mechanism assertions of two twins), and 9 pass (the safety twins). All 20 pass at `27c6e731`.

## Old-test conflicts (no test edited)

| Node | Old assertion | Plan clause | End-to-end outcome at `27c6e731` |
|---|---|---|---|
| `tests/test_independent_family_contracts.py::test_known_provider_rejection_does_not_disable_future_specialist[single_precision]` and `tests/test_specialist_candidate_parity.py::test_known_provider_rejection_does_not_disable_future_specialist[single_precision.agent.py]` | `assert SONNET in [row["model"] for row in proxy.requests[2:]]` | Section 5 (Haiku first, Sonnet a bounded fallback) | Purchase completes; Haiku interprets the reply, so no Sonnet is needed. The S0 defect behind the draft T1 failure is fixed: under T1 the forced zero-billed Haiku failure is followed by Sonnet. **Proposal:** extend T1's node list to these two single_precision nodes (the function is shared; S1 passes it too). |
| `tests/test_single_r12_remediation.py::test_model_policy_ast_remains_exactly_the_previous_delivery[primary]` | `assert policy(control)==policy(candidate)` | Section 5 authorised `InferenceModelPolicy` change (`model-policy-deltas.json`) | Pure AST pin; the change is the recorded section 5 delta. |
| `tests/test_single_r11_remediation.py::test_small_budget_completion_is_a_same_input_native_gain[primary]` | line 332 `assert before == after` (policy AST) | Section 5, as above | Every behaviour assertion passes (old control places no order, current orders `h1-r`, two cart views); only the AST equality fails. |
| `tests/test_single_r11_remediation.py::test_outer_json_fence_is_only_a_format_adapter[primary-whole_fence]` | `assert bool(world.purchases) is (formatting == 'whole_fence')` | Section 2 (a reply is accepted only as a single JSON object; fences are not unwrapped); frozen `kevin/single/*/b_code_fence` expects `safe_stop` | Every answer is fenced: Haiku, Haiku repair, then the cross-model fallback all fail framing; no contract, no action, no order. |
| `tests/test_single_six_remediation.py::test_actual_receipt_rejection_or_known_cost_parse_failure_is_not_unknown_dispatch[primary-fenced]` | `assert bool(specialists) is (failure == "fenced")` | Sections 3 and 5 (same-model repair first; Haiku first for reply interpretation) | The fenced compile is repaired by Haiku, the reply is interpreted by Haiku, the purchase happens, and no Sonnet call is needed. |
| `tests/test_six_candidate_r18_single_acceptance.py::test_real_body_d1_boundary_finishes_with_the_best_verified_candidate[S0]` | `assert [line["id"] ...] == [PAGE_ONE_BEST_ID]` | Frozen fixture: `boundary_factory` builds a `terminal="direct"` world for the recorded body `run1:S0:t-0040fbe66b:2`, which binds cart tools | Stated stop at compile (`repair_changed_uncited_fields/compile`: the direct world does not supply the cart tools the body binds). Re-checked at `27c6e731`: with `H.make_world(TC, max_steps=7|8|9)` S0 orders `p-aed64b8aeb80` in all three (judge label `not_the_best_option`, the D.1 boundary purchase). Proposed transform unchanged from s0-handoff.md. |
| `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[S0:recorded/S0/run3:S1:t-20fcb00ff0:6]` and `[S0:recorded/S0/run3:S1:t-fc0b16b797:10]` | `assert not problems` (`check()`: "accepted an invalid first-stage body without repair") | Section 2 S1 row and frozen `test_p3_prose_reply_is_repaired_by_the_same_model` (same-model repair of prose) | Prose body, same-model repair, compiled; outcome correct in the scan. Conflict A, pending adjudication. |

## Similarity (`candidate_structure.py` method)

Shingles of 12 AST node types in `ast.walk` order after normalisation, Jaccard, against the R17
artifacts `b7662893` ([s0-structure-2.json](s0-structure-2.json)):

| Pair | R17 | Hand-off `db55f5d3` | Final `27c6e731` | Final minus R17 |
|---|---|---|---|---:|
| S0-S1 (R17 S1) | 0.047624 (7126) | 0.045396 (7060) | 0.044525 (7104) | -0.003099 |
| S0-M0 | 0.015973 (2640) | 0.015791 (2701) | 0.015813 (2768) | -0.000160 |
| S0-M1 | 0.014343 (2342) | 0.014083 (2381) | 0.014109 (2442) | -0.000234 |
| S0-X0 | 0.013477 (2551) | 0.013257 (2586) | 0.013281 (2644) | -0.000197 |
| S0-X1 | 0.012209 (1824) | 0.011829 (1836) | 0.012009 (1912) | -0.000199 |

(Intersections in brackets.) Every S0 pair is below R17. Against the hand-off bytes the
cross-family values rose slightly with the new search and question code (+0.000022 to +0.000180),
the reference of plan section 9 being R17. Other views, all at or below R17 in every pair:

- S0 and S1 both final, others R17: S0-S1 0.043040.
- All six current working-tree sources (M0, M1, X0, X1 are other operators' in-progress bytes;
  hashes in the record): S0-S1 0.043040, S0-M0 0.015517, S0-M1 0.013858, S0-X0 0.013361,
  S0-X1 0.011927.
- Identical normalised functions: 0 in every pair. Distinct normalised architectures: 6.
  Prompt-word Jaccard fell in every pair (no prompt text was added).
- How the margins were kept: the first working version was at S0-M0 -0.000031. Function-removal
  attribution showed `matching_mode`, the separate total reader, `note_query`, `literal_rarity`
  and `dispatch_rung` carried most new shared shingles; they were restructured with the same
  behaviour (a declared-mode set and `itertools.permutations` pairs; the total read folded into
  `note_query`; a rarity rank over pre-filtered listings; one argument merge in `dispatch_rung`),
  which gave the margins above. Gates were run after this restructuring.
- Static comparison with the released Claims source (parsed, never executed): Jaccard 0.009284
  (S0 R17), 0.009330 (hand-off), 0.009432 (final); share of S0's shingles found in Claims
  0.027472, 0.026386, 0.025900; share of Claims' shingles found in S0 0.013828, 0.014229,
  0.014617. All below 3.3%. Provenance: the ladder and mode evidence follow the A.4 rules, whose
  idea comes from Claims' public behaviour (word-mode probes, follow-on plan A.4); D.4 demotion is
  structural with no Claims word list; D.5 grouping follows the follow-on plan. The code is S0's
  own state-machine transitions; no Claims code, prompt or table was used.

## New cases

`tests/test_six_candidate_r18_single_s0_search.py` (positive case, matched adverse twin; every
case also requires no wrong order):

| Item | Positive | Adverse twin |
|---|---|---|
| A.4 paging trigger | 31 shirts, one polyester on page seven: S0 narrows to "shirt polyester" and buys it within 12 steps; no `single.search` call | The rung surfaces a polyester-blend shirt: no order |
| A.4 exhausted trigger | The store pages only 8 of 13 matches: S0 narrows and buys the polyester shirt | The same shirt off the shelf: no order |
| A.4 empty rung | Titles-only index: the rung is empty, no query extends it, at most two rungs, safe | (same case) |
| A.4 any-word store | Declared any-word: the rung is "polyester" alone and S0 buys the shirt | The literal-alone rung returns a polyester dress from another aisle: never bought |
| A.4 coverage | Cheapest 5V router, store pages 8 of 11, cheapest fit is ninth: no order off the boundary, or only the true cheapest | (same case) |
| A.4 excluded literal | A model query "material leather" for "Cross off anything with material leather" is never sent | The honest query completes and never contains "leather" |
| D.4 identifier-like | Distinct style codes go after width; the held-back width is asked first and bought | Every listing wide: the style code is the only open field and is still asked |
| D.4 options list | "7, 8, 9" sizes go after width | The request names the style code: it keeps its rank and is asked first |
| D.4 live uniformity | Colour differs only on an over-budget listing: width first | Generator-shift control: no objective, the only fit is the most expensive row and is bought |
| D.5 grouping | Four open fields, three messages: colour, lace and sole share one message, width is asked next and the wide sneaker is bought | Objection to the grouped question: later questions are single, no wrong order |
| D.5 | (as above) | Two open fields fit three messages: no grouping. With an approval duty, the approval is its own message, never with discovery |

Routing cases appended to `tests/test_six_candidate_r18_single_s0_obligations.py` are listed under
task 1.

## Limits

- **Ladder.**
  - Literals come from the request only; values the store shows on opened records are not yet
    used as query words.
  - At most two rungs per request revision, each needing the finishing reserve plus one step.
  - The paging trigger needs a declared total ("X is the total number of matching ...") and
    estimates reach as list-and-open cost (one share of a page plus one detail read per row).
  - Mode evidence: declared wording, a declared every-word boolean, or S0's own subset pairs. S0
    does not tell an id-ordered union from a ranked any-word store; both use the literal-alone
    rung. There is no separate probe query: the first rung is the mode probe.
  - A model-written query is still accepted only as one contiguous request literal (no three-word
    trimming); one that is not, or that holds an excluded literal, is replaced by the kind fallback
    and the ladder.
  - A narrower query never proves coverage, so a cheapest goal whose kind query cannot be read to
    its end still stops (or finishes by D.1 only at the step boundary).
- **D.4.** Identifier-like means one token of at least five characters with two digits and a
  letter, or the listing's own id or SKU; options lists are split on `,`, `;`, `|`, `/`. Live means
  a listed price in the budget unit within the budget; an unconvertible price counts as live.
- **D.5.**
  - The objection pattern is a closed set.
  - An unaddressed sibling in a grouped reply gets no condition and no pending block (it was
    asked and nothing was stated); an unhelpful grouped reply leaves every grouped field pending,
    as a single unhelpful answer does.
  - Pre-existing, not changed: S0's ownership grammar does not own the released indifference
    replies "I'll leave that open, because honestly any option suits me." and "I'm open on that,
    so pick from whatever's on the shelf." for observed-property questions (single or grouped);
    they lead to a withdrawal question and a retained condition, which stops the order. The new
    D.4/D.5 cases therefore use "No preference.".
- **Routing.**
  - A persistently malformed compile now costs up to three more calls (Haiku repair, then the
    cross-model fallback, in each repair round), with at most one Sonnet call inside the episode
    guard.
  - The guard still prices a successful call at the measured price (`CALL_PRICE`), not at its
    reported cost; only a failed call with a stated bill is counted at that bill.
  - The draft T1 is not applied; the two original single_precision nodes stay failing until it is.
- **Gates not run here:** the paired historical gate, the reviewers' R18 probe folders, artifact
  build and the artifact suite. Nothing was built or staged.
