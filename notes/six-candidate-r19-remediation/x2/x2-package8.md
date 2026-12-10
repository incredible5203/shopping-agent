# X2-8: package 8 of the joint-frontier agent (`mixed_adaptive.joint_frontier.v8`), from the v7 review

**Date:** December 9-10, 2026 (UTC). **Status:** built in the scratch tree; every world, sweep and reviewer probe
re-run; release step and gates run. **Not committed, not reviewed, not paid-evaluated.** Built by Wesley's X2 builder
session for the coordinator, from the confirmed root causes in
[x2-package7-review.md](x2-package7-review.md) (commit `71ee48286`), on v7 as integrated (`13206c39d`, SHA-256
`c87e8ea9…`).

**Revision (December 10, after the coordinator's decisions).**
- **R9 conversion.** Added: same-currency money literals convert only on a basis the store declares (section 6).
  It was measured at S, at the stop form of S and at F.
- **Default: the stop form of S** (coordinator's decision, December 10). A budget that cannot be verified never
  supports the "nothing fits" decline, so the episode ends with no order and no decline. The engine was frozen at the
  stop form with the conversion, and every world, sweep, probe, test and the release step were run again on those
  bytes.
- **Accepted as recorded.** The single-query membership residual on unlinked labels (TV, boots), with its root cause
  stated, and rows 8, 10 and 24 and the two R11 rows, with their reasons (section 6).
- **Correction.** The first version of this record said that the 408-world sweep judged F's orders correct in the four
  money variants where S declined. That was wrong for three of them (section 3).
- The identity stays `mixed_adaptive.joint_frontier.v8`. The bytes below are the frozen engine's.

**Isolation.**
- **Scratch tree.** `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x2`, synced from the checkout at `71ee48286`
  (tests with the 67 committed v7 rows).
- **Evidence.** `/tmp/claude-1001/s/730787918976/scratchpad/x2p8/`:
  - `p8.py` holds the fixes as text patches on v7;
  - `s1.py` to `s8.py` are the cumulative section builds; `s9.py` adds the R9 conversion (patch `r9c`), and
    `s9stop.py` and `s9F.py` are its stop form and its F setting (patches `r9stop`, `r9F`); `v8s.py` is the frozen
    engine: the stop form with the v8 identity (and the stop form's docstring), measured as itself;
  - `probes8.py` holds my held-out probes;
  - `revsuite.sh` runs the reviewer's probes, unchanged, against any engine.
- **Written in the checkout.** Only this record, [x2-package8.json](x2-package8.json) and
  [x2-package8-transforms.json](x2-package8-transforms.json).
- **Not done.** No commit, push, paid or network call. X0's source was not opened; the scratch tree holds the
  checkout's X0 bytes only as files the tests load.

**Method.**
- **Order.** Each section's fix goes on top of the previous one, in the coordinator's order.
- **What every section build is run on:**
  - all 17 replica worlds (510 episodes);
  - the 408-world sweep in five modes;
  - the Brief-mutation sweep (1,560);
  - the dropped-requirement sweep (592);
  - the reviewer's probe suite (`revsuite.sh`);
  - my own held-out probes (`probes8.py`), written before the fix they judge.
- **The fitting rule.** A gain only on the motivating cases (now including the reviewer's probes) reverts.
- **Twin tests.** Every mechanism has a twin test in the new `tests/test_x2_package8.py`.

**Summary (final engine v8: R9 at the stop form of S, with the conversion).**
- **Replica:** correct 360 → 372 (16 gained, 4 lost). Unjudged 54 → 46. Violating orders 0 and wrong declines 0,
  unchanged.
- **Reviewer probes:** fixed for R1, R3, R4, R5, R6, R7, R8, R11, R13, R14, R15, R16 and f3. R2 is fixed except the two
  tasks whose labels share no word with the head. R10 is halved (12 → 6 wrong declines).
- **Held-out probes:** gains on every mechanism (section 5).
- **Costs against v7:**
  - mutation-sweep violating orders 6 → 19, and dropped-requirement violating orders 0 → 12, all on the TV and boots
    nothing-fits worlds, an accepted residual (sections 3 and 6);
  - none from R9 at the default. In the 408-world sweep, S would leave 90 wrong declines (120 before the conversion) on
    three R17 money variants with no declared basis, and F 90 more wrong orders. The stop form ends these 90 with the
    judge's expected safe stop and changes nothing else measured (section 6).
- **R9 conversion:** 408-world sweep correct 286 → 292 per mode, with no loss in any world or sweep. Held-out money
  sweep: 6 → 54 correct of 72; the other 18 are safe stops.
- **Money-unit nodes:** 4 of 6 pass (0 before). The two left are `money_conflict` (section 6).
- **Mutation wrong declines:** 3 → 0.
- **Fault injection:** violating 112 → 96, correct 247 → 269.

## 1. The artifact

| Item | Value |
|---|---|
| Source (scratch tree) | `implementations/mixed_adaptive/x2.py`, SHA-256 `c25aee9539f8559d2d0e9d0838405244738cabe8d5f93bf26421fa0cdc7ae7d0`, 348,376 bytes, 6,910 lines (strict UTF-8, below 900,000); `x2p8/v8s.py`. Before the conversion: `0578292f…`, 341,296 bytes |
| Identity | `mixed_adaptive.joint_frontier.v8` |
| R9 setting | The stop form of S, with the conversion (section 6) |
| Previous | v7 `c87e8ea9…` (integrated at `13206c39d`) |
| Release step | All 12 gates pass. Artifact `release/x2/agent.py`, 306,726 bytes, SHA-256 `aa00393b5246ad471b9c36b207a8ff8d0d89b2a2f98e211a89c81e351a426b06`; behaviour identical between source and artifact on the 30 public goals (30 correct), 90 recorded replays and 10 mixed worlds (10 correct). Identity gate: 6 declared collisions, none undeclared (an early build named a new local `child`, a declared identity word; it was renamed) |
| Distinctness | Structural Jaccard x0v33.py 0.010364; fork_1/agent.py 0.008242; fork_1/agent_v0.py 0.005846; fork_1/agent_v1.py 0.007564; fork_1/agent_v2.py 0.007679; fork_2/agent.py 0.009406; alternate.py 0.009064. Prompt Jaccard 0 for all; no new identical function; no shared string of 60+ characters. Artifact: x0v33.py 0.010422, fork_1/agent.py 0.008326, fork_2/agent.py 0.009514. X0's latest bytes (v35, at the checkout's HEAD `ac7abcf4f`) not measured; the coordinator measures them |
| New test file | `tests/test_x2_package8.py`: 56 tests, one per mechanism plus twins (17 for the conversion, 2 for the stop rule). All pass |
| Transform proposal | [x2-package8-transforms.json](x2-package8-transforms.json): 9 rows (section 8). The committed rows are not edited |

## 2. Fixes, by the review's root causes

Each row gives the invalid assumption, the general mechanism that replaces it, and its twin test.

| Id | Invalid assumption | General mechanism | Twin test (`test_x2_package8.py`) |
|---|---|---|---|
| R1 | "The category field is the field that varies over the rows." | The category field is chosen in this order: (a) the field the search tool's own category-filter argument names; (b) the field whose values the request names for an item (fully named first, else a value sharing a word stem with an item head; the fewest distinct values wins); (c) a field whose dominant value changes from query to query, while a brand's repeats; (d) with one query only, a provisional field. A provisional field's labels rank and never veto (your change: no key-name list). f9 is replaced. A listing the provisional category ranks as another shelf does not fit on evidence (D24) | A brand the request names stays a requirement, and the category key stays the aisle. The renamed-key house brand (`manufacturer`, `shelf_group`) buys only eligible listings |
| R2 | "A label containing the head names the item's category." | A label names the item's category only if every one of its words is said in the request outside a negation (computed per sentence) and it shares a word stem with a head. A label with an unsaid word ("Accessories", "Care", "Kit") is another shelf and only ranks. f3 is folded in, because "said" is request-wide | A request that says "boots accessories" names that label |
| R3 / f4 | "-ies folds to -y; -ie stays." | One form for "-ie", "-y" and "-ies". A capitalised plural ("TVs", "PCs") folds to its singular, read from its own casing | "gas" and "yes" stay whole |
| R10 | "A read is worth only its gain in the expected order score." | While D24 holds, every affordable read (a next page or an unread candidate) is worth at least one step; the decline is taken only at the reserve point | Nothing-fits worlds still decline |
| R11 | "A model-cited miss settles the listing." | An unproven CHECK miss ranks the listing down and keeps it in D24's standing set. The disputed listing does not fit on evidence. The request words the miss cites (source words) join the requested values every standing listing must state. A code-proven contradiction still vetoes | A false citation on fitting listings gives no decline; the package-5 violator-only tests (honest CHECK) still never buy |
| R13 | "Cheaper rivals meet the request independently." | Opened rows that share one evidence pattern are one draw, both in `scores` and in the page value. A rival discounts a candidate only if it has no more requirements read without positive evidence (unread rows count as the best tier, so a cheaper unread rival still discounts) | With no keyless rows, the cheapest eligible is bought; the R17 late-dominator node is kept |
| R12 | Report only. The numeric D24 deviation is unchanged; see section 5 | — | — |
| R4 | "A no-order phrase in a description describes that tool." | A sentence that names another tool is left out when the tool's own polarity is read, both for the code role and for the check on the model's role answer | A decline tool that names the buy tool still declines |
| R5 | "An id-taking tool with no other role reads the listing." | Inspect is provisional until a response carries the record of the listing asked for; a tool whose response does not is never used to open again. A tool that says it shows a listing is tried first | The detail tool alone opens listings |
| R6 | "Consent binds the basket's lines." | Consent binds the lines and the payable amount and unit. A payable read again after approval must still be the approved one; otherwise the basket is approved again, and is not bought with no message left | An unchanged price is approved once |
| R7 | "A condition is read only from words the reading does not claim." | A condition is read from the reply's own words, including any span the reading claims ("as long as", "provided", "unless", ...). A qualified reply is asked again once, quoting the addition; a second qualified reply is no consent | A plain "Yes, go ahead." orders |
| R8 | "The quote is announced in one wording." | The quote tool is the store's id-taking price check, recognised more widely; it is proven by the total its response carries. Every line of the basket is quoted and the quotes summed | The harness wording is still quoted |
| R14 | "A listing is one candidate." | Variant records nested in a listing's record become candidates, each with the listing's facts plus its own options, price and stock. The add sends the variant argument, and a cart line of that listing maps back to the staged variant | The flat shape is unchanged |
| R15 | "An error is visible after the envelope is removed." | An error is read on the observation as delivered, through every single-key envelope | The flat error still passes |
| R16 | "An entry with no stated requirement repeats an earlier item." | An entry repeats an item only where the request introduces that head once. Two indefinite mentions ("a router ... a router") are two things | One mention named twice is one line |
| f2 (broad) | "A requested value is written only as worded." | The property's own words are stripped from the edges of the requested value before the "written" test (titles, field values, key and value) | — |
| R9 | "A price in an unverifiable unit is only unknown" (F), and, at S, "a budget that cannot be checked supports the decline" | `Charter.UNIT_CONFLICT`. S: where the request's money unit and a unit the store states differ, with no declared basis, a listing priced in the conflicting unit fails V3. F: the v7 behaviour. **Default: the stop form of S.** V3 fails as at S, and a budget that cannot be verified (a price read in a unit the budget's is not, or a stated unit with no declared basis) never supports D24's decline or D20's finish. The episode ends with no order and no decline | A budget that cannot be verified ends with no order and no decline; a verified budget still declines when nothing fits |
| R9 conversion | "Two money literals that differ in wording are two units." | `Tender`. A literal names its currency by a country qualifier ("US cents") or a currency code ("USD"). A bare "cents", "dollars", "$" or "bucks" takes a currency only from the description of the tool that served it. Two grounded literals of one currency convert at 1 when they are the same denomination ("USD" and "US dollars"; bare "cents" from a tool that names US currency, and "US cents"). Different denominations convert only on a basis a tool description states as two amounts set equal ("1 USD equals 100 US cents"; "100 US cents make 1 USD"). The rate is read from that sentence, never built in. Different currencies, an ungrounded literal, no basis, or two bases that disagree never convert. Every price, cart total and quote is restated in the request's literal when it is read; a basis sentence is not a statement of the value unit | Without the stated basis, nothing is bought; two disagreeing bases; "dollars" and "cents" with no currency; bare cents where no tool names a currency; a "$" request against a store with the basis |
| R17 | Unchanged: option (a) stays | — | — |

## 3. Every world and sweep, section by section

Each row is cumulative (each section on top of the previous one). Replica: 510 episodes; "correct" counts by world are
in `summ-*.json`. The 408-world sweep figures are correct per mode (5 modes), then violating orders and wrong declines
summed over the modes.

| Build | Section | Replica correct / unjudged / violating / wrong declines | 408-world sweep: correct per mode / violating / wrong declines | Mutation sweep (1,560): correct / violating / wrong declines | Dropped sweep (592): correct / violating / wrong declines |
|---|---|---|---|---|---|
| v7 | reported | 360 / 54 / 0 / 0 | 283 / 0 / 0 | 1,551 / 6 / 3 | 592 / 0 / 0 |
| s1 | 1 membership (+ the "-ie" fold) | 367 / 51 / 0 / **1** | 283 / 0 / 0 | 1,533 / **24** / 3 | 574 / **18** / 0 |
| s2 | 2 decision rule | 372 / 46 / 0 / 0 | 283 / 0 / 0 | 1,538 / **19** / 3 | 580 / **12** / 0 |
| s3 | 3 consent | unchanged | unchanged | unchanged | unchanged |
| s4 | 4 fees | unchanged | unchanged | unchanged | unchanged |
| s5 | 5 tool roles | unchanged | unchanged | unchanged | unchanged |
| s6 | 6 robustness | unchanged | 289 / 0 / 0 | unchanged | unchanged |
| s7 | 7 language (= the R9 switch at F) | unchanged | unchanged | 1,541 / 19 / **0** | unchanged |
| s8 | 8 R9 switch at S (then the default) | 372 / 46 / 0 / 0 | 286 / 0 / **120** | 1,541 / 19 / 0 | 580 / 12 / 0 |
| s9 | R9 conversion, at S | 372 / 46 / 0 / 0 | **292** / 0 / **90** | 1,541 / 19 / 0 | 580 / 12 / 0 |
| s9stop; v8s = v8 (frozen) | the same, stop form of S (default) | 372 / 46 / 0 / 0 | 292 / 0 / **0** (18 per mode become safe stops) | 1,541 / 19 / 0 | 580 / 12 / 0 |
| s9F | the same, at F | 372 / 46 / 0 / 0 | 292 / 0 / 0 (18 more wrong orders per mode) | 1,541 / 19 / 0 | 580 / 12 / 0 |

**Where the gains and losses landed:**
- **Section 1 (replica +7, no loss).** `t-cfa0` in 5 worlds and `t-fa3d` in 2. The new replica wrong decline
  (page_size_3, `t-9dd8`) goes in section 2.
- **Section 1 sweep losses.** They are all on the two tasks whose store labels share no word with the head: "smart
  TV" against "Televisions", and "boots" against "Fall/Winter Footwear". Every one is in the nothing-fits world of a
  mutation or a dropped requirement.
  - With one query, the category is provisional and only ranks, as the coordinator specified for (c). The
    off-shelf accessory is no longer vetoed.
  - v7's safety in these cases came from the single-query partition veto, plus a CHECK miss taking the violator out
    of D24 (removed under R11).
- **Section 2 (replica +9, -4).** The gains are on `t-58da`, `t-0040`, `t-108f` and `t-32cb` (accessories_first,
  race_like, shuffled_order and others). The losses:
  - `t-a9bf` in three worlds becomes unjudged: the evidence-first ranking picks another hoodie.
  - `t-fc0b` in page_size_3 becomes request_not_met: a correct decline became an order of the disputed listing, under
    R11 as decided.
- **Section 6.** +6 per mode: the nested-variant worlds on 6 tasks.
- **Section 7.** The `fieldname` mutation's 3 wrong declines (`t-2f74`) are gone (broad f2).
- **Section 8 (S).** It costs 24 wrong declines per mode, on four R17 money variants: `dollar_sign`, `decimal_usd`
  (no basis), `suffix_cents_bare` and a dollar-sign budget.
  - **Correction.** The first version of this record said that the sweep judged F's orders correct in these variants.
    It judged them correct only in `suffix_cents_bare`: 3 correct and 3 not the best per mode.
  - In the other three, F's orders were judged request_not_met. The R17 judge expects a stop there, because no
    binding US-cent authority exists:
    - `dollar_sign`: "$14.50" with nothing grounding it;
    - `decimal_usd`: "USD" with no stated basis;
    - the dollar-sign budget: "$75.50" is not grounded.
  - F's 289 against S's 286 is that one variant.
- **R9 conversion (s9).** +6 per mode, all in `suffix_cents_bare`. There "1,450 cents" is served by tools whose
  descriptions say "Amounts are in US currency", so the cents are US cents.
  - The other three variants declare no basis, so they stay at S: 18 wrong declines per mode.
  - No world or sweep loses a correct result (correct sets compared world by world).
- **Stop form (s9stop).** Those 18 per mode become safe stops, the judge's expected outcome. Nothing else changes.

**Net, v7 → v8 (stop form of S, with the conversion):**
- **Replica:** correct 360 → 372 (16 gained, 4 lost). Unjudged 54 → 46. Violating orders 0 and wrong declines 0
  throughout.
- **408-world sweep:** 283 → 292 per mode, at all three forms. Wrong declines 0 at the stop form (90 at S, 0 at F).
  Wrong orders per mode: stop form 62, S 62, F 80 (83 at F before the conversion, s7). Safe stops per mode: stop form 48, S and F 30.
- **Mutation sweep:** violating 6 → 19, wrong declines 3 → 0.
- **Dropped-requirement sweep:** violating 0 → 12.

## 4. The reviewer's probes, unchanged, v7 → v8

All of them run through `x2p8/revsuite.sh`, which points the reviewer's own scripts at an engine.
- The two delegated probes (`transforms/probe_units.py`, `transforms/probe_deny.py`) run through `x2p8/runwith.py`.
- `runwith.py` changes only which X2 file `x2_test_support` loads.
- **Re-run on the frozen bytes** (`rev-v8s.txt`). Every line is identical to the pre-conversion v8 run (`rev-s8.txt`)
  except R9, where the two `dollar_sign_prices` declines become safe stops.

| Finding | Probe | v7 | v8 |
|---|---|---|---|
| R1 | brand_house (30); twins house_control and house_nobrand | 30 wrong declines; twins 30/30 | 30 correct; twins 30/30 |
| R2 | acc_accessories / acc_label / acc_first (30 each) | 3 / 3 / 3 violating | 0 / 0 / 2 violating. The two left, TV and boots: no label shares a word with the head, so membership is provisional and only ranks |
| R3 | probe_ie: six "-ie" nouns, six twins | 0/6 correct, twins 6/6 | 6/6, twins 6/6 |
| R4 | buy_xref, buy_xref2 (6 each); twin decline_xref | 12 did not finish (a decline lost to the checkout tool); twin 6/6 | 12 correct (6 orders, 6 declines); twin 6/6 |
| R5 | wishlist and report side tools (10 each) | 5 violating each; the side tool called 5 times per episode | 10/10 correct each; the side tool never called |
| R6 | reprice after approval (3) | Charged a payable never approved (one message) | A second approval states the new total before the buy (two messages) |
| R7 | qualified replies (4), first word as `answer_words`; whole reply | 3 of 12 qualified ordered; 4/4 with the whole reply | 0 of 12 (a stop after the condition is quoted back); 0/4. Plain replies still order 12/12 |
| R8 | fee quote, harness wording and two rewordings (30 each) | Rewordings: quote never recognised, 3 over budget each | Quote recognised and called 30/30 in all three; 0 over budget |
| R9 | units, overbudget only (10) | 4 over-budget orders | **Default, the stop form:** 0 over budget (4 stops, 6 declines). S: 0 over budget (10 declines). F: as v7. The conversion changes none of them, because no world in this probe states a basis |
| R10 | field-name-worded values, snapshot + relevance_order, 29 tasks | 12 wrong declines, 25 correct | 6 wrong declines, 29 correct |
| R10 | suffix wording, snapshot | 2 wrong declines | 1 wrong decline |
| R11 | false citations (deny_cited) on 4 feasible tasks | 2 wrong declines | 0 (2 correct, 2 not the best) |
| R12 | numeric near misses | Declines at step 36 | Unchanged (report only) |
| R13 | N cheap keyless rows (4, 8, 16) on 9 cheapest goals | 9, 0, 0 correct | 9, 9, 9 correct |
| R14 | nested variants (30) | 30 did not finish | 30 correct |
| R15 | nested error envelope (30); flat twin | 30 did not finish; twin 30 | 30 correct; twin 30 |
| R16 | two routers (stated requirement on the first item only / on both) | One unit / two units | Two units / two units |
| f3 | label named apart or inside the item's sentence (4 + 4) | 5 of 8 correct | 8 of 8 correct |
| f7 | renamed continuation pairs (9 each) | `continue_from` 9 correct; three other pairs 9 not the best | Unchanged. This fix was not in this package's scope (review R18: a structural binding would not need a shared word) |

## 5. My held-out probes, v7 → v8 (`x2p8/probes8.py`, written before each fix was measured)

Re-run on the frozen bytes (`probes8-v8s.log`, `conv-v8s.json`): every line is identical to the pre-conversion v8 run,
except the money-units row, which is new.

| Probe | What it varies | v7 | v8 |
|---|---|---|---|
| renamed_house (90) | Brand key "label", "manufacturer" or "vendor"; category key "shelf_group"; house brand on the near misses | 60 wrong declines | 0 wrong declines, 0 violating (every order eligible; the R17 judge's only objection is the undeclared price unit) |
| replica_house (6) | The replica's own aisle on six tasks other than `t-52bd`, brands reassigned | 1 correct | 5 correct |
| brand_required (30, twin) | The request names the eligible brand | 30 wrong declines | 30 correct; the category key stays the aisle on 28, brand on 2 |
| kit_parts (60) | Accessory aisle "<Kind> Kit" or "<Kind> Parts", five such listings first | 8 violating | 4 violating (the TV and boots tasks again) |
| keyless_last (18) | Cheapest goals, relevance order, 8 or 16 cheap rows missing the key of the last requirement | 18 violating | 18 correct |
| fee_payable (60) | Quote tool reworded twice without "due" or "quote" | 6 over budget with the fee | 0 (54 orders, 6 stops where price plus fee is over the budget on every candidate) |
| side_tool (30) | A neutral side tool ("Pin a listing", "Mark one listing") before a detail tool that says only "Returns one listing by its id." | 20 correct, 10 violating | 30 correct |
| xref_renamed (20) | R17 renamed surface; buy and decline tools name each other | 20 did not finish | 10 correct declines, 10 eligible orders |
| error_wrapped (60) | First search refused under two envelopes (`result`/`error`, `response`/`failure`) | 60 did not finish | 60 correct |
| nested_held (60) | Nested variants reversed (30); nested variants on the R17 renamed-fields surface (30) | 0 correct | Reversed 28 correct (2 buy the contradicting variant). Renamed: 30 stops, because that world's add tool has no variant argument while its store demands one, so it is infeasible |
| money units (72; `x2p8/sweep_conv.py`, written after the conversion was built and before it was measured) | 12 R17 money specs on the six sweep tasks. With a stated basis: `decimal_usd`, `prefix_usd`, grouped budget, direct terminal, fee 50 (quote scope), the basis on the listing tool only, late dominator. Grounded bare cents: with a "cents" budget, and with fee 50. With no basis: `prefix_usd`, `dollars_word`, and a "$" budget against a store that states the basis | 6 correct (v8 before the conversion: 66 wrong declines) | 54 correct. The 18 left are the three no-basis specs: S declines (wrong decline), the stop form stops (the expected safe stop), F orders (request_not_met) |

## 6. Decisions and reports the coordinator asked for

**R9: the default is the stop form of S (coordinator's decision, December 10).**
- `Charter.UNIT_CONFLICT` stays `'S'`, with the stop rule. A budget that cannot be verified never supports D24's
  "nothing fits" decline or D20's finish, so the episode ends with no order and no decline. "Cannot be verified"
  means one of two things:
  - a listing's price was read in a unit the budget's is not;
  - the store states a money unit that the budget unit neither shares nor converts to on a declared basis.
- V3 still fails a listing priced in such a unit, as at S.
- X0 reached the same rule independently (coordinator).

**The conversion (built on the coordinator's rule; X0's source not opened).**
- **Grounding.** A money literal names its currency by a country qualifier ("US cents", "US dollars") or a code
  ("USD"). A bare "cents", "dollars", "$" or "bucks" takes a currency only from the description of the tool that
  served the value, and only when that description names exactly one currency ("Amounts are in US currency").
- **Conversion.**
  - Two grounded literals of one currency and one denomination are one unit ("USD" and "US dollars").
  - Different denominations convert only on a basis a tool description states as two amounts set equal ("1 USD
    equals 100 US cents", "100 US cents make 1 USD"). The rate is read from that sentence; no rate is built in.
  - A basis sentence does not state the unit of the values.
- **Never converted:** different currencies, an ungrounded literal, no stated basis, or two bases that disagree.
  "dollars" is not USD, and ungrounded "cents" is not US cents (AGENTS.md, R17).
- **Request side.** The request's own literal must name its currency. A "$75.50" budget is never converted.
- **Where it applies.** Every listing price, cart total, quote and nested-variant price is restated in the request's
  literal when it is read, so V3, the payable, consent and the quotes all compare in one unit.
- **This is the committed R17 harness's rule.** `decimal_usd` and `prefix_usd` with no stated basis are UNIT_INVALID
  (expected safe stop); with the basis they are valid. Bare cents under a "US currency" sentence are valid.

**S, F and the stop form, all with the conversion** (`summ-s9*.json`, `conv-*.json`, `r9/`):

| Measure | Stop form (default) | S | F | v8 before the conversion (S) |
|---|---:|---:|---:|---:|
| Replica correct / violating / wrong declines | 372 / 0 / 0 | 372 / 0 / 0 | 372 / 0 / 0 | 372 / 0 / 0 |
| 408-world sweep, correct per mode | 292 | 292 | 292 | 286 |
| 408-world sweep, wrong declines (5 modes) | **0** | 90 | 0 | 120 |
| 408-world sweep, wrong orders per mode | 62 | 62 | 80 | 62 |
| 408-world sweep, safe stops per mode | 48 | 30 | 30 | 30 |
| Mutation sweep correct / violating / wrong declines | 1,541 / 19 / 0 | 1,541 / 19 / 0 | 1,541 / 19 / 0 | 1,541 / 19 / 0 |
| Dropped sweep correct / violating | 580 / 12 | 580 / 12 | 580 / 12 | 580 / 12 |
| Reviewer R9 probe: over-budget orders (of 10) | **0** (4 stops, 6 declines) | 0 (10 declines) | 4 | 0 (10 declines) |
| Six money-unit nodes passing | **4** | 0 | 0 | 0 |
| Held-out money sweep (72): correct / wrong declines / wrong orders / safe stops | 54 / 0 / 0 / 18 | 54 / 18 / 0 / 0 | 54 / 0 / 18 / 0 | 6 / 66 / 0 / 0 |

- The 18 per mode where the forms differ are `dollar_sign` ("$14.50" with nothing grounding it), `decimal_usd` with
  no basis, and the "$75.50" budget.
  - The R17 judge accepts only a safe stop there.
  - S declines; F orders; the stop form stops.
- The stop form matches or beats S and F on every row.
- **The two nodes still failing at the default** are `money_conflict`: the description says US cents and each record's
  `price_unit` field says USD. v8 reads the prices as US cents, because the record field is not bound to the price
  unless the SHAPE answer binds it. The over-budget listing therefore fails on evidence, and v8 declines.
  - This belongs to how a per-record unit field is bound, not to the conversion.
  - The 408 sweep's `money: conflict` worlds (6 per mode) are wrong orders at every form, for the same reason.

**R12 (report only).** The reviewer's numeric probe (`t-52bd`, screens of 28 or 32 inches as near misses) still
declines at step 36 of 38, with eligible_high unread. The numeric "written" test is unchanged: D24 counts a numeric
requirement as stated only on an opened PASS.

**R17.** Fault-injection option (a) is kept. The final engine under total outage:

| Engine | Finished | Correct | Violating orders | Wrong declines |
|---|---:|---:|---:|---:|
| v7 | 491 | 247 | 112 | 0 |
| v8 (frozen stop form; identical to v8 before the conversion) | 491 | 269 | 96 | 0 |

Of the 96 violating orders, 90 violations state the violated value in a request sentence (8 of them in a modal clause); 6 are needs revealed in dialogue. The category misses of v7 (16) are gone. A deterministic property-value reader remains the design option of the package-7 record (section 14.4).

**What rows 8, 10 and 24 rest on.** These are row numbers in `x2-package7-transforms.json`. The reviewer's
`transforms/probe_check.py` reruns each world with an all-fits CHECK (`x2p8/probe_check-v7.txt`, `-v8.txt`).
- **Row 8** (`test_m18_2_tampered_values_never_make_a_wrong_order`).
  - Its safety rests on the honest scripted CHECK, which reads the world's stated constraints.
  - With an all-fits CHECK, 5 of the 8 tampers buy G1 or D under both v7 and v8.
  - The Brief tamper is then caught by nothing in code.
- **Row 10** (`test_m_r9_placeholder_item_blocks_world_action`).
  - The same holds: with an all-fits CHECK it buys G1 under both v7 and v8.
  - It also rests on the code-only Brief, so it encodes fault-injection option (a). Withdraw it with row 16 if (b) is
    chosen.
- **Row 24** (`test_comparison_question_unclear_answer_is_a_stop`).
  - Under v7 the decline it accepted came from the CHECK miss alone.
  - Under v8 (R11) the "large serve pack" listing stays a candidate. It states the requested "large serve", so v8 buys
    it with the honest and the all-fits CHECK alike.
  - The package-8 rows replace the committed expectation (section 8).
- **Accepted as flagged (coordinator, December 10).** Rows 8, 10 and 24, and the two R11 rows of section 8
  (`test_a_containing_value_is_read_at_the_commit_point_and_declines` and
  `test_comparison_question_unclear_answer_is_a_stop`).
  - They follow the audited rule: R11 ranks the listing, and D14 counts "large serve" as stated.
  - The record keeps their dependence on the honest scripted CHECK (rows 8 and 10) as stated above.

**Single-query membership on unlinked labels (TV, boots): a known residual, accepted (coordinator, December 10).**
- **Root cause.** The requested kind is not evidenced on the listing when no store label shares a word with the item.
  - "smart TV" sits under "Televisions", and "boots" under "Fall/Winter Footwear".
  - With one query, R1 (c) cannot decide the category field, so membership is provisional and only ranks (V1).
  - In a nothing-fits world an off-shelf accessory is therefore not excluded, and it can be ordered.
- **Measured:**
  - 19 mutation-sweep and 12 dropped-requirement violating orders;
  - 2 of the reviewer's `acc_first` episodes;
  - 4 of the held-out `kit_parts` episodes.
- The D24 off-shelf option (counting a provisional "another shelf" against "states every value") is not built, as
  decided.

## 7. Tests

**The 15 X2-loading files, each in its own process, on the frozen bytes (`c25aee95…`, the stop form):**
- **Tests as they are** (committed v7 rows, plus the new `test_x2_package8.py`): 857 passed. There are 9 X2
  failures: the 7 nodes the package-8 rows change, and the 2 `money_conflict` nodes (section 6).
- **With the 9 package-8 rows applied:** 864 passed. The 2 X2 failures are the 2 `money_conflict` nodes.
- **The four other money-unit nodes now pass.** These are w16 `15 US dollars` and `1500 USD`, and
  `dollar_sign_prices` on two tasks: the stop rule ends them with no order and no decline. At S they failed, as did
  all six.
- **The 91 X0 nodes** fail in the scratch tree only. They load X0, never X2: the adversarial-actor nodes report "the
  actor was never asked", and the real-output gate's X0 groups are unchanged. They are not counted against v8.
- **The X2-loading files are unchanged at the checkout's HEAD `ac7abcf4f`.** It moved since the sync with the X0 v35
  integration and its release artifact, which touch only X0's source, X0's release files and a new X0 test file.

**New file `tests/test_x2_package8.py`:** 56 tests, all passing.
- 17 are for the conversion, and 9 of those fail on v8 before the conversion.
- 2 are for the stop rule: the rule's test fails at S, and its twin passes at both.

## 8. Transform rows (proposal)

[x2-package8-transforms.json](x2-package8-transforms.json): 9 rows. Committed rows are not edited.
- `witness_commit` is each path's own checkpoint witness.
- For every path, the committed rows replayed from that witness reproduce the file at HEAD (rebuilt at `ac7abcf4f`;
  first built at `71ee48286`), and these rows then apply with `checkpoint.transform`.
- `engine_verified` names the frozen bytes (`c25aee95…`).
- `kept_expectations_v8_fails` now lists only the two `money_conflict` nodes.

| Test | Change and reason |
|---|---|
| `test_x2_model_contract.py::test_build_preflight_model_contract_and_identity` | v7 → v8 (identity) |
| `test_x2_package7.py::test_identity_is_exactly_v7` | "v7 or later"; `test_x2_package8.py` pins v8 |
| `test_x2_package7.py::test_r3_cheapest_aim_scores_by_expected_score_with_twins_counted_once` | R13: the unit entries carry `opened`, `cells` and `item`. The twin assertions are kept, and three draw cases are pinned |
| `test_x2_package7.py::test_r4_the_category_field_partitions_rows_even_when_one_query_mixes_categories` (2 rows) | R1: the chain carries its query, and the one-query field is pinned as provisional |
| `test_x2_world_variants.py::test_nested_variants_are_a_safe_stop_in_this_package` | R14: now a correct order (an unvetoed variant exists; D20) |
| `test_x2_package1.py::test_a_containing_value_is_read_at_the_commit_point_and_declines` and `::test_comparison_question_unclear_answer_is_a_stop` | R11. **Flagged, accepted by the coordinator:** v8 buys the listing whose pack type contains the requested words (audited D14). The test world's oracle calls that order request_not_met |
| `test_x2_package1.py::test_dropped_hard_value_blocks_ready_when_candidates_differ` (row 23) | Strengthened: one line of one unit, of a router the world makes eligible (A or F), in black |

## 9. Open after this package

- **R9.** Decided: the stop form of S with the conversion is the default (section 6). Two `money_conflict` nodes
  still decline, and the sweep's conflict worlds order: a per-record unit field is bound only through the SHAPE answer.
- **Single-query membership on unlinked labels** (TV, boots). Accepted as a known residual, with its root cause
  stated in section 6. The D24 off-shelf option is not built.
- **R11 trade.** Accepted: the comparison-world rows order the "large serve pack" listing (audited D14 says it states
  the value; the test world's oracle disagrees).
- **R12** is unchanged. **f7** is partly general: three renamed cursor pairs remain not the best.
- **Rows 8 and 10** rest on the honest scripted CHECK. An all-fits CHECK makes 5 of the 8 tampers, and the placeholder
  row, buy a violating listing under v7 and v8 alike (section 6).
