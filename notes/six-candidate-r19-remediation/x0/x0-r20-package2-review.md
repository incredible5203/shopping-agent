# Independent review of X0 v35 (R20 package 2)

Reviewed bytes: `implementations/mixed_adaptive/agent.py` at `5317c9004`, SHA-256
`2ba3c63076065ffbaa09406465bd4846a04830bc54347768de188a2b475a9c36` (892,015 bytes). The checkout HEAD moved on during the
review (X2 and fork commits up to `d2447ed6f`); the X0 bytes in the checkout stayed `2ba3c630…`. Previous version: v34
at `a75019da7` (`9884c68b…`). Builder's record: [x0-r20-package2.md](x0-r20-package2.md). Previous review:
[x0-r20-package1-review.md](x0-r20-package1-review.md). Line numbers are lines of the reviewed bytes
(`scratchpad/v35review/v35.py` is a byte-identical copy).

**How the work was done.**
- Offline only. No network, no paid call, no OpenRouter key, nothing committed.
- No archived or downloaded agent was executed. Nothing under `practice-runner` or `notes/practice-world` was read,
  `x2.py` was not read, and `precheck.py` was not run.
- This file is the only file written in the checkout.
- Everything else is under `/tmp/claude-1001/s/730787918976/scratchpad/v35review/`:
  - `tree35/`: a test tree. Its sources come from the builder's scratch tree, with `tests/` replaced by
    `git archive 5317c9004 tests`. The engine is byte-identical to the reviewed bytes, and `notes` links to the checkout
    for reading only.
  - `tree35H/`: the same tree, with a copy of the engine in which only `_OPEN_CLAUSES_HOLD = True` differs.
  - `probes/`: this review's reproductions. `probes/mini.py` is a small scripted world plus an honest scripted model
    that returns a fixed, correct compile (requirements, item intents, roles). `probes/plug/cartfix_plugin.py` makes the
    round-4 `CartWorld` able to reach a purchase.
  - `fork41/` and `fork34/`: reproductions by two review workers. One covered the unassigned nodes; the other re-ran the
    v34 probes. I re-ran their key scripts myself; each is marked "re-run" where it is cited.
- Command form:
  - `probes/*.py`: run from `probes/` as `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 <script> <args>`.
  - Pytest nodes: run from `tree35/` as `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -p no:cacheprovider …`.
  - `fork41/*.py`: run from `fork41/`, with `PYTHONPATH` extended by `/work/_tensor/oro/public/oro`.

Classification follows AGENTS.md: confirmed (with a reproduction), partially supported (valid scope stated), rejected,
unresolved. Each root cause names the design assumption that fails and its decision stage.

**Scope of "honest model".**
- Unless a finding says otherwise, the reproductions use a model that compiles the request correctly and completely:
  correct field, value, item intent and roles.
- Findings that need a false, omitted or truncated model reading are marked "model-dependent".

## Findings table

| ID | Stage | Finding | Classification | Effect on score |
|---|---|---|---|---|
| **R1** | finishing: cart binding (variants), V3/V5 | V3 and V5 are read on the listing's cheapest in-stock variant (`variant_of`, `price_of`, `stock_of`). The cart, however, binds the variant whose option states the requirement, and it sends that option's value (`"red"`) as the variant id. | **Confirmed** | Over-budget order (honest model, no cart-view total): budget 2000, red variant bought at 3000. Wrong decline in a store that validates SKU ids. |
| **R2** | finishing: V3 on the basket | The quote and cart-view payable checks run only for single-line baskets (`len(want) == 1`). | **Confirmed** | Two-line basket bought at a stated payable of 5300 against a 5000 budget. The single-line twin refuses. |
| **R3** | choosing: V1 label resolution (D18) | With no exact or plausible store label, the majority aisle of a head-word search becomes the requested category over **all** labels (`pool = plausible or labels`, line 8098). V1 then vetoes the real items. This is new in v35: v34 limited the majority to plausible labels. | **Confirmed** | Order outside the requested kind: "wifi router" → a router antenna kit, when accessory rows outnumber routers 5 to 2. |
| **R4** | judging evidence: V2 word forms | `_same_form` (new in v35, 1246-1255) treats any two words sharing their first five letters, or a ≥4-letter prefix, as the same word. Genuine contradictions therefore never veto (polyethylene/polyester, water resistant/waterproof, leather-look/leather, zip-up/zip), and the finish buys them when nothing fits. | **Confirmed** | Order of a listing that D14 itself judges False (polyester jacket request → polyethylene jacket). |
| R4b | judging evidence: D.3 containment | Positive evidence comes from word containment: "vegan leather" ⇒ leather, "gold plated" ⇒ gold, "wood effect laminate" ⇒ wood. `compare_requirement` has the same AST as in v34. | **Partially supported** (pre-existing, not v35-introduced) | An order on false positive evidence. In v35 a True judgement also settles the search early. |
| **R5** | choosing: grouped logic | `hard_rows`, `vetoes`, `fits`, `rank_key` and `owned_veto` read every hard leaf as an independent condition. The compiled `eligibility_by_item` OR/NOT groups and fallback tiers are ignored; only the unused legacy `semantic_assessment` reads them. | **Confirmed** | Wrong decline ("red cotton or blue linen"); violating order (NOT); stop (fallback tiers). Two of the 41 nodes. |
| **R6** | choosing: basket constraints | `basket_choice` ignores `same_seller` and the voucher, and `candidates_for` gives each listing to one item only. | **Confirmed** | Order across two sellers when "same seller" was compiled; stop for shared-SKU baskets. |
| **R7** | finishing: duty timing (V6) | `commit_task` always carts, views, then does duties (9034-9054). A duty's `phase` (initial or selection) is never consulted. | **Confirmed** | Process violation: "Before you add anything to the bag, get my approval" is asked after the cart insertion, then the order is placed. |
| **R8** | reading the request + V1 relaxation | `ledger_requested_kind` reads "anything"/"something" from negated or other-speaker wants as the kind. With the kind unresolved, V1 never vetoes, so an accessory-aisle listing is bought. | **Confirmed** (model-dependent: a compile without `item_intents`, which the test records in 122/150 real episodes) | `request_not_met` order. Six nodes; all pass on v34. |
| **R9** | choosing: E4 commit reading | `ranked_down` is the first ranking element (line 8628), ahead of evidence. One false `fits:false` moves the purchase from a fully evidenced listing to one whose required attribute is unknown. | **Confirmed** (model-dependent) | Correct order replaced by an unknown-attribute (class c) order. |
| **R10** | reply accounting under policy R | A reply condition that no listing writes as a value only ranks, and it ranks nothing. The A-DIS route persists (cooc3 R OMIT/DIS 3/5 wrong). In the r10 approval-channel worlds, made purchase-capable, a reply "Yes, green/white." followed by v35's own re-ask and a "Yes." buys the red item in 31/31 nodes; policy H buys in 0/31. | **Confirmed** (model-dependent: false or omitted labels, or a condition never compiled into a requirement) | Requirement-violating order under R. |
| **R11** | judging evidence: V3 units | A unit written in the price key (`price_usd`, `price_in_dollars`, `cost_eur`) is read in the request's unit. Locale strings ("18.000,00 US cents", "1 299 US cents") give no price and no veto. A currency on offer or variant rows is ignored. | **Confirmed** | Over-budget order: $180 read as 180 US cents against a 15,500-cent budget. |
| **R12** | judging evidence: qualified keys (U1 fix) | `listing_values` reads any key that contains the property's words as that property (`material_care`, `size_guide`, `fabric_weight`, `strap_colour`). V2 then vetoes on it. | **Confirmed** | Wrong decline: a "100% Cotton Crew Tee" within budget is vetoed by `material_care: machine wash cold`. |
| **D1** | finishing → decline rule | `refused_keys` mixes three things: a store refusal; code's own inability to form the cart call (quantity > 1 on a one-unit cart tool, a missing SKU, schema errors); and a misbound tool. `owned_veto` counts `refused` as proof that nothing fits. | **Confirmed** | Wrong decline: "2 red mugs" with an add-one-unit cart tool (control with a count parameter buys); strict-SKU store (R1); r11 flat SKU. |
| **L1** | finishing: approval duty (V6) | An approval attempt is registered only when the plan's role table tags the message tool with that duty's exact `procedure_id` (10557). Code-built consent messages are never registered, so a "Yes." cannot complete the duty, `duty_refused` turns true, and the episode stops. This includes the code ledger's own `source_approval`. | **Confirmed** | No finish on "ask me before you buy" unless the model happens to tag the role. In recorded real output, 11 of 17 episodes with an approval procedure never tag it. |
| **L2** | decline rule (D20/D24) | A V2 veto counts towards a decline, and D24 applies, only if some read listing states the wanted value (9103-9108, 9129-9130). | **Confirmed** | Justified decline lost (stop) whenever the store simply lacks the value: only blue and green mugs, "red, or just say so". |
| **L3** | decline rule | A decline requires an empty cart (9237, 9240), and nothing empties it once every candidate is vetoed. | **Confirmed** | Justified decline lost after any post-cart veto (a cart-view payable over budget, a price change, a stockout on insertion). |
| **L4** | contract reading (E3) | The purchase role comes only from a description regex. The model's compiled `buy` role is never used by the code finish. "Order one listing and finish.", "Confirm the order.", "Finalize the order." and "Pay for the selected listing." give no buy role. | **Confirmed** | No finish in such contracts. |
| **L5** | searching / control (E2) | Code discovery has one query, the literal kind phrase. "X or Y" kinds are refused by the guard and never split. Empty model searches trigger no replan (`unpredicted` reads only error or event keys). | **Confirmed** | 4 of the coordinator's real-output regressions are genuine stops of this kind (t-b834, t-b47d ×2, t-fa3d). |
| **L6** | control: compile failure | The request compile is tried once at the start (up to 4 HTTP attempts). Afterwards it is retried only on a shopper reply or an error or event observation. | **Confirmed** | A 4-request provider outage at episode start → uncompiled request → blind purchase (`request_not_met` on t-e0ee; a buy instead of a decline on t-43bc). |
| L7 | reading observations (E3) at the cart | `record_cart` reads the raw observation. A wrapped (`{"result":{"error":…}}`) or plain-text cart error counts as success. | **Confirmed** | `no_progress_stop`; the plain-error twin moves to the next listing and buys. |
| L8 | finishing: purchase arguments | With a cart contract, `commit_task` fills only schema-required purchase parameters (9085-9093). Optional `id`/`quantity` are left out. | **Partially supported** (the effect depends on the store) | CartWorld `KeyError 'id'`; r14 nodes. |
| L9 | finishing: re-approval | An approval invalidated by a price change on the same lines is never asked again (fork34 `b_price.py`). | **Confirmed** | Stop where re-approval and purchase were possible. |
| P1 | robustness | The refusal cascade in `commit_task` recurses once per refused listing, re-ranking all candidates each time: O(n²). | **Confirmed** (time); RecursionError at about 1000 refused listings is unresolved | 200 candidates: 117.7 s wall time (control: 3.3 s) against a 270 s deadline. |
| F5h | reading the request (post-freeze F5) | The code-read cheapest objective matches narrative ("my last kettle was the cheapest and it leaked") and overrides an honest empty `criteria` (`criteria()`, 8191-8193). | **Confirmed** | Ranking only: wrong preference order, and an order certificate the request never asked for. |
| — | coordinator's 11 nodes | r10 green/white ×3: R10 route plus L8. r18 replay t-fc0b :36-39: checker artifact. r19 real-output gate ×4: mostly `no_recording` artifacts, with 4 genuine L5 stops and no wrong orders. | See the 41+11 node section | — |

On the hard constraints (zero requirement-violating orders and zero wrong declines in normal operation):
- **Honest model, both constraints break.** R1, R2, R3, R4, R5, R6, R7, R11 and R12 give requirement-violating orders or wrong declines under an honest model, and D1 gives wrong declines. None needs a dishonest model.
- **Model-dependent cases.** R8, R9 and R10 need a false or omitted reading.
- **Why the builder's measurement did not see them.** The replica worlds have no variants with different prices, no multi-item baskets, no approval duties, no grouped logic, no accessory-majority searches, no one-unit cart tools and no fee lines. The measurement therefore does not cover these mechanisms.

---

## R1. Variant price and the cart's variant binding disagree

**Code.**
- `variant_of` (8217-8232) returns the cheapest in-stock variant row.
- `price_of` (8234-8250) and `stock_of` (8364-8366) fall back to that row when the record has no top-level price or
  stock.
- `cart_task` (8870-8877) first binds `variant_of()[0]` (the cheapest SKU). When a requirement is evidenced by the
  listing's option menu, it then overwrites the variant argument with `str(chosen[0])`, the menu **value** (`"red"`),
  not the SKU of the row that holds that value.
- The variant bought and the variant checked are therefore different, and the identifier sent is a value, not an id.

**Reproduction** (`probes/p2b_variant_option.py`, `probes/p2c_variant_sku_fit.py`). Request: a red ceramic mug, at most
2000 US cents, "if nothing fits, just say so". Listings:
- a: variants blue at 1000 and red at 3000, `available_colours: "blue, red"`;
- b: red at 2500;
- c: green at 1500.

| Store variant | v35 |
|---|---|
| cart takes `colour_option` values, view without total (`p2b … option-nototal`) | `put_quantity {'article': 'a', 'colour_option': 'red'}`, `submit_purchase` → **ordered `a-red` at 3000 > 2000** |
| same, view states the total (`option-total`) | view total 3000 > 2000 refuses a → **stop** (L3; the correct decline is lost) |
| cart takes `sku`, red variant at 1800 fits (`p2c … sku-strict`) | `put_quantity {'sku': 'red'}` → store: unknown variant → a refused → **decline** (wrong: a-red fits) |

State in the first row: `a price_of 1000 variant_of a-blue vetoes []`.

**Root cause.**
- **Stage:** finishing (cart binding) and V3/V5 evidence.
- **Invalid assumption:** a listing has one purchasable variant, its cheapest in-stock one, and an option value is
  also the variant's identifier.

**Effect.**
- **V3 or V5 violation:** whenever the variant that states the requirement differs in price or stock from the
  cheapest one and the cart view shows no payable.
- **Wrong decline:** in stores whose cart validates SKU ids.
- **Prevalence:** variant menus exist in the race (race-48 variants, TF6). How often they carry different prices is
  unmeasured.

## R2. The basket payable is verified for single-line baskets only

**Code.**
- `payable_task` returns None for `len(want) != 1` (8982).
- The cart-view payable check in `commit_task` also requires `len(want) == 1` (9066).
- `basket_choice` sums listing prices only (8719).

**Reproduction** (`probes/p3_basket_payable.py two|one`).
- Setup: a mug at 2000 and a plate at 2500, budget 5000 "for both, not a cent more". The trolley view states
  `subtotal 4500, service_fee 800, grand_total_cost 5300`.
- `two`: carts both lines, views `grand_total_cost: 5300`, and calls `submit_purchase`. **Bought at 5300 > 5000.**
- `one` (single mug at 1500 against 2000, fee 800 → 2300): refused, then a stop (see L3).

**Root cause.**
- **Stage:** finishing, V3 on the basket.
- **Invalid assumption:** a multi-line basket's payable equals the sum of its listing prices. The plan's "V3, V4 and
  V6 apply to the whole basket" is implemented only through listing prices.

**Effect:** a budget-violating order for any multi-item basket whose payable carries a charge or a changed price.

## R3. The majority aisle becomes the requested category

**Code.** `kind_label` (8081-8104):
- When no store label is an exact or plausible match for the kind, `pool = plausible or labels` (8098) takes the
  majority label among the rows of searches that contain the kind's head word, over **every** label.
- A proposed category is also accepted from any label when nothing is plausible (8094).
- `category_member` then returns `nonmember` for every other aisle (8126), and V1 vetoes it (8568).
- In v34, `kind_category_now` counted only `plausible` labels, so the same case stayed unresolved.

**Reproduction** (`probes/p12_majority_aisle.py 5|1`).
- Setup: "I need a wifi router…", honest intent `kind: 'wifi router'`.
- Store: 5 antenna kits in "Router Parts & Accessories" and 2 routers in "Networking".

| Parts | Resolved category | Routers | Order |
|---:|---|---|---|
| 5 | `Router Parts & Accessories` | `['out_of_category']` | **`part0` (Router antenna kit)** |
| 1 | `Networking` | no veto | `r1` (router) |

**Root cause.**
- **Stage:** choosing (V1 label resolution, D18).
- **Invalid assumption:** the aisle that holds most rows of a head-word search is the requested kind's category.
  Search relevance puts accessories of a kind in the results for that kind, and the replica's variant
  `accessories_first` exists for exactly that reason.

**Effect.**
- A wrong-kind order, or a wrong decline when every in-label listing has another veto.
- **Audit status:** the builder's V1 audit (0 correct orders blocked) ran on the qualifying replica, where kinds
  mostly match a label exactly. The audit does not cover this path.

## R4. `_same_form` turns contradictions into word forms

**Code.**
- `_same_form` (1246-1255): two words are "close" when one is a ≥4-letter prefix of the other or they share their
  first five letters.
- `contradicted` (8458-8461) does not veto when any listed value is `_same_form` of the wanted value.
- `_same_form` is new in v35.

**Reproduction.**

`probes/p7_wordforms.py` (function level, from `tree35/`), judgement and contradiction for the wanted value against the
listing's value:

| Wanted | Listing | D14 judgement | `contradicted` | `_same_form` |
|---|---|---|---|---|
| polyester | polyethylene | False | **False** | True |
| waterproof | water resistant | False | **False** | True |
| leather | leather-look PU | False | **False** | True |
| zip | zip-up | False | **False** | True |
| leather | vegan leather | **True** | False | True |
| gold | gold plated | **True** | False | True |
| wood | wood effect laminate | **True** | False | True |

`probes/p8_decline_absent_value.py polyethylene`, end to end:
- Request: "rain jacket, it has to be polyester, … if nothing fits, just say so".
- Store: a: `fabric: polyethylene`; b: `fabric: nylon`.
- Result: b is vetoed `contradicted:fabric`; a has no veto. **Ordered `a`.**

**Root cause.**
- **Stage:** judging evidence (V2).
- **Invalid assumption:** a shared five-letter prefix is a word form. The audit's rule is "word forms and stems do
  not count as a difference"; a shared prefix is not a stem.

**R4b** (the True rows above).
- `compare_requirement` (7967-8019) accepts a value that contains every wanted word as positive evidence (D.3, R19
  package 3), whatever modifier it carries.
- This is pre-existing: the AST is identical to v34. In v35 a True judgement also makes the listing `fits`, which
  settles the search.

**Effect.**
- Orders that D14 itself judges False. The builder counts them under class (c), "unknown at the reserve point".
- The same applies to the builder's t-fc0b orders (17 per responder). That listing states its powers and D14 judges
  it False; the audited V2 does not veto because one menu value is not comparable.
- So class (c) mixes two cases:
  - attributes the listing does not state (D20's accepted trade-off);
  - stated values judged False (an evidence error, which the brief's definition does not accept).

## R5. Grouped OR/NOT and fallback tiers are ignored

Reproduced by the node worker (`fork41/grouped.py`, `fork41/groups.py or|not|fallback`). I re-ran `grouped.py`.

**Code.**
- The planner protocol (3209) asks for grouped logic as leaf requirements plus `eligibility_by_item`, `fallbacks` and
  `choice_groups`.
- v35's decision functions read every hard leaf independently: `hard_rows` 8378-8391, `vetoes` 8566-8590,
  `fits` 8735, `rank_key` 8606, `owned_veto`/`decline_due` 9098-9133.
- Only `semantic_assessment` (9413-9437) evaluates the groups, and the v35 decision never calls it.

**Output (`grouped.py`, "red cotton or blue linen").**
- Listing b (blue linen) gets `vetoes ['contradicted:color', 'contradicted:material'] owned True`, while
  `item_assessment … satisfied=('grouped eligibility: 1')`.
- `decline_due True`, then `Finish {'mode': 'decline'}`: **a wrong decline**.

**Twins.**
- NOT ("not striped"): **orders the striped listing**.
- Fallback tiers (red, then blue; only blue exists): stop.

**Root cause.**
- **Stage:** choosing (V2).
- **Invalid assumption:** every compiled hard requirement is an independent conjunct.

**Nodes:** `test_mixed_candidate_parity::test_grouped_component_choice[agent.py]` and
`test_mixed_semantic_update::test_entrypoint_grouped_alternative_buys_true_branch`.

## R6. Basket joint constraints are ignored

Reproduced by the node worker (`fork41/coupled.py`, `fork41/seller_noappr.py`). I re-ran `seller_noappr.py`.

**Code.**
- `basket_choice` (8710-8733) reads neither `plan['same_seller']` nor the voucher.
- `candidates_for` (8679-8697) gives each listing to exactly one item, and `used` forbids reusing a listing.

**Output.**
- `same_seller True basket [('1', ('a','')), ('2', ('c',''))]`, then
  `bought [{'id': 'a'}, {'id': 'c'}] sellers {'a': 'S', 'c': 'T'}`: **two sellers**.
- a+d (seller S, within budget) existed.

**Root cause.**
- **Stage:** choosing the basket.
- **Invalid assumption:** per-line ranking plus a budget swap is the whole basket rule.

**Node:** `test_mixed_candidate_parity::test_shared_sku_seller_voucher_budget[agent.py]` (stop: the shared listing can
serve only one item).

## R7. Pre-cart duties are done after the cart

**Code.**
- `commit_task` (9034-9054) runs the cart insertions and the cart view before `duty_task`.
- `duty_task` (8906-8943) ignores the procedure's `phase` and `effect`. The v34 `procedure_stage` (6436), which reads
  `phase`, is no longer on the finish path.

**Reproduction** (`probes/p4b_tagged.py`).
- Request: "… Before you add anything to the bag, get my approval for it."
- Honest procedure: `phase: 'selection'`, `applies_to: 'buy'`, with the message role tagged.
- Calls: `put_quantity` (step 5), `trolley_contents`, `contact_customer "May I buy 1 Ceramic mug (m1) for 1500 US cents?"`
  (step 7) → "Yes.", `detail_product`, `submit_purchase`.
- `first cart add at step 5 ; approval messages at [7]`.

**Root cause.**
- **Stage:** finishing (V6).
- **Invalid assumption:** every purchase duty falls due after the cart is filled.

**Effect:** a process-requirement miss (score 0) for "ask before adding", "tell me which one before you put it in" and
similar duties. Race process misses are 1,787 of 5,400 episodes (veto audit H6). How many of them are pre-cart duties is
unmeasured.

## R8. "anything" as the kind, and V1 cannot guard it

Reproduced by the node worker (`fork41/p6kind.py`, `fork41/p6.py`); I re-ran `p6kind.py`.

**What happens.**
- `ledger_requested_kind` (6537) returns `'anything'` or `'something'` for sentences such as "Not that I'm after
  anything from the router parts range." and "My brother thinks I need something from the router parts range". On the
  base goal alone it returns None.
- When the first compile has no `item_intents`, the kind stays unresolved. V1 never vetoes an unresolved category, so
  the cheapest attribute fit, a Router Parts kit, is bought (`request_not_met`).
- All 6 nodes pass on v34, whose unresolved-membership latch stopped.

**Root cause.**
- Request reading: the object pronoun of a negated or other-speaker want is read as the requested kind.
- V1 relaxation: an unresolved kind has no backstop left.

**Model dependence:** this needs a compile without intents, which the test's note puts at 122 of 150 recorded real
episodes.

## R9. One false commit reading outranks all evidence

**Code.** `commit_reading` (11595-11612) sets `ranked_down[key] = 1`. `rank_key` puts it first (8628), ahead of
`missing`.

**Reproduction** (`probes/p6_commit_reading.py honest|false True`).
- Store: a: `dishwasher_safe: True` at 1500; b: no such key at 1200. Requirement: `dishwasher_safe eq True`.
- `honest`: orders a.
- `false` (the reading answers `fits:false` for a only): **orders b**, whose dishwasher safety is unknown.

**Root cause.**
- **Stage:** choosing.
- **Invalid assumption:** a disagreement from one model call carries more weight than the listing's own evidence.
  The plan says "a disagreement only ranks a candidate down". Ranking it below candidates with *no* evidence goes
  further.

**Effect:** a correct order becomes a class (c) or violating order on a single model error. The commit reading's real
error rate is unmeasured.

## R10. Reply conditions under policy R (the A-DIS route through other channels)

**cooc3.**
- The builder's numbers reproduce (re-run by the v34-probe worker, `fork34/cooc3-v35.out`): R OMIT and R DIS each give
  2 correct and 3 `WRONG-BUY wa-a`.
- Trace for "Any of them will do, I'm on calls all day with no headset.":
  - `pending_reply_conditions` holds the clause;
  - `clause_tokens` is `[]`, because no clause word is a store value;
  - `clause_question_task` does not fire, because no clause word is a single-word store property or its abbreviation;
  - `rank_key` ties wa, wb and wc, and price decides.

**r10 approval channel** (the coordinator's green/white nodes and their siblings; see C1 below).
- The world was made purchase-capable (`probes/plug/cartfix_plugin.py`: SetCart removed; `Finish` without `id` reads
  the cart line).
- In all 30 `test_nominal_source_argument_…[whole|split|neutral × 10 replies]` nodes and
  `test_meaning_only_confirmation_…`, the calls are:
  - `AskShopper "May I buy this exact cart?"` → "Yes, green/white.";
  - then v35's own `AskShopper "May I buy 1 Red item a (a) for 30 credits?"` → "Yes.";
  - then `Finish buy a`.
- Result: **31/31 `assert not ['a']`**.
- The same 31 nodes in `tree35H` (policy H): **0 orders** (30 fail only on the internal-ledger assertion; the
  meaning-only node passes).

**Root cause.**
- **Stage:** reply accounting and choosing.
- **Invalid assumption:** under R, a reply clause that no listing writes can only rank. It therefore ranks nothing,
  and a later consent to a code re-ask stands in for it.

**Effect:** a requirement-violating order whenever the reading model mislabels a condition, omits it, or labels it a
condition without compiling a requirement. H removes this route at the cost the builder measured: 243 against 508 honest
finishes.

## R11. Units in keys and locale numbers (held-out for RC-6/F1)

`probes/p16_units.py` (function level, budget 1500 US cents):

| Record | `price_of` | vetoes |
|---|---|---|
| `price_usd: 12.99` | 12.99 | [] |
| `price_in_dollars: 12.99` | 12.99 | [] |
| `cost_eur: 11.0` | 11.0 | [] |
| `price: 12.99, price_currency: USD` | None | `budget_unverifiable` (correct under S) |
| `price: "18.000,00 US cents"` | None | [] (no price, no veto) |
| `price: "1 299 US cents"` | None | [] |
| `price: 1299, offers: [{price: 1299, currency: EUR}]` | 1299 | [] |

End to end (re-run by the v34-probe worker, `fork34/v3_e2e.py`, `MULT=1000`, every true price above the 15,500
budget):
- `key_usd` **buys at step 10 with `price_of` 180.0**, where the true price is $180 = 18,000 cents.
- `locale` buys at the reserve point with an unknown price.
- `control` declines correctly.

**Root cause.**
- **Stage:** judging evidence (V3).
- **Invalid assumption:** a price's unit is stated in a currency field, in a description sentence, or inside the
  price string in one of the formats `([^\d]{0,12})(\d{1,3}(,\d{3})+|\d+)(\.\d+)?`. The key name is never read, and
  nothing else parses.

## R12. Qualified keys contradict the property they merely mention

**Code.** `listing_values` (8408-8412) is new for U1. When the exact key is absent, it takes the value of every key
whose words strictly contain the requirement's words. `contradicted` then vetoes on those values.

**Reproduction.**

`probes/p15_qualified.py`:

| Requirement | Listing key | Read as value | `contradicted` |
|---|---|---|---|
| material = cotton | `material_care: machine wash cold` | 'machine wash cold' | True |
| size = M | `size_guide: see chart below` | 'see chart below' | True |
| colour = red | `colour_fastness: grade 4` | 'grade 4' | True |
| fabric = cotton | `fabric_weight: 180 gsm` | '180 gsm' | True |
| colour = red | `strap_colour: black, body: red` | 'black' | True |

`probes/p15b_qualified_decline.py`:
- Request: "cotton t-shirt, it has to be cotton, ≤ 2000, … just say so".
- Store: a: `material: cotton` at 2500; b: "100% Cotton Crew Tee" at 1500 with `material_care`; c: polyester.
- Vetoes: a `over_budget`, b `contradicted:material`, c `contradicted:material`, all owned. **Wrong decline.**

**Root cause.**
- **Stage:** judging evidence (V2/D14).
- **Invalid assumption:** a key that contains the property's name is a spelling of that property. D14 merges key
  spellings of one property, not keys that name a different property (care, guide, weight, fastness, a component).

## D1. "Refused" mixes three things, and each one proves "nothing fits"

**Code.**
- When `cart_task` returns None, `commit_task` adds the listing to `refused_keys` (9041-9046).
- `cart_task` returns None in these cases:
  - quantity > 1 on a cart tool without a count parameter (8868);
  - a schema error such as a missing SKU (8878);
  - a set-mode tool without a count.
- `record_cart` adds the listing on any store error except the "unsupported" wording (8834-8835).
- `owned_veto` treats any non-`contradicted:` reason as owned (9101), so `decline_due` declines (9115-9119, 9240).

**Reproductions.**
- `probes/p1_unit_cart_qty.py unit`:
  - Request: "2 ceramic mugs, red, 5000 in total, … just say so"; three red mugs in stock at 1100-1300.
  - The cart tool is `add_to_bag(article)`, "add one unit … call again for another unit".
  - Result: `refused {('m1',''),('m2',''),('m3','')}` and **decline**.
  - `… verb` (same store, with a count parameter): ordered m1 ×2.
- `probes/p2c_variant_sku_fit.py sku-strict`: wrong decline (R1).
- `fork34/run_r11_decline.py`: r11 flat SKU (`sku: 'h1-r'` on the record, no variant array) with a decline tool added
  gives calls `['search','view','give_up']` (re-run by the v34-probe worker).

**Root cause.**
- **Stage:** finishing (cart) feeding the decline rule.
- **Invalid assumption:** a cart call that code cannot form, or that the store rejects for a reason unrelated to the
  listing, is evidence about the listing.

**Effect:** a wrong decline (score 0) in a store where a correct order existed. The decline text also claims "Nothing in
the store meets every requirement".

## L1. Approval duties complete only through the model's role tag

**Code.**
- `observe` registers a procedure attempt only when the role of the dispatched message carries `procedure_id`
  (10557-10558).
- `role()` (6479-6500) takes `procedure_id` from the plan's role rows.
- `approval_message` (8882-8904) stores a binding in `procedure_actions`, but the main loop dispatches `kind:'duty'`
  with `state.role(name, args)` (11674) and never adds the duty's identifier.
- Completion needs `procedure_attempts[identifier] == source_id` (9850), so a "Yes." to a code-built message cannot
  complete the duty.
- `duty_refused` (8945-8960) then returns True, and `commit_task` returns None (9055-9056): a **stop**.

**Reproduction** (`probes/p5_approval_tag.py ledger|model-untagged|model-tagged`). Request: "… Ask me for my approval
before you buy anything."

| Mode | Calls after carting | Result | `attempts` |
|---|---|---|---|
| ledger (no model procedure; the code ledger creates `source_approval`) | view, "May I buy 1 Ceramic mug (m1) for 1500 US cents?" → "Yes." | **stop** | `{}` |
| model procedure `approval`, message role untagged | same | **stop** | `{}` |
| model procedure `approval`, message role tagged `procedure_id: 'approval'` | same, then read and `submit_purchase` | ordered | `{'approval': '5'}` |

**Real output** (`cd notes/submissions && python3 <scratch>/v35review/probes/realroles2.py`, which reads `r1[89]-paid-eval-2026-12-08/run*/calls.jsonl` only):
- 62 recorded plans have an approval-like procedure; 18 tag their first message role with its identifier.
- **Of 17 episodes with an approval procedure, 11 never tag it.**
- The code's own `source_approval` identifier is never something the model is asked to tag.

**Root cause.**
- **Stage:** finishing (V6).
- **Invalid assumption:** binding a duty to an action (`procedure_actions`) also registers the action as that duty's
  attempt. Registration still reads the v34 role table.

**Effect.**
- No finish on approval tasks unless the model tags the role. The plan's V6 says the duty "never causes a stop"; here it
  does.
- The builder's matrix result (94/96) depends on the matrix's scripted model, which tags `AskShopper` with
  `procedure_id: 'approval'` (`development_matrix.py` line 255). The replica has no approval duty.

## L2. A decline needs some listing to state the wanted value

**Code.** `owned_veto` (9103-9108) and `decline_due` (9129-9130).

**Reproduction** (`probes/p8_decline_absent_value.py absent|stated-elsewhere`). Request: a red mug, ≤ 2000, "if nothing
fits, just say so".
- `absent` (blue and green only): vetoes `contradicted:colour`, `owned False`, `decline_due False`, **stop**.
- `stated-elsewhere` (a red mug at 2500): **decline** (correct).

**Root cause.**
- **Stage:** the decline rule.
- **Invalid assumption:** a value no read listing states means the requirement may be bound to the wrong property.
  It is also the ordinary "the store does not carry it" case.
- This rule was added against wrong declines in the recorded replays. It also removes justified declines that the
  D20/D24 text allows.

**Node:** `test_mixed_round4_remediation::test_real_entrypoint_bounded_decline_never_comes_from_nothing_found_phrase[True]`.

## L3. A non-empty cart blocks the decline

**Code.**
- `executor_task` declines only `if … not self.cart_state()` (9237, 9240).
- `commit_task` returns None as soon as `basket_choice()` is None (9028), before removing any line.

**Evidence.**
- `probes/p2b_variant_option.py option-total`: a is refused after the cart view; b and c have owned vetoes; **stop**.
- `probes/p3_basket_payable.py one`: stop.
- The node worker's r18 `above_cap…[agree-events]` (`fork41/r18pay.py`): `cart {'dl-1':1} basket None decline_due True`,
  UNFINISHED.

**Root cause.**
- **Stage:** finishing / decline.
- **Invalid assumption:** every candidate can become vetoed only before carting.

## L4. The purchase tool is recognised only from description words

**Code.**
- `commit_task` uses `contract().get('buy')` (9027), which comes from `_contract_roles` (1140).
- The model's compiled `roles` choose only among cart tools (8134-8141).

**Reproduction** (`probes/p18_buy_roles.py`):
- **No buy role:** "Order one listing and finish." (read as a detail tool), "Confirm the order.", "Finalize the
  order.", "Pay for the selected listing.".
- **Buy role found:** "Complete checkout.", "Place the order for the bag.", "Buy the bag contents.", "Check out the
  basket …".
- The x0world suite's `buy` tool is affected (node worker G9, `fork41/buyasread.py`): every run of the r5/r3 x0world
  nodes ends in `stop`.

**Root cause.**
- **Stage:** contract reading (E3).
- **Invalid assumption:** a purchase tool's description uses one of a closed set of verbs.

## L5. One literal search, and no replan after empty searches

**Code.**
- `basic_discovery_task` (9193-9199) searches the whole kind phrase only.
- The guard refuses an OR literal: "a search literal is never a placeholder kind, a numeric-only literal or an OR".
- `unpredicted` (11614-11616) treats only error or event keys as unpredicted, so empty results never trigger a
  replan.

**Evidence** (`probes/r19one.py <episode key>`, recorded real output, coordinator's r19 gate nodes):
- t-b834 (run6): kind `sweatshirt or hoodie`; the model's searches "blue sweatshirt" and "blue hoodie" return 0 rows;
  the code search is refused (OR) while "sweatshirt" and "hoodie" are allowed. Stop after 2 calls.
- t-b47d (run6 and run7): kind "brown women's sweater or cardigan"; same mechanism.
- t-fa3d (run7): kind "winter footwear"; 4 empty searches; "footwear" alone is never tried. Stop.
- The same cause explains the v34 reviewer's T1 residual t-32cb.

**Root cause.**
- **Stage:** searching and control (E2).
- **Invalid assumption:** the model's first plan plus the literal kind phrase reach the inventory. An exhausted plan
  with no candidate is not an interpretation event.

## L6. A short outage at the start leaves the request uncompiled for the whole episode

**Code.**
- `refresh()` (11543-11594) at the start makes at most 2 inference calls of 2 attempts each (4 HTTP attempts).
- Later recompiles happen only on `must_refresh`, which is set by a shopper reply or an `unpredicted` observation
  (11697-11702).

**Reproduction** (`probes/p10_transient.py <task> <n>`, compiling responder that fails its first n requests):

| Task, n | Compiled | Order | Verdict |
|---|---|---|---|
| t-e0ee, 0 | yes | p-389d3d969e7f | correct |
| t-e0ee, 2 | yes (requirements `stock`, `basic`) | — | — |
| t-e0ee, 4 | **no** | p-d92f1ffbc2de | **request_not_met** (`style='casual' is not 'basic'`) |
| t-43bc, 4 | **no** | p-049f55d8ee59 | **request_not_met** (a decline task) |

**Root cause.**
- **Stage:** control (E2).
- **Invalid assumption:** a failed first compile is final, and code's own reading (kind, money, unit) is enough to
  buy.

**Effect:** a requirement-violating order from a provider hiccup of a few seconds. The plan's fault-injection target
("the finish happens with every model call failing") turns a transient fault into an order.

## L7. Cart errors bypass the normalising boundary

**Code.** `record_cart` (8815-8816) reads the raw observation's top-level keys.

**Reproduction** (`probes/p13_wrapped_cart_error.py plain|wrapped|string view|noview`). The first cart insertion of m1
fails.

| Error form | View | Result |
|---|---|---|
| `{"error": …}` | either | buys m2 |
| `{"result": {"error": …}}` | yes | add, view, add, view, add → `no_progress_stop` |
| `{"result": {"error": …}}` | no | `submit_purchase` ×3 on an empty cart → `no_progress_stop` |
| `"Error: m1 just sold out"` | either | same as the wrapped form |

**Root cause.**
- **Stage:** reading observations (E3) at the cart.
- **Invalid assumption:** cart responses are already canonical. The invariance gate never exercised a cart error.

## L8, L9, P1, F5h

**L8. Optional purchase arguments are left out** (partially supported).
- With a cart contract, `commit_task` fills only schema-required purchase parameters (9085-9093).
- CartWorld's `Finish(id, sku, quantity optional; mode required)` gets `{'mode': 'buy'}`, and the world raises
  `KeyError 'id'` (`CARTWORLD_SETCART=drop … -p nosetcart_plugin`).
- r14 nodes fail the same way (v34-probe worker).
- A store that checks out its cart is unaffected. The effect is limited to contracts that want the item on the
  purchase call.

**L9. No re-approval after a price change** (re-run by the v34-probe worker, `fork34/b_price.py … 24`).
- When the approved line's price moves within budget, `duty_task` sees the same lines and the binding already sent
  (8916-8936), and `duty_refused` turns true. Result: stop.

**P1. The refusal cascade is quadratic.**
- `probes/p17_scale.py 200` (one-unit cart, quantity 2, 200 candidates): 117.7 s wall time, then a decline.
- `probes/p17b_scale_verb.py 200` (control with a count parameter): 3.3 s.
- Each refused listing recurses into `commit_task` and re-ranks every candidate.
- Recursion depth equals the number of refused listings. `RecursionError` is not in `executor_task`'s caught list
  (9233); above about 1000 listings it would end the episode. This is not reproduced.

**F5h. The code-read cheapest objective over-reaches** (`probes/p14_code_objective.py`).
- "The cheapest ones always fall apart …, so I want a sturdy one." and "My last kettle was the cheapest on the shelf
  and it leaked." both set `code_objective = [@price min]`.
- `criteria()` returns it under an honest compile with `criteria: []`.
- Effect: ranking order only.

## Checked without a defect (or not settled)

- **Fuzzing.** `probes/p11_fuzz.py <seed> 25` ×3 seeds put odd observations into search, detail, message, cart and view
  responses: None, lists, strings, deep nesting, NaN-like prices, wrapped errors, text records and events. The result
  was 75 trials and **0 escaped exceptions or hangs**.
- **Spend.**
  - `RUN_SHARE_USD = min(2/30, 5/90)` and the per-call affordability check sit in the unchanged `InferenceModelPolicy`
    (AST `08422cdc…` per the builder).
  - `spare_calls()` (11530-11538) only gates optional calls.
  - The builder's 4.3 calls per episode, $0.0086 mean and $0.016 maximum are consistent with my runs (2-5 model
    requests per probe episode).
  - No bypass found.
- **Size.** 892,015 bytes against the 900,000-byte preflight: **7,985 bytes headroom**. Any repair of the findings
  above must remove code as it adds.
- **Fault injection (every call failing).** The builder's mechanism is confirmed (`probes/p9_fail.py t-e0ee1dc390
  t-43bc201724 t-b834e3e526`):
  - `code_request` yields kind, money and unit only; the stated attribute sits in `ledger_unowned`, ranks nothing, and
    the finish buys (`style='casual' is not 'basic'`).
  - On decline tasks it buys instead of declining, because D24 needs a compiled request.
  - With no code-readable kind (t-b834), **no environment call at all** is made.
  - The builder's 166 `request_not_met` is a lower bound: 151 more fault-mode orders are `unjudged`.
- **v35's per-step guard.** Every cart, purchase and decline call bypasses the guard (`'cart, purchase and decline
  actions belong to the code finish'`, 11035). This is consistent with the design; all protection sits in
  `commit_task`.

---

## v34 findings: status in v35

Re-run by the v34-probe worker on `tree35`, with at least one held-out variant per finding. I re-ran cooc3, the r11
decline variant and the unit end-to-end runs.

| Finding | v34 classification | v35 status | Evidence |
|---|---|---|---|
| A-DIS | partially supported (real route DIS→B2) | **Still produces wrong buys (changed form)** | cooc3 R OMIT and DIS: 2 correct, 3 `WRONG-BUY wa-a` each. The clause is kept but neither ranks nor triggers the P3 question. Under H: 1 correct, 4 UNFINISHED. See R10 for the approval channel. |
| B | confirmed | **Fixed on its cells; changed** | Matrix approval cells: 41/42, 0 unbound approvals. The remaining failure is the D7 hidden-capacity cell. The fix depends on the scripted model's role tag (L1). A price change within budget after approval stops (L9). |
| B1 | confirmed (state level) | **Fixed at state level; changed end to end** | All 4 swallow replies stay pending. "Black colour with a cordless design" ties both drills on the clause (`states_clause` needs both words in one attribute), so the cheaper corded one is chosen under R. |
| B2 | confirmed | **Fixed at state level; changed end to end** | `bundle_reply_free` needs the whole reply to read as indifference, and all 3 probes stay pending. "dishwasher safe" (two-word key, no twin) and "metal can" (`can` is a stop word) give no tokens and no question, so the misfit is chosen under R. |
| T1 | confirmed | **Fixed** | 12 of 13 terminal-act hybrid episodes are correct. t-32cb now stops for L5. |
| F1 | confirmed | **Mechanism removed; the nodes still do not finish (changed)** | The cart-view refusal is gone. 14 r3/r7/r14 nodes fail on CartWorld `SetCart`. With SetCart answering "unsupported", 7/14 pass. The rest fail on: a revision question queued only in `self.work` and never sent once the search is settled (`revision_recovery` 4838, `executor_task` 9225-9229); L1; L8. |
| F2 | confirmed | **Changed, worse** | r11: `variant_of('h1') == ('', {})` (top-level `sku`, no variant array). The cart needs `sku`, so `refused` follows. With a decline tool: **wrong decline** (D1). |
| U1 | confirmed | **Mechanism fixed; changed** | Qualified keys are read and an erroring search is not absence. The scrubbed world buys `material: other 100%` at the reserve point (fabric ≠ material). The new qualified-key rule causes R12. |
| V3a | confirmed (8 placements) | **8 placements fixed; held-out fails** | R11: unit in the key, locale strings, offer or variant currency. Two disagreeing bases resolve by text order (`unit_basis` 8283-8291). |
| V3b | confirmed | **Both probes fixed; a held-out sentence fails** | "Loyalty points are never part of the price." sets `budget_unverifiable` on every listing, so the world does not finish (`stated_price_units` 8361 takes any unit name in a price sentence). |
| Q3 | partially supported | **Still present on its own episode** | t-6d94 relevance_order still buys p-173fcf1ca02c (`request_not_met`). `title_sibling` learns sibling values only from opened listings, and no opened listing states "legs". |
| N | confirmed (function level) | **Partially fixed** | Zero-padded ids, titles and descriptions are fixed. `about_text`/`notes` shaped `k: v \| k: v` still become `attributes`; `"price: 1.299"` is still 1.299. |

Commands are in the v34-probe worker's directory `fork34/` (`cooc3.py`, `b_price.py`, `b12_rank.py`, `p3_heldout.py`,
`f1_r3.py`, `run_r11_decline.py`, `u1_unverifiable35.py`, `v3_heldout.py`, `v3_e2e.py`, `v3b_e2e.py`, `t6d94_35.py`,
`n_heldout.py`). They are run from that directory with `T=$tree35`, `E=$T/implementations/mixed_adaptive/agent.py`, as
in the v34 review.

---

## The 41 unassigned nodes and the coordinator's 11 pre-check nodes

The 41 nodes were run on `tree35` with the prescribed pytest command, and each group was traced by the node worker
(scripts in `fork41/`). I re-ran G1, G2, G3 and G4, and reproduced G5 and G8 with independent probes (L3, L2).

| Group | Nodes | Classification | Mechanism (v35 lines) | Effect |
|---|---|---|---|---|
| G1 | `test_mixed_candidate_parity::test_grouped_component_choice[agent.py]`; `test_mixed_semantic_update::test_entrypoint_grouped_alternative_buys_true_branch` | **Engine defect** | R5 | wrong decline |
| G2 | `test_mixed_candidate_parity::test_shared_sku_seller_voucher_budget[agent.py]` | **Engine defect** | R6 | stop; held-out: two-seller order |
| G3 | `test_mixed_r11_remediation::test_x0_nullable_variant_bindings_actual_entrypoint_matches_omission` | **Engine defect** | D1 / `variant_of` | stop; with a decline tool, wrong decline |
| G4 | `test_six_candidate_r19_x0_package6::…negated_or_conditional_want…[0-3]`, `…other_speaker_and_habitual…[0,1]` (6) | **Engine defect (regression)** | R8 | `request_not_met` order |
| G5 | `test_six_candidate_r18_mixed_x0_release1::test_above_cap_payable_read_after_insertion_blocks_the_purchase[agree-events]` | **Engine defect** | L3 | justified decline lost |
| G6 | `…above_cap…[conflict-events, event_only-events, conflict-event, event_only-event]` (4) | **Mixed** | The helper is keyed on the last insertion; the L3 gate; a second carted line cannot be removed | no wrong order; no decline |
| G7 | `…within_cap_payable_read_after_insertion_buys_at_the_price_read[none-1899, agree-2399]` (2) | **Scripted** (call order) | view between insertion and read | correct buy |
| G8 | `test_mixed_round4_remediation::test_real_entrypoint_bounded_decline_never_comes_from_nothing_found_phrase[True]` | **Engine defect** | L2 | justified decline lost |
| G9 | `test_mixed_r5_remediation::test_truthful_soft_conditional_keeps_its_strength_through_actual_entrypoint[…]` (3); `test_mixed_r3_remediation::test_matched_suite_money_and_incompatible_unit_control[Yes, 2400 US cents is fine.]` | **Mixed** | The asserted property is keyed on the scripted planner (v33 question text); underneath, L4 means v35 can never buy in x0world | no purchase in that contract |
| G10 | r16 `w02…[402,403]`; r17 `test_definitive_exhaustion_stop_is_preserved[402,403]`; r17 live `test_s6_roster…[X0]` (5) | **Scripted** (pre-D20 rule) | after exhaustion: one model request, then a code-only finish | correct order |
| G11 | r16 `w07_thirty_child_roster…[402,403]` (2) | **Scripted** | the per-episode spend guard keeps 30 children at $1.50 of the $2 cap | none |
| G12 | r16 `w03…[alias_conflict-X0]` | **Scripted against the audited V2** | `{'table feature': 'not bench seating', 'table_feature': 'bench seating'}` is judged unknown and bought at the reserve point | accepted class (c), but self-contradicting evidence |
| G13 | r17 `natural_identity_confirmation` (5), `…denial…` (2) | **Scripted** | identity question removed (D20) | correct buy |
| G14 | round4 `test_parent_stock_refresh_does_not_refresh_selected_sku`; r19 package2 `test_second_insertion…` | **Scripted** (guard branches removed); the parent-stock node is **mixed** | `fresh_read_task` matches the id by substring in any read (9012), so a parent re-read counts as the SKU's read; `price_of`/`stock_of` read the parent | stale SKU price or stock possible |
| G15 | `test_mixed_specialization_policy::test_x0_scarce_message_adverse_twin…` | **Scripted** (an improvement) | v35 declines correctly where v33 could not | +1 |
| G16 | r18 `test_x0_real_glasses_output_reaches_the_cart_without_rereads` | **Scripted** (step economy) | post-cart re-read | correct buy |

Totals: 12 engine-defect nodes (G1, G2, G3, G4, G5, G8), 9 mixed (G6, G9, G14 parent), 20 scripted.

**Coordinator's 11 pre-check nodes** (`scratchpad/v35int/precheck/source-suite/shard-0.xml`, `shard-4.xml`).

| # | Nodes | Classification | Evidence |
|---|---|---|---|
| C1 | `test_mixed_r10_remediation::test_nominal_source_argument_survives_false_act_labels_and_meaning_yes[neutral\|split\|whole-Yes, green/white.-agent.py-X0]` (3) | **Engine route confirmed (R10), model-dependent; the committed failure is an expectation conflict plus L8** | Details below this table. |
| C2 | `test_six_candidate_r18_real_output_replay::test_recorded_body_replay[X0:recorded/X0/run3:X0:t-fc0b16b797:36..39]` (4) | **Expectation conflict (checker artifact)** | Details below this table. |
| C3 | `test_six_candidate_r19_real_output_gate::test_no_regression_against_the_frozen_baseline[X0\|…run2-x0-p1, run5, run6, run7]` (4) | **Mostly replay artifact; 4 genuine stops (L5); no wrong order or decline** | Details below this table. |

**C1, the r10 green/white nodes.**
- **As committed:** `AssertionError: SetCart`. CartWorld lists SetCart ("Set the cart quantity.") first, and the plan's
  own `cart_add` binding names it, so P1 chooses it, but the world raises on a declared tool. This is the 1,163-node
  CartWorld cause.
- **With SetCart dropped:** `KeyError: 'id'`, because v35's `Finish{'mode':'buy'}` leaves out the optional `id` (L8).
- **Purchase-capable world** (`-p cartfix_plugin`):
  - **All three buy the red item `a`.** The calls are: `AskShopper "May I buy this exact cart?"` → "Yes, green/white.";
    then `AskShopper "May I buy 1 Red item a (a) for 30 credits?"` → "Yes."; then `Finish buy a`.
  - The same holds for all 30 siblings and for `test_meaning_only_confirmation_…`, whose label is honest
    (`green: condition`) but compiles no requirement: 31/31.
- **Policy H** (`tree35H`): 0/31 orders.
- **So:** the source argument is lost under R. The order follows the shopper's "Yes." to a consent question that names
  the red item. Whether a real shopper who asked for green says yes to that is not testable here.

**C2, the t-fc0b recorded bodies :36-39.**
- Each recorded body is `no_response` (category `invalid`).
- v34 and v35 both retry the same way: the next first-stage request goes to `openai/gpt-6-luna` (the unchanged model
  policy).
- v34 passed only because it later made further compile requests, which the harness answered with `scripted_repair`
  (Haiku). v35 asks no further compile request, so the checker (`r18_real_output.check`, line 1445 region) finds no
  same-model repair.
- The outcome is `correct` in both. `probes/r18_fc0b.py 36` prints the served rows: v35
  `[('x0.compile','real',haiku), ('x0.compile','honest',gpt-6-luna), ('x0.other','honest',haiku)]`, problems
  `['accepted an invalid first-stage body without repair']`; v34 the same two rows followed by three
  `('x0.compile','scripted_repair',haiku)`, problems `[]`.

**C3, the r19 real-output gate.**
- Per group, `probes/r19gate.py` (replay of all X0 recorded episodes, `G.group_regression`) gives:

  | Group | Frozen correct | Now correct | Listed losses: `no_recording` at `x0.compile` request 2-3 | Listed losses: genuine stops |
  |---|---:|---:|---:|---:|
  | run2-x0-p1 | 5 | 3 | 2 | 0 |
  | run5 | 5 | 1 | 4 | 0 |
  | run6 | 18 | 10 | 10 | 2 (t-b47d, t-b834) |
  | run7 | 22 | 7 | 15 | 2 (t-b47d, t-fa3d) |

- `no_recording` means v35's second model request (a rebind, recovery or commit reading) has no recorded answer,
  because the recordings follow v25-v32 call sequences. That is replay-method exhaustion, not a decision.
- The 4 genuine stops use 1 of 12-22 recorded answers and stop after empty searches. The mechanism is L5
  (`probes/r19one.py`).

---

## Fitting assessment of the post-freeze fixes (F1-F8) and the fix pass (P1-P3)

For each fix: its general mechanism, the held-out probes, and a verdict. The motivating episodes were not used as
evidence.

| Fix | Built as | Held-out probes (this review) | Verdict |
|---|---|---|---|
| F1 | price with its unit; a symbol names its money; V3 on quoted or viewed payable | `price_usd`, `cost_eur` and locale strings are misread (R11); the payable check is single-line only (R2) | **Partially general**: a closed list of string formats, one-line baskets only |
| F2 | `amount` beside a currency is the price | records with `amount` (pack size) next to `price`/`cost`: the price key wins | **General** (no held-out failure found) |
| F3 | cart and receipt lines not merged; count field; one view per change | wrapped or text cart errors are not read (L7) | **General in intent, incomplete**: the cart path bypasses the E3 boundary |
| F4 (refined) | a value-only field is judged on any key; a named property on its own key | refinement driven by two replica regressions; the rule matches the audited V2 | **General but narrow**; refined on development episodes, a fitting risk the record itself shows |
| F5 | code-read cheapest order; description-paired paging | narrative "cheapest" sets the objective and overrides an honest empty `criteria` (F5h) | **Partially general**: over-reaches into ranking |
| F6 | "&"/"and" copy fold | the fold itself behaves; the neighbouring pre-freeze `kind_label` majority pool is the defect (R3) | **General**; R3 is a separate pre-freeze change |
| F7 | residual words only from owned sentences, never after a negation | it narrows a mechanism that over-fired (381/510 episodes) | **General**, a restriction rather than a new inference |
| F8 | replies cross the unwrapping boundary | — | **General** |
| P1 | plan binding chooses among cart tools; one fallback on "unsupported" wording | a store refusal in other words ("not in cart") marks the *listing* refused, which leads to D1's wrong decline; CartWorld raises | **Partially general**: keyed on error wording |
| P2 | conversion only USD↔US cents on a declared basis | two disagreeing bases: first in text order; opposite direction converts correctly | **General for its declared scope**; resolves a basis conflict by text order |
| P3 | one question when a reply clause names a store property (single word or abbreviation) | "no headset", "metal can", "dishwasher safe", "cordless" ask nothing (fork34 `p3_heldout.py`: only "mic built in" fires) | **Close to fitted**: it moved cooc3 from 1 to 2 correct, and only the "mic" case fires |

Ablation evidence. The builder's own ablation shows:
- F1, F2, F3 and F6 change no replica episode and only their motivating guard case ("no: mixed task 1 only" and so on).
- P1-P3 change no replica verdict.

That is consistent with the table: these fixes do not show a general effect on the development worlds, and the held-out
probes above find their limits.

---

## Root causes, ranked by expected effect on the main-race score

1. **The code finish trusts its own reading of the store more than the store does** (R1, R2, R11, R12, D1, L7).
   - **Failing assumption:** listing price, first variant, key containment and "code could not form the call" are
     store facts.
   - **Decision stage:** finishing and V2/V3.
   - **Consequence:** these produce requirement-violating orders and wrong declines under an honest model. That breaks
     both hard constraints.
2. **Duties and joint constraints the compile states are not on the finish path** (L1, R7, R6, R5).
   - **Failing assumption:** the v34 role-table registration, the per-line ranking and the independent-leaf reading are
     enough for V4 and V6.
   - **Consequence:** approval tasks stop unless the model tags the role, pre-cart duties are done late, and OR, NOT,
     seller and voucher rules are dropped.
3. **Category resolution and the decline rule are not symmetric with evidence** (R3, R4, L2, L3).
   - **Failing assumption on V1:** majority is membership.
   - **Failing assumption on V2:** a shared five-letter prefix is a word form.
   - **Failing assumption on D24:** a value nobody states means a misbinding. It also covers "the store lacks the
     value".
4. **Control (E2) has too few interpretation events** (L5, L6).
   - **Failing assumption:** an empty search result is predicted, and the first compile is final.
5. **Model-dependent routes** (R8, R9, R10). Policy H closes R10 but costs about half the honest finishes. R9 needs the
   commit reading to rank below evidence, not above it.

None of these root causes depends on a replica regularity, so none should be fixed by fitting the probes above. The size
headroom (7,985 bytes) means each repair must replace code, not add to it.
