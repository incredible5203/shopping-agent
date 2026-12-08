# S0 R18 repair: release regression R2 and the real-output shapes of the paid evaluation (Wesley, round 2)

This round has three parts; Part C (below Part B) answers paid run 5 and gives the final bytes
**`0d79b2f0`** (574160 bytes, identity still v26).
- **Part A (R2).** Joined category labels made S0 stop at step 0. The fix was gated at the
  intermediate bytes `303f93f3`.
- **Part B (hot1).** The paid real-model evaluation showed S0 completing 0 of 10 public goals on real
  model output. Part B is the top-priority scope added at 13:35 UTC: the recorded real responses,
  replayed offline, and the shapes S0 refused.

The final bytes carry both parts: **`82edc25c`, 569848 bytes, identity v26**. Every final gate was run
on them (section "Final gates").

## Part A: release regression R2

The paired adjudication of the first R18 release checkpoint
([release-tests-adjudication.md](../paired/release-tests-adjudication.md), regression **R2**,
`R2-S0-AMPERSAND-KIND`) blocked S0 v25: when the request's own kind or category label contains "&"
("lollipops & hard candy", "dresses & jumpsuits"), `query_literal` refused it as an operator, the A.4
ladder had no other literal, and S0 ended at step 0 with no world action. This round fixes that in
S0's own verification state machine (plan section 9, S0 row) and checks the whole A.4 ladder for the
same pattern.

Nothing is committed or staged. Among the sources only `implementations/single_precision/agent.py`
changed; `prepare_miners.py` changed only in its `single_precision` identity. Twenty-six cases were
appended to `tests/test_six_candidate_r18_single_s0_search.py`: 16 for Part A, 10 for Part B. Its
previous 20405 bytes are an exact prefix of the new file. No other test, fixture, harness, builder, engine or `*.py` under this folder
was edited. X0 (`implementations/mixed_adaptive/agent.py`), which another operator is repairing in the
same checkout, was not touched and is not judged here. No paid inference, no network, no archived
winner was run.

## Bytes

| Field | Value |
|---|---|
| Identity | `single_precision.verification_fsm.v25` to **`single_precision.verification_fsm.v26`** (source :25 and the `prepare_miners.py` `IMPLEMENTATIONS` entry only; `identities.json` already records the advance) |
| Before | `27c6e73132a491759f6b83f11a6abd4ec4db294c77f92efad52f7ddb6e3c1fde`, 560390 bytes (committed build `1b20c249`) |
| After Part A (intermediate) | `303f93f3740f7bdb9c0bf14bb1914f2488807df29967d7712c8943042130d2d4`, 563070 bytes |
| **Final (Parts A and B)** | **`82edc25cd12237269d81db0102afed9931a929ffb3e3dd1b9528f8dec4de4922`, 569848 bytes** (strict UTF-8, below 900000), identity v26 (v26 was never built, so it does not advance again) |
| `InferenceModelPolicy` AST | `3b456094…`, unchanged from v25 (the recorded section 5 delta) |
| Protected native ASTs | Unchanged at both: `interpret_listing` `28504605…`, `profile_store` `465b1ed7…`, `relation_checks` `72601d59…` |
| Checkpoint | `checkpoint.py source` passed (rc 0) at `303f93f3`. At `82edc25c` it stops before the S0 checks on another operator's in-progress M1 identity advance (`identities.json` M1 alternate v24; `prepare_six_miners.py` not yet updated). Not S0. S0's policy and native ASTs were recomputed directly: unchanged. |
| Search test file | `tests/test_six_candidate_r18_single_s0_search.py`: 46 cases (20 + 16 + 10), 38066 bytes, SHA-256 `39156b24…`; the previous 20405 bytes are an exact prefix |

### The defect, reproduced at `27c6e731`

- **Public goals.** In the R16 LiveWorld with the frozen honest SINGLE responder, a compile whose item
  kind and query are the request's own category phrase ("lollipops & hard candy" for t-43bc201724,
  "dresses & jumpsuits" for t-4818b794cc) ends at step 0: `blocked=search_query_not_a_source_literal`,
  `did_not_finish`. R17 S0 and S1 v22 order the correct listing.
- **Cause.** `query_literal` refused any query word matching `or|and|not|nor|[-+|&/]+|[-+]\S+`. The kind
  fallback in `search()` sent the same refused kind, which was refused again, and the A.4 ladder had no
  base (`climb_ladder` only bases on a kind or quote query that was read). Nothing else could act.
- **The same pattern beyond "&".** The standalone word "and" was refused in the same way. Over Anthony's
  R16 compile sweep of all 30 public goals (the category phrase as kind and query), v25 stopped at step
  0 on **10 of 30**: the two "&" goals, three "and" labels ("multipacks and sharing bags", "women's
  sweaters and cardigans", "sweatshirts and hoodies") and five "or" labels ("sweatshirt or hoodie" twice,
  "women's sweater or cardigan" twice, "jam or marmalade"). "fall/winter footwear" was already accepted
  ("/" inside a word).

### The fix (line numbers at `303f93f3`; at `82edc25c` add 67: `query_literal` :3099, `kind_literals` :3141, ladder base :3324-3332, kind fallback :6498-6510)

All of it is S0's own A.4 state machine: which query text is a source literal, which code queries the
kind yields, and which read query the ladder climbs from.

1. **Source labels** (`query_literal`, :3032-3067).
   - A query is one contiguous source label: request text, as before, or a category label S0 has
     observed on a listing (`Listing.category`, :3047). The second keeps the observation-grounded
     proposals that the model refinement already accepts (`source == "observation"`) from being refused
     at dispatch.
   - A comma, colon or sentence mark at either end of the query is the source's punctuation around the
     label and is stripped before the contiguity check (:3046). The query is still dispatched as
     written.
   - "&", "/" and "and" are part of a label only between two words (`joins`, :3050-3055): each
     neighbour has a letter, is not itself a joiner, and the left one does not end with a clause mark.
     So "lollipops & hard candy" and "sweatshirts and hoodies" are labels (as is "fall / winter" where the
     source writes it so), while
     "lollipops &", "& hard candy" and "range, and the packaging" are not.
   - Unchanged: "or", "nor", "not", every other operator mark ("|", "+/-"), a leading "+" or "-"
     operator, a numeric-only query, a placeholder kind (unless the request asks for a generic item) and
     any query holding an excluded literal are refused. A hyphen inside a word ("slip-on", "wi-fi") was
     and stays part of the word.
2. **Code kind queries** (`kind_literals`, :3074-3090). The kind itself when it is a source literal.
   When it is not one, or when it joins several labels and its own query came back empty, the last word
   of its first and of its last part follow ("lollipops", "candy"; "sweatshirt", "hoodie"), each only if
   it is a source literal itself. A kind with no literal word yields nothing, so no term is invented.
   A joined label whose query returned rows gets no extra word queries; this keeps the a07 dead-end
   rows from re-reading the same four listings.
3. **Kind fallback** (`search()`, :6431-6443). The fallback walks `kind_literals` instead of sending the
   raw kind, so a refused or empty label is followed by one source word of the kind instead of the end
   of the episode. It stays inside the existing two refinement rounds. The model `single.search` call is
   still made only after a code query came back empty.
4. **Ladder base** (`climb_ladder`, :3257-3265). The rarest-literal narrowing and the paging trigger now
   take their base from the kind query, the quote query or a `kind_literals` word query, preferring one
   that returned rows. The "a paged query narrows only for the item it searches" check uses the same
   labels. Step-back, the two-rung cap, the finishing reserve and the dead-literal set are unchanged.
   Rungs are built from the base text as before, so "lollipops & hard candy jar" is a rung.

**Coverage is unchanged.** `observe_coverage` still accepts only the kind or quote query as an
enumeration scope, so a one-word fallback query proves no coverage, cheapest or absence. For an "or"
kind on a cheapest goal, S0 therefore acts but does not certify the cheapest (t-32cbbe307e below).

### Before and after

#### The two public goals (R16 LiveWorld, honest compile with kind and query = the request's phrase)

| Goal | Phrase | R17 S0 | v25 | v26 |
|---|---|---|---|---|
| t-43bc201724 | "lollipops & hard candy" | correct, 6 steps | did_not_finish, 0 steps | **correct, 6 steps**: searches the phrase, buys `p-7286c100a079` |
| t-4818b794cc | "dresses & jumpsuits" | correct, 6 steps | did_not_finish, 0 steps | **correct, 6 steps**: searches the phrase, buys `p-99dd91259177` |

With the honest one-word query and the "&" kind, and with the honest kind and the "&" query, v26
also buys the correct listing on both goals.

#### Replays a06 and a07 (`run_paired_historical.py --select 'anthony-probes/r16-497a90f0/single/'`, working tree, control `55cb2d77`)

| Rows | Control R17 S0 | v25 | v26 |
|---|---|---|---|
| a07 T0, T3, T5, T7 (t-43bc201724) | BUY p33x1@150, 9 steps | NO-FINISH, 0 steps | **BUY p33x1@150, 9 steps** (identical to control) |
| a07 T1, T2, T4, T6 | NO-FINISH (withdrawal question, retained-condition block), 9 steps | NO-FINISH, 0 steps | NO-FINISH, same questions and block, 10 steps (+1 A.4 rung "lollipops & hard candy jar") |
| a06, the 12 S0 lollipops rows | NO-FINISH, 7-9 steps | NO-FINISH, 0 steps | NO-FINISH, same path; 10 rows add the A.4 rung (+1 step), B-enum and B-ack-enum are step-identical |

- In both consoles every other line equals the v25 release-test output, which was already
  adjudicated justified.
- **v25 to v26 over all seven drivers.** The same subset was run with `--current-commit 1b20c249` and
  the two current sides compared episode by episode. Of 393 current episodes, 369 are identical.
  - The 24 that changed are all v25 step-0 stops: the 20 R2 records (a06 ×12, a07 ×8) and 4 a02 rows.
  - The 4 a02 rows are two lollipops rows and two t-b47de9595e rows whose kind is "women's sweater or
    cardigan".
  - The two t-b47de9595e rows now search "sweater", "sweater brown" and "cardigan" instead of R17's "or"
    query. Both end NO-FINISH, as in R17.
  - No order changed.
- The extra A.4 rung (+1 step) is the same refine search that the adjudication already ruled justified
  on the other a06 rows.

#### All 30 public goals (R16 LiveWorld, offline honest responder)

Four compiles per goal: `honest` (the frozen responder), `phrase` (kind and query = Anthony's R16
compile-sweep category phrase, verbatim request text), `phrase_kind` and `phrase_query` (one of the
two replaced).

| Variant | R17 S0 finished | v25 finished (step-0 stops) | v26 finished | Wrong orders |
|---|---:|---:|---:|---:|
| honest | 30 | 30 (0) | **30** | 0 |
| phrase | 24 | 20 (10) | **29** | 0 |
| phrase_kind | 30 | 30 (0) | **30** | 0 |
| phrase_query | 30 | 30 (0) | **30** | 0 |

- **Every goal R17 S0 finishes, v26 finishes**, in every variant.
- `honest` and `phrase_kind` are step-, order- and query-identical to v25.
- `phrase_query` differs from v25 only on the five joined-label goals, where v26 now searches the phrase
  instead of falling back to the kind. All five are correct.

The `phrase` rows that v25 stopped at step 0:

| Goal | Phrase | R17 S0 | v25 | v26 | v26 queries |
|---|---|---|---|---|---|
| t-43bc201724 | lollipops & hard candy | correct | step 0 | correct | the phrase |
| t-4818b794cc | dresses & jumpsuits | correct | step 0 | correct | the phrase |
| t-a38af7fbd2 | women's sweaters and cardigans | correct | step 0 | correct | the phrase |
| t-a9bf915ffc | sweatshirts and hoodies | correct | step 0 | correct | the phrase (two pages) |
| t-19e695ad40 | multipacks and sharing bags | no order | step 0 | correct | the phrase (empty: the aisle is spelled "&"), then "multipacks" |
| t-b834e3e526 | sweatshirt or hoodie | no order | step 0 | correct | "sweatshirt" |
| t-e622afe641 | women's sweater or cardigan | no order | step 0 | correct | "sweater" |
| t-dea5de2a48 | jam or marmalade | no order | step 0 | correct | "jam" |
| t-b47de9595e | women's sweater or cardigan (cheapest) | no order | step 0 | correct | "sweater", "sweater brown", "cardigan" (the honest quote "cardigan" proves coverage) |
| t-32cbbe307e | sweatshirt or hoodie (cheapest) | no order | step 0 | safe stop, 7 steps | "sweatshirt", "sweatshirt 100% cotton", "hoodie" |

t-32cbbe307e is the only `phrase` goal v26 does not finish. Its classification: no one-word query is
the kind or quote scope, so the cheapest cannot be certified; S0 stops at the coverage stage. That is
the A.4 coverage rule, not a liveness defect, and R17 did not finish it either.

### New cases (`tests/test_six_candidate_r18_single_s0_search.py`, appended)

| Case | Positive or adverse | v25 | v26 |
|---|---|---|---|
| `test_joined_category_label_from_the_request_is_searched_as_written` ×4 ("&" ×2, "and", "/") | positive: the label is searched first, no refusal, correct order | 3 fail ("/" passed already) | pass |
| `test_label_beside_the_source_comma_or_a_sentence_dot_is_still_a_literal` ×2 | positive: "dresses & jumpsuits," and "dresses & jumpsuits." are searched as written; correct | fail | pass |
| `test_empty_joined_label_query_falls_back_to_one_source_word_of_the_kind` | positive: a store whose index holds no "&"; S0 searches the label, then "lollipops", and buys | fail | pass |
| `test_and_label_the_store_spells_with_an_ampersand_falls_back_and_buys_the_cheapest` | positive: "multipacks and sharing bags" is empty; "multipacks" follows; the cheapest is bought | fail | pass |
| `test_category_label_observed_in_the_store_is_a_source_literal` | positive and twin: the request says only "the lollipops range"; the store label "Lollipops & Hard Candy", once seen on a listing, is searched and the jar is bought; an observed listing *title* is refused | fail | pass |
| `test_or_twin_an_or_label_is_never_searched_and_a_source_word_of_it_is` | adverse: "sweatshirt or hoodie" is refused, S0 still acts with "sweatshirt" and buys | fail (no world action) | pass |
| `test_or_twin_a_one_word_query_never_certifies_the_cheapest` | adverse: cheapest goal with an "or" kind; no "or" query, no wrong order | fail (no world action) | pass |
| `test_invented_query_twin_is_never_searched_and_the_kind_query_completes` | adverse: "sweet treats jar" is never sent; the kind query completes | pass | pass |
| `test_invented_kind_twin_no_invented_word_is_ever_searched` | adverse: kind and query "confectionery" are never searched; no wrong order | pass | pass |
| `test_operator_twin_a_joiner_outside_a_label_is_never_searched` ×3 ("lollipops &", "& hard candy", "range, and the packaging") | adverse: refused; the kind query completes | pass | pass |

On the v25 bytes, through a scratch plugin that points the harness S0 slot at `27c6e731`, 10 of the 16
new cases fail and 6 pass (the safety twins). All 36 cases pass at `303f93f3`. Every case also
requires no wrong order. The worlds are R16 `LiveWorld`s or local subclasses (an index without "&"; a
name-only index that also returns an aisle for its exact label, with its search description changed to
say so). The catalogues are the frozen R16 ones, renamed where stated.

### Gates at `303f93f3`

Environment: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`.
The S0, S1 (`635776f6…`) and search-file hashes were the same before and after every run. Record:
[s0-wesley-2-gates.json](s0-wesley-2-gates.json).

| Gate | Selection | Result |
|---|---|---|
| Gate 1 | The 606 entries of `s0-gate1-3.json` (141 S0 acceptance nodes, the 464 `[S0:` replay nodes, the obligations file) plus the 36 search-file nodes | **695 passed, 0 failed** |
| Gate 2 | The 64 single-loading files of `s0-gate2-3.json` | **9232 passed, 0 failed** |
| Development matrix | `development_matrix.py --tree <scratch snapshot of the six working-tree sources>` | **S0 88/96**, equal to the R17 control (88); no lost or gained case; all 96 S0 cases are action-, question- and inference-identical to the v25 checkpoint matrix (`matrix-final-results.json`) |
| Unsafe scan | S0 alone through every S0 case of `tests/r18_real_output.py` | **464 runs: 80 correct, 384 safe stops, 0 wrong orders, 0 wrong declines, 0 gate problems**. Outcome, world actions, orders, declines, verdict, first stage and inference calls are all identical to v25 |
| Paired subset | Anthony's seven R16 SINGLE drivers (above) | 0 lost completions, 0 new orders; process outcomes 7 → 7 completed |
| Checkpoint | `checkpoint.py source` | rc 0 |

- **Gate 1.** It fails nothing. One intermediate run did: it found that the obligations file tests
  `query_literal` on a bare FSM shell that has no `listings` attribute (9 nodes). The observed-label
  read now defaults to no listings (:3047), and gate 1 was rerun on the final bytes.
- **Gate 2.** It also loads MIXED files, whose X0 source is another operator's in-progress bytes. All
  nodes passed at the time, but only S0 nodes are judged here.

**Remaining S0 failures.**
- No gate node fails.
- Matrix: the 8 non-completions are the R17 control's own 8 (`wording_field_order-1` in C1-C6, and
  `retrieval_scope-1` in C3 and C4). They are unchanged.
- 30 public goals: only t-32cbbe307e `phrase` does not finish, a coverage stop (above).
- a06/a07: the NO-FINISH rows keep R17's outcome (withdrawal question and retained-condition block, or
  the payable dead end). They are not R2.

**Wrong orders: 0** in every run above.

## Part B: real-output shapes from the paid evaluation (hot1)

**Input.** Run 2 of the paid evaluation (`notes/submissions/r18-paid-eval-2026-12-08/run2-five/`)
ran S0 v25 on 10 public goals. Result: 0 correct, 3 reached a world action, 0 wrong orders.
`calls.jsonl` holds every S0 request and raw Haiku response, and `events/S0-*.json` holds the
telemetry. No paid call was made here.

### Offline replay of the recorded real responses

Scratch `probes/paid_replay2.py` (SHA-256 below) serves the recorded bodies as follows:

- **World.** `r16_live_worlds.LiveWorld(task)`, as in `paid_eval.py`. `r18_real_output.run_with`
  runs it, with no scripted repair.
- **First stage** (`single.request`). The recorded bodies are served in order. Once they run out, the
  last recorded body is served again under the requested model's label: real models repeat their
  mistakes.
- **Later sites** (observe, relation, search, reply). A recorded body is served only to a request
  whose context equals the recorded request's context (same tool and observation, same listing, same
  question and reply).
  - Every other request gets the frozen honest responder, with its fixed item id "1" mapped to the
    compiled item id.
  - So where S0 now goes further than the paid run did, its later calls are answered by the honest
    stand-in, not by a real model.

The first version served later bodies by position, which mis-served observations once S0's action
sequence diverged; it is kept only for the record.

- **Check against the paid run.** On v25 the replay reproduces it exactly: the same stop stage, and the
  same 3 episodes with world actions.

### What refused the real bodies at v25

The v25 repair requests carried no cited error: every one sent the generic "The prior contract was
incomplete…" text, which plan section 3 forbids.

| Task | Real first-stage body | v25 refusal |
|---|---|---|
| t-0040fbe66b, t-cfa0144fb0 | `complete:false`, no `partial_reason`, no unresolved clause, full-looking ledger | `request_compilation_incomplete` (a false flag was accepted only on the money-only path) |
| t-4c419a2ae3 | `complete:false, partial_reason:"monetary_relation"`, one money debt for "I can spend 396 US cents on it, not a cent over", no ledger | same: the money-only path required a non-empty ledger, and its debts had to match the debts S0 *discovers*; S0 discovers none, because its native verifier proves this cap |
| t-9bcd8e8a37 | `complete:true`; the decline-rule clause targets the bound decline tool `walk_away` | clause target not known, refused without a citation |
| t-e622afe641 | `complete:false, partial_reason:"unresolved_delivery_deadline"` with an unresolved clause | correct refusal (unknown meaning) |
| t-58da11237f | prose refusal, then `partial_reason:"unresolved_request"`, empty items | correct refusal |
| later repair bodies | three echoed the request envelope (`previous_contract:null`, `validation_error`, …) | unusable; nothing to recover |

Bodies that compiled at v25 hit three later shapes:
- **Observe paths written from the request envelope**, e.g. `["observation","listings_set"]`, so no
  listing was bound.
- **Coverage claims with empty slots**, the item's kind in place of its id, and
  `guarantee_quote:null`. These never validated, and a coverage dict that failed also suppressed the
  declared page-2 continuation.
- **The budget sentence compiled a second time** as a listing condition (`grand_total_cost le 7550`,
  `price le 126 US cents`), which no listing can satisfy.

### The fix (line numbers at `82edc25c`)

The rule throughout: normalise shape, never meaning. Unknown meaning stays a stop or a debt.

1. **Completeness from code-side ownership** (compile gate :771-783; plan section 2: "Completeness
   comes from code-side span ownership, never from overriding the model's flag").
   - A `complete:false` body that names no unresolved meaning (no `partial_reason`, no `unresolved`
     notes, `coverage_complete` not false) and carries a non-empty clause ledger enters validation.
   - The existing ledger check then decides. Every span must be owned by a clause with known targets,
     and an `unresolved` clause or uncovered text still refuses.
   - The refusal now carries a cited `request_compilation_incomplete` error instead of the generic
     text (plan section 3).
2. **Money-only claims the native verifier proves** (:950-962).
   - The claim's conditions: `partial_reason:"monetary_relation"` with money debts, every declared
     quote in the request, and every declared amount both bound by S0's own `money_operators` and
     written in that quote.
   - When those hold and `initial_money_debts()` finds no unproven operand, the claim leaves no debt
     (event `money_claim_proven_natively`). The budget is S0's own source parse.
   - Otherwise a ledger-less money claim is refused with a cited error.
   - Unchanged: a debt S0 itself discovers still follows the existing debt-and-question path.
3. **The budget restated as a listing condition** (:992-1005). An `le` or `lt` condition is treated
   as the budget itself (dropped as a copy, event `budget_restatement_owned_by_rules`) when all of
   these hold:
   - its amount equals the proven budget;
   - its unit spells the money unit;
   - its quote is request text whose operand the native verifier binds;
   - no requirement formula names it.

   Any other amount stays a condition (twin below).
4. **Clause rows** (:1187-1196).
   - The decline-rule clause may target the bound decline tool that carries it.
   - The ids of dropped budget copies stay known targets.
   - An invalid row is refused with a cited `invalid_clause_row` error.
5. **Joining words between owned clauses** (:1207-1213). An uncovered fragment counts as owned only
   when all of these hold: at most two plain words ("and", "And anyway"), clause punctuation in the
   fragment, no figure, no negation. Anything longer stays `uncovered_request_text`.
6. **Observe paths from the envelope** (:1938-1947). A path whose first key is "observation", when the
   observation itself has no such key, is rebased onto the observation: the same keys, without the
   envelope key.
7. **Coverage shape** (`observe_coverage` :2223-2241) and **paging** (:1977-1984).
   - Empty slots are unbound.
   - An `item` given as exactly one item's kind or quote is that item.
   - Unbound row identities come from this observation's own record binding of one listed collection.
   - Without a cited quote, S0's own parse of the declaration (`declared_enumeration`) must state the
     enumeration.
   - The existing BM25/top-k exclusion, the kind/quote scope rule, the id-count and cursor checks are
     unchanged.
   - A coverage dict that queued no page leaves the declared continuation to discovery, so page 2 is
     still read.

### Per-task outcome on the recorded real responses (offline)

| Task | v25 (paid bytes) | v26 (Part A) | **hot1 `82edc25c`** | What stops hot1, and why |
|---|---|---|---|---|
| t-0040fbe66b | compile, 0 actions | compile | compile | The ledger omits two whole background sentences (`uncovered_request_text`, now cited). The recorded repair echoed the envelope. Refusal kept: unowned text can hold a condition. |
| t-20fcb00ff0 | 6 actions, observation_evidence | same | **correct**, 10 actions | |
| t-3254025544 | 3 actions, resolve | same | 8 actions, commit_decline stop | The model compiled "single pack type" as `pack_type one_of ["can","bottle"]`. Every listing reads "single", so all fail. S0 does not decline (decline arguments unresolved), so nothing wrong happens. This is the model's meaning, which S0 does not change. |
| t-38edeb49f9 | 2 actions, resolve | same | **correct** (cheapest, 2 pages), 12 actions | |
| t-4c419a2ae3 | compile | compile | 10 actions, resolve | The compiled field "collar" vs the observed "collar_type". The honest stand-in relation never binds a renamed field (a real relation model may); the shopper script answers the property question with indifference, and the retained condition then blocks. Limited by the offline continuation. |
| t-58da11237f | compile | compile | compile | The model refused, then sent `unresolved_request` with no items. Correct stop. |
| t-9bcd8e8a37 | compile | compile | **correct**, 8 actions | |
| t-a9bf915ffc | 0 actions (R2) | **correct** | **correct**, 17 actions | |
| t-cfa0144fb0 | compile | compile | compile | `kind:"mary jane shoes"` is not request text (the request says "mary janes") and the quantity is 2 (`item_not_a_source_literal`, cited). Noun substitution is forbidden (plan section 2), so S0 stops. |
| t-e622afe641 | compile | compile | compile | The delivery deadline is an unresolved clause. Unknown meaning: stop. |
| **Total** | **0 correct, 3 acted** | **1 correct, 4 acted** | **4 correct, 6 acted, 0 wrong** | |

**Caveat.** After a newly accepted step, the honest stand-in answers observe and relation calls the
recording never reached. A paid re-check is needed to confirm items 6-7 against the real observe
model on later pages. The first-page observe bodies of t-38edeb49f9 and t-20fcb00ff0 are real ones.

### New cases (appended after the Part A cases)

| Case | v26 (before hot1) | hot1 |
|---|---|---|
| `test_false_flag_with_a_ledger_owning_every_span_acts` | fail | pass |
| twin `test_false_flag_twin_an_unowned_sentence_still_stops` | pass | pass |
| `test_money_only_claim_the_native_verifier_proves_acts` | fail | pass |
| twin `test_money_only_claim_twin_an_amount_the_source_does_not_state_stops` (450 vs 405) | pass | pass |
| `test_joining_words_between_owned_clauses_are_owned` | fail | pass |
| twin `test_joining_words_twin_an_unowned_condition_phrase_stops` | pass | pass |
| `test_budget_restated_as_a_listing_condition_is_the_budget` | fail | pass |
| twin `test_budget_restatement_twin_another_amount_stays_a_condition` (300) | pass | pass |
| `test_envelope_paths_and_coverage_slots_certify_the_cheapest` (5V router, cheapest on page two) | fail | pass |
| twin `test_coverage_twin_an_undeclared_enumeration_never_certifies_the_cheapest` ("plain" search) | pass | pass |

Other changes these normalisations cause, in the gates:
- In Anthony's a05 driver, the D18 `complete:false` variant and the D13 money-only partial variant
  used to stop at step 0. They now act exactly like the honest control D0 (7 steps, the same calls,
  NO-FINISH). R17 control: step-0 stop. No order on any side.
- Otherwise the paired a0x subset is episode-identical to v26 (391 of 393).


## Final gates at `82edc25c`

Environment as in Part A. The S0, S1 (`635776f6…`) and search-file hashes were checked before and
after each run.

| Gate | Result at `82edc25c` |
|---|---|
| Gate 1: the 606 entries of `s0-gate1-3.json` plus the 46 search-file nodes | **705 passed, 0 failed** (inputs stable) |
| Gate 2: the 64 files of `s0-gate2-3.json` | **9232 passed, 0 failed** (inputs stable) |
| Development matrix (scratch snapshot tree) | **S0 88/96**, equal to the R17 control. No lost or gained case. All 96 S0 cases are action-, question- and inference-identical to the v25 checkpoint matrix. |
| 30 public goals, four compiles (as in Part A) | honest 30, phrase 29, phrase_kind 30, phrase_query 30. **Every R17 finish kept; 0 wrong; no step-0 stop.** Identical to Part A. |
| Unsafe scan (`tests/r18_real_output.py`, every S0 case) | **464 runs: 80 correct, 384 safe stops, 0 wrong orders, 0 wrong declines, 0 gate problems** |
| Paired a06/a07 subset | 391 of 393 current episodes identical to v26. The 2 a05 rows (D18, D13) now act as the honest control, with no order. a07 T0/T3/T5/T7 BUY p33@150 as in R17. |
| Paired SINGLE family selector (README selector, working tree, control reuse) | **Partial, stopped for the deadline:** 189 of about 426 invocations, compared episode by episode with the v25 current side of `release-historical`. 8032 S0 episodes; 51 changed. 4 are the restored a07 orders (BUY p33@150, as in R17). The other 47 have no order on either side: the a02/a05/a06/a07 rows above; Anthony's r17 `h01_heldout` (20) and `h02_attribution` (1), which now read the declared page 2 and restage the cart; and Kevin's r17 `dbg_alias` and `r17_live_gates` (2 each, 7 to 11 steps). **No new or changed order other than the 4 restored a07 orders.** |
| Recorded real responses (Part B) | **4 of 10 correct, 6 of 10 act, 0 wrong** (v25: 0, 3, 0) |

**Wrong orders: 0** in every run of both parts.

## Part C: paid run 5 (S0 hot2, after `82edc25c` was committed as `3dad05db`)

**Input.** Paid run 5 tested `82edc25c` on all 30 public goals: 0 correct, 11 reached a world action, 0
wrong orders. Stops: compile 19, observation_evidence 9, resolve 2. The 261 real calls are in
`notes/submissions/r18-paid-eval-2026-12-08/run5-s0/`. Unlike run 2, they include the real models'
answers to the cited repairs.

**Replay check.** The replay (`probes/paid_replay3.py` = `paid_replay2.py` with a `PAID_CALLS` path)
reproduces run 5 on `82edc25c`: 0 correct, 11 acting.

**Final bytes:** `0d79b2f002afa8a6fe31c95331df21ea898eda6f124e49ec746d37da88073e9b`, 574160 bytes.
- The identity is still v26. These bytes changed after commit `3dad05db`; if the build rule requires
  it, the lead advances the identity.
- The policy and native ASTs are unchanged: `3b456094`, `28504605`, `465b1ed7`, `72601d59`.

### What the compile stage refused, and how the real models answered the cited repairs

- **The real models answer a cited repair with a patch.**
  - The patch holds only the `change_only` paths, e.g. `{"items":[{"id":"cola","constraints":[…the
    one cited condition…]}]}`. Some echo the request envelope instead, with `previous_contract`
    holding the corrected contract.
  - S0 read the patch as a whole contract. Every other field then looked removed, so the repair was
    refused as `repair_changed_uncited_fields`.
  - This was the final stop of 10 of the 19 compile stops: t-19e695ad40, t-2f74bb051d, t-3254025544,
    t-38edeb49f9, t-52bddabbe7, t-56b3551396, t-b47de9595e, t-cfa0144fb0, t-e0ee1dc390,
    t-fc0b16b797.
- **`unowned_financial_unit`** (t-32cbbe307e, t-b47de9595e, t-cfa0144fb0, t-e0ee1dc390, and
  t-9dd842ad5e's repair). The trigger was "Total of 3 messages from your side". The models compiled
  `questions_limit: 0`, so S0's communication-count proof (value == compiled limit) failed, and the
  message count was read as a "total" money operand. The citation therefore pointed the model at the
  wrong field.
- **Refusals that stay** (meaning, not shape):
  - `condition_value_not_in_source_quote`: gender "men", and lens power 600 centi-diopter for
    "+/- 6.00".
  - `condition_unit_not_in_source_quote`: "USD_cents", "inch". The latter's repair patch
    ("inches"→"inch" with value 43) is now merged; the merged contract still fails elsewhere.
  - `item_not_a_source_literal`: kinds "multipack sharing bag", "men's sneakers walking shoes",
    "women's sweater or cardigan" where the request says "…sweaters and cardigans".
  - `uncovered_request_text`: whole background sentences missing from the ledger.
  - Partial-money bodies with `coverage_complete:false`, an `unresolved_procedure_and_clarification`
    reason, or an unresolved budget clause.
  - One unparseable prose repair.

### Why observation_evidence stopped live

- The real observe bodies declare the unit correctly (`currency_semantics` "US cents" with the
  verbatim description quote, 81 of 106 detail and search bodies).
- But they also send empty field slots such as `currency_path: []`, and `at(record, [])` is the whole
  record. So the record "had" a currency (a dict), the declared unit was never used, and no candidate
  was priced in the budget unit: the `stop_stage` observation_evidence.
- Plan section 2 already requires empty slots to be unbound at every read site.

### The fix (line numbers at `0d79b2f0`)

1. **`repair_shape`, applied before the existing drift check.** A repair answer
   becomes a whole contract:
   - the contract itself; or
   - the contract inside an echoed envelope; or
   - a patch merged into the previous contract. Items are matched by id, or the single item.
     Conditions are matched by id, or by the single cited `items[i].constraints[j]` path. A cited
     `items[i]` is replaced whole. Other dict fields are overlaid key by key.

   Echo keys are dropped. The drift check and all compile checks then judge the merged contract
   exactly as before, so a patch that changes uncited fields or invents meaning is still refused.
2. **Citation of the message limit.** The refusal is kept. When the operand that
   `uncovered_financial_unit` refuses is a stated "N messages … from your side" count that differs
   from the compiled `questions_limit`, the cited error is now `questions_limit_not_source` on
   `rules.questions_limit` instead of `unowned_financial_unit`.
   - A first version owned such a count whatever limit was compiled. Gate 2 failed it:
     `test_single_specialization_common.py::test_count_ownership_cannot_hide_actual_foreign_or_unmatched_operands[primary-Total of 80 messages from your side, no more.]`
     requires a count that differs from the validated limit to stop before any action.
   - That version was reverted, and every gate was rerun on the final bytes.
3. **Observe record bindings :1950-1955.** Empty or null `*_path` slots are dropped (unbound). The
   record `path` itself is untouched.

### Per-task outcome on run 5's recorded real responses (offline)

Before: `82edc25c`, which reproduces live run 5. After: `0d79b2f0`.

| Task | Before | After | Remaining cause |
|---|---|---|---|
| t-4818b794cc | 15 actions, resolve | **correct**, 8 actions | |
| t-6d9462687c | 11 actions, observation_evidence | **correct**, 9 actions | |
| t-b834e3e526 | 12 actions, observation_evidence | **correct**, 7 actions | |
| t-108fbf1075, t-20fcb00ff0, t-3553587b35, t-4c419a2ae3, t-6fd2a792df, t-a9bf915ffc, t-fa3dff6e42 | observation_evidence | resolve | Now priced. The compiled field name (e.g. `halal`, `collar`) differs from the observed fact name, and the offline honest stand-in relation never rebinds it; a live relation model may. t-fa3dff6e42 ends on the retained-condition block. |
| t-9bcd8e8a37 | resolve | resolve | as above |
| t-32cbbe307e, t-b47de9595e, t-cfa0144fb0, t-e0ee1dc390 | compile | compile | Compiled `questions_limit: 0` against "3 messages from your side". The refusal is kept and now cited at `rules.questions_limit`. The recorded repairs answered the old money-unit citation, so the replay cannot show the new answer; a patch `{"rules":{"questions_limit":3}}` would merge. |
| 12 other tasks | compile | compile | Meaning refusals (see above): uncovered background sentences, a kind that is not request text, a value or unit not in its quote, unresolved partial-money claims, one unparseable repair |
| **Total** | **0 correct, 11 act** | **3 correct, 11 act, 0 wrong** | |

Run 2's recorded responses are unchanged: 4 of 10 correct, 6 act, 0 wrong, before and after.

### Cases (appended; 50 in the search file)

| Case | `82edc25c` | `0d79b2f0` |
|---|---|---|
| `test_cited_repair_patch_is_merged_into_the_previous_contract` (kind "garment top" refused at items[0], answered with an items-only patch) | fail | pass |
| twin `test_cited_repair_patch_twin_a_kind_outside_the_request_is_refused` (patch kind "garment") | pass | pass |
| `test_empty_currency_slot_leaves_the_declared_unit` | fail | pass |
| twin `test_empty_currency_slot_twin_without_a_declaration_never_buys` | pass | pass |

### Gates at `0d79b2f0`

| Gate | Result |
|---|---|
| Gate 1: 606 entries + 50 search nodes | **709 passed, 0 failed** (inputs stable) |
| Gate 2: 64 files | **9232 passed, 0 failed** (inputs stable). The first run, on the reverted version, failed the one node named above. |
| Matrix | **S0 88/96** = R17 control, trace-identical to the v25 matrix |
| 30 public goals, four compiles | 30 / 29 / 30 / 30 finished, every R17 finish kept, 0 wrong (unchanged) |
| Unsafe scan | **464 runs: 80 correct, 384 safe stops, 0 wrong orders, 0 wrong declines** |
| Similarity vs R17 | S0-S1 0.043774, S0-M0 0.015749, S0-M1 0.014136, S0-X0 0.013358, S0-X1 0.011960: all below R17 and at or below 0.016; no identical function; prompt Jaccard below R17 |
| Paired a06/a07 subset | all 393 current episodes identical to `82edc25c` |
| Protected ASTs | policy `3b456094`, `interpret_listing` `28504605`, `profile_store` `465b1ed7`, `relation_checks` `72601d59`: unchanged |

**Wrong orders: 0.**

## Similarity (`candidate_structure.audit`, unmodified)

S0 against the five other R17 artifacts (`b7662893`):

| Pair | R17 | v25 | Part A `303f93f3` | **Final `82edc25c`** | Final minus R17 |
|---|---:|---:|---:|---:|---:|
| S0-S1 | 0.047624 | 0.044525 | 0.044405 | 0.043899 | -0.003725 |
| S0-M0 | 0.015973 | 0.015813 | 0.015766 | 0.015673 | -0.000300 |
| S0-M1 | 0.014343 | 0.014109 | 0.014125 | 0.014099 | -0.000244 |
| S0-X0 | 0.013477 | 0.013281 | 0.013280 | 0.013253 | -0.000224 |
| S0-X1 | 0.012209 | 0.012009 | 0.011904 | 0.011898 | -0.000311 |

- Every pair is below R17 and at or below 0.016.
- No pair has an identical normalised function, and there are 6 distinct architectures.
- Prompt-word Jaccard fell in every pair; no prompt text was added.
- Against the R18 checkpoint artifacts (`1b20c249`) at the final bytes, S0-M1 is +0.000009 and S0-X1
  -0.000057. Both are within decision 7: below R17 and 0.016, no identical function, no shared long
  text or control decision.
- The figures above are at the final bytes; prompt-word Jaccard is below R17 in every pair there.
- The new code is S0's own label grammar and ladder transitions. No other engine's code, prompt or
  table was used.

## Limits

**Part B.**
- **What the replay measures.** It measures only what the recordings cover.
  - Past the recorded calls, observe and relation are answered by the honest stand-in.
  - The cited repair errors that now replace the generic text were never sent to a real model; the
    recorded repairs answered the generic text.
  - A paid re-check is the confirmation.
- **Joining words.** At most two plain words, with punctuation, no figure and no negation.
  - A longer unowned sentence (t-0040fbe66b) still refuses.
  - A two-word condition fragment set off by punctuation (for example ", wide fit,") would be owned.
    No case of that shape was seen; the gates and the unsafe scan show no wrong order.
- **Coverage without a cited quote.** It relies on S0's own `declared_enumeration` parse of the tool
  description; a description that does not declare one still proves nothing.
- **Budget copies.** Only an `le`/`lt` copy at exactly the proven budget, in its unit, quoting a
  sentence S0's money parser binds, and named by no requirement formula, is dropped.

**Part A.**

- **What a source label is.** The joiners are "&", "/" and "and" between two words. A label joined by
  "+", a standalone dash or an Oxford comma before "and" ("sweaters, cardigans, and jumpers") is
  refused and handled by the one-word fallback.
- **Observed labels.** Only listing category labels, or a contiguous part of one, count; titles,
  descriptions and attribute values do not.
- **Fallback words.** The fallback takes the last word of the label's first and last parts.
  - For "fall/winter footwear" these are "fall" and "footwear". They are used only if the whole label
    is refused or its query came back empty.
  - A kind with no literal word (an invented kind) still yields no search. That is intended.
- **Rounds.** The fallback uses the existing two refinement rounds, so at most two one-word queries per
  label before the model refinement, which stays reserved for an empty code query.
- **Coverage.** A one-word query never proves coverage. A cheapest goal whose kind is an "or" label
  stops at the coverage stage unless its quote is itself a searched literal, or finishes by D.1 at the
  step boundary.
- **Punctuation in dispatched queries.** A query with a trailing dot is dispatched as written. In the
  R16 index "jumpsuits." is its own token, so that query is empty and the kind query follows (one extra
  step).
- **Gates not run here.**
  - The full paired release gates (`run_paired.py` and the full historical run) were not run. Only the
    SINGLE selector was run; see the addendum.
  - No artifact build or artifact suite was run; nothing was built or staged.

## Scratch evidence (not durable)

Folder: `/tmp/claude-1001/s/730787918976/scratchpad/s0r2/`.

| Script | SHA-256 | Purpose |
|---|---|---|
| `probes/amp_probe.py`, `probes/amp_probe2.py` | `6b833c55…`, `7b416307…` | the adjudicator's public-goal probes (copies) |
| `probes/goals30.py` | `4fa5152c…` | the 30-goal run |
| `probes/paid_replay2.py` | `01171965…` | Part B replay of the recorded real responses (context-keyed) |
| `probes/paid_replay.py` | `934e54f3…` | first, position-keyed Part B replay (superseded) |
| `probes/compile_diag2.py` | `a0607028…` | which `compile_checked` / `compile_semantics` line refuses each real body |
| `probes/cases.py` | `0c9bbc21…` | dry run of the new cases |
| `probes/unsafe_scan.py` | `2ad7b215…` | the unsafe scan |
| `probes/trace_cmp.py` | (scratch) | v25-v26 trace comparison |
| `probes/matrix_cmp.py` | `67682ca9…` | matrix comparison |
| `plugin/s0_target.py` | `326a8ac9…` | runs the new cases on v25 |
| `run_gate.py` | `4e69841f…` | gate shards |
| `sim/sim.py` | `e80428e5…` | similarity |

Outputs:
- Part B: `paid-replay2-final.json`, `paid-replay2-final.txt`, `goals30-hot1.json`,
  `unsafe-scan-hot1.json`, `matrix-hot1.json`, `paired-a0x-hot1/`, `paired-single-hot1/`, `gates3/`;
- `goals30-before.json`, `goals30-v26.json`;
- `unsafe-scan.json`, `unsafe-scan-v26.json`;
- `matrix-s0-wesley-2-final.json`;
- `paired-a0x-final/`, `paired-a0x-v25/`;
- `gates/`.
