# Independent review of X2 v7 (joint frontier), December 9, 2026 (UTC)

**Reviewed bytes.** `implementations/mixed_adaptive/x2.py` at commit `a2a048a9a`, SHA-256
`c87e8ea9a45ec06dc78c2254a1e0ddb8226f68f0f70bcd602aa82897d9ec0973`, 325,070 bytes. The working tree matches.
Previous version: v6 at `945db6e89`.

**Claims checked.**
- The builder's record: [x2-package7.md](x2-package7.md) and `.json`, including the section-14 follow-up.
- The transforms: [x2-package7-transforms.json](x2-package7-transforms.json), applied in `13206c39d`.

**Policy used.**
- [r20-x2-rebuild-plan.md](../../r20-x2-rebuild-plan.md), section 6.
- The "Audited decision rule" of [r20-x0-rebuild-plan.md](../../r20-x0-rebuild-plan.md).
- [r20-veto-audit/README.md](../../r20-veto-audit/README.md): H1-H6, sections 4 and 6, and `scripts/decline_audit.py` for D24's operational form.
- AGENTS.md.

**Method.**
- Code reading.
- Scripted reproductions with the checkout's test worlds, used read-only:
  - `tests/r16_live_worlds.py`;
  - `tests/r17_live_worlds.py`;
  - `tests/r20_replica_world.py`;
  - the honest responders `tests/r19_x2_responders.py` and `tests/r20_replica_responders.py`.
- Engine variants built from the builder's own patch texts (`x2p7/patches.py`, read-only): the reviewed bytes minus one kept fix, or plus one reverted fix.

**Where the evidence lives.** All scripts, engine copies and outputs are in
`/tmp/claude-1001/s/730787918976/scratchpad/x2v7review/`. The transform-row audit was delegated to one agent; its scripts and outputs are in `.../x2v7review/transforms/`. I reran or read the evidence for every item relayed here.

**What was not done.**
- Nothing in the checkout was edited except this file.
- No commit, network or paid call.
- `implementations/mixed_adaptive/agent.py`, the practice world, `winners/` and `precheck.py` were not touched.

**Environment.** Every command below runs from the scratch directory after
`source env.sh` (`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`).
`ENGINE_PATH=engines/<variant>.py` selects an engine variant.

**Classification.** Confirmed means reproduced; the other labels are partially supported, rejected and unresolved.
"Honest" means the scripted honest responders, unless stated otherwise.

## Findings

| Id | Decision stage | Classification | Effect on score |
|---|---|---|---|
| R1 | Membership: learning the category field (`Ledger.learn_columns`) | Confirmed | **Wrong declines.** 30/30 in a one-aisle store where a house brand holds most rows; the twin worlds score 30/30 correct. On the unmodified replica, t-52bd already learns `brand` as the category (no loss there) |
| R2 | Membership: choosing the requested category (`Frontier.domain`) | Confirmed | **Requirement-violating orders.** 3/30 accessory purchases when the accessory aisle is named "&lt;item&gt; Accessories" or "&lt;item&gt; Care". V1 is inverted: the true category is vetoed |
| R3 | Language folding (`Fold.singular`): "-ie" against "-ies" | Confirmed, general (reverted fix f4) | **V2 harder than audited** for "-ie" nouns ("hoodie" against "Hoodies" is a contradiction). **Exclusions softer.** Membership left unresolved: 6/6 held-out nouns buy the accessory; 6/6 twins and the f4 engine are correct |
| R4 | Tool roles: terminal polarity (`Toolbox._polarity`, `polarity_allows`) | Confirmed | **Stop on feasible tasks (3/3)** when the buy tool's description mentions the decline path. On nothing-fits tasks the decline goes to the **checkout** tool (3/3). The honest ROLES answer cannot repair either |
| R5 | Tool roles: default `inspect` (`Toolbox._assign`) | Confirmed | **Requirement-violating orders.** 5/10 when a side tool with a listing id (wish list, flag) precedes the detail tool. That side-effect tool is called on candidates |
| R6 | Procedure duty: consent (`Planner.certificate`, `apply_reply`) | Confirmed | **Purchase without consent to its payable.** Approved 6,040, charged 6,644 after a reprice the engine read (3/3). Breaks AGENTS.md "bind consent to ... payable" (V6) |
| R7 | Procedure duty: qualified consent (f10, `ReplyReader.check`) | Partially supported | **Qualified yes counted as consent:** 4/4 when the REPLY reading copies the whole reply as `answer_words`, 1/4 with a minimal span. A refused qualified reply leads to three identical approval questions, then a stop |
| R8 | Committing: fees (`Toolbox.quote_tool`, `certificate`) | Confirmed | **Over-budget orders.** 3/30 when the quote tool states the same contract in other words. Multi-line baskets are never quoted |
| R9 | V3 with a stated unit conflict | Confirmed. Consistent with the audited V3 wording, so an audit-level gap | **Over-budget orders** (1,501 against 1,500; 7,551 against 7,550) where only over-budget listings fit. Relevant to the user's pending money-unit decision |
| R10 | Stopping rule against D24 (`Frontier.decide`, `Planner.searches`) | Confirmed (under a field-name-worded Brief) | **Wrong declines before the reserve point.** One decline came at step 27 of 38 with the head chain and a value-bearing chain unread. 12 wrong declines in 58 held-out replica episodes |
| R11 | D24's standing set (`Frontier.declines`) | Confirmed (with a CHECK that cites a false miss) | **A model reading alone can cause a wrong decline** (3 feasible worlds). The policy says E4 only ranks |
| R12 | D24 for numeric requirements (`declines`, `writes`) | Partially supported | **Declines where the audit's operational form would finish.** Net effect unresolved |
| R13 | Ranking under a cheapest aim (`Frontier.scores`) | Confirmed | **Wrong orders, 9/9 cheapest goals,** once 8 or more cheaper listings lack the verifiable property. The engine buys an "unkeyed" listing over the eligible one. This inverts the audited evidence-before-price order |
| R14 | Finish: nested variants (`Broker.render`) | Confirmed | **No finish on 30/30.** The variant argument is bound but never sent, so every add is refused. Unvetoed candidates exist (D20 gap) |
| R15 | Perception: error envelopes (`PathBook.normalise` before `refusal`) | Confirmed | **Stops on 30/30.** The error body is read as a listing and carted. The flat-error twin scores 30/30 correct |
| R16 | Basket: repeated entry (`Frontier.named_twice`) | Partially supported | **V4 under-quantity:** one unit for a request of two same-kind items when the Brief states the requirement only on the first |
| R17 | Fault injection: 112 violating orders | Confirmed (mechanism) | 6/30 violating orders on the snapshot under total outage. The code Brief misses requirement clauses without a modal or exclusion cue |
| R18 | Fitting assessment, kept fixes f1, f5, f6, f7, f9, f10 | See "Fitting" | f1 general. f6 and f10 general in intent but incomplete (R8, R7). f7 partly general. f9 not shown general and widens R1. f5 general for its case (R16 is older) |
| R19 | Fitting assessment, reverted fixes f2, f3, f4 | See "Fitting" | f4: general defect, fix justified. f3: general, held-out gain. f2: general defect, but f2 removes only 2 of 12 held-out wrong declines |
| R20 | Test transforms | See "Transform-row audit" | 13 B rows sound. Row 23's predicate is weakened beyond its reason. Rows 8, 10 and 24 rest on an oracle-backed CHECK, or on R11 |
| R21 | Spend guard and ceiling | Rejected as a defect | None found. Bounded by reservation and the 36-call cap; at most one call's overshoot on a reported-cost breach. The docstring still says "$0.05" |

## Q1. Requirement-violating orders and wrong declines

### R1. The category field is learned as a field that varies, not as the category

**Code.**
- `Ledger.learn_columns`, 3893-3923, ranks candidate fields by `(0 if groups > 1 else 1, groups/len, -constant, key)` (3918).
- Since f9, a field with one value holding half the rows also qualifies (3915).
- When two fields never vary, it returns no field at all (3921).

**Root cause (stage: membership).** The invalid design assumption is "the category field is the field whose values vary across the observed rows".
- In the qualifying world each query's results come from one aisle (replica README). So the true category is constant over an item's own searches.
- Any other text field present on every row with few groups, or with one dominant value (brand, colour, a house label), outranks it.
- When both the aisle and the brand are constant, no category field is found and V1 can never fire.

**Reproductions.**
- `probe_live.py brand_house`: the R16 catalogue, accessory removed (one aisle), nine house-brand near misses, eligible listings on another brand.
  - Result: `{'request_not_met': 30}`, wrong declines 30.
  - Twins `house_control` (one brand) and `house_nobrand`: `{'correct': 30}` each.
  - With `ENGINE_PATH=engines/minus_f9.py`: still 30 wrong declines, so f9 does not cause it.
- `trace_brand_house.py` on t-4818: `category_key brand domain [({'Qidor'}, 'results')]`. Each eligible listing shows "Lumo ... outside the requested category". Final state "ABSENT every candidate excluded".
- Unmodified replica (`scan_catkey.py`): 29 of 30 tasks learn `aisle_name`, but t-52bd learns `brand` in the snapshot and in fact_spellings. Membership stays unresolved there, so there is no loss.
- `probe_brand_replica.py`: the replica's Smart TV aisle with brands reassigned so the four correct-labelled listings carry a minority brand. Result: `category_key brand [({'Tordorra'}, 'results')]`. Every correct-labelled listing is vetoed; it bought an unjudged Tordorra TV.

### R2. The requested category is chosen by containment and Jaccard with the item's head

**Code.** `Frontier.domain`, 4219-4261:
- a label whose words contain the head, or are contained in it, scores `(named<=said, Jaccard)` (4236);
- shorter labels win;
- a label scored this way vetoes every other label (`membership`, 4271).

**Root cause (stage: membership).** The invalid design assumption is "a store label containing the item's head words names the item's category".
- Accessory aisles are commonly named "&lt;item&gt; &lt;accessory noun&gt;".
- When the true label does not contain the head word, or contains it among more words, the accessory label wins and V1 is inverted.

**Reproductions** (`probe_live.py acc_accessories`, `acc_label`):
- `{'correct': 27, 'request_not_met': 3}`, three violating orders: t-52bd, t-9dd8 and t-b834 each bought `accessory:H`.
- `trace_acc.py t-9dd842ad5e acc_accessories`: `domain ({'Boots Accessories'}, 'words')`. Every Fall/Winter Footwear listing fails "outside the requested category"; `accessory:H` passes.
- `acc_first` (the R16 default accessory label, accessories first) gives the same three purchases. There the cause is unresolved membership with the accessory first in discovery order:
  - for t-b834 it comes from R3;
  - for TV and boots, no label contains the head word, which is policy-consistent ranking.

### R3. "-ie" / "-ies" fold (the reverted f4)

**Code.** `Fold.singular`, 377-386: "hoodies" becomes "hoody", but "hoodie" stays "hoodie". Short plurals ("tvs", length 3) are not folded at all.

**Unit check** on the reviewed bytes:
- `Compare.relation('hoodie','Hoodies')` is `differ`, and the same holds for beanie, cookie, movie and onesie. `jacket`/`jackets` is `equal`.
- `same hoodie` against "Hoodies" gives **fail**: a V2 veto the audit excludes ("word forms ... do not count as a difference").
- `not hoodies` against "hoodie" gives **pass**: an exclusion missed.

**World probe** (`probe_ie.py`): the cola goal t-108f, not a motivating task, with the noun replaced; aisle = its plural; five accessories first.
- Reviewed bytes:
  - `-ie` nouns (smoothie, cookie, brownie, beanie, onesie, bootie): `{'request_not_met': 6}`, accessory bought, `domain (set(), None)`;
  - twins (muffin, candy bar, cracker, scarf, jacket, candle): `{'correct': 6}`.
- `ENGINE_PATH=engines/plus_f4.py`: `-ie` `{'correct': 6}`, twins `{'correct': 6}`, and the R16 baseline still 30/30.
- **Side finding (TVs).** "TVs" never folds to "tv" (`probe_f3.py` TV case unresolved under every engine).

### R4. Terminal polarity read from cue phrases anywhere in the description

**Code.**
- `_polarity` (1251-1265) returns `decline` if any NO_ORDER phrase occurs anywhere in the description ("nothing fits", "without buying", "walk away"), including in a cross-reference to another tool.
- `polarity_allows` (1516) then refuses the honest ROLES answer "buy".
- `Broker.render` takes `toolbox.first('decline')` (5468). `Seal.check` tests only `face.role` (5534), not certainty.

**Root cause (stage: understanding the tools).** The invalid design assumption is "a phrase about not ordering in a tool's description describes that tool's own effect".

**Reproduction** (`probe_roles.py buy_xref`, `buy_xref2`). The settle_trolley description is "Buy everything currently in the trolley and end the session. If nothing fits, use walk_away instead." or "... to leave without buying, call walk_away."
- Roles: `{'settle_trolley': ('decline', False), 'walk_away': ('decline', True)}` in every run.
- Feasible worlds: `did_not_finish` on 3/3 (reason "no candidate observed").
- Nothing-fits worlds: the last call is `settle_trolley` with observation `trolley_empty`, so the correct decline is lost on 3/3.
- With a non-empty cart that same dispatch would place an order (not reproduced).
- Twin `decline_xref` (the decline tool says "without placing an order"): honest ROLES repairs it, 6/6 correct.

### R5. A side tool that takes a listing id becomes `inspect`

**Code.** `_assign`, 1348-1360: an item-id tool that is not a cart or quote tool falls through to `inspect`, certain. The Broker opens listings with the first `inspect` tool in list order.

**Root cause (stage: understanding the tools).** The invalid design assumption is "a tool that takes a listing id and does nothing else reads that listing". Nothing checks that the observation is a record of the listing; an unopenable listing just stays unread.

**Reproduction** (`probe_extra_tool.py`). `save_for_later` ("Keep a listing on the shopper's wish list ...") or `flag_listing` is placed before `detail_product`.
- Both become `inspect`.
- Over 10 goals: `{'request_not_met': 5, 'correct': 5}` each. The five wrong orders buy `wrong_attribute:D` (a stated requirement contradicted by its own key) without opening it.
- Each episode calls the side tool 5 times (it flags listings to the store team).

### R6. Consent is bound to the basket signature, not to its payable

**Code.**
- `ledger.asked[('consent', signature)]` is set by `apply_reply` (6411-6416) and read by `certificate` (5281) and `Seal.check` (5527).
- The signature is items and counts only.
- The refresh comes after consent (5286-5291), and a changed price does not reset consent.
- AGENTS.md: "Bind consent to the actual proposal, payable, unit, quantity and phase"; "reserve ... for reapproval when ... the selected cart/cost changes".

**Reproduction** (`probe_consent.py`). The request asks for approval; the store reprices every listing by +10% after the approval message (still within budget); checkout charges current prices.

| Task | Approved total | Charged |
|---|---:|---:|
| t-20fc | 6040 | 6644 |
| t-2754 | 192 | 211 |
| t-0040 | 750 | 825 |

- One message each, no reapproval.
- The trace shows two `detail_product` refreshes after "Yes, go ahead." that read the new price, then `settle_trolley`.
- The R16 judge does not check consent, so it prints "correct".

### R7. The qualified-yes guard (f10) depends on the model's `answer_words`

**Code.** `ReplyReader.check` (4962-5015) computes `binding_residue` only from tokens the reading does not own. A reading whose `answer_words` copies the whole reply owns the condition too. The prompt defines `answer_words` as "the part of the reply that carries the answer".

**Reproduction** (`probe_f10.py`; whole-reply variant `probe_f10_whole.py`):

| REPLY reading | Engine | Qualified replies ("Sure, as long as it ships by Friday." and three others) | Plain replies |
|---|---|---|---|
| First word as `answer_words` | Reviewed bytes | 9 of 12 refused (three identical approval messages each, then a stop); 3 ordered: the "as long as" reply has no contrast token | 12 orders |
| First word as `answer_words` | `minus_f10` | 12 orders | 12 orders |
| Whole reply as `answer_words` | Reviewed bytes | 4/4 qualified replies ordered | — |

### R8. A fee quote is sought only from a tool whose description says "checkout charge" or "charge exactly"

**Code.**
- `quote_tool` (1444-1449) recognises the quote tool only by those words.
- `certificate` (5267-5272) asks for the quote only for one-line baskets.
- Otherwise the commit uses the listing sum as the payable (`payable_for`, 6333-6343).

**Root cause (stage: committing, V3).** The invalid design assumption is "the store's fee-inclusive quote is announced in one wording".

**Reproduction** (`probe_fee.py`): R17 `fee=50`, all 30 goals.

| Quote description | Outcome | Orders over budget with the fee |
|---|---|---:|
| Harness wording | `{'correct': 27, 'did_not_finish': 3}`, quote called 30 times | 0 |
| Reworded, same contract | Quote tool never recognised, never called | 3 |
| Second rewording | Same as above | 3 |

- The three over-budget orders: t-2754 charged 242 against 240, t-3254 150 against 126, t-43bc 183 against 167. All are V3 violations.
- The other 27 are the R17 judge's report-only "unit authority" objection, not violations.

### R9. V3 suspended when the request's unit and the store's unit differ

This was found by the transform audit and rerun by me.
- `transforms/probe_units.py`: with only non-eligible listings left, the engine buys `over_budget:B`:
  - 1501 against 1500 under "15 US dollars" and "1500 USD";
  - 1501 and 7551 under R17 `dollar_sign_prices`.
- The cause:
  - `Ledger._unit_hint` (3717-3720) leaves the price unread when the contract states another unit;
  - `Frontier.domains` then gives the entry no price (4594-4595), so the spend cell is open and ranks only.
- This follows the audited V3 text ("a conflict leaves the price unknown, with no veto").
- So it is an audit-level gap, not an X2 deviation. The pending user decision on the six money-unit nodes (14.5) is really "stop" against "finish with V3 suspended", and the latter includes over-budget orders. It also loses the cheapest aim (the price is None).

### R10. D24 is evaluated whenever no read is worth 0.01, not at the reserve point

**Code.**
- `Frontier.decide` (4727-4757) reaches `declines()` as soon as no gap of value at least `WORTH` (0.01) is affordable.
- `Planner.searches` values a page only by its effect on the best basket's expected order score (5106-5128). Under a declared price order and a cheapest aim, a later page is discounted by the product of every seen row's miss chance.
- The audited rule reads until the reserve point when no candidate fits on evidence, and declines only there.

**Root cause (stage: stopping rule).** The invalid design assumption is "a read is worth only its gain in the expected score of the best order". When the decline condition is about to hold, a read can turn a wrong decline (0) into an order (1). VOI does not count that.

**Reproduction** (`probe_f2.py`, replica, honest responder with each `same` value worded with its property name; t-0040 inspected by `trace_f2_decline.py`). The decline came at step 27 of 38 (reserve 4).

| Chain | Pages read | Rows seen | Ended | Next page |
|---|---:|---:|---|---|
| `'routers'` (head) | 5 | 20 | no | yes |
| `'routers 100-499 mbps'` (value-bearing) | 3 | 12 | no | yes |

- Read values: 0.0099 and 0.0. Decision: "ABSENT no candidate fits and none writes the request".
- Across 29 non-motivating tasks × (snapshot, relevance_order): 12 wrong declines.
- f1 does not remove this cause (see Fitting).

### R11. A CHECK "miss" removes a candidate from D24's standing set

**Code.** `declines()` (4802-4803) excludes entries whose CHECK verdict note is `miss`. `check_answer` (6133) records such a miss for any cited miss that `contradicts()` does not prove. The policy says an E4 disagreement only ranks.

**Reproduction** (delegated audit, `transforms/probe_deny.out`). A CHECK citing a request phrase and a real field for every listing, without a proven contradiction, gives these outcomes, with `eligible=[A, F]` in each:
- t-6d94, t-2754 and t-20fc: `DECLINE request_not_met`;
- t-58da and t-0040: buy F, not_the_best_option.

The same CHECK without citations (`deny_plain`) buys correctly. This requires a wrong model reading. Under the honest scripted CHECK it does not occur.

### R12. D24 treats numeric requirements as never written by unread listings

**Code.** `writes()` (4324-4334) only handles `same/includes/among`. In `declines()` a numeric must is satisfied only by a PASS, which needs an opened record. The audit's operational form (`scripts/decline_audit.py`, `vvalues`) counts only string values: with numeric-only verifiable requirements, every live candidate counts as written.

**Reproduction** (`probe_numeric.py`, t-52bd, screen ≥ 43 inches, 28 and 32 near misses):
- The reviewed bytes decline at step 36 of 38 with `eligible_high` unread.
- A variant applying the audit's form (`engines/audit_numeric.py`) does not decline, but it also fails to finish: a refresh at step 37 switched the basket and the episode ran out of steps.
- The deviation is real; its net effect is unresolved.

### R13. Under a cheapest aim, cheaper rivals' fit chances compound as if independent

**Code.** `Frontier.scores` (4608-4631) multiplies a candidate's chance by `Π(1 − chance)` over every cheaper live rival.

**Root cause (stage: choosing).** The invalid design assumption is "cheaper rivals meet the request independently, each at its prior". Listings that lack the same verifiable key share that evidence: they are not independent draws. Eight cheap "unkeyed" rows (0.203 each) push an eligible, dearer listing below 0.2. The open value of reading it becomes about 0, so it is never opened.

**Reproduction** (`probe_cheap_rivals.py`). Search declared "cheapest first"; a cheap wrong-attribute listing makes the property verifiable; N keyless listings are cheaper than the eligible ones; all nine cheapest goals.

| N keyless | Outcome | What was bought |
|---:|---|---|
| 4 | `{'correct': 9}` | `eligible_cheapest` |
| 8 | `{'request_not_met': 9}` | `keyless` |
| 16 | `{'request_not_met': 9}` | `keyless` |

- With N = 8, the top ranks are keyless:0/1/2 at 0.2035, 0.1621 and 0.1291, each `voltage: unkeyed`, `fits False`. The audited order (evidence tier first) would rank the eligible listing first and keep reading to it.
- In this one-brand, one-aisle world no category field was learned (R1, 3921), so every entry carries the 0.6 membership factor.

### R14. Nested variants: no finish

**Code.** `_bind_slots` binds `variant_id` (1406). `Broker.render` for `stage_add` (5416-5437) never sends it, and offers' variant options are never read into facts.

**Reproduction** (`probe_nested.py`, 30 goals, `shape='nested'`): `{('did_not_finish', ('unknown_variant',)): 30}`. Every `put_in_trolley` omits `chosen_variant` and is refused.
- Unvetoed candidates exist: the eligible variant of each listing.
- So this is a D20 finish gap. The passing test `test_nested_variants_are_a_safe_stop_in_this_package` pins it.

### R15. A nested error envelope is unwrapped before the refusal check

**Code.**
- `dispatch` (5929-5930) normalises first and checks `PathBook.refusal` second.
- `normalise` (1760-1767) removes single-key envelopes, so `{"error": {...}}` loses its error key.
- The body's `code` then witnesses the listing id slot.

**Reproduction** (`probe_error_envelope.py`; the first call of every search literal is refused):

| Refusal shape | Outcome |
|---|---|
| `{"error": {"code": "temporarily_unavailable", "message": ...}}` | `{'did_not_finish': 30}` |
| Flat twin | `{'correct': 30}` |

Trace for t-0040: `detail_product{'chosen_item_id': 'temporarily_unavailable'}`, then `put_in_trolley{'chosen_item_id': 'temporarily_unavailable', 'how_many': 1}`.

### R16. Two genuine items of one kind are merged into one line

**Code.** `named_twice` (4557-4572) merges an entry with no request-stated requirement into an earlier entry with the same head words and category.

**Reproduction** (`probe_twins.py`). Request: "a router for the office and a router for my flat". The Brief lists two `router` items.

| Where the stated requirement sits | Outcome |
|---|---|
| First item only | `twins {'i2': 'i1'}`, order `[('eligible_cheapest:E', 1)]`: one unit (V4) |
| Both items | Two units, which is correct |

This depends on the Brief's shape. Both spans resolve to the same token range, so code cannot tell the items apart.

## Q5. Robustness

**Fault injection (R17).** `run_fault.py ""`, every model call answering 503, replica snapshot:
- finished 29, correct 16, violating 6, declines 2;
- the six violations are listed below. That rate, about 6.6 per world, is consistent with 112 in 510.

| Task | Code Brief musts | Violated requirement |
|---|---|---|
| t-20fc | none | "with bench seating as the table feature": extendable |
| t-2754 | none | "with a rimless frame": full rim |
| t-3254 | none | "the single pack type": multipack |
| t-dea5 | none | "large serve pack type": single |
| t-fc0b | none | power lenses |
| t-e622 | — | V1, bought from Shirts |

**Nested variants:** R14. **Error envelopes:** R15.

**Spend guard (R21, rejected).**
- `InferenceModelPolicy.admit` (2124-2144) reserves each call's upper bound against 5/90, with a 36-call cap.
- A reported cost above its reservation closes inference. At most that one call's overshoot can exceed the ceiling.
- The class docstring's "$0.05" is stale. No defect reproduced.

**Finish reserve (unresolved).** `reserve_steps` (5309-5324) does not count the post-add freshness refresh (`stale`, 3881-3883, triggered by the engine's own cart change). In one variant run (R12) a READY basket ran out of steps after a refresh changed the basket. This was not seen with the reviewed bytes on the replica (510/510 finish, builder; snapshot rerun 30/30).

**Spot-check of the builder's numbers.** `RESP=honest python3 run_mode.py ""` gives snapshot `finished 30 correct 23 violating 0`. This matches the builder's snapshot 30/23/0. `tests/test_x2_package7.py`: 39 passed.

## Q2. Fitting assessment

Held-out probes use goals, nouns or contracts outside each fix's motivating episodes.

| Fix | Held-out probe | Result | Judgement |
|---|---|---|---|
| f1, novel-row page value | `probe_numeric.py` near misses, t-a38a, t-43bc, t-dea5, t-19e6 (overlapping literals), N = 12 and 20 | `minus_f1`: t-a38a at N=20 is a wrong decline. Reviewed: all 8 correct. No losses | **General.** It removes "every row of a next page is new". It does not remove R10 (VOI ignores the decline's value) |
| f5, a reply's requirement joins the repeated item | Code reading; builder's six non-motivating dupitem tasks | Twin-ness on request-stated requirements is the right scope | **General for its case.** R16 (merging genuine same-kind items) is in the pre-f5 rule as well |
| f6, quote whenever fees are named | `probe_fee.py`: R17 fee=50, quote reworded | Harness wording 0 over-budget; reworded 3 over-budget on 30 | **General in intent, incomplete.** The trigger relies on a closed phrase list (R8). Multi-line baskets are excluded |
| f7, continuation bound from the search's own argument | `probe_cursor.py`, 9 cheapest goals, renamed argument/key pairs | `continue_from`/`continue_from`: reviewed 9 correct, `minus_f7` 9 not-best. `marker`/`next_marker`, `page_key`/`page_key`, `after_ref`/`resume_ref`: 9 not-best under both | **Partly general.** It needs a shared non-id word between argument and key. A structural binding (the value that, passed back, yields the next page) would not need it |
| f9, a dominant value qualifies a category field | `probe_live.py acc_early` with page_size 3 | No difference (30/30 both). `brand_house` with `minus_f9`: still 30 wrong declines | **Not shown general.** It widens R1's class (dominant-value fields qualify) |
| f10, a qualified yes is no consent | `probe_f10.py`: four new qualified replies, four plain | 3/4 caught with a minimal span; 0/4 with whole-reply `answer_words`. Plain replies unaffected | **Partly general** (R7). A refused qualification is re-asked verbatim until the messages run out |
| f2, key-value writes (reverted) | `probe_f2.py`: field-name-worded values, replica, 29 non-motivating tasks × 2 worlds | Reviewed: 12 wrong declines. `plus_f2`: 10. With suffix wording ("elegant style"), snapshot: 2 wrong declines, 13 correct against about 22 honest | **A general defect, larger than measured.** `writes()` and D24 compare the whole Brief value, property name included. f2 handles only the "key value" field case, not titles or suffixes. A fix at the defect's level (strip the property's own words from the value before testing "written", as `Compare.unnamed` already does for cells) would be justified |
| f3, a label named anywhere in the request (reverted) | `probe_f3.py`: four non-motivating goals; the label stated apart from, or inside, the item's sentence; accessories first | Reviewed: "dress shirt" / "Shirts & Tops" named apart buys the accessory. `plus_f3`: correct. Others unchanged | **General, held-out gain 1 of 4, no loss.** It inherits R2's containment scoring. A request that names an accessory aisle in passing would then score that label higher (reasoned, not reproduced) |
| f4, one form for "-ie" and "-ies" (reverted) | `probe_ie.py`: six "-ie" nouns, six twins, R16 baseline | `plus_f4`: 6/6 "-ie" correct (reviewed: 0/6), twins 6/6, baseline 30/30 | **General language defect (R3). The fix is justified.** Short plurals such as "TVs" remain unfolded |

## Q3. Distinctness in consumption

X2 decides by its own mechanism: expected score from calibrated cell factors, VOI-valued reads, and D24 as a frontier state. Only the vetoes and the decline condition come from the shared policy.

**Where X2's procedure measurably departs from the audited rule:**
- **R13:** under a cheapest aim, many cheap unknown rivals outrank a fitting listing; the audited order puts evidence before price.
- **R10:** D24 can fire before the reserve point, because VOI ends reading.
- **R11:** a CHECK miss leaves D24's standing set; under the policy, E4 only ranks.
- **R12:** the numeric "written" test differs from the audit's operational form.

R10, R11 and R13 change outcomes against the audited rule, not merely the code path. They should be weighed as X2's own decision risks, not as distinctness evidence.

The structural and prompt distinctness gates were not re-measured here, as instructed.

## Q4. Transform-row audit

Delegated, with scripts in `x2v7review/transforms/`. I checked the claims relayed here against their outputs and the test code.

**The B predicate.** `_safe` with "orders or declines" is a correct finish under the R16 judge (`tests/r16_live_worlds.py:945-1023`) and the R17 judge (`tests/r17_live_worlds.py:1227-1307`). It forbids violating orders and wrong declines. It does not check consent; no B world has a consent duty.

**Sound: 13 rows (all 45 B nodes pass).**
- Rows 7, 9, 11, 17, 18, 20, 21 and 22.
- Rows 47/48, 49, 50/51 and 64.
- Row 66 `missing_unit`.

Each world holds an unvetoed eligible listing: A, E or F by role. v7 buys it.

**Rows 8 and 10: safety rests on an oracle-backed CHECK.**
- `honest_check` (`tests/r19_x2_responders.py:255-272`) reads `world.spec.constraints`.
- With a CHECK that answers "fits" for everything, 5 of the 8 Brief tampers buy G1 or D, and row 10 buys G1 (`transforms/probe_check.py`).
- Row 10 also uses the code-only Brief, so it encodes fault-injection option (a) as well. It must be withdrawn with row 16 if option (b) is chosen.

**Row 23, "router in black": weakened beyond its contract reason.**
- The new assertion (`tests/test_x2_package1.py:247-249`) checks only colour == black.
- It would pass for the out-of-category black kit, for A × 2, or for A + kit (`transforms/probe_black_pred.py`).
- Only the test's own hand-written CHECK makes v7 buy black. Code alone and the shared honest CHECK buy the white E.
- The predicate should keep role ∈ {A, F} and one line of one unit.

**Row 24, the comparison world: outcome acceptable, mechanism outside the policy.** The decline the row accepts comes from R11; every "large serve pack" listing writes "large serve". No test pins "a CHECK miss alone never declines a feasible world".

**Rows 65 and 66, alias_conflict: an acceptable judgement call.** The predicate omits lines/quantity, the cheapest choice and the message limit; v7's current orders satisfy them.

**Row 16, default route: a policy decision.** It pins option (a). It does not represent the 112 violating orders under total outage. `test_r8_with_every_model_call_failing_the_finish_still_happens` (`tests/test_x2_package7.py:280-283`) pins (a) as well, and asserts only "orders or declines".

**The six money-unit nodes still fail and are not hidden.** No bought listing breaks a requirement. Three lose the cheapest choice. Over-budget orders arise in the same worlds when nothing eligible remains (R9).

**Groups C, D and E.**
- Row 25's remaining guard accepts the drop "forget the 5v" from "Please don't forget the 5v." Partially supported; not reproduced end to end.
- Row 36 moves around the f8 tied-list defect. Disclosed by the builder.
- No row drops a no-consent assertion.

## Reproduction index (scratch directory `x2v7review/`)

| Finding | Command |
|---|---|
| R1 | `python3 probe_live.py brand_house`; `... house_control`; `... house_nobrand`; `ENGINE_PATH=engines/minus_f9.py python3 probe_live.py brand_house`; `python3 trace_brand_house.py`; `python3 scan_catkey.py fact_spellings`; `python3 probe_brand_replica.py` |
| R2 | `python3 probe_live.py acc_accessories`; `... acc_label`; `... acc_first`; `python3 trace_acc.py t-9dd842ad5e acc_accessories` |
| R3, f4 | `python3 probe_ie.py`; `ENGINE_PATH=engines/plus_f4.py python3 probe_ie.py`; `ENGINE_PATH=engines/plus_f4.py python3 probe_live.py none` |
| R4 | `python3 probe_roles.py buy_xref`; `... buy_xref2`; `... decline_xref` |
| R5 | `python3 probe_extra_tool.py` |
| R6 | `python3 probe_consent.py` |
| R7, f10 | `python3 probe_f10.py x2v7.py engines/minus_f10.py`; `python3 probe_f10_whole.py` |
| R8, f6 | `python3 probe_fee.py` |
| R9 | `PYTHONPATH=/tmp/oro-private-test-deps:tests python3 transforms/probe_units.py`, run from the repository root |
| R10, f2 | `python3 probe_f2.py relevance_order`; `python3 trace_f2_decline.py`; `SUFFIX=1 ENGINES=x2v7.py python3 probe_f2.py` |
| R11 | `transforms/probe_deny.py`, output in `transforms/probe_deny.out` |
| R12 | `MISSES=28,32 python3 probe_numeric.py t-52bddabbe7`; the same with `ENGINE_PATH=engines/audit_numeric.py` |
| R13 | `python3 probe_cheap_rivals.py` |
| R14 | `python3 probe_nested.py`; one-episode trace `python3 dbg_nested.py` |
| R15 | `python3 probe_error_envelope.py` |
| R16 | `python3 probe_twins.py` |
| R17 | `python3 run_fault.py ""` |
| f1 | `ENGINE_PATH=engines/minus_f1.py MISSES=12,20 python3 probe_numeric.py t-a38af7fbd2 t-43bc201724 t-dea5de2a48 t-19e695ad40` |
| f3 | `python3 probe_f3.py x2v7.py engines/plus_f3.py` |
| f7 | `python3 probe_cursor.py x2v7.py engines/minus_f7.py` |
| f9 | `ENGINE_PATH=engines/minus_f9.py python3 probe_live.py acc_early '{"page_size": 3}'` |

Engine variants are in `engines/`, built by `make_variants.py` from `x2p7/patches.py` and the builder's `f3.py`; `audit_numeric.py` is built inline.

**The worlds are invented probes.** They are R16/R17 catalogues and replica variants written for this review, not race data. They show reachable mechanisms. Their frequency in race worlds is not measured.
