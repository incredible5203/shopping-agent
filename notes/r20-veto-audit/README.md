# R20 veto audit for X0's rebuild, and the decision-rule specification (D20, plan step 1)

Written December 9, 2026 (about 16:15-16:45 UTC) by an analysis agent of Wesley's builder session, for step 1 of the
[X0 rebuild plan](../r20-x0-rebuild-plan.md) (decision D20). It follows [Kevin's review](../x-family-essential-defects-2026-12-09.md),
sections 1 (F1-F3) and E1, and the AGENTS.md standing development guidelines:
- Each check is judged by what it does to graded real outcomes, not by the episodes that motivated it.
- No count here is a target. Counts show how widespread a mechanism is.
- A check that needs a property the tool contract does not declare counts as world-fitting.

**What was done.**
- No engine, test, registry or other record was edited. Nothing was committed or pushed, and no paid call or network
  request was made.
- X0's own comparison and membership functions were imported with a stub proxy client and called on real listings.
  This is the method of the relaxation analysis. Three offline probes ran v33 or v34 on the replica with the
  honest scripted responders; they made no model call.
- Scratch is in `/tmp/claude-1001/s/730787918976/scratchpad/veto-audit/`.

**Sources.**

| Source | Version | What it gives |
|---|---|---|
| X0 v33 | `implementations/mixed_adaptive/agent.py` at `50aeef122`, 808,894 bytes, SHA-256 `92cf3241…` | the checks as submitted; line numbers below refer to these bytes |
| X0 v34 | scratch tree `r19-trees/x0/…/agent.py`, snapshot at 16:14 UTC: 846,058 bytes, SHA-256 `e8a06044…` | the builder is still finishing. The snapshot is **not** `eaffcfad…` (846,025 bytes); v34 line numbers refer to the snapshot |
| Qualifying replica | `notes/qualifying-replica/data/` | 4,453 real episodes of 75 agent versions: 3,292 orders (2,631 correct; 426 request not met, 178 needs not found, 57 not the best option), 630 declines (240 correct), 531 without a finish. Also the catalogue, recorded search pages and labels |
| R19 census | `scratchpad/overrestrict/census-X0.json` | 120 exact-bytes replays of X0 v22-v26 paid runs: real model output, synthetic R16 LiveWorld, world judge. It holds every guard refusal on the finish path |
| Released race episodes | `race.json.gz` | 5,400 episodes of races 33, 42, 47 and 48. Order keys and labels only: race goal texts are not released |

## 1. Result in brief

**Columns.**
- "Replica, blocked" counts real labelled orders of any agent that the check would block, evaluated on the listing
  and the request: correct / wrong.
- "Recoverable" counts blocks where the same episode had already observed another listing that no audited hard veto
  excludes and that the judge accepts. It is an upper bound on the recovery rate r in F1.
- "Census" counts X0's own refused finish proposals whose order would have scored 1 / 0.

| # | Check | Replica, blocked: correct / wrong | Recoverable: of the correct / of the wrong blocks | Census 1 / 0 | Decision |
|---|---|---:|---:|---:|---|
| H1 | Out of category (D18) | **0 / 37** (all request not met); with X0 v34's own category choice: 0 / 21 nonmember | – / 19 | (G3 ablation: 10-11 accessory wrong orders without membership) | **Hard veto.** Elsewhere: race 47, 7 of 7 out-of-category orders failed; practice world, 0 of 11,286 look-alikes accepted |
| H2 | Stated requirement contradicted by the listing's key and value (D14, audited form below) | **0 / 179** (all request not met); revealed needs: 0 / 8 | – / 45; needs – / 7 | – | **Hard veto in the audited form.** As built in v34: 191 / 179. v33 literal: 120 / 209 |
| H3 | Over budget (inclusive) | **0 / 6** | – / 1 | strict-bound refusals 3 / 0 | **Hard veto** (thin). The bound is read inclusively |
| H4 | Wrong quantity or wrong lines | **0 / 2**; race: 4 of 4 failed | – / 0 | double insertion 0 / 7 | **Hard veto** (thin) |
| H5 | Out of stock, stated by the listing | **0 / 0** (5 of 2,750 harvested listings are out of stock) | – | stock unknown 2 / 0 | **Hard veto on declared meaning; no graded evidence** |
| H6 | A due procedure duty not done | qualifying: no duty labels; race: 104 orders whose basket was accepted elsewhere failed as `process_requirement_missed` | the duty can be done, then the finish | – | **Hard precondition** (thin): do the duty, then finish; never a stop |
| S1 | Stated requirement unknown (neither stated nor contradicted) | 221 / 196 (v34 209 / 216; v33 364 / 218) | 6 / 61 | 25 / 1 | **Ranking signal** (evidence tier) |
| S2 | Membership not provable by kind fold (v33) | 214 / 64 | 0 / 19 | 52 / 5 | **Ranking**; superseded by H1 |
| S3 | v34 D14 variant rule: a listed variant counts only when chosen | **191 / 3** | 108 / 2 | – | **Not a veto**; a tie-break at most |
| S4 | R8 optimality: chain read to its end, no unopened in-budget listing, ranking best | 588 / 286 of 953 cheapest-goal orders (643 / 310) | 0 / 136 | 24 / 4 | **Stopping and ranking signal** |
| S5 | D22 declared-order certificate absent | 145 / 85 | 0 / 64 | – | **Stopping signal only** (as D22 decides) |
| S6 | A cheaper observed listing with no hard veto exists | 226 / 100 | 0 / 86 | – | **Ranking**, inside the evidence tier |
| S7 | Price unit not declared by the contract | every candidate in qualifying (probe) | – | 1 / 0 | **Removed.** It needs a declaration the qualifying contract never makes |
| S8 | Reply-condition latch (R9) | X0 state | – | 27 / 0 | **Removed as a finish block** |
| S9 | Completeness or clause latch (R4/R15); plan unresolved | X0 state | – | 14 / 5, and 36 / 1 at cart entry | **Removed as a finish block** (E4 check ranks down) |
| S10 | Cart role binding (R6) | X0 state | – | 25 / 0 | **Not a veto**: the contract binding belongs to E3 |
| S11 | Message reserve on the finish (R13) | X0 state | – | 0 / 4 | **Not a veto**: the budget plan holds the reserve; the 4 wrong orders are caught by H2 |
| S12 | Dirty plan after any cart or message action (E2) | live: 60 of 60 v33 episodes ended `no_final_order` | – | – | **Removed** (code-only finish) |
| S13 | v33 decline proof | permits 10 of 240 correct declines, blocks 384 of 390 wrong ones | – | – | **Replaced** by the decline rule (§4) |

**F1 net, per check (upper bound, replica).** The net is wrong blocks × r_w − correct blocks × (1 − r_r).

| Checks | Net |
|---|---:|
| H1, H2, H3, H4 | ≥ 0 in each case, because none blocks a correct order. Upper bounds +19, +45, +1, 0 |
| S1 | about −154 |
| S2 | −195 |
| S3 | −81 |
| S4 | −452 |
| v34 D14 as built | −56 |

The census agrees. It holds 247 refused would-score-1 proposals against 29 would-score-0, and only 20 of the 247
were followed by a correct finish (r_r = 0.08).

**The rule on real observations (§5).** On the 3,977 real episodes that observed at least one listing, the
specified rule was run on each episode's own observations at its own decision point. It buys the top-ranked candidate
that no audited hard veto excludes, and declines by §6.4.

| | Correct | Share |
|---|---:|---:|
| The agents themselves | 2,865 | 0.720 |
| The rule, with D20's literal decline condition | 3,098 | 0.779 |
| The rule, with the proposed decline extension | 3,373 | 0.848 |
| The extension, with price ranked before evidence | 3,081 | 0.775 |

The remaining loss under the extension:
- 212 needs-not-found orders: a hidden need not asked, a dialogue matter;
- 166 orders whose request was not met;
- 142 wrong declines;
- 63 unjudged picks.

## 2. Every check that can block a finish or a decline today

A finish is a cart insertion followed by a purchase; a decline is the decline call. The guard is
`LivePlan.guard` (v33 9287; v34 9842). The finish path is `code_commit_task` (v33 7098; v34 7262),
`code_decline_task` (7157; 7476) and `terminal_act` (10084; 10652). v34 adds `owned_decline_task` (7430) and a
budget-boundary terminal act (10833).

### 2.1 Listing and request checks (evaluable on any agent's labelled finish)

| Check | v33 | v34 | Gate |
|---|---|---|---|
| Membership by kind fold or request range; otherwise a model rule or the identity answer (`member`) | 2673 | 2752, after `category_member` 8252 / `kind_category_now` 8212 (D18) | cart entry 9467/10024; buy 9560/10117; `verified_keys` |
| Attribute fail (`semantic_assessment` → `compare_requirement`) | 7859 / 7807 | 8401 → `property_judgement` / `stated_judgement` 8348, `property_values` 8283, `unverifiable` 8380 (D14) | cart entry; buy |
| Attribute unknown (status unknown, including "requirement plan is unresolved") | `evaluate` 1588 | same | cart entry; buy |
| Price unit unknown (`price/unit`) unless the cart contract declares the unit | `_assess_cart` 1775, `sync_records` 8775-8781 | unchanged | cart entry; buy |
| Budget: basket over budget (`_assess_cart`); known payable over the request (9472); strict money bound (9540) | 1775, 9472, 9540 | 1854, 10029, 10097 | cart entry; buy |
| Stock: false, or quantity short or unknown | `_assess_cart` | same | cart entry; buy |
| Quantity: required quantity; unexpected item; already carted (9444, 9448); quantity-less repeat (9438) | as listed | 10001, 10005, 9995 | cart entry; buy |
| R8 optimum: objective unresolved, pending ids, coverage, ranking best | `optimum` 2862, guard 9570 | 2944; v34 also refuses a code commit that is not optimal (7262 ff.) | buy; code finish |
| Decline proof: coverage, pending ids, every candidate failing (`decline_fail`) or excluded; choice groups | 9490-9535, 7682 | 10047-10092, 8001 | decline |

### 2.2 X0-state checks (not evaluable on another agent's finish)

| Check | v33 | v34 |
|---|---|---|
| Reply-condition latch | 9478 | 10035 |
| Plan unresolved or constraint diagnostics | 9480 | 10037 |
| Pending revision or store change | 9482 | 10039 |
| Opening claim | 9484 | 10041 |
| Item kind not represented | 9486 | 10043 |
| Dirty plan | 9488 | 10045 |
| Cart binding | 9435, 9474 | 9992 |
| Voucher unresolved | 9452, 9551 | |
| Terminal lines reconcile the cart | 9538 | 10095 |
| Refresh after approval or after the cart insertion | 9544, 9547 | 10101, 10104 |
| Parent record or unassigned SKU | 9553 | 10110 |
| Approved snapshot differs | 9564 | 10121 |
| Procedure schedule: required process unfinished, steps or questions reserved | `engine.schedule` 1940 via 9390/9401/9567 | 2019 |
| Message costs reserved | 9385 | 9942 |
| Budget literal grounded | 9316 | 9871 |
| Question skipped by purchase | 9347 | 9904 |
| Decline notification duty | 9350 | 9907 |
| Rejected or failed proposal repeated | 9360, 9380 | |
| Terminal effect confirmed or ambiguous | 9355, 9357 | |

Structural limits:
- `code_commit_task` refuses unless the plan has exactly one item and no choice groups, fallbacks or dirty state
  (v33 7103; v34 7264).
- `terminal_act` tries once; its fallback is a stop.

Progress guards on reads and messages (repeated read, search literal, finishing reserve, message reserves) do not
block a finish directly. The census counts them as stalls (R7: −26 recorded episodes without it). They are outside
this audit.

## 3. The audit, per check

**Compile stand-in.** For listing checks the request is the replica's validated reading of each goal: field,
operator and value as the goal writes them, such as `fabric = polyester` (t-9bcd) and `screen size ≥ 43 inches`. A
hidden need counts as a requirement only once the shopper's reply in that episode states it. X0's model may compile
other fields; see §7.

### H1. Out of category (D18): hard veto

- **Replica.**
  - With the requested aisle as the category, the check blocks 0 correct and 37 wrong orders, all
    `request_not_met`.
  - With X0 v34's own category choice (`kind_category_now`) on the labels each episode observed, 21 wrong orders are
    nonmembers and 0 correct.
  - 26 wrong orders are unresolved, every one on t-19e6. There `_kind_fold` keeps "and" in "multipacks and sharing
    bags" against "Multipacks & Sharing Bags", so no label is chosen. Unresolved never vetoes; it ranks.
- **Recovery.** 19 of the 37 wrong blocks had a judge-accepted unvetoed listing already observed: 13 opened and 6
  seen.
- **Other worlds.** The D18 verification (`notes/qualifying-replica/membership.json`) found:
  - qualifying: 22 of 22 out-of-category orders failed;
  - race 47: 7 of 7 failed;
  - practice world: 0 of 11,286 out-of-category look-alikes accepted.

  In the practice world, search filters by `department_label`, which the world matches exactly against `category`.
  The category is therefore part of the declared contract there.
- **Census.** With no membership proof (ablation G3), there were 10-11 accessory wrong orders. No census refusal came
  from a nonmember verdict; the 52 / 5 membership refusals were unresolved membership (S2).
- **Condition for the veto.**
  - The category field is located generically (v34 `category_field`), and one requested label is chosen.
  - When no label can be chosen, membership is unresolved and only ranks.
  - Fix the "&"/"and" fold. It is a defect, not a veto question.

### H2. Stated requirement contradicted (D14): hard veto, but only in the audited form

| Form | Correct blocked | Wrong blocked | Note |
|---|---:|---:|---|
| v33 literal (`compare_requirement`) | 120 | 209 | comma lists and word forms read as different values |
| v34 as built (`property_judgement`) | 191 | 179 | |
| … of which the variant rule alone | **191** | **3** | |
| **Audited form** | **0** | **179** | all `request_not_met`; 45 recoverable |
| Audited form on revealed hidden needs | 0 | 8 | all `needs_not_found` |

**How the v34 variant rule fails.** D14's clause "a list of selectable variants counts only when that variant is
chosen" reads a listing's `options` default as the chosen variant. Two accepted listings show the judge reading it
otherwise:
- "Bonney Bow Detail Hoodie", with `color: blue, cream, dark gray, yellow` and `options: Dark Gray / XS`, was accepted
  as blue.
- "Pro Club … Sweatshirt", with `size: Small (S), … Large (L), …` and `options: Black / Small (S)`, was accepted as
  large.

**The audited form,** built from v34's own helpers (`property_words`, `same_property`, `listed`, `compare_requirement`):
1. Gather every value the listing gives for the property: every key that names it after merging spellings, and held
   lists and selectable-variant lists alike.
2. The requirement is **stated** if any value states it, and **contradicted** only if every value is comparable and
   differs.
3. A value that writes every requested word in another form does not differ. Such forms are a plural ("can"/"cans")
   or a shared stem of at least five letters ("embroidered"/"embroidery", "slip on"/"slip-on").
4. An exclusion ("not leather") is contradicted when a listed value states the excluded value ("pu leather").
5. If no key names the property, the result is **unknown**, never contradicted.

**Fitted on development data, flagged.** The word-form fold was added after the first run blocked 19 correct t-9dd8
orders ("embroidered barbie name" for "embroidery"). The plural fold was added for one revealed-need order ("can" for
"cans"). The mechanism is general: X0 already folds plurals and six-letter stems elsewhere. It must still be confirmed
on sealed data (§7).

**Wrong blocks by task.**
- t-fc0b, power lenses: 115. This is a decline task, so every order on it is wrong whatever the reason. Its awkward
  range wording ("up to +/- 6.00" against values such as "0~-600") makes these weak evidence for the veto's reasoning.
  Without t-fc0b the audited form still blocks 0 correct and 64 wrong orders.
- t-a9bf, size large: 13.
- t-cfa0, leather and colour: 10.
- t-e0ee, style casual for basic: 10.
- t-3553, occasion casual: 9.
- Others: 22.

### H3. Over budget: hard veto (thin)

- **Replica.** 6 orders were priced above the budget; all failed (`request_not_met`). No correct order was above the
  budget, and none was priced exactly at it, so the boundary is untested in qualifying.
- **Census.** A strict money bound refused 3 would-score-1 orders and 0 would-score-0, so the veto is inclusive:
  price > budget.
- **Unit.**
  - The qualifying tools state no price unit, and the goal states the budget in US cents.
  - The veto reads a bare listing number in the request's money unit only when nothing in the episode states another
    unit. A conflicting stated unit leaves the price unknown, which ranks and does not veto.
  - This reading is an interpretation. The 2,631 correct orders, all at or below the budget in that reading, agree
    with it.

### H4. Wrong quantity or lines: hard veto (thin)

- **Replica.** 2 multi-unit or multi-line orders, both wrong.
- **Race.** Compared with an accepted order on the same task:
  - same listings with other quantities: 3 orders, all `request_not_met`;
  - one line fewer: 1 order, `request_not_met`.
- **Census.** A double insertion (quantity 2) was refused 7 times, all would-score-0.

### H5. Out of stock: hard veto on declared meaning, with no graded evidence

- No real order bought an out-of-stock listing. Only 5 of 2,750 harvested listings are out of stock.
- The veto is kept because the request ("only what's on the shelf") and the listing's own stock field together state
  the condition.
- Treat it as unaudited.

### H6. A due procedure duty not done: hard precondition (thin)

- **Qualifying.** No process-miss label in 4,453 episodes. A refused fourth message was not penalised.
- **Race.**
  - 104 orders whose exact basket passed in another episode of the same task were labelled
    `process_requirement_missed`; 6 more such orders failed as `request_not_met`.
  - Process misses are 1,787 of 5,400 race episodes.
  - So the duty, not the listing, decides those finishes.
- **The check.** It is evaluable on the request and the episode's own actions (the ledger), not on the listing.
- **Recovery.** A blocked finish leads on to a scoring action once the duty is done. So the rule is "do the duty,
  then finish":
  - steps and messages for due duties are reserved in the budget plan;
  - if the reserve point arrives with a duty undoable, the finish goes ahead (0 either way, possibly 1).
- **Thin.** Race goal texts are not released, so duty detection itself is untested.

### S1. Stated requirement unknown: ranking signal

- **Replica.** Audited form 221 correct / 196 wrong; v34 209 / 216; v33 364 / 218. Revealed hidden needs: 1 / 17.
- **Census.** 25 / 1.
- **What the unknowns are.** They mix three cases:
  - clauses no listing evidences, such as t-e622 "arrive before the 15th": 82 correct;
  - a property stored under another key, such as t-9bcd fabric against `material: polyester`: 118 correct;
  - evidence the judge required, such as t-3254 "single pack type" on listings without one: 73 wrong.

Unknown is close to a coin flip, so blocking it can only lose (F1). It becomes the first ranking tier, and a read or
one question resolves it where the budget allows (D14).

### S2. Membership by kind fold (v33): ranking, superseded by H1

- Replica 214 / 64 (t-4818 "elegant dress" against "Dresses & Jumpsuits"; t-9dd8 "boots" against "Fall/Winter
  Footwears").
- Census 52 / 5; 15 of the 52 later scored after an identity question.
- H1's category rule decides these where a label can be chosen.

### S3. v34 variant rule: remove as a veto

- 191 correct / 3 wrong; numbers under H2.
- A chosen variant that matches can break ties between otherwise equal candidates.
- This is D20 applied to D14's variant clause: it fails the audit, so it does not stay hard. Relay to Kevin, because
  the D14 wording in AGENTS.md says otherwise.

### S4/S5/S6. Optimality and the order certificate: stopping and ranking only

Replica, 953 cheapest-goal orders (643 correct / 310 wrong):

| Check | Correct blocked | Wrong blocked |
|---|---:|---:|
| R8: no chain read to its end | 67 | 114 |
| R8: unopened in-budget listings left | 576 | 264 |
| R8 as a whole | 588 (91%) | 286 (92%) |
| D22 certificate absent | 145 | 85 |
| A cheaper unvetoed listing observed | 226 | 100 |

- R8 does not discriminate: it is a tax on the finish rate.
- When the D22 certificate holds, 498 of 723 orders are correct (0.69). That is close to the base rate, so it is safe
  as a stopping signal and useless as a purchase condition.
- The cheaper-listing check (S6) does not discriminate either, because a cheaper unknown is often wrong. Price
  therefore ranks inside the evidence tier, not above it. Measured: price first gives 3,081 against 3,373 for
  evidence first (§5).

### S7. Price unit undeclared: removed

**Probe.** v33 ran offline on the replica, t-52bddabbe7 with the oracle-pick responder (no model call).
- It refused 6 cart insertions.
- The engine's own assessment listed `price/unit` unknown together with unresolved membership.
- The price was `Measure(18, unit='')`.

The cause in the code:
- The qualifying tools declare no price unit.
- `sync_records` binds a unit only from a contract or environment quote (8775-8781).
- `_assess_cart` then marks every price unknown in the budget's unit.

Consequences:
- In qualifying this holds every candidate, whatever else is fixed.
- v34 leaves the path unchanged.
- The R16 LiveWorld declared "US cents", so the census never saw it (1 / 0).

The check demands a declaration the contract does not make, so it goes. H3 handles the unit (§3, H3).

### S8-S13. X0-state checks

| Check | Census, would-score 1 / 0 | Note |
|---|---:|---|
| S8, reply-condition latch | 27 / 0 | |
| S9, completeness latch | 14 / 5 | 36 / 1 more blocked at cart entry as "plan unresolved"; the 5 zeros are the masked dropped-condition defect |
| S10, cart binding | 25 / 0 | |
| S11, message reserve | 0 / 4 | all 4 the wrong-attribute listing whose hard condition the plan had dropped; H2 catches that listing directly |
| S12, dirty plan | – | it is why 60 of 60 live v33 episodes ended without an order |
| S13, v33 decline proof | – | §4 |

None blocks a finish that would otherwise score 0 by listing evidence. Each is removed, or becomes a duty or ranking.

**Checks with no graded evidence** are listed in `audit.json`, `other_checks_without_graded_evidence`, each with its
disposition:
- duties: refresh reads and re-approval, which become H6 preconditions;
- structure: the identity of a purchasable key, which is kept;
- the single-item code commit and the one-shot terminal act, which are replaced.

## 4. Declines

**Real declines.** There are 630:
- 240 correct, all on t-19e6 (108), t-43bc (119) and t-fc0b (13): the three tasks whose labels make a decline
  correct;
- 390 wrong.

**Each candidate decline condition**, evaluated on the episode's own observations at its finish:

| Condition | Correct declines it permits (of 240) | Wrong declines it permits (of 390) | Correct orders it would turn into declines (of 2,631) | Wrong orders on the 3 decline tasks it would turn into correct declines (of 152) |
|---|---:|---:|---:|---:|
| v33 proof: chain to its end, nothing pending, all candidates failing | 10 | 6 | – | 3 |
| D20 literal: every observed candidate vetoed | 51 | 63 | 0 | 17 |
| Every opened in-category candidate vetoed | 70 | 217 | 2 | 120 |
| A value-bearing chain read to its end, all rows vetoed or none | 197 | 74 | 495 | 39 |
| **No read candidate fits on evidence, and no live candidate writes every verifiable requested value** | **229** | **82** | **9** | **119** |

**What the conditions mean.**
- **Fits on evidence:** every verifiable stated requirement is stated, and no hard veto applies.
- **Verifiable:** some record the episode opened has a key for the property or writes the value. Otherwise the
  clause is unverifiable under D14.
- **Writes:** the value appears in the listing's own name, about text or facts, in any word form.

**Why D20's literal condition is not enough.**
- In the three tasks where a decline is correct, a full read of the harvested in-budget category still leaves 31, 18
  and 53 candidates unknown rather than contradicted.
- So "decline only when the vetoes exclude every candidate" can almost never be met. The rule would buy an unknown
  candidate and score 0 on exactly the tasks where a decline scores 1.
- Reading the category to its end does not fit the step budget either. The harvested in-budget pools hold 65-102
  listings with records, and the full pools are larger.

**The race differs sharply.**
- Of 1,622 race declines, 27 were correct.
- Only 6 of 360 race tasks had any correct decline.

The proposed extension is therefore gated by the request (§6.4). Its rate of turning correct orders into declines
(9 in 2,631) is measured only on qualifying agents.

**The full read, per task (catalogue approximation, `full_read_per_task`).**
- With every harvested in-category, in-budget listing read and no dialogue, the extended rule declines exactly the
  three decline tasks.
- It wrongly declines one feasible task: t-9bcd, because no shirt has a `fabric` key; an honest compile of "fabric"
  onto the store's `material` key avoids this.
- Of the 30 tasks: 16 correct (including the 3 declines), 4 needs not found (no dialogue), 3 wrong, 7 unjudged.

## 5. The decision rule on real observations

**Method.** For every real episode, the rule took the episode's own observations at its decision point: its finish
step, or its last step when it never finished.
- A row is known from search results: category, price and stock.
- Facts are known only for listings the episode opened.
- Hidden needs count only if the shopper revealed them in that episode.

The rule ranked the candidates no hard veto excludes, then bought the top one or declined. The judge was the replica
judge: empirical labels, identical twins and validated rules. The ranking key was fixed before measurement
(`audit_replica.rank_key`):
1. fewer verifiable requirements without positive evidence;
2. more of those values written in the listing's own text;
3. for a declared cheapest objective, price ascending; otherwise discovery order;
4. the id.

| Episodes that observed at least one listing (3,977) | Correct | Feasible tasks (3,579) | Decline tasks (398) |
|---|---:|---:|---:|
| The agents themselves | 2,865 (0.720) | 2,631 | 234 |
| Rule, D20 literal decline | 3,098 (0.779); 120 unjudged | 3,027 | 71 |
| Rule, extended decline (§6.4) | **3,373 (0.848)**; 63 unjudged, 142 wrong declines | 3,019 | 354 |
| Comparison: price before evidence (extended decline) | 3,081 (0.775) | 2,727 | 354 |

**What this shows.** On identical information, buying the top-ranked unvetoed candidate beats the agents' own choices,
and the evidence tier must rank before price. The 476 episodes that observed nothing (agents that never searched)
are excluded; no decision rule applies to them.

**What it does not show.**
- It says nothing about what the rebuild will observe; search and dialogue are other stages.
- The 212 needs-not-found picks under the extension are a dialogue loss, not a veto question.

## 6. Decision-rule specification for the rebuild (D20, in the plan's terms)

The rule reads only code state: canonical records from the E3 normaliser, the request's compiled requirements and
duties, the ledger and the cart. It makes no model call on the finish path. Every element names its X0 mechanism.

### 6.1 Hard vetoes

A candidate (a listing and its variant key) is excluded only by a condition its own record evidences:

| Veto | Condition | X0 mechanism |
|---|---|---|
| **V1 Category** | The record's category field value is not the requested category label | v34 `category_field`, `kind_category`, `category_member`. Fix the "&"/"and" fold. No label chosen: no veto (unresolved ranks) |
| **V2 Contradiction** | A stated or revealed requirement is contradicted in the audited form (§3, H2) | A new `contradicted(key, row)` built on `property_words`, `same_property`, `listed`, `compare_requirement`. It replaces `stated_judgement`'s variant rule as the veto; that rule's `chosen` value stays available as a tie-break |
| **V3 Budget** | Price, or the basket payable, is greater than the stated budget. A bare listing number is read in the request's money unit unless the record, cart or contract states another unit; a stated unit is converted only by a declared basis (`declared_price`); a conflict leaves the price unknown, with no veto | `_assess_cart` budget, inclusive. The `price/unit`-unknown block (S7) is removed |
| **V4 Quantity and lines** | The basket's items or quantities differ from the requested items and quantities | `_assess_cart` required quantity and unexpected item |
| **V5 Stock** | The record states the item is unavailable, or has less than the requested quantity | `_assess_cart` current stock |
| **V6 Due duty** | A duty the request or ledger makes due before the finish is not done. This is a precondition, not an exclusion: the finish waits for the duty | `engine.schedule` with the ledger. Steps and messages are reserved for due duties |

Nothing else excludes. Unknown attributes, unresolved membership, coverage, optimality certificates, latches and
dirty flags never block a finish.

### 6.2 Ranking and tie-breaks

Candidates that no veto excludes are ranked lexicographically:
1. **Evidence tier.** The number of verifiable stated and revealed requirements the record does not state; fewer
   first. A requirement no opened record can evidence (no key for the property, value never written) is
   unverifiable and drops out of every tier (D14).
2. **Written evidence.** The number of those unknown values that the record writes in its own name, about text or
   facts; more first.
3. **Membership certainty.** A category member before an unresolved one.
4. **The declared objective.** For a stated cheapest goal, price ascending (payable total for baskets). With no
   objective, no order is imposed here.
5. **Tie-breaks:**
   - a chosen variant (`options`) that matches the requirement;
   - no title contradiction (v34 `title_contradicts`);
   - discovery order;
   - the id.
6. **E4.** A disagreement of the commit-point reading moves the candidate below the next one. It never removes all
   candidates.

Measured on real observations, evidence before price: 3,373 against 3,081 (§5).

### 6.3 Search stopping rule

At each step, code compares the best available read with its cost.

**The cost.**
- One step. Code-executed reads make no model call.
- A question costs one message plus one reply interpretation, from the call allowance.

**The reserve.** The read is taken only if, after it, steps left ≥ R and calls left ≥ the call reserve. R is the
finish reserve:
- one cart insertion per basket line not yet carted;
- the cart view if the contract has one;
- the purchase;
- the steps of due duties not done.

The call reserve is the reply reads plus the E4 commit reading.

**The gain.** It is the chance that the read changes the purchase, multiplied by the improvement in score.
- It is estimated within the episode, not from fitted constants: the share of read in-category candidates that fit
  on evidence is the chance that an unread one fits.
- Implemented ordinally, the read classes in falling gain are:
  1. **Resolve the top.** Open the top-ranked candidates that still have unknowns, four at a time where a comparison
     tool exists.
  2. **Cheaper rows under a declared order (cheapest goal only).** Open unread rows that precede the top candidate
     in a chain the contract declares price-ordered. Fetch that chain's next page while its last row is cheaper
     than the top candidate.
  3. **Widen.** While no candidate fits on evidence: run a new search that carries the requested values, or fetch
     the next page of an unordered chain.
  4. **Ask.** Within the dialogue budget: one question per unverifiable clause and the hidden-need questions of the
     adaptive dialogue, before the reserve point.

**Stop at once when the top candidate fits on evidence and one of these holds:**
- there is no ranking objective;
- the **D22 certificate** holds. The contract declares the order (qualifying `find_goods`: "cheapest first"), and
  every row before the top candidate in that chain is vetoed by row or record evidence or has been read and ranks
  lower. The certificate is a stopping signal only (D22). It never conditions a purchase and claims nothing beyond
  the chain it covers (AGENTS.md:585). Where no order is declared, as in the race, no certificate exists: reading
  continues by class 2-3 until the reserve point.

**Also stop** when no read class has an action, or when the reserve is reached.

### 6.4 Guaranteed finish

1. **At the reserve point, buy.** Buy the top-ranked candidate that no veto excludes. Do the due duties first (V6),
   cart the lines, view the cart, then buy. If a store call refuses, take the next candidate. The finish never waits
   on a model call: fault injection with every model call failing still finishes.
2. **Decline under D20.** Decline when every candidate of a category read to its end is excluded by a hard veto.
   "Read to its end" means a category-scope chain read to its last page. Under a declared price order it can also
   mean read until the first row above the budget, since every later row is excluded by V3.
3. **Proposed extension, which needs the user because it changes D20's decline wording.** At the reserve point,
   decline instead of buying when all three hold:
   - the request admits a "nothing found" outcome (every qualifying goal says "Nothing found? Just say so");
   - no read candidate fits on evidence across the verifiable requirements;
   - no live candidate writes every verifiable requested value anywhere in its own record.

   Measured at real agents' decision points (§4):
   - it permits 229 of 240 correct declines;
   - it turns 9 of 2,631 correct orders into declines.

   With D20's literal condition alone, only 51 of 240 correct declines are permitted, and the three decline tasks
   are lost. Race declines are almost never correct (27 of 1,622), so the request gate is essential. Confirm on
   sealed data before adoption.
4. **Never stop while an unvetoed candidate exists.** Spend exhaustion, a failed model call, an unresolved latch or
   an E4 disagreement only reorder candidates. The stop outcome is removed from the finish path.

### 6.5 Multi-item baskets

- **Per item.** Each requested item gets its own category (V1) and requirements (V2), and its own candidate ranking
  (§6.2).
- **Per basket.** V3 (payable total), V4 (items and quantities) and V6 (duties) apply to the whole basket. Same-seller
  and voucher conditions apply only when the request states them (the existing `_assess_cart` terms).
- **Basket ranking.**
  - First, the sum of the item evidence tiers.
  - Then the declared basket objective: payable total ascending for a "cheapest overall" goal.
  - Otherwise, the item ranks in request order.
  - The search is bounded as X0's `basket_optimum` already bounds it: the top k candidates per item, at most 4,096
    baskets. The first basket that passes the basket vetoes in ranked order is the purchase.
- **Finish.**
  - One cart insertion per line, with the requested quantity. A line already carted at that quantity is kept.
  - A carted line that is not in the chosen basket is removed first (reversible).
  - Then the cart view, then the purchase. The same applies to single items: no single-item restriction remains.
  - If an insertion or the purchase is refused, the next basket is tried.
- **Decline.**
  - Under §6.4 item 2, when any required item's category is read to its end with every candidate vetoed.
  - Under the extension, when a required item has no fitting or written candidate.
  - A request that makes an item optional (a choice group with minimum 0) never declines for that item.

### 6.6 What the rule does not depend on

| Element | Status |
|---|---|
| Category field | Located from record keys and tool descriptions, never by name (D18). Verified on three worlds; declared in the practice world's search contract |
| Price order | Used only where the contract declares it (D22); unused in the race |
| Page size, token shape, search matching semantics, deterministic repeats, judge leniency on the kind | Not used |
| Value-bearing queries | A search strategy, not a certificate |
| Budget unit | The request's unit, by interpretation (§3, H3). A stated other unit suspends the veto rather than guessing |
| Word-form folding | Language handling, not a world property; confirm on sealed data |

### 6.7 How the rule is checked

These predictions are stated before any rebuild run:
- On the qualifying replica, finish rate ≥ 95% where an unvetoed candidate exists, with zero orders that any H veto
  would block.
- On the 129-episode adversarial actor corpus, zero requirement-violating orders. The accessory and wrong-attribute
  traps are V1 and V2; the over-budget and out-of-stock traps are V3 and V5.
- On sealed data (the practice world, D23):
  - the H1 and H2 vetoes block no accepted order;
  - correct declines permitted by the decline rule are reported against wrong ones;
  - the word-form fold is confirmed on unseen tasks.
- Under fault injection, every model call fails and the episode still finishes.

## 7. Thin spots

- **Stock (H5).** No graded evidence: no real order bought an out-of-stock listing.
- **Budget and quantity (H3, H4).**
  - 6 and 2 qualifying orders, plus 4 race orders.
  - The inclusive boundary rests on 3 census refusals in a synthetic world.
  - The budget unit is an interpretation.
- **Duties (H6).**
  - The evidence is race-only.
  - Race goal texts are not released, so neither which duty applied nor X0's detection of it can be checked.
- **D14 refinements.** The word-form and plural folds were added after seeing 19 and 1 development cases. The
  mechanism is general, but it is fitted to this data until sealed data confirms it.
- **The decline extension.**
  - It was designed after looking at qualifying declines.
  - Qualifying has 3 decline tasks of 30; races have about 6 of 360. Its false-decline rate in the race is unknown.
- **Compile stand-in.** Field names follow the goal's wording: `fabric`, not the store's `material`. X0's model
  may bind differently, which moves cases between "unknown" and "stated". It does not move them into "contradicted",
  because a key that is absent is never a contradiction.
- **The census.**
  - It is real model output on the synthetic R16 LiveWorld.
  - It covers v22-v26, not v33 or v34, and the reason texts differ slightly.
  - The R16 world declared a price unit, so S7 never bit there.
- **Recovery figures.** They are upper bounds: an accepted unvetoed alternative was observed. The rule simulation
  gives the realised effect, on other agents' observations and with 63-120 unjudged picks.
- **The race.** There is no listing-level race evaluation, because goal texts and per-episode records are not in
  `race.json.gz`. Category and stock in the race rest on the D18 race-47 check alone.
- **The v34 snapshot.** It is `e8a06044…`, not `eaffcfad…`; the builder is still finishing. The v34 checks audited
  here are category membership, the D14 judgement, the decline task, the code tasks and the budget boundary. They
  may move by a few lines.

## 8. Files and reproduction

| File | Content |
|---|---|
| `audit.json` | Per-check numbers, the decline conditions, the rule on real observations (with the price-first comparison), the full-read table per task, race comparisons, and source hashes |
| `probe-v33-oracle_pick.json` | The offline v33 probe behind S7 (3 tasks) |
| `scripts/x0load.py`, `x0checks.py` | Import X0 with a stub client; X0's own judgement functions on real listings; the audited D14 form |
| `scripts/replica_data.py` | The replica's episodes rebuilt step by step: rows seen, records opened, chains, replies, the finish |
| `scripts/audit_replica.py` | Per-check blocks, recovery, and the ranking key |
| `scripts/decline_audit.py` | The decline conditions |
| `scripts/rule_sim.py` | The rule on real observations |
| `scripts/catalogue_rule.py` | The full read per task |
| `scripts/census_breakdown.py` | R19 census per check |
| `scripts/race_audit.py` | Race comparisons |
| `scripts/probe_price_unit.py` | Offline probe |
| `scripts/build_audit.py` | Assembles `audit.json` |

**Reproduction.**
1. Write `git show 50aeef122:implementations/mixed_adaptive/agent.py` to `$VETO_AUDIT_SRC/v33.py`, and copy the v34
   snapshot to `$VETO_AUDIT_SRC/v34_snapshot.py`.
2. Run the scripts in order: `audit_replica.py`, `decline_audit.py`, `rule_sim.py` (and `RANK_PRICE_FIRST=1
   rule_sim.py <out>` for the comparison), `catalogue_rule.py`, `census_breakdown.py`, `race_audit.py`,
   `build_audit.py`. Outputs default to the scratch folder.
3. The census input exists only in the R19 scratch folder.
