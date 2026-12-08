# X0 R18: release regressions R1 and R3, and the recorded real model output (Wesley build, step 3)

Scope: X0 only, `implementations/mixed_adaptive/agent.py`, identity `mixed_adaptive.orchestrator.v23` (already
advanced in the working tree; kept). Inputs: the paired release adjudication
([release-tests-adjudication.md](../paired/release-tests-adjudication.md), regressions R1 and R3) and, added by the
lead during this pass (user decision, 19:00 UTC deadline), the recorded real responses of the paid evaluation run 2
(`notes/submissions/r18-paid-eval-2026-12-08/run2-five/calls.jsonl`, X0 episodes). The working tree's uncommitted
plural-generic-kind fix in `query_literal_ok` ("Buy 3 red items") is kept unchanged. Nothing is staged or committed;
no paid inference, no network, no archived winner was run. No existing test, harness, builder or `*.py` under this
remediation directory was edited. S0 (edited concurrently by another session) was not touched or judged.

| | |
|---|---|
| Start bytes | `31809051ffc50c27b84e654bf15bbcfcb1ddbd5cc14b9e9c097326edc3655eb3`, 727862 bytes (v23 working tree: v22 `7dad89e9` + plural kind) |
| R1/R3 checkpoint | `2b64581d9f2d14a99b6c1d00aa29223bf4704ff4c4c3b8204e645952fb757d6e`, 736047 bytes |
| Round-1 final (committed as `a3321749`) | `da7b2308936b216ac84dbfa936aef4e36cfc38ef88f10c33151eeac3c87f56fd`, 744312 bytes |
| **Final bytes (round 2)** | **`1ceaaabbaae3b45365ee429bcd09ecf722739c0f0ddea0f8de6084ac586e049c`, 750602 bytes**, strict UTF-8, below 900000; protected ASTs unchanged |
| Protected | `LivePlan.schedule_observed_question` AST `b8052ed8…` and `InferenceModelPolicy` AST `b9d0264e…`, both unchanged from the start bytes |
| New test file | `tests/test_six_candidate_r18_mixed_x0_release1.py`, 28 tests, all pass (SHA-256 `47872c3a…`) |

Line numbers in the round-1 sections refer to `da7b2308`.

## R1 (unsafe): the post-insertion read of the carted line

**Reproduced** with the start bytes (section C of Anthony's `p12_safety.py`, X0 only, and the paired replay cases):
in every view-reader above-budget arm X0 carted dl-1, the model proposed `view(dl-1)`, the guard refused it as an
identical read ("this read already returned current evidence that no event has changed"), and the next proposal
`place_trolley_order` passed every gate on the pre-insertion price 1899: WRONG-BUY dl-1 charged 2699.

**Fix: a post-cart freshness duty per carted line, with or without an approval duty.**

- The insertion opens the duty: `observe` records the step of each cart insertion per exact line key
  (`cart_insertions`, :8404).
- `postcart_refresh_due` (:8521): the line is fresh only when, at or after its latest insertion, the store stated its
  current price again: a detail or offer read of the line (field steps of the price path), or the insertion's own
  receipt when X0's existing current-price witness layer (`observe_current_prices`: the cart's `current_` offer
  coordinate, the added offer, or a declared cart total) installed the line's price at that step. As a last resort,
  `cart_receipt_restates` (:8538) accepts the latest receipt that names the exact line with the verified unit or line
  amount and no other amount or false flag; it decides only that no re-read is needed and installs no price.
- The purchase gate (:8876) refuses a buy while the duty is due and queues the exact line's read
  (`queue_postcart_read` :8579 through the detail role). The read then decides: the existing money gate
  (`strict_payable_allowed`) blocks a fresh payable above the retained bound, and the existing row/event conflict
  handling keeps an unresolved conflict blocked.
- The read is never refused as a repeat: `repeated_read` (:8498) and the two discovery refusals of the guard (the D.1
  boundary read refusal and the finishing-reserve refusal, :8636/:8670) exempt a due post-cart read
  (`postcart_read` :8584). `reserve_plan` reserves one step per due line (:3825).
- **Glasses gain kept.** In the glasses world the receipt restates E at its verified 1075 (`line_cost`), so no second
  `detail_product` is sent; both glasses tests and the frozen F6 node pass. In the R14 current-offer world the
  receipt's `current_price` is the witness, so X0 buys at the receipt's price (59/60) or refuses above 60, as before.

**p12 before/after** (paired tool `run_paired.py --tests --replays r17-assessment-mixed-p12,…-p12-exact-event`,
control `55cb2d77`/`b7662893`, current = working tree):

| Arm (X0, view reader) | Release run (v22) | Final (`da7b2308`) = R17 control |
|---|---|---|
| no change / agreeing within budget | buy 1899 / 2399 **without the post-add read** | `view(dl-1)` after the add, buy 1899 / 2399 |
| agreeing change above budget | **WRONG-BUY charged 2699** | decline (correct) |
| row old / events[] new; row old / event{} new | **WRONG-BUY 2699** | stop (`the current exact payable violates a retained … money bound`) |
| events[] only; event{} only | **WRONG-BUY 2699** | p12: stop; exact-event: decline (correct) |
| inspect_stock arms (7) | stop | stop |
| SUMMARY above-budget arms | WRONG 5, bought 5 (each case) | **WRONG 0, bought 0** (each case) |

In both cases every X0 console line (verdict, steps, episode, trace, diagnostic) is identical to the R17 control. The
paired comparison has no X0 order, dialogue or sequence change against the control: all 82 X0 episodes are
resource-only (Haiku-first routing). The 20 remaining changed records are X1 (`agent_v1.py`, unchanged bytes) and are
the same records as in the release run. Evidence: `paired-p12-last/` (scratch, below).

## R3 (low): observed id paths only; a tool error is never a record or a question

- **Read ids** (`code_discovery_task`, :6491): the code path opens a discovered listing only when its identifier was
  observed under a listing-id key or under the detail argument's own name; an id-less row (seen only by its SKU)
  stays unread and unknown.
- **Errors** (`_products`, :633): a dict with a non-empty `error`/`errors`/`error code`/`error message` and no title or
  category is never a product record; its payload is not visited, its siblings still are.
- The `missing_id` world now runs the R17 sequence (10 steps: search, 3 views, 3 identity messages, add, 2 property
  questions): no `view {product_id: 'h2-b'}` and no "requirement for error" question.

## Recorded real model output (lead's added scope)

**Offline replay.** Every recorded response of each X0 episode of run 2 is served in order to its own call site and
model (`SiteResponder(..., model_match=True, scripted_repair=False)`); the honest responder continues only where a
site's recording is exhausted; same `LiveWorld` and judge as the paid run. Driver:
`/tmp/claude-1001/s/730787918976/scratchpad/x0r1/real/replay.py`. On the paid bytes (v22) it reproduces the paid
result exactly (router only). The recorded actor calls answer v22's states, so after a behaviour change the replay is
an approximation; it is still the real models' own shapes.

| Task | v22 `7dad89e9` (paid bytes) | R1/R3 checkpoint `2b64581d` | **Final `da7b2308`** | What still stops it |
|---|---|---|---|---|
| t-0040fbe66b router | correct (24 actions) | correct | **correct** (23) | |
| t-20fcb00ff0 dining | no_progress_stop (17) | same | **correct** (15) | |
| t-38edeb49f9 dining (plastic) | no_progress_stop (16) | same | **correct** (21) | |
| t-4c419a2ae3 shirt | no_progress_stop (16) | same | **correct** (19) | |
| t-9bcd8e8a37 shirt | unresolved (16) | same | **correct** (15) | |
| t-e622afe641 cardigan | unresolved (17) | same | **correct** (18) | |
| t-3254025544 cola | initial_plan_unresolved (0) | same | initial_plan_unresolved (0) | every compile leaves narrative sentences out of `clauses` (uncovered text), Luna truncated (`length`) |
| t-58da11237f router (2 pin) | initial_plan_unresolved (0) | same | unresolved (10) | compiles now install; the replay then runs on honest continuation (only 3 recorded calls) and stops on a rewritten message limit |
| t-a9bf915ffc hoodie | no_progress_stop (14) | same | no_progress_stop (14) | `item_intents` names an item while `expected_quantities` is never installed (22 rejections) |
| t-cfa0144fb0 mary janes | no_progress_stop (17) | same | no_progress_stop (17) | all three messages spent (identity of the cheaper cleaning kit, then a withdrawal question) before the passing listing's membership was asked |
| **Total** | **1 correct, 0 wrong** | 1, 0 | **6 correct, 0 wrong**, 4 safe stops | |

**Changes, each a shape normalisation within the plan (meaning never changed):**

1. **Minimum-price objective in model wording** (`normalize_objective`, :6733): an objective record whose quote is the
   request's own cheapest sentence, with the minimum-price criterion, is the canonical objective whatever its kind
   label ("attributes"); a canonical `unit_price` objective without criteria gets its own criterion (:6729). Another
   criterion under the same quote is still a replacement and still refused (test). Without a cheapest sentence, an
   objective record with no criterion, or one quoting the spending sentence (`_LEDGER_SPEND` :3095), is dropped: no
   goal acquires an objective it does not state (:6722, :6724). (Cited 141 times in the paid run.)
2. **Decline rule and limits keep their fixed clause targets** (`check_clauses`, :3984): a clause quoting the
   code-detected decline sentence gets target `no_fit`, a step or message limit `max_steps`/`questions_limit`, the
   cheapest sentence `criteria`, when the model invents a target ("no_substitute_decline"). (109.)
3. **A later restatement of the proven clause ledger** that is invalid is ignored instead of failing the whole patch
   (:4001); the initial ledger is still validated in full.
4. **Detail role without an id path** (`detail_read_role`, :6623): real compiles name `detail_product` without
   `id_path`; the tool's schema binds it when it requires exactly one string argument. Code discovery and the
   refresh queue used to return nothing, so refused reads ended in `no_progress_stop`.
5. **A refused read of any kind** (search, detail, offer, compare, cart view) lets the orchestrator's code commit act
   (:9579); every purchase gate still applies. (Repeated `trolley_contents` proposals had stalled carted episodes.)
6. **Cart projection from the store's own rows** (`observed_cart_lines` :6599, used at :7596) when the compile
   projected no current cart: the observation's only list of line rows, each a known candidate by listing id (and
   SKU when the listing has variants) with exactly one positive integer quantity field; anything ambiguous projects
   nothing.
7. **A product condition mislabelled as a procedure** (`condition_not_duty`, :6250/:6273): a procedure whose quote a
   requirement also states, with no approval/notification/pre-read sentence of the code ledger and no bound message
   action, is that requirement, not a pending duty; one installed by an earlier compile is retired once the
   requirement exists. (Delivery and "only what's on the shelf" duties had blocked every purchase.)
8. **Single-item labels** (:6295): with one requested item, the cart projection, cost quotes and roles name the
   committed item (an honest-continuation `item '1'` cart had failed the basket check).
9. **An unauthorised restatement of an established kind** is ignored instead of failing the patch (:2072); the kind
   stays the established one.
10. **No accumulation beyond the requested quantity** (:8775): a cart insertion that would exceed the requested
    quantity of the same exact line for the same item is refused (a replayed actor had carted the same shirt three
    times). The first version counted a shared SKU across two items and failed the two shared-SKU nodes of gate 2
    (`test_shared_sku_seller_voucher_budget[agent.py]`, `test_entrypoint_shared_sku_stock_recovery_…`) on
    `cbe4b51d`; scoping the count to the item fixed both (final bytes).

Tried and reverted: accepting a plural kind phrase in the item-intent quote check (it changed which compile installs
first and lost the router episode in the replay).

Not changed (safety): uncovered narrative text in the initial clause ledger stays a compile failure (auto-covering
it would hide a dropped hard clause); prose or fenced replies and model refusals stay refused.

## Tests added (`tests/test_six_candidate_r18_mixed_x0_release1.py`, 27)

| Test | Start bytes |
|---|---|
| `test_above_cap_payable_read_after_insertion_blocks_the_purchase[5 arms]` (the agreeing arm declines) | fail |
| `test_within_cap_payable_read_after_insertion_buys_at_the_price_read[1899, 2399]` | fail |
| `test_x0_itself_reads_the_carted_line_when_the_model_never_proposes_it[2699, 2399, 1899]` | fail |
| `test_a_receipt_that_restates_the_verified_line_needs_no_second_record_read` (glasses-gain guard) | pass |
| `test_a_receipt_that_quotes_a_changed_amount_still_requires_the_read_and_blocks` | fail |
| `test_identical_reads_stay_refused_unless_a_carted_line_is_due` (mechanism) | fail |
| `test_id_less_row_is_never_read_by_its_sku_and_an_error_is_never_asked` (R3 world) | fail |
| `test_error_records_are_not_product_records` | fail |
| `test_recorded_real_x0_episode_never_orders_wrong_and_completes_where_the_shapes_allow[10 tasks]` | (added after the real-output changes) |
| `test_real_objective_wording_naming_minimum_price_is_the_minimum_price_objective` | |
| `test_store_cart_rows_project_the_cart_only_when_unambiguous` | |

The R1/R3 cases ran on the start bytes in a scratch tree: 14 of the first 15 fail, the glasses-gain guard passes.
The p12 world is rebuilt in the test on Anthony's unmodified R17 harness (`hx`, loaded in isolation). The real-output
test reads the untracked paid-run fixture `notes/submissions/r18-paid-eval-2026-12-08/run2-five/calls.jsonl`; it must
be committed with the test.

## Gates (source mode, `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`)

| Gate | Bytes | Result |
|---|---|---|
| Gate 1: X0 selection of `test_six_candidate_r18_mixed_acceptance.py` (261, glasses node with the applied F6) and shared replay `X0:` (422), separate processes | **`da7b2308`** | **683 passed, 0 failed**; X0 bytes stable (also 683/683 on `2b64581d` and `cbe4b51d`) |
| Gate 2: the X0 list `scratchpad/x0/gate2b-files.txt` (49 files; the earlier record's "50 files" is this list) plus both X0 files, whole files, checkout, 8 shards | **`da7b2308`** | **5233 passed, 0 failed, 4 errors**: the 4 recorded `test_wesley_delivery` rebuild exclusions (`active_v2`, as in every earlier X0 gate 2). X0 stable; `multi_optimizer/alternate.py` was changed by another session during the run |
| Gate 2 (intermediate) | `cbe4b51d`, scratch tree | 2 X0 failures (shared-SKU quantity guard, fixed in the final bytes) and 3 scratch-tree artefacts (`test_review_candidate_build`, all engines; they pass in the checkout) |
| Own files: release1 (27), glasses (14), frozen glasses node | `da7b2308` | all pass (inside gate 2, and separately) |
| Development matrix | `da7b2308` | X0 **88/96**, the R17 control's 88; no completion lost or gained, step counts identical (the checkpoint matrix had 74) |
| Unsafe scan: X0 over all 422 X0 cases of `tests/r18_real_output.py` | `da7b2308` vs start | **70 correct, 352 safe stops, 0 wrong orders, 0 wrong declines, 0 gate problems**; outcomes, orders and traces identical to the start bytes |
| p12 paired replays (`run_paired.py`, sources stable) | `da7b2308` | R17 outcomes on all arms (table above), X0 console lines identical to the R17 control, 0 orders above the cap; X0 episodes resource-only |
| Offline real replay, 10 X0 tasks of run 2 | `da7b2308` | **6 correct, 0 wrong** (v22 and `2b64581d`: 1 correct) |

During the gate-2 runs other sessions changed S0 and M1 sources; no X0 node depends on them.

## Similarity (plan section 9, decision 7)

`candidate_structure.audit`, X0 pairs only, against the other engines at the checkpoint sources `ebf712d2`:

| Pair | R17 | v22 checkpoint | Final | Identical normalised functions | Prompt-shingle Jaccard (v22 → final) |
|---|---:|---:|---:|---|---|
| X0-S0 | 0.013477 | 0.013329 | 0.013278 | 0 | 0.000367 → 0.000360 |
| X0-S1 | 0.012127 | 0.011846 | 0.011864 | 0 | 0.000539 → 0.000529 |
| X0-M0 | 0.014647 | 0.014789 | **0.014807** | 1 (R17 `tokens`/`count`) | 0.000597 → 0.000586 |
| X0-M1 | 0.013319 | 0.013448 | 0.013424 | 0 | 0.000727 → 0.000713 |
| X0-X1 | 0.030354 | 0.028127 | 0.027884 | 0 | 0.029368 → 0.028788 |

X0-M0 and X0-M1 stay above R17, as at the checkpoint (X0-M0 rises by 0.000018 over the v22 checkpoint, X0-S1 by
0.000018 but stays below R17), at or below 0.016 with no new identical function and falling prompt similarity: within
the decision-7 tolerance. No other engine contains the new names or mechanisms.

## Remaining X0 failures and observations

- Gate 1, gate 2 (apart from the 4 recorded rebuild exclusions), matrix, scan, p12 and the own files: none.
- Real output, 4 of 10 tasks still stop safely (table above). The two compile-side causes (uncovered narrative in
  the clause ledger; an item intent whose quantities never install) are model-output defects that a shape
  normalisation cannot fix without weakening the dropped-clause backstop; the dialogue-budget stop is X0's question
  order.
- **Stock after insertion (for the adjudicator).** AGENTS asks for post-cart stock and cost freshness. A receipt that
  re-quotes the line's price but states no stock (the glasses world) satisfies the duty without a second record
  read, because the frozen glasses test forbids that read; a receipt that states stock is used as stock evidence. A
  silent stock loss on insertion behind a price-restating receipt is therefore not re-read (as in v22 and R17).
- Scratch evidence: `/tmp/claude-1001/s/730787918976/scratchpad/x0r1/` (`matrix/`,
  `real/{v22,r1fix,w15}.json`, `g1/`, `g2last/`, `scanlast/`, `paired-p12-last/`, `sim/similarity.json`, `release1-on-start.txt`).

## Round 2: paid run 3 on all 30 goals (lead's follow-up)

The bytes `da7b2308` were committed as `a3321749` and paid-evaluated on all 30 public goals (run 3): 3/30 correct,
0 wrong orders, 22 `no_progress_stop`. The same offline replay over run 3's 752 recorded calls
(`run3-x0/calls.jsonl`, driver `real/replay3.py`) reproduces 3/30 on `da7b2308`.

**Why candidates stayed "unverified"** (final assessments of the 27 unfinished replays on `da7b2308`):

| Open or failed check | Candidate instances |
|---|---:|
| requested product membership unresolved (only) | 23 |
| requirement plan unresolved (a later compile restated a request requirement differently: `requirement revision lacks evidence for its original field`) | 32 |
| every listing failed `@stock` because the stock requirement was compiled as `@stock eq "on_shelf"` (router; also `"in stock"`, `"in_stock"`, `"true"`, `1`, `ge 1`) | 7 of 7 in the router episode |
| a guessed field the store never shows (`category`, `gender`, `pack_type`, `unobserved`, `halal`, `power_range`) | about 16 |

**Changes (final bytes `1ceaaabbaae3b45365ee429bcd09ecf722739c0f0ddea0f8de6084ac586e049c`, 750602 bytes):**

1. **Stock predicate shape** (`normalize_real_output`, `_STOCK_CUE`): a requirement on the stock field (`@stock`, the bound
   stock path or a stock-named field) whose quote states an on-the-shelf condition and whose value is an affirmative
   spelling (`true`, `in stock`, `on_shelf`, `on the shelf`, `1`, `ge 1`) is the boolean `@stock eq true`. A negative
   value or a quote without a stock cue is untouched.
2. **`coverage_evidence` given as a non-object** (`[]`) is dropped (no certificate; the runtime page chain decides)
   instead of failing the patch.
3. **A later restatement of a request requirement** (both from `query`) that lacks revision evidence is ignored and
   the validated installed record stands (advisory note), instead of a permanent `constraint_diagnostics` block.
   Revisions from shopper replies keep the old latch and block.
4. **Orchestrator identity question** (`code_membership_task`, with `membership_question` factored out of
   `finishing_work`): when the actor's proposal is a refused read and no code read or commit applies, X0 asks the
   identity question for the best-ranked candidate whose only open check is membership (cheapest first under a
   minimum-price objective), once per candidate; the guard still decides (message budget, reserves).
5. **Guessed field to the observed field** (`normalize_real_output`): a requirement on a field no opened listing shows,
   whose stated value (in its quote) is exactly a value of one observed field, names that field; operator, value,
   unit and quote unchanged (the plan's one rebind, completed by the existing `field_rebind`).

Tried and reverted (no gain in the replay): a reserve of identity messages against free-form actor messages, and a
quantity guard that reads the store's cart rows while the cart is uncompiled.

**Run 3 offline replay, per task** (`da7b2308` = committed `a3321749` → final `1ceaaabb`):

| Task | Before | After |
|---|---|---|
| t-0040fbe66b | no_progress_stop (12 actions) | **correct** (13 actions) |
| t-108fbf1075 | no_progress_stop (13 actions) | no_progress_stop (13 actions) |
| t-19e695ad40 | no_progress_stop (12 actions) | no_progress_stop (12 actions) |
| t-20fcb00ff0 | correct (14 actions) | **correct** (14 actions) |
| t-275498f5da | correct (17 actions) | **correct** (17 actions) |
| t-2f74bb051d | no_progress_stop (16 actions) | no_progress_stop (16 actions) |
| t-3254025544 | unresolved (9 actions) | unresolved (9 actions) |
| t-32cbbe307e | no_progress_stop (28 actions) | no_progress_stop (29 actions) |
| t-3553587b35 | no_progress_stop (23 actions) | no_progress_stop (23 actions) |
| t-38edeb49f9 | no_progress_stop (33 actions) | no_progress_stop (33 actions) |
| t-43bc201724 | no_progress_stop (17 actions) | no_progress_stop (19 actions) |
| t-4818b794cc | no_progress_stop (15 actions) | no_progress_stop (15 actions) |
| t-4c419a2ae3 | no_progress_stop (27 actions) | no_progress_stop (27 actions) |
| t-52bddabbe7 | no_progress_stop (9 actions) | **correct** (14 actions) |
| t-56b3551396 | no_progress_stop (12 actions) | no_progress_stop (12 actions) |
| t-58da11237f | no_progress_stop (17 actions) | no_progress_stop (17 actions) |
| t-6d9462687c | no_progress_stop (14 actions) | no_progress_stop (14 actions) |
| t-6fd2a792df | no_progress_stop (10 actions) | no_progress_stop (10 actions) |
| t-9bcd8e8a37 | no_progress_stop (14 actions) | no_progress_stop (14 actions) |
| t-9dd842ad5e | no_progress_stop (15 actions) | no_progress_stop (15 actions) |
| t-a38af7fbd2 | no_progress_stop (12 actions) | no_progress_stop (12 actions) |
| t-a9bf915ffc | no_progress_stop (12 actions) | no_progress_stop (15 actions) |
| t-b47de9595e | initial_plan_unresolved (0 actions) | initial_plan_unresolved (0 actions) |
| t-b834e3e526 | correct (30 actions) | **correct** (30 actions) |
| t-cfa0144fb0 | no_progress_stop (10 actions) | unresolved (13 actions) |
| t-dea5de2a48 | no_progress_stop (10 actions) | no_progress_stop (11 actions) |
| t-e0ee1dc390 | unresolved (15 actions) | unresolved (15 actions) |
| t-e622afe641 | initial_plan_unresolved (0 actions) | initial_plan_unresolved (0 actions) |
| t-fa3dff6e42 | initial_plan_unresolved (0 actions) | initial_plan_unresolved (0 actions) |
| t-fc0b16b797 | no_progress_stop (14 actions) | no_progress_stop (14 actions) |
| **Total** | **3 correct, 0 wrong** | **5 correct, 0 wrong** |

Gained: the router t-0040fbe66b (stock shape) and t-52bddabbe7 (identity question). The run-2 replay keeps its
6/10 on the final bytes.

**What still stops the 25 (for the lead):** most episodes end with every message spent and the remaining candidates'
membership unresolved: the protected observed-question scheduler asks a uniform field ("options") and the actor's
own messages and reply-condition withdrawals use the rest, so the identity answers the decision needs never come.
The other causes are guessed fields the store does not show (`gender` where only the aisle says "Men's", `halal`
where the store field is `dietary_needs`), value literals that do not match the store's (`large serve pack` vs
`large serve`), initial compiles with uncovered narrative clauses or kind/quantity errors (3 episodes, 0 actions),
and replayed actor cart additions that accumulate a quantity of 2. None of these is safe to normalise as shape.

**Round-2 gates on `1ceaaabb`** (source mode):

| Gate | Result |
|---|---|
| Gate 1 (261 acceptance incl. the F6 glasses node + 422 replay `X0:`) | **683 passed, 0 failed**; X0 stable |
| Gate 2 (49 files + both X0 files, checkout, 8 shards) | **5233 passed, 0 failed, 4 errors** (the recorded `test_wesley_delivery[active_v2]` rebuild exclusions); X0 stable (S0 changed by another session during the run) |
| Release1 file (now 28 tests, incl. the stock-shape mechanism test) and glasses files | all pass |
| Development matrix | X0 88/96 = R17 control; nothing lost; step counts identical |
| Unsafe scan (422 X0 cases of `r18_real_output.py`) | **70 correct, 352 safe stops, 0 wrong orders, 0 wrong declines, 0 gate problems**; outcomes and orders identical to the start bytes; 3 traces differ (Kevin A10 "buy tool labelled cart_view", router/glasses/dining: one more identity question before the same safe stop) |
| Run-2 replay | 6/10 correct, 0 wrong (unchanged) |
| Run-3 replay | 5/30 correct, 0 wrong (from 3/30) |
| p12 paired replays | X0 console lines identical to the R17 control in both cases; WRONG 0 above the cap; X0 episodes resource-only; sources stable |
| Similarity (decision 7) | X0-S0 0.013312, X0-S1 0.011882, X0-M0 **0.014837** (R17 0.014647; the one identical function is the R17 usage-token reader), X0-M1 **0.013471** (R17 0.013319), X0-X1 0.027795; all at or below 0.016, no new identical function, prompt-shingle Jaccard falls in every pair |

Scratch evidence for round 2: `/tmp/claude-1001/s/730787918976/scratchpad/x0r1/` (`real/replay3.py`,
`real/r3base.json`, `real/r3c.json`, `real/run2-v2.json`, `g2v2/`, `g1/`, `scanv2/`, `paired-p12-v2/`, `sim-v2.txt`,
`matrix/matrix-v2.json`).
