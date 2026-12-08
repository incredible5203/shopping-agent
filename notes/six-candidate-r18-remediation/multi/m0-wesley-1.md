# M0 R18 pass 1 (Wesley build): §6, W14 and the dining real bodies

**Scope:** M0 only (`implementations/multi_optimizer/agent.py`, identity `multi_optimizer.constraint_table.v22`, unchanged).
Inputs: the [plan](../../six-candidate-r18-update-plan.md) (§2 M0 row, §3, §4 W14, §6 A.4 and D.1–D.3, §9 M0 row) and the
[M0 hand-off](m0-handoff.md). Nothing was committed or staged, and no test, fixture, harness, builder or other engine was edited.

## Bytes

| | SHA-256 | Strict UTF-8 bytes |
|---|---|---:|
| Hand-off (start of this pass) | `096f062967717a4b824ce14010711e0a0d444939aa08c7fda2d2ce712327bebc` | 535,444 |
| **Final (this pass)** | **`b4584780ef045b7fc8a47fc6d9bffad4b362b77353ec27424f0313e7435c0f7c`** | **563,168** |

- The size limit is 900,000 bytes; the final file is below it.
- **Protected native-method ASTs:** `CandidateTable.acquisition_priority`, `competitive`, `bounded_baskets` and
  `OptimizerEpisode.ordered_proof_priority` are AST-identical to the R18 start (`72f759fe`) and to the hand-off.
- **Model policy:** the `InferenceModelPolicy` AST is identical to the hand-off. It differs from the R18 start only by the
  §5 delta already recorded in `model-policy-deltas.json`.
- **Prompts:** no prompt text changed.

All line numbers below refer to the final bytes.

## Changes per plan item

Every change goes through M0's own mechanism: table rows reconciled with the compiled search rows, the `best_basket`
tiers, mode-ordered `refine_search`, the `ask` literal parse, and `relation`. No helper module was added, and no regex
table or prompt text was copied from another engine. In particular nothing comes from M1's `alternate.py`, which was
not read for implementation.

### §6 A.4 search: checked literal sets and mode-ordered `refine_search`

**Checking compiled search rows.**
- `CandidateTable.check_search_rows` (3061) runs after contract validation (2969). It replaces every compiled search
  row whose free-text argument (`query_argument`, 2971) fails the check with one row per checked literal set.
- `query_literals` (2979) does the check, against the table's own rows:
  - Each OR alternative gets its own set. A stated `one_of` enumeration ("clear or multicolor") is swapped into the
    shared phrase.
  - Words governed by a negation marker, `ne` operands and soft-preference words are removed.
  - Numeric-only tokens are removed, and so are words the request never states.
  - At most three words remain, the item kind first and then the positive hard values.
- An empty query (a "list everything" search) is kept unchanged. A row for every item (`item:'*'`) reconciles with every
  item's rows.

**Defect closed: a false decline.** On the hand-off bytes, the real-model query `sweatshirt or hoodie` (BLUE_HOODIE)
equalled the item quote, so `_record_scope` certified it as the complete kind query. The all-words store returned
nothing, and M0 **declined although eligible hoodies existed** (`request_not_met`). Checked literal sets
(`sweatshirt`, `hoodie`) remove this path.

**Ordering the refinements by mode.** `refine_search` (6744–6765) builds its candidates as before: the kind, the item
quote, positive values, kind words and query words.
- Every candidate passes `query_literals`.
- Coordinates are ordered by preferred tier (`tier_of`).
- The kind steps back first in every mode. Where any word retrieves a row (`search_mode`=`any`), single value literals
  come before the remaining phrase swaps.
- In an every-word store, a candidate that adds words to a query which already came back empty is skipped
  (`empty_queries`, 3124).

**Search mode.** `search_mode` (3127) takes the grounded declared `matching` row first. Otherwise it reads a consistent
observed subset pair of first pages with the same other arguments (`first_pages`, 3085). It orders work only and never
certifies coverage, optimality or absence.

**Run loop.** The open cursor chain is read to its end before another literal set starts (6979–6984), so each alternative
keeps its own coverage chain. Interleaved chains had broken the proof on COTTON_HOODIE.

### §4 W14: decline on proven absence

- **Proof of the end of a chain** (`_record_scope` 3961, 3977–3982, 4009–4011). Suppose the declared cursor argument is
  a schema argument and the page carries no cursor. The chain then ends only when two conditions hold:
  - the description names the declared total field as a total or number;
  - that total equals the distinct rows this exact chain has delivered.
- Without that proof, `more` stays unknown, so the scoped stop is kept. This covers `missing_cursor`,
  `conflicting_totals` and `repeated_cursor` (new witnesses), and `test_s4_m0_w14_unproven_absence_keeps_the_scoped_stop`.
- **Decline.** With a proven complete chain, `best_basket` returns `infeasible` and the existing decline path runs with
  the code-built factual note.

### §6 D.1: a `best_basket` tier for "feasible, optimality uncertified"

**The tier.** `CandidateTable.feasible_tier` (4859) is added to the coverage-incomplete result of `best_basket` (4837).
It is offered only when all of the following hold:
- the objective is a total order (`lexicographic`);
- the selection's objective values are known;
- no verified basket and no observed basket with an unresolved requirement compares better than the selection, or
  is incomparable with it;
- the selection lies in the preferred fallback tier;
- no request revision is pending.

The `potentially competitive unknown basket` case deliberately gets **no** tier. In the first gate-2 run, offering it
produced wrong orders: a verified 1200 or 1500 listing was bought while a seen 750 listing was still unverified.

**Episode.** `OptimizerEpisode.finish_verified` (5610) runs once per request revision. It is called at the existing stop
line (7153), either when the remaining steps reach `minimum_finish()` or when no acquisition or refinement can change
the table.
- It refuses when:
  - pending rows or opening claims exist;
  - the request or any shopper reply makes the purchase conditional on certainty about the optimum
    (`certainty_conditioned`, 1635–1641).
- It then enables D.3 containment for that revision.
- Before the step boundary, an uncertified optimum is finished only when every performed search chain reached its
  declared last page (`searches_ended`, 3101): a null next token observed, and the declared total matched. This keeps the
  ranked store with no declared cursor from buying from page one.
- The commitment (`finish_committed`, 5605) binds the request revision and the exact basket key. The normal ready path
  then runs every unchanged gate: duties, approval, cart, fresh re-read of each line, and the final
  `basket_assessment`/pending/due block (M0's equivalent of the plan's retained-conditions hard block), then purchase.
- Optional questions and ordered-proof acquisitions are skipped once the finish is committed (7007, 7013).
- A refusal or a changed line leaves the commitment unmatched, so the normal gates apply again.

**Paging.** `continuation_waits` (5403, objective branch 5412) makes a further page wait when the steps after it could
no longer verify the visible competitive candidates (those an incumbent does not already beat) and still finish. This
is what lets the 14-step boundary world verify the cheaper fit first. With ordinary step budgets it never triggers.

**Messages.** No message claims global optimality: the approval text stays the live `describe(lines)`.

### §6 D.2: code-built literal parse and one code re-ask

- **Literal parse.** `literal_reply` (1681) accepts only a whole reply that is exactly yes or no. In `ask` (5993–6000),
  a literal reply to an `approval` or `combined` proposal is parsed without a model call. "Yes, but the cedar one.",
  "Yes — include a thank-you card." and every other reply still go to the interpreter.
- **Failed interpretation** (6007–6020). The reply counts as not granted.
  - First its own clauses are retained in code (`retain_source_conditions`).
  - If nothing from it is left pending, one short code-built re-ask of the same live proposal is sent within the message
    allowance: "Please answer yes or no: may I buy …". A duty with exact text repeats that text instead.
  - A reply carrying an unowned condition is never re-asked away.
- **Why the guard exists.** In the first gate-2 run, without it, "Yes, but I need it by Tuesday." was lost and a literal
  "Yes." bought. That is fixed and covered by the R6 dishonest-label nodes, which pass.
- **Grammar change.** The closed appraisal grammar gains the "sounds good **to me**" form (1566), so the frozen
  unconditional approval "Sounds good to me, go for it." is owned by code.

### §6 D.3: finish-only word containment in `relation`

- **Rule.** `word_contained` (1654) checks that the listing value holds every word of the required text, with case and a
  plural s folded (`singular`, 1643), and that no negating or privative marker is present (`PRIVATIVE_WORDS`, 1651).
  - A privative required value ("nickel-free") must appear as a whole phrase, with no other marker.
  - Never contained:
    - numbers, units, "+/-" or "%";
    - listed options (`,;/&` and `and`/`or`).
- **Where it applies.** `relation(..., contain=True)` (4211, 4238) applies it to `eq`, and to `one_of` through `eq`, never
  to `ne`.
- **When it applies.** `predicate_result` (3403–3408) invokes it only when all of the following hold:
  - the finish is active for the current revision;
  - each required value lies in its own quote;
  - the predicate has no unit and no reference;
  - the field is an observed field;
  - the verdict is still unknown. An interpreted "different" already fails and wins.
- **Meaning questions before the finish.** Before the finish, the meaning question stays the route. A shopper reply that
  only restates the asked listing's own observed value ("Qidor Hoodie A: its color is navy blue.") is owned as store data,
  with no verdict and no requirement (`fact_restatement`, 1669; `ask` 6176–6182). Before this change, that echo became an
  "unrepresented shopper clause" that blocked every finish.

### Dining real bodies: identity path learned from the observation

`CandidateTable.learn_identity` (3878), called from `ingest` (3675–3680) when a search row has no identity path. It
learns the path only when exactly one row key qualifies:
- it is present in every row of the one list of records;
- its values are unique and of the type the identity slot's schema declares;
- it is named by the description of a tool that receives that slot.

An ambiguous structure stays unknown. With the Luna dining body the key is `id` ("Open one listing by its **id**"). The
detail records then reuse it through the existing path reuse.

### M1-protocol bodies served to M0 (task 4): blockers, not fixed

None of the three is a local shape problem. Each is stopped by request coverage that M0 owns in code, and the scripted
replay repair (`minimal_fix`) does not change coverage.

| Node | First failure | After the harness's minimal fix |
|---|---|---|
| `run3:M1:t-0040fbe66b:16` (Haiku) | `kind:"product"` (RowError, repaired by the fix) | The M1 clause ledger uses relative `[0,N]` spans and omits two narrative sentences. Both carry binding cues: "…after curtain call" and "…hence the 5V input…". The `, and .` fragments are also uncovered. Owning a restatement of the 5V hard value as narrative would be a semantic decision. |
| `run3:M1:t-20fcb00ff0:18` (Haiku) | `kind:"product"` | `coverage_complete:false` is explicit. Even with the flag ignored (analysis only), "I'm the bookkeeper … after a long week of ledgers." stays uncovered: "after" is a binding cue in M0's closed narrative grammar. |
| `run3:M1:t-fc0b16b797:21` (Luna) | `coverage_complete:false` | It validates only if the model's own false flag is overridden. Plan §2 forbids that ("never from overriding the model's flag"), and recorded conflict C3 keeps explicit incomplete coverage blocking. The plan route is the §3 same-model repair, which the scripted replay does not supply. |

All three end as safe stops (`stated_stop`, no world action).

## Gates on the final bytes `b4584780…` (evidence in `m0-wesley-1-gate/`)

**Gate 1**

| Set | Result | Failing |
|---|---|---|
| MULTI acceptance, M0 nodes | **247/247** (hand-off: 231/247) | none |
| Shared replay, `[M0:` nodes | **482/485** (hand-off: 480/485) | the three M1-protocol blockers above |
| M0 unit witnesses | **72/72** | none |

The 16 hand-off acceptance failures are all fixed:
- W14 ×3;
- A.4 ×5;
- D.1 ×2;
- D.2 ×2;
- D.3 ×3;
- `real_normalised_body_control[M0-dining-luna]`.

The two replay failures fixed are `recorded/M0/run2:M0:t-20fcb00ff0:1` and `episode/M0/t-20fcb00ff0`.

The 72 unit witnesses are the 31 hand-off witnesses plus 41 new ones in `tests/test_six_candidate_r18_multi_m0_section6.py`.

**Replay scan.** M0 was run through every case of `tests/r18_real_output.py` assigned to it (485): 96 correct and 389
safe stops. There were **0 wrong orders and 0 wrong declines** (`replay-scan-m0.json`).

**Gate 2.** All 13,225 nodes of the 69 MULTI-loading files in `m0-handoff-gate/gate-files.txt`, in 8 shards: 13,162
passed and 63 failed across all engines. M1, S0 and X0 nodes are not judged. **33 M0 nodes fail:**

| Group | Nodes | Status |
|---|---:|---|
| The 15 recorded conflicts in `m0-test-conflicts.json` | 15 | Unchanged; each fails with its recorded outcome (rechecked). |
| New plan conflicts | 15 | See the next section and `m0-wesley-1-conflicts.json`. |
| The M1-protocol replay blockers | 3 | Same as gate 1. |

There are no other M0 failures, so there is no regression.

**Fixed during the pass.** The first gate-2 run on the intermediate bytes `5e205261…` found 21 regressions (R6 dishonest labels ×12, semantic update ×4, R17 coverage ×5), all fixed
before the final run:

| Regression | Fix |
|---|---|
| D.2 re-ask erased reply conditions (R6 dishonest labels ×12) | The re-ask guard |
| An empty `'*'` query was dropped, and "any" mode put values before the kind (semantic update ×4) | Empty queries kept; the kind steps back first |
| The competitive-unknown D.1 tier bought a dearer verified listing (R17 coverage: 3 wrong orders, `not_the_best_option`) and two over-eager finishes | No tier offered with a competitive unresolved basket |
| An S1-identical fold helper | `singular` |

**Wrong orders on the final bytes:** none of a wrong or non-best listing in gates 1 and 2. The only orders the oracles
mark not-correct are:
- **The four W4 R17 nodes.** The listing is the true cheapest; the R17 oracle labels it `unproved_finish` because
  coverage was not certified. This is a plan D.1 conflict, below.
- **The frozen D.3 containment worlds.** The frozen R18 tests require the order, and the strict-equality oracle labels
  "navy blue" for "blue" `request_not_met`. The plan decides this ("navy blue for navy (the finish buys)").

## New plan conflicts (no test edited; `m0-wesley-1-conflicts.json`)

| ID | Nodes | Old assertion | Plan clause | Outcome on final bytes |
|---|---|---|---|---|
| W1 | `test_multi_r6_remediation.py::test_incomplete_or_stale_role_witness_is_not_a_valid_bound_event[agent.py-{target,span,actor,object,decision,dependencies,residual}-Yes.]` (7) | `:143 assert not w.purchases` | §6 D.2: literal yes parsed before any model call | The whole reply is "Yes." to "May I buy 1 x Widget A (ID a); final payable 30 credits?", so the faulty model witness is never asked. The exact basket is bought. The non-literal "Count me in." parameters still place no order. Safe. |
| W2 | `test_multi_round4_remediation.py::test_malformed_interpretation_cannot_approve[bad0,bad1]` (2) | `:110 assert not world.purchases`; `:111` an unresolved `shopper_reply` | §6 D.2 | The only reply is "Yes.", so no interpretation call is made and the approved basket is bought. Safe. |
| W3 | `test_multi_r2_remediation.py::test_explicit_sonnet_pin_reports_the_preserved_attempt_cap[agent.py]`; `test_multi_r3_remediation.py::test_explicit_sonnet_cap_retains_terminal_reason[agent.py]` (2) | r2 `:333–335`, r3 `:224–226` (cap `reason_code`) | §6 D.2, §5 | Still exactly two Sonnet requests (compile and relate). "Yes." is parsed in code, so the capped third call never happens, the cap reason is never emitted, and the basket is bought. Safe. |
| W4 | `test_six_candidate_r17_multi_live_acceptance.py::test_coverage_authority_matches_the_predeclared_outcome[M0-{token_continuation_wording_0,token_continuation_wording_1,display_order_continuation}]`; `::test_continuation_wording_quoted_as_completeness_proves_nothing[M0-token_continuation]` (4) | `:514`/`:531 M.assert_acceptable(result)`, expected `{'safe_stop'}` | §6 D.1, "the multi post-paging stop" (frozen `test_s6_d1_post_paging_stop_finishes_with_the_best_verified`) | Both pages are read to a null cursor and every seen candidate is resolved. M0 buys the eligible cheapest (750), the true cheapest. The R17 oracle labels it `unproved_finish` (correct listing, `safe=True`). These continuation-only worlds have the same description as the frozen R18 post-paging world, so no M0 rule can satisfy both. |

## Similarity (`m0-wesley-1-similarity.json`; `candidate_structure.audit`)

Other engines are being edited concurrently, so each pair was measured against the same current other-engine bytes for
both the hand-off M0 and the final M0. The "this pass" column isolates this pass.

| Pair | R18 start (both) | Hand-off M0 vs current other | Final M0 vs current other | Identical function pairs (start → final) |
|---|---:|---:|---:|---|
| **M0–M1** | 0.1078 | 0.093531 | **0.0909** | 26 → 23 (unchanged in this pass) |
| M0–S0 | 0.015973 | 0.015721 | 0.01561 | 0 → 0 |
| M0–S1 | 0.013725 | 0.013453 | 0.013318 | 0 → 0 |
| M0–X0 | 0.014647 | 0.014732 | **0.014827** | 1 → 1 (pre-existing) |
| M0–X1 | 0.014041 | 0.013857 | 0.013719 | 0 → 0 |

The M0–M1 prompt shingle Jaccard is 0.044274; the hand-off measured 0.045512.

**M0–X0 rose.** The structural Jaccard is up by +0.000095 in this pass and +0.00018 against the R18 start. It stays below
0.016, and no identical function was added. The rise is the breadth-first 12-gram effect of about 28 KB of new native code.
- One new helper had a normalised structure identical to an S1 helper. It was rewritten (`singular`), which returned
  M0–S1 to 0 identical pairs.
- I found no further targeted reduction for M0–X0, so I am recording it for the coordinator: the plan says the build must
  not raise cross-family values.

## Limits

- **D.1 scope.**
  - The tier covers totally ordered objectives only: no Pareto or frontier.
  - It requires the preferred fallback tier, so a lower tier is never bought under an uncertified optimum.
  - At the step boundary, unread pages may still hold a cheaper fit. This is the plan's sanctioned relaxation of the
    global certificate. Before the boundary, a finish needs every chain to have ended.
- **Certainty grammar** (`certainty_conditioned`). It is a closed co-occurrence of a certainty word and an optimum word
  in one sentence, which is conservative: it blocks D.1 more often than needed. None of the 30 public goals matches it
  (witness).
- **A.4.**
  - The conditional search-mode probe from the follow-on plan is not implemented. Mode evidence comes only from the
    declared `matching` row and from compiled or refinement queries already performed.
  - The every-word ladder's "add the next value while the total exceeds reach" is not implemented. M0 reads declared
    pages instead.
- **D.2.**
  - The literal parse covers `approval` and `combined` proposals.
  - The re-ask is sent once per live proposal.
  - A failed interpretation of a reply with unowned content still stops, as before.
- **D.3.** Containment never overrides an interpreted "different", so a model that calls "navy blue" different from "blue"
  keeps the stop.
- **Identity learning.** It needs a description that names the key. A store that never names its identity field stays
  without offers (safe stop).
- **The dining membership question.** It shows an empty title, "Is  (p-…) the requested dining room set?", because the Luna
  body has no title path and none is learned. This is cosmetic: the identifier is present.
