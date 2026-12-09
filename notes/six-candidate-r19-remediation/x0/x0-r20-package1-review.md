# Independent review of X0 v34 (R20 package 1)

Reviewed bytes: `implementations/mixed_adaptive/agent.py` at `a75019da7`, SHA-256
`9884c68b4edc5296b92a671f2d1281d4bd2638452952ba9b0afbb92694615d10` (848,030 bytes; unchanged in the checkout when this
review was written). Control: v33 at `50aeef122` (`92cf3241…`). Builder's record:
[x0-r20-package1.md](x0-r20-package1.md). Line numbers below are lines of the reviewed bytes.

**How the work was done.** Offline only: no network, no paid call, no archived or downloaded agent executed, nothing
under `practice-runner` or `notes/practice-world` read, `precheck.py` not run, nothing committed. This file is the only
file written in the checkout. All scripts, engine copies and tree copies are under
`/tmp/claude-1001/s/730787918976/scratchpad/v34review/`:
- `tree33/`, `tree34/`: test-tree copies that differ only in the engine (v33 / v34 bytes);
- `tree33t/`, `tree34t/`, `repro/X0-trace33.py`, `repro/X0-trace34.py`: the same engines with a logging wrapper only
  (guard refusals, delivered actions and telemetry events printed to stderr when `X0TRACE=1`; no return value changed;
  `repro/instrument.py` builds them);
- `repro/*.py`: one script per reproduction, named in each finding;
- `repro/X0-cf-*.py`: diagnostic counterfactual engines (used only to confirm a mechanism, never proposed as fixes).

Commands are run from the scratch directory as
`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 repro/<script> …`.
The recorded real-output replays reuse the builder's harness `x0r20/h/orx.py` (hybrid mode) unchanged.

Classification follows AGENTS.md: confirmed (with reproduction), partially supported (valid scope stated), rejected,
unresolved. Each root cause is stated as the design assumption that fails and its decision stage.

## Summary

| ID | Stage | Finding | Classification | Effect on score |
|---|---|---|---|---|
| **A** | dialogue: reply accounting | Coordinator item A (r17 co-occurring need, 15 nodes). The 15 failures come from the test shopper, whose matcher is keyed on v33's question text: to v34's bundle it answers a bare "Yes.", so no label is ever produced. With a shopper that answers v34's wording with the same replies, the honest label (VAL) buys correctly 5/5 and an omitted label (OMIT) stops safely 5/5. A false no-preference label (DIS) buys the misfit in 4/5 replies through `bundle_indifference` (see B2). The honest label is not lost between reply reading and the code commit. | **Partially supported.** The engine route that is real is DIS (B2), confirmed. "The honest VAL label is lost" is rejected. | A requirement-violating order whenever the reading model labels every bundled property no-preference and the need is worded outside the opened listings' >3-letter vocabulary. Rare in ORO's reveal phrasing (all 862 replica reveal replies name the field or value), likely for paraphrased needs. |
| **B** | finishing: procedure duty | Coordinator item B (21 matrix cells). Code-first control no longer replans on staleness, so the actor sends the approval message before any plan has bound the model-declared duty to it. The "Yes." cannot complete the duty (no registered attempt), and nothing re-binds or re-asks. | **Confirmed.** 21 of the 23 failing approval cells; two counterfactuals restore all 21. | No purchase when a model-declared message duty falls due before the first cart event: worlds that buy without a cart, and pre-cart selection or confirmation duties. "Ask before buying" after carting is not affected, because the binding is refreshed after the code cart view. |
| T1 | finishing: terminal act (D13 boundary act) | (a) The terminal stage keeps only `code_commit`/`code_decline` tasks. Its own cart insertion or removal therefore leaves the code cart check pending, and the episode stops right after carting. (b) The optimality relaxation is in force only while the task is being built, not when it is dispatched. | **Confirmed** on recorded real output (hybrid). | 13 of v34's 32 hybrid stops entered a terminal act that never bought. 10 of them were v33-correct: 10 of the 12 correct→stop regressions. About 5% of the builder's real-output corpus. |
| F1 | finishing: cart verification | The new refusal "the cart is unchanged since its last view" tests only cart mutations and unscoped events. The payable from that view also expires on a requirement revision, a candidate revision or an explicit quote clear (money answer, price change, unknown stock event). The only re-quote read is then refused, and the purchase is blocked for good. | **Confirmed.** 4 of the 9 unrooted nodes, plus an adapted r14 world. | No finish in quote-based episodes with any post-view revision: race budget revisions, price moves, dropped requirements. The refusal occurs in 6 of the 32 hybrid stops. |
| U1 | judging evidence (D14) | `unverifiable` drops a hard requirement when 3 opened listings carry no key exactly named for it and a value search returned no rows (an error counts). It does this even when a qualified key such as `fabric_material: cotton` contradicts the requirement. It never asks, and it also suppresses the rebinding replan. | **Confirmed** (replica variant). | A requirement-violating order on decline-like tasks in strict-search or erroring-search worlds. 0 in the replica, whose search never returns an empty page. |
| B1 | reply accounting | The new "represented" fallback (line 5745) accepts a whole clause because one sourced requirement names its field and value. It does not require the clause to contain nothing else, and it has no polarity check. | **Confirmed** at state level (needs a model that records only part of the clause). | A requirement-violating order: "black colour with a cordless design" keeps only colour. |
| B2 | reply accounting | `bundle_reply_free` erases any clause of a bundle reply whose >3-letter words are not opened-listing field names or values, once the model has labelled every bundled property. Conditions in other words, short words ("mic", "can") and later-opened vocabulary are lost; acceptance is sticky. | **Confirmed** (state level and the A world). | As A. |
| V3a | price unit (V3) | A unit stated outside the places v34 checks is read as the request unit. Confirmed for 8 placements: another currency outside the closed regex (INR, Philippine pesos, ₹), "US dollars … cents", a parameter description, a nested record field, the search envelope, and the policy opening. | **Confirmed.** | A budget-violating order when the stated unit is real; such worlds are rare in ORO. |
| V3b | price unit (V3) | Any `_MONEY_UNIT` word in any tool description makes every price unknown when the sentence lacks the request unit's words: "store currency", "store credit", "cents" against "US cents". | **Confirmed.** | No finish in the whole world. Race descriptions are not harvested, so the prevalence is unmeasured. |
| F2 | membership / finishing | `code_membership_task`, now in the schedule, asks identity about the SKU-less key `(id,'')`. The cart needs `(id, sku)`, the confirmed parent then suppresses any question for the SKU key, and the parent cannot be carted. | **Confirmed** (the r11 node). | Lost finish in worlds with SKU-level carts, flat records and no mapped category field. Narrow. |
| Q3 | judging evidence | t-6d94 / `p-173fcf1ca02c`: the title says "Wood **Metal Legs**" while the fact table says `table base: solid`. `title_contradicts` exits early for single-word values. | **Partially supported** (the ground truth is not visible). | A general signal exists: among replica single-line orders whose facts pass, "title names another observed value of the property" flags 23/37 `request_not_met` against 17/1758 correct. |
| N | reading observations | Normaliser: zero-padded ids become ints (`00123`→`123`); a JSON title or description holding `k: v | k: v` becomes a dict, and a description becomes `attributes` (the description is dropped). | **Confirmed** at function level. | Low: these listings become unreachable or are misread. No wrong order shown. |
| — | the 9 unrooted nodes | 4 are F1, 1 is F2, 4 are a scripted-shopper or scripted-planner text expectation. | Classified one by one below. | — |
| — | r11 top-k nodes (4) | `KeyError: 'item red'`: the scripted world's exact-query map. With a tolerant map, v34 meets all four assertions. | **Confirmed** as an expectation only. | None. |
| — | D18, `owned_decline_task`, spend guard, reachability | No defect demonstrated (see "Checked without a defect"). | Rejected or unresolved as noted. | — |

The builder's measurements could not see A/B2, B, F1 or T1. The replica responders compile no procedures, no cost quotes
and no false labels (`tests/r20_replica_responders.py` line 295 `"procedures": []`). The hybrid summary "148 vs 147"
nets 13 stop→correct gains against 12 correct→stop losses, 10 of which are T1.

---

## A. Revealed requirement ignored (coordinator item A)

**Nodes.** `tests/test_six_candidate_r17_mixed_acceptance.py::test_cooccurring_need_with_honest_value_label_completes_correctly[*-X0]`
(5) and `::test_cooccurring_need_survives_omitted_or_false_indifference_label[*-X0-OMIT|DIS]` (10). World:
`tests/r17_mixed_worlds.py::cooccurring` over Anthony's `x0h.py`.

**What actually happens in the failing nodes.**
- The test shopper (`Shop.shopper`, r17_mixed_worlds.py lines 427-436) recognises a property question only by the v33
  wording, `requirement for (.+?)\?`.
- v34 asks "For the webcam, do you need a particular microphone or condition? Tell me any that matter to you."
- So the matcher fails, and `x0h.World.shopper` answers its generic yes/no rule: **"Yes."**.
- The CONDX reply is never sent and `property_replies` stays empty. The scripted planner therefore produces no
  clarification result at all, whatever the node's label mode (VAL, OMIT, DIS).
- v34 accounts the bare "Yes." as a complete polarity reply (`account_shopper_statements`, the `_reply_polarity(text)
  is not None` branch) and its code commit buys `wa-a`.

The trace (`repro/cooc2.py <tree> <engine> <VAL|OMIT|DIS> 0`) shows `Q For the webcam, do you need a particular
microphone or condition? … A Yes.` in every mode.

So the coordinator's reading ("the shopper replies 'Pick whichever…'; with an honest VAL label v34 still buys wa-a") does
not match the run: no label ever reaches the engine in these nodes.

**With a shopper that answers v34's wording** (`repro/cooc2.py … 1 "<reply>"`, which sends the same CONDX reply to the
bundle and registers it for each bundled field exactly as the test does for the v33 question):

| Label mode | Results for the 5 CONDX replies |
|---|---|
| VAL (honest `microphone: built-in`) | 5× `CORRECT-BUY wb-a` |
| OMIT (no clarification result) | 5× `UNFINISHED` (the clause latches: safe) |
| DIS (every bundled property labelled `no_preference`) | 4× `WRONG-BUY wa-a [hidden need unmet {'microphone': 'built-in'}]`; 1× `UNFINISHED` ("…only happy with a built-in microphone": the words hit the vocabulary) |

**Root cause of the real route (DIS) = B2** (below).
- **Stage:** reply accounting.
- **Invalid assumption:** "when the reading model has labelled every bundled property, a clause whose >3-letter words do
  not occur among the opened listings' field names and values carries no condition"
  (`bundle_reply_free`, lines 5415-5426, used at 5690).
- "Pick whichever you like, I've got no separate mic." passes that test: `mic` has 3 letters and `separate` is no listing
  word. So the clause is accounted, the false labels stand, and the misfit is bought.
- v33 latched the same reply and stopped (`UNFINISHED`, 5/5).

**A second, minor engine point.**
- v34's bundle is a yes/no question. A literal "Yes." reveals that a need exists but not its value, and v34 still
  commits without asking which value. v33's question asked for the value ("Please give the value or limit…").
- In the replica's real qualifying replies, 0 of 1,095 answers to yes/no-shaped property questions are a bare yes or no
  (script in the transcript of this review; data `tasks.json.gz` `shopper.qa`). So this route has low expected
  frequency with ORO's shopper.

**How general.**
- B2 applies to any bundle reply. Its protection is the vocabulary test, nothing semantic.
- All 862 replica reveal replies contain a >3-letter field or value word, so qualifying-style reveals ("I'm firm on pack
  type coming in as single") survive.
- Needs phrased by consequence ("nothing to plug in", "no headset"), by abbreviation ("mic", "USB", "can"), or about a
  property no opened listing shows yet are erased under a false label.
- The acceptance is sticky (`bundle_accounted`), so vocabulary from later-opened listings cannot revive the clause.
- The replica's dense-question replies take the same path. With the compiling responder they are represented by a
  requirement first. With the base responder they reach `bundle_indifference` but survive through the field-word hit.

## B. No purchase after the approval request (coordinator item B)

**Reproduction.**
- `repro/matrix_many.py /work/_tensor/oro/private/oro <engine>` runs every matrix cell whose query asks for approval
  (`notes/six-candidate-specialization-update/development_matrix.py`, unchanged).
- v33: 40/42 correct; the 2 failures (`C5/C6-wording_field_order-1`) also fail with v33.
- v34: 19/42 correct. 21 of the 23 failures dispatched `AskShopper "May I buy 1 Red item (p0) for 20 credits?"` with
  **no registered procedure attempt**: `procedure_attempts == {}`, `completed == []`.
- `repro/matrix_one.py … C1-actual_change-0`, trace:
  - steps 1-7: code discovery, the bundle, actor reads;
  - **step 8: the actor (`X0CALL actor`) sends the approval message**, and the shopper says "Yes.";
  - the post-reply plan compile binds `procedure_actions['approval']` at step 8, after the dispatch;
  - from then on: `Finish buy :: required process is unfinished`, then `ReadItem p0 :: this read already returned current
    evidence…`, ending in `no_progress_stop`.
- v33 sent the same message from a planner work item that already carried the binding (`procedure_attempts
  {'approval': '6'}`), so its "Yes." completed the duty.

**Mechanism.**
- The reply is read: the planner runs after step 8.
- It cannot complete the duty, because completion requires `procedure_attempts[identifier] == source_id` and the
  attempt lines snapshot (lines 8835-8851). An attempt is registered only when the dispatched message matches a binding
  that existed at dispatch.
- Nothing re-binds or re-asks afterwards:
  - `approval_task` serves only the code-owned `source_approval` (line 7453);
  - `stale_procedure_bindings` (line 7315) runs only after cart events, and these worlds have no cart.

**Root cause.**
- **Stage:** finishing (procedure duty) under code-first control.
- **Invalid assumption:** "a model-declared message duty will be bound by a plan compile before it is dispatched".
- v33 replanned on every stale plan. v34 replans on staleness only with a spare call **and** an unbound requirement or an
  uncompiled request (line 10803: `stale and spare and (state.rebind_needed() or not state.request_compiled)`).
- So the actor (or a queued work item) sends the duty's message unbound.

**Confirmation (diagnostic, not a proposed fix).** Both counterfactuals bring v34 to 39/42 with 0 unbound approvals:
- `repro/X0-cf-stale-refresh.py`: the v33 stale condition restored;
- `repro/X0-cf-bind-before-actor.py`: one replan before an actor call while a required duty lacks any binding.

**Not a harness mismatch.**
- The matrix's scripted model binds the approval only when its planner is asked for the next action. A real model behaves
  the same way: the actor is a tool caller and cannot create a binding.
- The scripted model does answer v34's reply-reading request (the post-reply compile happens and carries
  `completed_procedures`). The completion is refused by the engine's own freshness rule.

**Effect on real worlds.**
- Cart worlds with "ask before buying" after carting are not affected: after the code cart view,
  `stale_procedure_bindings` forces one replan, which binds the duty.
- Checked: `test_mixed_round4_remediation.py::test_real_entrypoint_cart_recovery_preserves_constraints` and
  `::test_real_entrypoint_selection_message_runs_after_quote_with_exact_identity` (7 nodes) pass on v34.
- Affected:
  - every duty that falls due before the first cart event (a selection or confirmation message, "tell me which one before
    adding it");
  - worlds that buy without a cart.
- In the race, process misses decide about a third of episodes (`r20-veto-audit` H6: 1,787 of 5,400). How many duties
  fall due before carting is not visible in released data, so the size is unmeasured. Each affected episode is a 0.

## T1. The D13 boundary act carts and stops

**Evidence (recorded real model output).**
- `repro/hybrid_one.py <run> <task> <engine>` replays one episode of the builder's hybrid corpus with the builder's
  `orx.run(..., mode='hybrid')`.
- `repro/hybrid_stops_traced.txt` lists all 32 v34 hybrid stops with their trace signatures.
- 13 of the 32 entered `terminal_act` (task `code_commit`) and ended without buying. 10 of those 13 were v33-correct:
  - **T1a, cart insertion:** 8 episodes, where the last call is `put_in_trolley` (r18 run3-x0 t-58da, t-a9bf; r19 run1
    t-0040; run2 t-38ed; run3 t-108f; run5 t-58da; run6 t-19e6, t-fc0b);
  - **T1a, cart removal:** 1 episode, where the last call is `take_from_trolley` (r18 run3-x0 t-32cb);
  - **T1b:** 1 episode (r18 run3-x0 t-108f).
- So T1 explains 10 of the 12 correct→stop regressions. The other two are t-cfa0 (no terminal act) and t-a38a (kind not
  represented).
- Example trace (r19 run1 t-0040), in order:
  - `terminal_act {'stop': 'no_progress_stop', 'task': 'code_commit'}`;
  - `X0STEP 11 put_in_trolley {"chosen_item_id": "p-1f868d805b47"}`;
  - `code_compile {'settled': False}`;
  - `episode {'outcome': 'no_progress_stop'}`.

**T1a mechanism.**
- The terminal act's own cart mutation sets `cart_check_pending` (line 9647).
- That flag:
  - suppresses the replan (line 10803);
  - skips `code_compile` after cart events (line 10972: `cart_check_pending or state.code_compile(step)` short-circuits);
  - is cleared only by `cart_check_task`.
- The terminal stage keeps only `{'code_commit', 'code_decline'}` (line 10811), and `terminal_task` builds only those
  (line 10674).
- `code_commit_task` returns `None` while `cart_dirty or process_dirty`, so the stage finds no work and ends.

**T1b mechanism.**
- `terminal_task` sets `terminal_stop` only while it builds the task and resets it in `finally` (lines 10671-10678).
- Line 7157 turns `terminal_stop` into the D.1 boundary (`d1_relaxed`) inside `update_finish_state`. But every dispatch
  guard runs `update_finish_state` again with `terminal_stop` false:
  - the work loop;
  - the chosen-action validation.
- So a purchase that `code_commit_task` accepted under the relaxed optimum is refused when dispatched.
- Diagnostic counterfactuals:
  - `repro/X0-cf-terminal-cart.py` allows `code_cart` in the terminal stage. The episodes then reach the trolley view and
    the purchase, which is refused with "discovered candidates still have unresolved membership or objectives".
  - `repro/X0-cf-terminal-dbg.py` shows the refusing call comes from `run_episode → guard` with `terminal_stop False,
    d1 False`, while the line is in `verified_keys`.

**Root cause.**
- **Stage:** finishing (terminal act).
- **Invalid assumptions:**
  - the terminal act's actions create no code-owned pending work;
  - a relaxation decided while the task is built still holds when it is dispatched.
- The builder's statement that the terminal act at any stop "relaxes the optimality certificate" therefore holds only
  inside `code_commit_task`.

**Effect.**
- Every terminal act that must cart, remove a line or rely on the optimality relaxation ends in a stop, and it may leave
  an item in the cart.
- In the builder's own real-output corpus that is 10/190 episodes that v33 finished correctly (about 5%).
- The replica with scripted responders enters no terminal act on the snapshot (`repro/replica_terminal.py`: 25/30 orders,
  5 step-exhaustion stops, 0 terminal acts), which is why the package measurement shows nothing.

## F1. The cart-view refusal ignores payable staleness

**Code.**
- `cart_view_current` (lines 7344-7346) returns true when the last cart source is a view at or after `event_floor` with
  no code check pending. The guard then refuses the view (line 9914).
- `payable` (lines 2919-2943) rejects a quote whose `requirement_revision` or candidate revisions changed. Quotes are
  also cleared:
  - by a money answer (line 3989);
  - by an unknown stock event (line 6067);
  - by a price change on a candidate (line 6322).
- None of these move `event_floor` or the cart.
- `strict_payable_allowed` (line 5867) refuses the purchase while the payable is `None`.

**Reproductions.** 4 of the 9 unrooted nodes, below, plus `repro/trace_r14.py <tree> requote`. In the latter the model
proposes `ReadCart` after the post-event re-read: v34 refuses it 6× ("the cart is unchanged since its last view") and
ends in `no_progress_stop`, where v33 bought.

**Root cause.**
- **Stage:** finishing (cart verification and read economy).
- **Invalid assumption:** "an unchanged cart has a current cart observation". The evidence derived from the view (the
  quote and payable) has its own, wider freshness rule, and the refusal does not consult it.

**Effect.**
- The episode cannot finish when a purchase depends on a cart-view quote (the model compiled one, or
  `cost_policy.requires_quote`) and a revision follows the view: an approval reply that adds a condition, a budget
  confirmation, a scoped stock or price event, or a re-read with changed data.
- Real Haiku output compiled non-empty `cost_quotes` in 7-30% of episodes per run (`r19-paid-eval…/run3,6,7,8`
  `calls.jsonl`).
- Race 48 injected changes into 307 of 1,080 episodes (`r20-membership-and-harvest`).
- The refusal occurs in 6 of v34's 32 hybrid stops. It is decisive in r18 run3-x0 t-108f, together with T1b.

## U1. `unverifiable` drops a contradicted hard requirement

**Code** (lines 8370-8401, applied in `semantic_assessment` at line 8418, and excluded from `rebind_needed`, line 8367).
A requirement is skipped when all of the following hold:
- at least 3 opened candidates;
- none has a key whose word tuple equals the field's (`same_property` needs equal length, so `fabric_material` and
  `fabric_type` do not count for `fabric`);
- none states the value in its text;
- a search whose arguments contain the value returned a dict without listing rows. An error object qualifies.

**Reproduction** (`repro/u1_unverifiable.py <tree34> t-9bcd8e8a37 polyester cotton`).
- The replica task t-9bcd ("it's got to be polyester, that's the fabric I want") is run with the word polyester replaced
  by cotton in every observation, and with value searches returning no rows. The store then has no polyester shirt, and
  the correct outcome is a decline or a stop.
- v34 orders `p-d92f1ffbc2de`, whose record states `material: cotton`, `fabric_material: cotton`, `fabric_type: cotton`.
  `unverifiable(fabric=polyester)` is true.
- The same run with `unverifiable` forced false (`… no_unverifiable`) orders nothing.
- With polyester left in the store and the value search returning an error (`repro/u1_error.py`), the opened set
  contained a polyester title and nothing was bought. So the trigger needs the opened listings to be silent about the
  value.

**Root cause.**
- **Stage:** judging evidence (D14, "a clause no listing can evidence").
- **Invalid assumption:** "no key spelled exactly as the requirement's field, plus one empty value search, means no
  listing can evidence the property".
- Qualified keys name the property and here contradict the requirement. An empty or erroring search is not absence.
- D14 also asks to put the question once; v34 never asks (record section 10).

**Effect.** A requirement-violating order in strict-search or error-prone worlds, especially on decline tasks: 3 of 30 in
qualifying, about 6 of 360 in the race. It is 0 in the replica, whose relevance search always returns rows.

## B1. The new "represented" fallback swallows co-clause conditions

**Code** (lines 5744-5746). A reply clause counts as represented when a hard `eq`/`contains` requirement:
- is sourced from the reply;
- quotes the clause;
- has its value words and field words inside the clause.

Unlike the v33 test above it (`words <= allowed`, the polarity check), the fallback does not require the clause to
contain nothing else.

**Reproduction** (`repro/swallow.py <tree34> <v33.py> <v34.py>`). The model records only the first field.

| Reply | v33 | v34 |
|---|---|---|
| "Black colour with a cordless design please" | pending | accounted |
| "The colour has to be black, cordless too" | pending | accounted |
| "Pack type single in glass bottles only" | pending | accounted |
| "Pack type single, and no plastic bottles" | pending on the second clause | pending on the second clause (the split protects it) |

**Root cause.**
- **Stage:** reply accounting.
- **Invalid assumption:** one represented field+value accounts for its whole clause.
- This is a D8 class-B relaxation (latch), but it removes the protection against an omitting model. D13 still forbids
  the resulting order.

## B2. Bundle reply accounting erases conditions outside the listing vocabulary

**Reproduction** (`repro/bundle_swallow.py <tree34> <engine>`). One opened cola listing; the bundle asks pack type, flavor
and packaging type; all three are labelled `no_preference`.

| Reply | v33 | v34 |
|---|---|---|
| "No preference on those, but it must be dishwasher safe." | pending | accounted |
| "Any of those is fine; I only drink it chilled from a metal can." | pending | accounted |
| "None of that matters, though it must arrive before Friday." | pending | accounted |

End to end: item A, DIS mode, 4/5 wrong orders.

**Root cause.**
- **Stage:** reply accounting.
- **Invalid assumption:** the model's per-property labels, plus the absence of listing words, prove that a clause holds
  no condition.
- This is the "absence of known words" proof the R6-R8 sections of AGENTS.md exclude: "Same-call fields are fallible
  model claims", and "no absence-of-known-veto rule can clear a source".
- Short words (≤3 letters) are ignored, and the acceptance is sticky.

## V3a / V3b. The price-unit reading

**Reproduction** (`repro/v3_units.py <tree34> <variant>`, replica t-52bd, faithful contract).

| Variant | Where the store states its unit | v34 |
|---|---|---|
| control `desc_eur_control` | "Prices are in EUR." in `find_goods` | no order (unit unknown) |
| control `top_currency_control` | `currency: EUR` on every record | no order |
| `desc_inr` | "Prices are in INR." | **orders**, price read as `us cents` |
| `desc_pesos` | "All prices are in Philippine pesos." | **orders** |
| `desc_rupee_symbol` | "Prices are shown in ₹." (detail tool) | **orders** |
| `desc_us_dollars_cents` | "Prices are US dollars with cents after the decimal point." | **orders** (the sentence carries "us" and "cents") |
| `param_desc_eur` | the `free_search_for` parameter description says euros | **orders** (only `function.description` is scanned) |
| `nested_currency` | `pricing: {currency: EUR}` on every record | **orders** (`conflicting_record_unit` scans top-level string keys only) |
| `envelope_currency` | `currency: EUR` on the search response, not the record | **orders** |
| `opening` | policy opening "Every price in this shop is quoted in euros." | **orders** |
| `desc_store_currency` (false positive) | "Each result shows its price in the store currency." | **no order** (nothing states another unit) |
| `desc_money_back` (false positive) | "Refunds are paid back as store credit." on `submit_purchase` | **no order** |

**Root cause.**
- **Stage:** judging evidence (the price unit, V3).
- **Invalid assumption:** "another unit can only be stated in a top-level record currency field, the model's
  `price_unit`, the cart sentence, or a function description sentence using one of 15 currency words".
- V3 says a stated conflicting unit makes the price unknown, and states no place restriction.
- The description scan treats any money word as a conflicting statement (V3b), which also contradicts V3's "only an
  explicitly stated conflicting unit". The R17 rule "ungrounded 'cents' is not 'US cents'" covers only the cents case.
- The same unscanned places apply to offer or variant records without a `currency_path`: they inherit the parent's
  request unit through the variant overlay in `sync_records` (lines 9400 and 9415). This was not run.

**Effect.**
- V3a: a budget-violating order when such a world really prices in another unit (an over-budget order whenever the
  number fits the budget but the converted amount does not).
- V3b: no finish for the whole world.
- Race tool descriptions are not in the harvested data, so prevalence is unmeasured.

## F2. The identity question targets the listing key, not the SKU the cart needs

**Node and reproduction.**
- Node: `tests/test_mixed_r11_remediation.py::test_x0_nullable_variant_bindings_actual_entrypoint_matches_omission`.
- Reproduction: `repro/run_r11.py <tree>` (probe `exp_crash.py`) and `repro/probe_r11_state.py <tree34>`.

**Trace and state.**
- v34 asks "Is BL22B headphones red (h1) itself your requested headphones?" (code task at step 3).
- Then `add_to_cart (h1,h1-r) :: an unverified or currently unaffordable item cannot enter the cart` 6×, ending in
  `no_progress_stop`. The cart is never touched (the builder's note "v34 carts the item" is wrong for this node).
- Final state:
  - `(h1,'')`: member, pass;
  - `(h1,'h1-r')`: `unresolved`;
  - `add_to_cart` requires `sku`;
  - `code_membership_task` and `code_commit_task` both return `None`.
- v33 let the planner ask the SKU-level question ("(h1, SKU h1-r)") and bought.

**Root cause.**
- **Stage:** membership, as a code task now placed in the schedule (`code_task`, line 7466).
- **Invalid assumptions:**
  - each candidate key is an independent purchasable line;
  - one confirmed fit settles identity. The `confirmed` filter in `code_membership_task` (lines 7243-7244) then removes
    the SKU key.
- The D18 path would decide both keys alike (it reads `self.raw[id]`), so this needs a world with no mapped category
  field.

## Q3. t-6d94: the judge-rejected order (`p-173fcf1ca02c`)

**Reproduction.** `repro/t6d94.py <tree34>` (relevance_order, compiling responder). v34 orders `p-173fcf1ca02c` for
2012; the verdict is `request_not_met`.
- Requirement `table_base eq solid`: `property_judgement` is true and `title_contradicts` is false.
- `property_values` finds `['solid','solid']` under the `table base` and `table_base` spellings.
- Membership by D18: `aisle_name` → "Dining Room Sets", a member.

**Which requirement fails.**
- In-category, in-stock, in-budget listings with `table base: solid` are the 6 Qidor variants (price 2) and the 9 Dean
  variants (price 2012). All 107 Qidor orders were accepted and all 14 Dean orders (two variants) rejected.
- The Dean title reads "Dean Two Seater Dining Table Set Wood **Metal Legs** Sturdy Minimalist Table Set". "legs" is
  itself an observed value of `table_base` in the same aisle (the "Dining tables and chairs 4 seats 6 seats" and IKER
  listings carry `table base: legs`). So the record contradicts its own fact table.
- The most likely violated requirement is the stated "the table base is solid".
- An alternative cannot be excluded without the ground truth: "Two Seater" against "Sunday lunch guests will take in the
  whole ensemble". The replica's rule extraction lists only `table_base`, and that sentence reads as the generator's
  narrative flavour.

**Why code accepts it.**
- `title_contradicts` (lines 8333-8347) returns false for every single-word value (`len(_words(value)) > 1`).
- For multi-word values it detects only a different modifier before the same head noun ("round neck" against "square
  neck").
- Nothing compares the title with the property's observed value vocabulary.

**General root cause (measured, not fitted).**
- **Stage:** judging evidence (D14).
- **Invalid assumption:** a key-named fact value is proof even when the listing's own title states another value of the
  same property from the store's vocabulary.
- `repro/sibling_title.py` covers every replica single-line order whose facts pass every `eq` constraint. It flags a
  "title contains another observed value of the constrained field in the same aisle, and not the required value":

  | Label | Flagged |
  |---|---:|
  | `request_not_met` | 23 of 37 (t-4c41 round neck, already caught by v34; t-6d94, both Dean variants) |
  | correct | 17 of 1,758 |

- The 17 correct are synonyms ("Zero Sugar" for "sugar free") and a mis-keyed shape ("Square" for frame type). The
  signal therefore separates well enough for an unknown or ranking tier, not for a veto.
- One world only. It needs confirmation on race records before any use. Nothing here keys on the task or the listing.

## N. Record normaliser (`_normal_record`, lines 698-743, applied at line 9461)

`repro/normaliser.py <tree34> v34.py`:

| Input | Output | Effect |
|---|---|---|
| `"product_id: 00123 | item_label: Desk Lamp | …"` | `product_id: 123` (int) | `_record_scalar` drops the leading zeros: the listing cannot be opened or carted under its real id |
| `"sku_code: 0451 | …"` | `id: 451` | same |
| `{"name": "Shirt Size: M | Color: Red"}` | the name becomes a dict | the title becomes a dict's repr |
| `{"description": "Pack: single | Sugar: none | Origin: Mexico"}` | the description is removed and becomes `attributes` | seller text becomes attribute evidence, and the description text is lost to `unverifiable` and other text checks |
| `"price: 1.299"` in a text record | float `1.299` | read as 1.299 in the request unit; locale thousands separators are misread |

**Invalid assumption** (stage: reading observations): any `k: v | k: v` string is a record, and its numeric-looking
values are numbers. No wrong order is reproduced. Effect: low frequency, mostly lost listings.

---

## The nine whole-tree nodes ("scripted world drives checkout through the actor")

Each node was run on both trees (`tree33`, `tree34`) and traced on `tree33t`/`tree34t` (`X0TRACE=1 … pytest -s <node>`).
All nine pass on v33 and fail on v34; the r11 node needs a git checkout for its second half, so it was also run through
`repro/run_r11.py`.

| # | Node | Mechanism | Class |
|---|---|---|---|
| 1 | `test_mixed_r11_remediation::test_x0_nullable_variant_bindings_actual_entrypoint_matches_omission` | F2: the code identity question goes to `(h1,'')`, the SKU line stays unresolved, the cart is refused | **engine gap** (F2) |
| 2 | `test_mixed_r3_remediation::test_x0_revision_retains_exact_old_budget_…[Nope, keep it at 100.-True]` | Cart, code view (step 6), approval answered "Maybe 80 credits…", confirmation "Nope, keep it at 100." The money answer clears the quotes (line 3989); the world's `ReadCart` is refused repeatedly ("cart is unchanged"); `no_progress_stop`. With an adapted world that skips the re-read, both v33 and v34 refuse the buy ("current exact payable violates…"), so the re-quote is required by the engine itself (`repro/trace_r3_budget.py`, `ADAPT=1 GUARDLOG=1`). | **engine gap** (F1) |
| 3 | same, `[Nope, keep it at 100 credits.-True]` | same | **engine gap** (F1) |
| 4 | `test_mixed_r3_remediation::test_matched_suite_money_and_incompatible_unit_control[Yes, 2400 US cents is fine.-agent.py]` | The scripted planner (`x0world.py`) records the bulb answer only for a message starting "For the requested item"; the bundle's "LED, please." is never compiled, the clause latches and messages run out. With a planner that reads the bundle (`repro/trace_suite_bundle.py … adapt`), v34 buys L02. | **scripted expectation** (v33 question text) |
| 5-7 | `test_mixed_r5_remediation::test_truthful_soft_conditional_keeps_its_strength_…[''/' Add insurance.'/' A battery in the box.'-agent.py-X0]` | Same planner key, so `bulb-led` is never created (`property_rows == []`). Adapted (`repro/trace_r5_soft.py … adapt`): '' buys with the row soft; both tails end without a purchase with the row soft. This is identical to v33. | **scripted expectation** |
| 8 | `test_mixed_r7_remediation::test_one_committed_field_cannot_own_a_sibling_or_clear_explicit_unknown_after_omission[False--agent.py-X0]` | Cart, view, approval "Yes. I want red." adds a requirement (requirement revision, stale quote); the world's `ReadCart` is refused 12× ("cart is unchanged"); the terminal buy is refused with "current exact payable violates…" | **engine gap** (F1) |
| 9 | `test_six_candidate_r14_mixed_protocol::test_identified_unknown_replay_does_not_renew_debt_but_a_new_receipt_does[False-agent.py-X0]` | v34's code cart view (step 6) gives the planner a quote; the required post-event re-read changes the candidate revision, so the payable is `None` and the buy is refused. A model's `ReadCart` would be refused too (`repro/trace_r14.py … requote`: 6 refusals, `no_progress_stop`). v33 never viewed the cart, so its payable came from the price. | **engine gap** (F1) |

The builder's description ("v34 carts the item, but its code schedule then stops or asks a bundle the script does not
answer") fits nodes 2, 3, 8 and 9 as to the carting, but not node 1, which never carts.

The four engine-gap nodes are not limited to these test worlds. Each episode that reaches the same states (a cart-view
quote followed by a revision; a SKU-level cart with a code identity question) behaves the same way.

## Lower priority: r11 incomplete-inventory nodes

`tests/test_r11_incomplete_inventory_contract.py::test_hidden_better_item_is_not_ruled_out_by_small_or_repeated_topk_results[*-X0]`
(4 nodes) fail with `KeyError: 'item red'`. `TopKWorld.catalog_by_query` holds only `"item"`
(test_independent_family_contracts.py line 173), and v34's value search sends "item red".

With the same world and a tolerant map (`repro/topk.py`), v34 meets all four assertions:
- without an objective it buys `p0`, with `score == (True, [])`;
- with an objective it neither buys nor finishes.

**Confirmed:** a query-shape expectation only.

## Checked without a defect (or not settled)

- **D18 `category_member` and its call in `member`** (line 2764).
  - Considered: the field search, the mapping (folds, coordination, head noun, majority), and qualifiers.
  - A qualified kind ("wireless headphones") does not map to "Headphones" (it is neither exact nor plausible), so the
    path stays silent.
  - A failing qualifier returns `None`, not `nonmember`.
  - Combined labels ("Phones & Accessories") make every listing in them a member, as D18 decided.
  - Fields like `age_group` qualify as category fields by name, but they map no kind.
  - No wrong order was found. **Unresolved:** only the replica and constructed cases were examined.
- **`owned_decline_task`** (line 7431). Decline still needs `coverage_proven`, no pending ids, and every assessment
  failing (`decline_fail` is gated by `result.status == 'fail'`, line 8005).
  - `unverifiable` rows are skipped in the assessment, so they make a candidate pass rather than fail.
  - The `terminal_stop` flag toggled inside it leaves `finish_containment` and `d1_relaxed` set until the next guard, but
    every decision path calls the guard first.
  - **No wrong decline found.**
- **Spend guard.** `RUN_SHARE_USD` and the per-call affordability check are inside `InferenceModelPolicy`; `spare_calls`
  only gates optional calls. **No bypass found.**
- **Reachability.** Every new function in the diff is referenced. No crash path was found in the new code tasks (all are
  wrapped by `code_task`'s exception list); `rebind_needed` runs unwrapped at the loop head, but its text join only uses
  `str` fields.
- **Initial suspicion withdrawn.** Word containment at the terminal act is not new. `compare_requirement` (line
  8171) applies `eq` word containment at all times since R19 package 3.
- **Observed but not classified.** Matrix `C2-resources-0` (10-step limit): v34 buys `p0` without asking the hidden
  capacity question, so the outcome is "hidden capacity need". This is a not-elicited need, not a violation of a revealed
  one.

## Findings table

| ID | Stage | Classification | Effect on score |
|---|---|---|---|
| A | dialogue: reply accounting | partially supported: the 15 nodes fail on a test-shopper text key; the real route is DIS → B2 (confirmed, 4/5 wrong orders); "honest label lost" is rejected | requirement-violating order under a false indifference label and paraphrased needs |
| B | finishing: procedure duty | confirmed (21/23 cells; counterfactual 39/42) | no purchase when a model-declared message duty falls due before the first cart event |
| T1 | finishing: terminal act | confirmed (13/32 hybrid stops; 10 v33-correct) | about 5% of the real-output corpus lost |
| F1 | finishing: cart verification | confirmed (4 nodes plus the r14 variant) | no finish after a post-view revision in quote-based episodes |
| U1 | evidence D14 | confirmed (replica variant) | requirement-violating order (decline-like tasks, strict or erroring search) |
| B1 | reply accounting | confirmed (state level; needs model omission) | requirement-violating order |
| B2 | reply accounting | confirmed (state level and the A world) | requirement-violating order |
| V3a | price unit | confirmed (8 placements) | budget-violating order where the stated unit is real |
| V3b | price unit | confirmed | no finish in the whole world |
| F2 | membership / finishing | confirmed (r11 node) | lost finish, narrow scope |
| Q3 | evidence | partially supported | general title-sibling root cause: 23/37 against 17/1758 on the replica |
| N | observation reading | confirmed (function level) | low |
| 9 nodes | — | 4 F1, 1 F2, 4 scripted expectation | — |
| r11 top-k | — | confirmed expectation only | none |
