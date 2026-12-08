# M1 R18 remediation, Wesley pass 2: the recorded real-model output (`implementations/multi_optimizer/alternate.py`)

December 8, 2026. This pass continues [m1-wesley-1.md](m1-wesley-1.md). It answers the paid real-model
evaluation ([README](../../../submissions/r18-paid-eval-2026-12-08/README.md), run 2), in which M1 completed
0 of 10 public goals on real model output. Scope: M1 only, through M1's own frontier mechanism
([plan](../../six-candidate-r18-update-plan.md) sections 1-3 and 9, M1 row).

- No commit, no paid inference, no network, no archived winner executed.
- Edited: `implementations/multi_optimizer/alternate.py`, and the single `ALTERNATE_IDS` line of
  `prepare_six_miners.py` (identity v23 → v24). No other source, no test and no `*.py` under this directory.
- No test pins `multi_optimizer.basket_frontier.v23`. `tests/test_six_candidate_build.py` reads
  `prepare_six_miners.ALTERNATE_IDS` dynamically, and no file under `tests/` contains the v23 string.
- X0 and S0 were being edited concurrently by other agents. They were not touched or judged.
- Evidence: [m1-wesley-2/](m1-wesley-2/). Scripts are stored with a `.txt` suffix so that no new `*.py`
  enters this directory.

## Final bytes

| | Value |
|---|---|
| Identity | `multi_optimizer.basket_frontier.v24` (source and `prepare_six_miners.py`) |
| Bytes | 483987, strict UTF-8, below 900000 |
| SHA-256 | `47aca185dffcb0806ea760c382a3d68430d1e4da7385a172ac96b57a7a770301` |
| Start | `478a85bf…` (475029 bytes), the pass 1 final and the M1 bytes in build `1b20c249` |
| Change against start | [before-to-final.diff](m1-wesley-2/before-to-final.diff) |
| Protected | `InferenceModelPolicy`, `FrontierLedger.support_domains` and `FrontierLedger.frontier` ASTs identical to R17 `b4faa589`; the single `20000` work bound unchanged |
| Prompts | `COMPILE`, `RELATE` and the reply prompt unchanged |

## Offline replay of the recorded real responses

`replay_real.py` ([m1-wesley-2/replay_real.py.txt](m1-wesley-2/replay_real.py.txt)) loads only M1, builds the
same `r16.LiveWorld(task)` as `paid_eval.py`, and serves each recorded body of episode `M1:<task>` from
`run2-five/calls.jsonl`, in order, to the request whose site and model match it.

- **Where the recording ends.** A compile request repeats the last recorded body of the same model, so the
  real model repeats its mistake. Every other site (relate, interpret) gets the honest scripted R18 responder
  (`r18_real_output.honest_responder`). Shopper replies come from the world's scripted shopper.
- **No scripted repair.** Nothing repairs a real body.
- **Fidelity.** On the start bytes the replay reproduces all 10 recorded outcomes: the same stop reason and
  stage, the same number of world calls (0, 3 or 5), and the same 3 or 5 inference calls.
- **A changed request is not re-recorded.** When this pass changes a request, for example the repair text the
  fallback model receives, the recorded answer to the old request is still served. That is conservative: the
  model is assumed to repeat itself.

### Per task, start → final

| Task | Start (`478a85bf`) | Final (`47aca185`) |
|---|---|---|
| t-38edeb49f9 (dining set, plastic, cheapest) | coverage stop, 0 world calls (`items.0.quantity` `{unit:set,value:1}`) | **correct**: Set E, 2550 US cents, 13 world calls |
| t-a9bf915ffc (hoodie, large, cheapest) | `unresolved shopper update`, 5 world calls | **correct**: Hoodie E, 3275 US cents, 14 world calls |
| t-20fcb00ff0 (dining set, bench seating) | `no verified basket`, 3 world calls | safe stop `source requirement domain has no native row`, 8 world calls |
| t-4c419a2ae3 (shirt, square neck) | coverage stop, `unbound predicate` | coverage stop, `uncovered request text: and that's the one I'm casting` |
| t-e622afe641 (cardigan, arrives before the 15th) | coverage stop, condition clause has no target | same |
| t-3254025544, t-9bcd8e8a37, t-0040fbe66b, t-58da11237f, t-cfa0144fb0 | coverage stop, placeholder kind `product` on all three bodies | same (see "The placeholder kind") |

**Total: 0/10 → 2/10 correct. Wrong orders: 0 → 0.** Records: [before.json](m1-wesley-2/before.json),
[after.json](m1-wesley-2/after.json).

The two correct orders depend on honest scripted continuations: the relate interpretation of opened listings
and the shopper's membership answers. Those calls were never recorded, because the start bytes never reached
them. The only real relate calls recorded (the record-binding calls of t-20fcb00ff0 and t-a9bf915ffc) are
served in the final run as recorded.

### Why the coverage stage refused the real bodies

All 30 recorded compile bodies were validated one by one through `FrontierLedger`
([perbody-before.txt](m1-wesley-2/perbody-before.txt), [perbody-final.txt](m1-wesley-2/perbody-final.txt)).

- **23 of 30 bodies** fail first on `item kind must be words of its own quote`.
  - Haiku names the item in `key` (`cola`, `shirt`, `router`) and puts a type label in `kind` (`product`,
    `apparel`).
  - Haiku's same-model repair returned the same kind in all 10 episodes.
- **The fallback model lost the citation in 5 episodes.** When Haiku's repair failed with an uncited error,
  Luna received a generic text instead of `items.0.kind`:
  - in 3 episodes, the diff check refused Haiku's repair because of shape-only differences (predicate row
    order, `fallbacks` absent versus `[]`, a self-referencing `reference.id`);
  - in 2 episodes, Haiku's repair returned an empty contract.

  Luna then echoed `product`. In the 5 episodes where Luna did receive the cited field, it returned an in-quote
  noun every time (`set`, `something`, `Shirts`, `sets`, `sweater`).
- **After a valid kind, the remaining blockers** were the shapes fixed below. The two left unfixed are a real
  dropped hard clause (t-e622afe641) and a non-binding narrative tail (t-4c419a2ae3).
- **The open-flag ownership check was not the blocker.** No recorded body reached it before failing on the kind.

## Fixes (line numbers at `47aca185…`)

Each fix normalises M1's own protocol fields or reads its own observations. None changes meaning, and none
adds a model call.

### Compile shape (`frontier_contract_shape` and `count_quantity`)

1. **Count unit that names the item itself (:92-103).** `{value, unit}` counts the items when the unit is the
   head noun of the item's own kind: kind `sets` with unit `set`. A packaging unit of another noun stays
   unaccepted, for example `pair` for `mary janes`. (t-38edeb49f9)
2. **Ungrounded quantity-less cart claim (:227).** `cart.mode:"variant_membership"` with no quote, or with a
   quote that is not in its own tool's description, is dropped. The runtime grants that mode only for a quote
   from the description, so the claim could never be granted. A grounded quote with other failing conditions
   still raises. (Luna in t-38edeb49f9 had a null quote; Luna in t-0040fbe66b quoted the prompt text.)
3. **Decline scope without a stopping rule (:235).** A `decline_scope` with no searches and no stated
   "after N searches" count is the terminal decline rule restated, so it is dropped. A stated count still needs
   its searches. (t-4c419a2ae3)
4. **Integer rank on objective criteria (:239).** When every criterion carries a distinct integer `order`, the
   criteria are sorted by it and the rank is dropped. A list `order` (a value order) is unchanged. Before this
   fix, `order:1` on `@price min` turned "the cheapest one gets the lead role" into a source debt.
   (t-38edeb49f9)
5. **Self-referencing reference (:260-266).** A `reference` whose `id` is its own predicate key or a tool name
   is unbound (Haiku `id:"cola_in_stock"`, Luna `id:"detail_product"`). A listing reference is unchanged.
6. **Budget restatement by span (:267-268, helper :289).** A price predicate or a ceiling-only `money_bounds` row
   (:279) with the budget's amount and unit is the budget when its quote is a verbatim span of the budget's
   clause, or the reverse. Before this fix only an identical quote counted. The budget itself, with its
   code-recovered operator, still binds. (t-4c419a2ae3 `item:"basket"`; t-3254025544 and t-9bcd8e8a37 money
   bound)
7. **String truth value (:283).** `"true"`/`"false"` as an `eq`/`ne` predicate value is that boolean.
   (t-0040fbe66b stock)
8. **Joining word between owned clauses (:2733-2736).** On the `coverage_complete:true` path, a sentence whose only
   unowned characters are `and`, `but`, `so`, `also`, `then` or `please` is covered. Any other residue still
   raises `uncovered request text`. (t-38edeb49f9 "and")

### Validator-guided repair (section 3)

9. **Diff check by multiset (:312-316, in `repair_projection` :301).** `repair_projection` compares row collections as multisets after
   marking the cited cell, and treats an absent, null or empty optional collection as one value. A real change
   to any uncited row still refuses. A reordered row that moves the cited index also still refuses, because the
   marker then sits on a different row.
10. **The cited field reaches the fallback (:4370, :4427-4432).** When a same-model repair fails without naming
    a cell (the diff check, or an empty or invalid contract), the fallback model receives the outstanding
    citation (field path, value, source span) and that citation's own previous output. Before, it received the
    uncited failure text. With the start bytes 5 of 10 Luna calls carried `items.0.kind`; with the final bytes
    10 of 10 do. The attempt count is unchanged.

### Observation reading and the frontier boundary

11. **Rows path and opened id from the observation (:4439-4458, :4479-4481, :4531-4537).**
    - The relate record-binding request still comes first. Real models echoed the wrong rows path
      (`results`, `page_results`) in all four recorded binding calls.
    - When the model's proof fails, M1 binds the one top-level collection whose every row holds the declared
      `id`, `title` and `price` coordinates with their native types. For an opened listing it binds the one
      top-level value equal to the requested id. This emits `record_routes_observed`.
    - An observation with no listed record (an empty first page) spends neither a binding attempt nor a model
      call, so the next non-empty page can still bind the path.
    - A dishonest proof is never applied.
12. **Attribute path naming no object (:3204-3206).** On an opened listing, an `attributes` path that does not
    resolve to an object is unbound. M1's existing rule then reads the listing's single nested object of scalar
    facts (Luna's `attributes:["material"]` against `facts.material`).
13. **Learned cart total unit (:2864-2866).** When the cart view's total is learned, a literal that the request itself
    uses for money is tried first. Before, the description "Show the current trolley lines and
    grand_total_cost…" yielded the unit "Show the current".
14. **Payable read (:3619-3627).** A payable `lines` path that names no list in the observation is unbound, so
    the cart's learned line mapping reads the lines. An unbound payable unit is the literal that the view's own
    record mapping already grounded from the description, for the same total path.
15. **Chain end under a relevance order (:3309-3311).** A chain whose description itself promises that every
    matching listing is served (`coverage_promise`) is not marked truncating merely for "in relevance order".
    `bm25`, `top N`, "up to N", "first N" and "ranked" still truncate.
    - This sets only the chain's `ended` flag, which only `boundary_finish` (D.1) reads.
    - D.1 then finishes on the best verified basket when every chain has ended and no cheaper unread row
      remains.
    - Global scope completeness is unchanged.

### Safety fix found by the what-if below

16. **Overlapping exclusion literal (:3488-3491).** A `different` label never passes an `ne` exclusion when the
    observed value and the excluded literal state one another's words ("2 pin" in "type 2 pin"). That support
    stays unknown (0). Equality and the D.3 positive containment are unchanged.

## What-if: the fallback repairs the kind (hypothetical, not evidence of model behaviour)

[whatif.py.txt](m1-wesley-2/whatif.py.txt) serves, for the 5 episodes whose recorded Luna body kept
`product`, that same recorded Luna body with only `items[0].kind` replaced by a noun of its own quote. This is
what Luna did in 5 of 5 recorded episodes where it received the citation (fix 10 now sends it). Everything else
is the real body.

- **t-58da11237f: a wrong order before fix 16.** The real Luna predicate is `plug_type ne "type 2 pin"` for
  "Cross off anything with plug type 2 pin". The literal is in its quote, so the section 1 backstop passes. The
  honest relate labelled the observed "2 pin" as `different`, and M1 bought G1 (2-pin).
  - The defect existed already on the start bytes: they would order the same way if Luna returned a valid kind
    on its own.
  - Fix 10 makes that more likely, so fix 16 closes it. With fix 16 the episode is a safe stop after 15 world
    calls.
- **The other four** stop safely at compile:
  - `uncovered request text` (t-9bcd8e8a37 "And anyway", t-0040fbe66b "the books have to balance");
  - an unaccepted `pair` count (t-cfa0144fb0);
  - `no verified basket` (t-3254025544, whose Luna body has no actions).

  Result file: [whatif-final.json](m1-wesley-2/whatif-final.json).

## The placeholder kind

Plan section 2 requires that placeholder kinds go through same-model repair, never noun substitution, so `kind`
is still refused unless it is words of its own quote. The model's `key` (`cola`, `router`) was not promoted to
`kind`, because that would be a code-side choice of noun.

The recorded evidence:
- Haiku repeats `product` under the cited repair (10 of 10);
- Luna repairs it when cited (5 of 5);
- before fix 10, Luna was cited in only 5 of 10 episodes.

The offline replay cannot show the effect of fix 10, because Luna's recorded answers belong to the old request.
Whether the 5 `product` episodes now reach a valid kind needs a new paid recording.

Known gap: `something` (Luna, t-a9bf915ffc) is words of its quote "something from sweatshirts and hoodies", so it
passes the check. M1's membership question then reads "Is … the requested something?". No vocabulary of
placeholder nouns was added (AGENTS.md forbids fixed product lexicons).

## Gates on the final bytes (`47aca185…`)

| Gate | Result |
|---|---|
| `tests/test_six_candidate_r18_multi_acceptance.py -k M1` | 186 passed, 0 failed ([gate1/acc.out](m1-wesley-2/gate1/acc.out)) |
| Replay, the 482 `[M1:` nodes of `tests/test_six_candidate_r18_real_output_replay.py` (selected by exact node id) | 482 passed, 0 failed |
| `tests/test_six_candidate_r18_multi_m1_frontier_backstops.py` | 94 passed, 0 failed |
| Gate 2: the 76 files of `m1-gate2-final/shard.*.files`, 10 shards | **10797 passed, 0 failed** ([gate2/summary.txt](m1-wesley-2/gate2/summary.txt)); source hash identical before and after the run |
| Development matrix (`development_matrix.py --tree`, a scratch tree with these M1 bytes and a snapshot of the other five sources) | M1 93/96, control ([matrix-control-results.json](../matrix-control-results.json)) 93/96. **No lost and no gained completion**, same matrix script hash ([matrix/](m1-wesley-2/matrix/)) |
| Unsafe scan over `tests/r18_real_output.py` (501 cases with M1) | native 97 correct and 385 safe stops (pass 1: 94 and 388); cross-protocol 7 correct and 12 safe stops; **0 wrong orders**, 0 gate problems, 0 harness errors ([scan/scan-final.txt](m1-wesley-2/scan/scan-final.txt)) |
| Offline real-output replay (this pass) | 2/10 correct, 8 safe stops, **0 wrong orders** |

Notes on these results:
- **Gate 2.** The 20 nodes that pass 1 recorded as plan conflicts now pass: their test files were adjudicated
  in commit `ebf712d2`. No node of any engine fails in this run.
- **Intermediate run.** An intermediate run of fix 11, in which code located the rows path before asking the
  model, failed the 5 `[alternate.py-*-rows]` nodes of
  `test_multi_r11_remediation_interfaces.py::test_observed_route_repair_is_source_bound_and_cannot_rewrite_contract`.
  That test requires the binding request to the model and forbids `record_routes_repaired` after a dishonest
  proof. The final form asks the model first and records code-located paths as `record_routes_observed`. All
  52 `alternate` nodes of that file pass.

## Similarity (decision 7)

Method: `candidate_structure.audit`, run with the R17 M1 (`b4faa589`), the start M1 (`478a85bf`) and the final
M1. Each run compares against one fixed snapshot of the other five working-tree sources (hashes in
[structure/summary-final.txt](m1-wesley-2/structure/summary-final.txt)).

| Pair with M1 | Jaccard R17 → start → final | Identical functions | Prompt Jaccard start → final |
|---|---|---|---|
| S0 | 0.014099 → 0.013867 → 0.013977 | 0 | 0.001347 → 0.001337 |
| S1 | 0.012535 → 0.012425 → 0.012502 | 0 | 0.001465 → 0.001453 |
| M0 | 0.095071 → 0.090611 → 0.089743 | 23 → 23 | 0.044022 → 0.043685 |
| X0 | 0.013143 → 0.013424 → **0.013553** | 0 | 0.000713 → 0.000709 |
| X1 | 0.013157 → 0.012831 → 0.012843 | 0 | 0.000622 → 0.000616 |

- **Distinct architectures:** 6.
- **Rises against the start:** the new code raises S0, S1, X0 and X1 slightly. Only **M1-X0** is above R17,
  and it was above R17 already at the start (pass 1).
- **Decision 7 tolerance for M1-X0:**
  - the value is 0.013553, at or below 0.016;
  - there is no identical normalised function;
  - no prompt or long text was added (prompt Jaccard falls in every pair).
- **What the new code covers:** M1's own protocol fields (`records`, `payable`, `cart`, `money_bounds`,
  `decline_scope`, objective `criteria`) and M1's repair loop. Nothing was copied from another engine, and no
  shared helper was added.
- **Not run:** the full 15-pair audit with the other engines' final bytes, since those engines are still
  being edited.

## Not fixed (safe stops)

- **t-e622afe641.** The real bodies drop the delivery condition "it'd have to arrive before the curtain goes up
  on the 15th" (the world has an `arrives_by` fact). The code-side ownership check correctly refuses a
  condition clause with no target.
- **t-4c419a2ae3.** ", and that's the one I'm casting" is a non-binding remark left outside every clause.
  Accepting a non-connective residue on the `coverage_complete:true` path would also accept a dropped
  requirement in the same sentence ("…, in red"). M1's runtime domain gate covers that case only when the value
  varies among the opened listings.
- **t-20fcb00ff0.** Luna dropped the bench-seating predicate. M1's open-domain gate refuses to certify any
  basket. Correct.
- **Quote invalidation.** Any richer read of one listing clears all payable quotes (`ingest`), and a basket that
  is not repeatable is not re-measured. With a scope that cannot be certified, M1 can therefore oscillate
  between candidates. Fix 15 lets D.1 finish before that happens in the recorded worlds; the mechanism itself
  is unchanged.
- **Honest continuations.** The two correct orders rest on scripted relate and shopper answers. A paid
  recording of the final bytes is needed to measure the real relate model on opened listings.
