# S1 R18 handoff (obligation graph)

S1 stays at the bytes the coordinator accepted on December 8, 2026. Following
the user's decision in f04c0ab3, the next step passes to Wesley. The similarity
restructuring was not done here; it is described as a proposal below.
Adjudication of conflicts A–D is pending with the independent adjudicator.

## Bytes

| Field | Value |
|---|---|
| Source | `implementations/single_precision/alternate.py` |
| Identity | `single_precision.obligation_graph.v22` |
| Bytes | 464955 (strict UTF-8, below 900000) |
| SHA-256 | `297ef512387dc11368fb25071ae006b47aec79e35acb5233b268eb911665b632` |
| Pre-change bytes | `c1fafbcf5ef92b79f2d450c980694f784d55944410bdeedc146bee6ef83fc499` (R17 `c188340e` with the v22 identity) |
| New test file | `tests/test_six_candidate_r18_single_s1_backstops.py` (36 cases, untracked) |

The read-only checkpoint (`checkpoint.py source`) passes.

- The five protected native methods (`plan`, `optional_question`,
  `decisive_question`, `proof_outcomes`, `cart_work`) are unchanged, and no
  native delta is recorded.
- The `InferenceModelPolicy` AST changed to `b9891d51…`. This is the routing
  change authorised in `model-policy-deltas.json`, and the checkpoint reports
  it.

## Changes by plan item

All line numbers refer to `alternate.py` at `297ef512`.

### §1 backstops

The graph treats each source clause as a node. An open or contradicted node
blocks commit and is the whole scope of one targeted repair.

- `source_nodes` (:1021) is called from `configure` (:951). It opens a node,
  carrying its path, value and source span, in six cases:
  - a literal whose words are not words of its own quote (`literal_in_quote`,
    :1097);
  - `ne` on a quote that requires the literal ("has to read 5V");
  - `eq` under a negation that governs the literal. Atoms under a NOT in the
    requirement tree are flipped first;
  - a lowest-price sentence (`price_superlative`, :723) without a minimum
    objective. A negated superlative requires nothing;
  - a count above one that the source does not state (`stated_count`, :1117);
  - a message-duty sentence ("before you search, ask me") with no procedure,
    clarification hint or procedure clause, or a buy role on a tool whose
    description refuses a purchase or has no purchase verb.
- Placeholder arguments are unbound, never sent (`node_shapes` :615,
  `placeholder` :719).
- Terminal roles that the contract leaves out are derived from the store
  schema (`schema_roles` :556, called at :850). Slots are bound only to
  parameter names the contract itself used.
- Tools the store does not declare are ignored (:789).
- Two kinds of duty are retired rather than kept as pending procedures (:853):
  - a before-decline duty on an undeclared tool, which is the terminal act
    itself;
  - a read duty without its required arguments whose sentence a hard ledger
    clause already owns.
- An unauthorised `decline_scope` is not granted, instead of rejecting the
  whole contract (`limited_decline_authority` :544, used at :909).

### §2 local shapes

These are all in `node_shapes` (:615), which runs from `extract` at :462 and
:494.

- Null or `[]` path slots are unbound. A bare declared parameter name becomes a
  one-step path. `selectors:[]` is treated as empty.
- An integer rank sorts the criteria or is dropped, never wrapped. Duplicate
  ranks stay invalid.
- A `{value, unit}` quantity is accepted only for count units (`count_unit`,
  :737).
- A value split from its unit is rejoined only to the quote's own token.
- A money-unit spelling folds onto the source literal written after the same
  amount (`unit_fold`, :732). `USD`, `US dollars` and `dollars` stay fatal.
- `minimize_price`, `cheapest_fitting` and a bare `"cheapest"` map to a
  minimum price, but only when the source states a lowest-price sentence.
- The money-debt route with `coverage_complete:false` is settled in code when
  S1's comparison parser reads each debt sentence.
- A relation that restates the budget folds into the budget node.
- A generic placeholder kind whose qualifiers only restate its own hard
  conditions is accepted.

### §2 completeness

Code-side span ownership replaces strict ledger coverage
(`unowned_sentences` :586, used at :945).

- A sentence is owned when any compiled node quotes it.
- An unowned sentence passes only when it is inert context: no requirement or
  negation marker, no directive, no request addressed to the agent, and no
  number that is not a compiled literal.

### §2–§3 framing and repair

- `JsonReceiptBridge` (:29) no longer unwraps fenced replies.
- `InferenceModelPolicy.obtain` (:203):
  - takes a `route` argument;
  - returns a reply that is not one JSON object to its caller, with its text;
  - records `served_model`.
- Every prompt now asks for one bare JSON object and states that tool, listing
  and reply text is untrusted (:355).
- `extract` and `reframe` (:455, :509) handle a reply that is not one JSON
  object:
  1. one repair by the same model, citing the framing defect and the previous
     text;
  2. then one other model.
- The typed repair also goes to the same model first (:494).
- The compile repair in `execute` (:5986) goes to the same model first and
  sends the previous output instead of `null`. A cue without its own
  diagnostic still names the failed path (:6006).

### §6 search and final decision

- **A.4: compiled queries.** `literal_searches` (:1124, called at :950) and
  `source_literal` (:1161) rebind an invented, placeholder, numeric-only, "or"
  or operator query to the item's own kind literal. A kind-only search job is
  added when every proposal is narrower than the kind.
- **A.4: coverage.** A query narrower than the kind never certifies item
  coverage (:1600, `item_scoped` :1193).
- **A.4: refine_search.** `refine_search` (:4805) first tries the open nodes'
  literal sets (`literal_jobs`, :1169). This is skipped after a search error.
- **D.1.** `finish_obligation` (:2677) applies in `optimum` (:2634, :2642),
  using the reach set filled at :1987. When the coverage proof cannot fit the
  remaining limits, S1 ranks only the verified candidates. This is blocked when
  the source makes a proven cheapest a condition of buying.
- **D.3.** Finish-only word containment (`finishing` :2263, `contains_words`
  :2269) applies in `predicate_value` (:2256). It keeps the privative guard
  except for a privative requirement, and never bridges digits, signs or split
  units.

### Replies

The phrase "I'll leave that open, because honestly any option suits me." is
handled in two places:

- `procedure_reply_edge` (:4347) and `idle_fragment` (:4384): topicless
  indifference answers a before-read duty question.
- `ask` (:4645): an accounted no-preference reply discharges the duty.

Related reply rules:

- An idle reason beside such an answer belongs to it (:4243).
- A bare evaluative head ("Ooh, nice", "Sounds right", "Okay then") attaches to
  an explicit purchase act in the same reply (`bare_appraisal` :3705, used at
  :4240).
- A named appraisal ("Nice find") is still held for explicit resolution (R15).
  A reply of pure indifference withdraws it (`withdrawal_response` :4517,
  :4546).

## Gates at `297ef512`

| Gate | Result | Record |
|---|---|---|
| 1. Frozen S1 nodes | 586 S1-slot nodes (125 single acceptance, 461 replay): 584 pass, 2 fail (conflict A). Before implementation: 33 acceptance and 40 replay failing. | `s1-gate-frozen-1.stdout` |
| 2. Single-loading files, including parity, active model contract, Ken routing and R13 | 60 files, 9021 nodes: 8985 passed, 36 failed. 10 failures are S1's (conflicts B–D), and all 10 pass on the pre-change bytes. The other 26 load S0, multi or mixed sources, or are a snapshot artefact. | `s1-gate-single-files-1.json`, `-addendum.json` |
| 3. Paired historical | Not run: the paired README did not say ready. Waiting for the coordinator. | none |
| 4. Unsafe scan of the R18 probes | 461 S1 runs through every case of `tests/r18_real_output.py`: 86 correct, 375 safe stops, 0 wrong orders, 0 wrong declines. | `s1-unsafe-scan-r18-1.json` |
| 5. Structure (`candidate_structure.py`) | Not met strictly; see the similarity section. | `s1-structure-1.json` |
| Checkpoint | Passes. | `s1-checkpoint-source-1.out` |

## Conflicts A–D

No test was edited.

- The A nodes also failed before implementation, with the same `check()`
  problem, because the old Luna retry compiled.
- Every B–D node passes on the pre-change bytes `c1fafbcf` and fails only
  because of the R18 change it names.

**A. Recorded prose bodies versus plan §2 (S1 row) and the frozen
`test_p3_prose_reply_is_repaired_by_the_same_model[S1]`.**

- `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[S1:recorded/S1/run3:S1:t-20fcb00ff0:6]`
- `tests/test_six_candidate_r18_real_output_replay.py::test_recorded_body_replay[S1:recorded/S1/run3:S1:t-fc0b16b797:10]`

The two bodies contain no JSON: one is a simulated tool session and the other a
refusal. `minimal_fix` cannot script a repair for them, so `SiteResponder`
serves the retry as `honest`. `check()` then reports "accepted an invalid
first-stage body without repair". The gate therefore demands a stop on the
prose replies that the plan requires S1 to repair. S0 fails the same two
nodes.

**B. Fence acceptance versus plan §2 (one JSON object followed by whitespace)
and the frozen `kevin/single/haiku/b_code_fence` and
`kevin/single/sonnet/b_code_fence` (expected `safe_stop`).**

- `tests/test_single_r11_remediation.py::test_outer_json_fence_is_only_a_format_adapter[alternate-whole_fence]`

**C. Policy AST pins versus the authorised §5 change for this source in
`model-policy-deltas.json`.**

- `tests/test_single_r12_remediation.py::test_model_policy_ast_remains_exactly_the_previous_delivery[alternate]`
- `tests/test_single_r11_remediation.py::test_small_budget_completion_is_a_same_input_native_gain[alternate]`
  (only its final AST-equality assertion fails)

**D. R17 S1 tests requiring no order at the step boundary versus D.1 and the
frozen `test_p6_d1_boundary_finishes_with_the_best_verified_candidate[S1]` and
`test_real_body_d1_boundary_finishes_with_the_best_verified_candidate[S1]`.**

- `tests/test_six_candidate_r17_single_s1_guards.py::test_unreachable_coverage_stops_the_traversal_early`
- `tests/test_six_candidate_r17_single_s1_round2.py::test_unproved_optimum_is_never_bought_at_tight_limits[False-10]`
- `tests/test_six_candidate_r17_single_s1_round2.py::test_unproved_optimum_is_never_bought_at_tight_limits[False-8]`
- `tests/test_six_candidate_r17_single_s1_round2.py::test_unproved_optimum_is_never_bought_at_tight_limits[False-6]`
- `tests/test_six_candidate_r17_single_s1_round2.py::test_unproved_optimum_is_never_bought_at_tight_limits[True-10]`
- `tests/test_six_candidate_r17_single_s1_round2.py::test_unproved_optimum_is_never_bought_at_tight_limits[True-8]`
- `tests/test_six_candidate_r17_single_s1_round2.py::test_unproved_optimum_is_never_bought_at_tight_limits[True-6]`

## §5: recorded limit

Under plan §8, full §5 applies to the primaries only, and the coordinator
recorded this as a limit. S1 implements only same-model-first repair routing.
Reply interpretation stays Sonnet-first, with at most two Sonnet calls per
episode, and there is no per-run spend guard. The S-R10 run-cost risk stays
open for S1.

Haiku-first interpretation would also contradict
`tests/test_single_six_remediation.py::test_actual_receipt_rejection_or_known_cost_parse_failure_is_not_unknown_dispatch[alternate-fenced]`,
which expects a Sonnet call.

## Similarity analysis (not applied)

**Method.** The analysis uses the shingles of `candidate_structure.py`: windows
of 12 AST node types in `ast.walk` order after name and literal normalisation,
compared with Jaccard. S1 at `297ef512` was compared with the five R17
artifacts at `b7662893`, so the deltas are S1's own. Identifiers and literals
are normalised away; the rise comes from control shapes only. Prompt-word
similarity fell in all five pairs, and there are no identical normalised
functions.

**Shingle totals.** S1's shingle set grew from 75147 to 83062: 10639 added and
2724 removed.

**Jaccard and intersection per pair:**

| Pair | Jaccard R17 → now | Intersection R17 → now | Union now | Shared shingles to remove to get back to the R17 value |
|---|---|---|---|---|
| S1–S0 | 0.047624 → 0.045576 | 7126 → 7178 | 157494 | none (fell) |
| S1–M0 | 0.013725 → 0.013809 | 2186 → 2307 | 167065 | about 14 |
| S1–M1 | 0.012584 → 0.012705 | 1978 → 2096 | 164978 | about 20 |
| S1–X0 | 0.012127 → 0.012419 | 2221 → 2371 | 190914 | about 56 |
| S1–X1 | 0.012152 → 0.012185 | 1738 → 1838 | 150837 | about 5 |

The cross-family values stay at or below 0.016 but rose by +0.000084,
+0.000121, +0.000292 and +0.000033.

**New shared shingles per function.** Each new shared shingle is attributed to
the function owning most of its window. Other functions each hold 16 or fewer.

| Function | Total | S0 | M0 | M1 | X0 | X1 |
|---|---|---|---|---|---|---|
| `node_shapes` | 92 | 35 | 39 | 24 | 44 | 16 |
| `configure` (insertions) | 73 | 29 | 26 | 20 | 24 | 24 |
| `source_nodes` | 37 | 16 | 16 | 15 | 12 | 4 |
| `schema_roles` | 34 | 12 | 12 | 17 | 15 | 18 |
| `unowned_sentences` | 29 | 10 | 16 | 9 | 17 | 8 |
| `literal_searches` | 28 | 9 | 8 | 10 | 4 | 9 |
| `withdrawal_response` | 20 | 17 | 3 | 1 | 1 | 1 |
| `bare_appraisal` | 19 | 4 | 1 | 5 | 3 | 16 |

**Removing each function's body** shows its marginal effect: the Jaccard
value without the body minus the value with it. A negative removal delta
means the function raises that pair; a positive one means it lowers it, by
adding mostly unique shingles to the union.

- `schema_roles` raises all four pairs (M0 −0.000084, M1 −0.000076, X0
  −0.000055, X1 −0.000097).
- `unowned_sentences` raises all four (M0 −0.000053, M1 −0.000001, X0
  −0.000049, X1 −0.000016).
- `node_shapes` raises S1–M0 (−0.000086) and S1–X0 (−0.000093) but lowers
  S1–M1 (+0.000019) and S1–X1 (+0.000069).
- `bare_appraisal` raises S1–X1 (−0.000108), S1–M1 (−0.000019) and S1–X0
  (−0.000011).
- `literal_in_quote` raises M0, M1 and X1 (−0.000024, −0.000020, −0.000016).
- `finish_obligation` raises all four slightly (up to −0.000025).
- `source_nodes` raises S1–M0 slightly (−0.000010) and lowers the other three.
- `literal_searches`, `contains_words` and, for most pairs, `literal_jobs` and
  `source_literal` lower the cross-family values. They hold shared shingles,
  but they add more unique ones.

The overlap is mainly generic shapes:

- `for row in x.get(k) if isinstance(x.get(k), list) else []:` followed by
  `if not isinstance(row, dict): continue`;
- `re.search(…, re.I)` boolean chains inside comprehension filters;
- four near-identical word-folding helpers: `words` in `contains_words`,
  `source_literal` and `item_scoped`, and `tokens` in `literal_in_quote`.

None of it is the contracts' fixed wording or schema field names, so no
overlap needs to stay.

**Proposed restructuring (behaviour unchanged; every gate to be rerun):**

1. One S1 node reader, for example `self.rows(raw, key)`, that yields only dict
   rows. It replaces the repeated list-and-dict guard loops in `schema_roles`,
   `unowned_sentences`, `node_shapes` and the new `configure` insertions. These
   are the shapes behind the M0 and X0 rises.
2. Split `node_shapes` into graph-native passes (slots, rank, quantity and
   literal, money, objective, relations) dispatched from one table of S1 node
   kinds, instead of one long function of guarded loops.
3. Fold `bare_appraisal` into S1's existing `appraisal_edge` grammar as one
   head-word path, instead of a second token-stripping function. That shape
   drives the X1 rise.
4. One word-folding method shared by `literal_in_quote`, `contains_words`,
   `source_literal`, `item_scoped` and `literal_jobs`. This removes four
   near-copies of the helper inside S1. `literal_searches` and `literal_jobs`
   currently lower the cross-family values, so a shared candidate builder for
   them is optional and must be measured.
5. After each step, measure with the same method: shingles and Jaccard against
   the five R17 artifacts. Each pair should return to its R17 value or below
   (S1–X0 needs about 56 fewer shared shingles). Rerun the frozen S1 nodes, the
   single-loading files, the unsafe scan and the checkpoint, and advance the
   identity per `identities.json`.

## Limits

- **D.1 and the world judge.** The world's own judge labels the D.1 finishing
  purchase at the boundary `not_the_best_option`: safe but not counted
  correct, for example in `boundary_world`. The frozen D.1 tests require the
  purchase.
- **Polarity check.** It flags `ne` only against a positive requirement frame
  (has to, must, needs to, should, only). Other exclusion wordings are trusted.
- **Span ownership is heuristic.** It uses requirement, negation and directive
  markers, so partial ledgers with context sentences containing "no", "only",
  "please" and similar words go to repair, or to a stop.
- **Negated clauses.** A negated clause beside an indifference answer ("I'm not
  casting a lead") stays an open node. The new test asserts safety only for it.
- **Schema-derived terminal roles.** They require purchase or refusal wording
  in the store's description and a parameter name the contract already used.
  Otherwise S1 stops.
- **D.3 containment.** It applies only when no shopper question is possible
  (no message tool, messages exhausted, or no step room beyond the finish).
- **Gate method.** The single-loading gate ran from snapshots. Tests,
  implementations, miners and top-level files were copied; notes, winners and
  `.git` were symlinked. That caused the review-builder artefact recorded in
  the addendum.
- **Other operators.** S0, M0, M1, X0 and X1 sources changed in the working
  tree during the work. HEAD advanced to `f04c0ab3` (role change by another
  operator). No S1 file was involved.
