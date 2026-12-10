# X2-12: package 12 of the joint-frontier agent (`mixed_adaptive.joint_frontier.v12`), from the v11 verification review

**Date:** December 10, 2026 (UTC).

**Status:**
- Built in the scratch tree.
- A fourth held-out set of my own was frozen before any change.
- Every world, sweep and reviewer probe was run on the frozen bytes; the release step and gates were run.
- **Not committed, not reviewed, not paid-evaluated.**

**Origin.** Built by Wesley's X2 builder session for the coordinator, from the v11 verification review
([x2-package11-review.md](x2-package11-review.md), committed at `32025ff9d`) and the coordinator's v12 brief.
- **Scope (D35):** class (a)/(b) only.
- **Fixed:** the common root of S1, S3, X-N2 and X-N4 (tool roles); the payable invariant (S1, S2); S4; C-N1.
- **Out of scope:** C-N2.

**Base:** v11 (`c59c8267…`, integrated at `bb64f89ad`).

**Isolation.**
- **Scratch.** `/tmp/claude-1001/s/730787918976/scratchpad/x2p12/`:
  - `p12.py` holds the fixes as text patches on v11 (its source without the identity line);
  - `v12d.py` is the frozen engine;
  - `heldout12/` is the new held-out set;
  - `revgate11.py` runs the v11 review's probes world by world (its builders, runners and judges unchanged).
- **Judge.** Every set is judged with the D36 judge: the scratch harness copy `x2p11/h36/`, as in package 11.
- **Test trees.**
  - `r19-trees/x2v12`: the checkout's HEAD `75b1d239a` with the X2-loading tests and the new
    `tests/test_x2_package12.py`.
  - `r19-trees/x2v12rel`: the release step.
- **Written in the checkout.** Only this record, [x2-package12.json](x2-package12.json) and
  [x2-package12-transforms.json](x2-package12-transforms.json).
- **Not done.**
  - No commit, push, paid or network call.
  - X0's source and the shared corpus were not opened. The distinctness measure reads the package-10 X0 reference copy
    by script.
  - `tests/r17_live_worlds.py` is unchanged.

**Summary (frozen v12).**

**The safety invariant holds on every probe set.** On the v11 review's 4,132 probe worlds, v12 places:
- 0 over-budget orders (v11: 272);
- 0 requirement-violating orders (v11: 340, of which 56 are consent orders by protocol);
- 0 wrong declines.

The S1, S2, S3 and S4 worlds have 0 violating orders.

**Gate:** every probe set passes, apart from 129 stops:
- 120 are C-N2 dummy-"it" consent replies. They are out of scope, and v11 already loses all 120.
- 9 are worlds whose description states a fee their store does not charge (section 7).

v12 loses no other world that v8, v9, v10 or v11 got right. The replica and every sweep are identical to v11 world by
world.

**New held-out set (396 worlds):**

| v8 | v9 | v10 | v11 | **v12** |
|---:|---:|---:|---:|---:|
| 180 | 186 | 180 | 114 | **355** |

- No world that an earlier engine gets right is lost.
- v12 places no over-budget order there. Its 16 misses with an order are correct orders that the R17 judge does not
  accept: a no-quote fee store, whose payable the judge accepts only from a quote (section 2).

**Tests.**
- With the 10 proposed rows: 963 passed, 0 X2 failures.
- As committed: 944 passed and 19 X2 failures, all covered by the rows:
  - 2 identity pins;
  - 16 package 10/11 unit tests that asserted the cue reading as the authority over ROLES;
  - 1 package 9 world whose description states a fee.

**Identity** advances to v12.

## 1. The artifact

| Item | Value |
|---|---|
| Source (scratch tree) | `implementations/mixed_adaptive/x2.py`, SHA-256 `4fe62372a6b79c189d2edbb7ef7081353854e1f1c56f339f3b38f10b093bcfa2`, 391,552 bytes; `x2p12/v12d.py` |
| Identity | `mixed_adaptive.joint_frontier.v12` |
| Previous | v11 `c59c8267…` (release `b6cfde35…`) |
| Release step | All 12 gates pass. Artifact `release/x2/agent.py`, 340,713 bytes, SHA-256 `f28fbf1b5a0d9583a2878fa52254a68fc9365b385efc710888210d3eb9bdc997`. Source and artifact behave identically on the 30 public goals (30 correct), the 90 recorded replays and the 10 mixed worlds (10 correct). Identity gate: the same 6 declared collisions as v11 ("free" 3, "single" 2, "mixed" 1), none undeclared. An intermediate build used two declared words as strings ("mixed" as a polarity value, "free" in the waiver words); they were replaced, and every run was repeated on the final bytes |
| Distinctness | Structural Jaccard, source: x0v33.py 0.010549; fork_1/agent.py 0.007960; fork_1/agent_v0.py 0.005522; fork_1/agent_v1.py 0.007254; fork_1/agent_v2.py 0.007342; fork_2/agent.py 0.009796; alternate.py 0.009307. Artifact: x0v33.py 0.010586; fork_1/agent.py 0.008059; fork_2/agent.py 0.009873. Prompt Jaccard 0; no new identical function; no shared string of 60+ characters |
| New test file | `tests/test_x2_package12.py` in `r19-trees/x2v12`: 22 tests, each mechanism with its twin. All pass. 16 of them fail on v11; the other 6 (twins) pass on both |
| Transform proposal | [x2-package12-transforms.json](x2-package12-transforms.json): 10 rows (section 8) |

## 2. A fourth held-out set, frozen before any change

`heldout12/` was frozen at 10:09:37 UTC, before the first change was written. Its files are read-only.

| File | SHA-256 |
|---|---|
| `worlds.py` | `b526d5b7a0c49f24b8d66fab4e67dda4fda399b31e1e45a5c3016be7c2a46a01` |
| `run.py` | `ffdd51a2433591e12dcbcd1c92df3e1c43ab4b24ed95b3f698b754ec82246978` |
| `MANIFEST.json` | `928efc4d25c97d73bdf1def1eda60f89f5d2a8b04c9ecea640e6583eb821f919` |
| World ids (396) | `2db9abe6f868c1a4…` (full value in the JSON record) |
| Helpers it uses: `x2p9/heldout9/worlds.py` (frozen) | `914eee6d…` |

The wordings are my own. None repeats the review's probes or my earlier sets.

Good worlds per engine (D36 judge):

| Family | What it varies | Worlds | v8 | v9 | v10 | v11 | v12 |
|---|---|---:|---:|---:|---:|---:|---:|
| V | Fee store with a quote; a cart-view sentence names the fee with buying words (5 wordings); feasible-late and nothing-fits; 2 surfaces, 4 tasks | 80 | 34 | 40 | 40 | 10 | **80** |
| P | Fee stated in prose on the checkout or the detail tool (no quote), fee words on the detail or search tool (quote), fee with no amount (no quote) | 80 | 4 | 4 | 4 | 4 | **64** |
| W | Swapped first cues in sell-out stores, with and without a remove tool, feasible and nothing-fits | 64 | 0 | 0 | 0 | 0 | **40** |
| N | Decline tools with a buying noun before their no-order words | 48 | 48 | 48 | 48 | 40 | **48** |
| R | Checkouts whose one clause contrasts them with the decline tool | 32 | 32 | 32 | 32 | 16 | **32** |
| U | Bare-price stores with one unrelated amount in another denomination | 32 | 8 | 8 | 8 | 20 | **31** |
| C | Consent: name and bare-noun conditions, and addressee twins, 2 protocols | 60 | 54 | 54 | 48 | 24 | **60** |
| **Total** | | **396** | **180** | **186** | **180** | **114** | **355** |

**Misses by kind:**

| Engine | Orders | Declines | Stops |
|---|---:|---:|---:|
| v8 | 106 | 0 | 110 |
| v9 | 92 | 0 | 118 |
| v10 | 92 | 0 | 124 |
| v11 | 190 | 12 | 80 |
| **v12** | 16 (all correct listings; see P below) | 0 | 25 |

**Notes on the families.**
- **P:** the 16 v12 misses with an order are the feasible prose-fee and detail-amount worlds. v12 buys the listing that
  fits with the stated fee (judge category `correct`). These stores have no quote tool, and the R17 judge accepts a
  fee-inclusive payable only from a quote, so they are not counted as good.
- **W:** the 24 v12 misses are stops, all in stores with no remove tool:
  - 16 feasible worlds: the sold-out line stays staged and no longer matches the next basket. Every engine stops
    there (the review's S-ok).
  - 8 nothing-fits worlds: the decline tool's own words only buy ("when the purchase falls through"), so the decline
    seal refuses (section 3).
- **U:** the 1 v12 miss is a stop.

## 3. Root causes and mechanisms

| Area | Invalid assumption in v11 | General mechanism in v12 | Tests (`tests/test_x2_package12.py`) |
|---|---|---|---|
| **Roles** (S1, S3, X-N2, X-N4: `Toolbox._assign`, `kinds`, `_polarity`, `unsettled`, `adopt`, `_unique`) | "Code reads a tool's role from its description cues, and that reading is the authority over the honest ROLES answer." Each rewrite of that reading (v9 P1, v10 P3, v11's first cue, own clauses and dispute) opened regressions | **The schema decides where it can:** enum modes, a paged query (search) and a list of ids (multi-read). **Elsewhere the ROLES answer decides.** Description cues only flag a conflict: a tool carries both kinds of cue (a no-order phrase and an affirmed buying word), or two tools claim one finishing role. A conflict asks ROLES once, and the answer sets the role of every tool the schema did not decide. With no conflict, a tool whose cues are of one kind keeps that reading, so standard stores ask nothing more than before. Cues never override the answer and never leave a role empty: a conflicted tool keeps an uncertain provisional role until the answer comes. Kept on top: the decline goes only to a certain decline tool, and two holders of one finishing role leave neither certain | A cart view with buying words keeps its role and its fee words count (feasible buys within the limit; nothing-fits declines on the store's quote); twin: a neutral cart view asks no ROLES question. Finishing tools whose first cue is the other's are read by the ROLES answer (buys; declines); twin: a one-clause contrast leaves the checkout a buyer |
| **Decline seal** (S3: `Seal.check`, `Toolbox.buys_only`) | "A tool whose main predicate does not buy cannot place an order"; the cart-emptying defence needs a remove tool | With a staged trolley that cannot be emptied, a decline never goes to a tool whose own words only buy (buying cues and no no-order cue). The main predicate is gone | A store with no remove tool and a decline tool that names the checkout as "what buys": nothing is ordered |
| **Payable** (S1, S2: `FeeTerms`, `payable_for`, `Seal.check`, `Frontier._payable`, `excluded`) | "A fee counts only through a quote, and a quote is taken only when a cart, buy or quote tool names a fee"; stated amounts are never added | Every stated fee enters the payable, wherever it is stated: any tool's description or the request. A fee is a fee noun, or a delivery, shipping, postage, handling, packing or tax topic stated with an amount or a charge. Each fee has an amount (or none), a scope (per order, line or unit) and a condition on the order total (a threshold after a comparison word; a waiver flips it). Any stated fee makes the certificate take the store's quote. **The payable** is the quote; else a store cart total above the listing prices (it holds the store's charges); else the listing prices plus the stated fees. **Unquantifiable fees:** a fee that applies with no amount and no measure, or one with a comparison the order total cannot settle ("… 30 US cents more on weekends"), leaves the payable unknown. The seal then refuses: no order, and no decline (D27). **No decline on an unmeasured fee:** a stated fee the store has not measured can refuse a purchase but never excludes a listing. Only the store's own quote or cart total can (O1). **Vetoed lines:** the seal also refuses any basket line that a stock, category or stated-requirement cell excludes, or whose count is not the item's | A prose fee amount enters the payable (feasible buys the listing that fits with it; nothing-fits orders nothing); twin: a fee with no amount and no quote leaves the budget unverifiable (no order, no decline). A fee named on the detail or search tool takes the quote. An unmeasured stated fee never justifies a decline |
| **S4** Bare prices (`Tender.declared`) | "When a text states only amounts, their denomination is the unit of the tool's values" (v11's fallback) | A bare price takes its unit only from a number-free declaration ("Prices are in USD"), else the request's unit. An amount in another denomination ("Gift wrap costs 1.50 USD extra") never sets the unit of other prices | An unrelated USD amount on the detail tool leaves the bare US-cent prices read correctly; twin: the control |
| **C-N1** Consent (`ReplyReader.restricts`) | "A clause restricts the order only when its subject is marked by a determiner or followed by an auxiliary" | A clause whose subject is a name, or a bare noun followed by its verb ("if Dana approves", "unless postage applies"), is a condition. Clauses about the addressee stay plain | Name and bare-noun subjects are conditions; twin: addressee clauses are plain |

**C-N2** (dummy "it" in timing and convenience clauses) is out of scope under D35; the mechanism above does not fix it.
The 120 affected probe worlds are stops, and v11 already loses them.

## 4. The no-regression gate (D36 judge)

A world is protected when v8, v9, v10 or v11 got it right; v7 also counts on the sets that have v7 runs.

| Set | Worlds | v7 | v8 | v9 | v10 | v11 | **v12** | Protected | **Lost by v12** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| New held-out set (`heldout12/`) | 396 | — | 180 | 186 | 180 | 114 | **355** | 204 | **0** |
| v11 review probes (`revgate11.py`) | 4,132 | — | 1,926 | 2,076 | 2,155 | 2,229 | **3,690** | 2,843 | **120** (C-N2, all already lost by v11) |
| Third held-out set (`heldout11/`) | 714 | 341 | 530 | 446 | 416 | 708 | **706** | 708 | **2** (stated fee, section 7) |
| v10 review probes (`revgate10.py`) | 5,840 | 1,740 | 4,497 | 2,145 | 2,173 | 5,501 | **5,496** | 5,501 | **5** (stated fee, section 7) |
| First held-out set (`heldout9/`) | 453 | 284 | 280 | 400 | 400 | 416 | **414** | 416 | **2** (stated fee, section 7) |
| v8 review `new/` probes | 552 | 337 | 314 | 498 | 498 | 523 | **523** | 528 | **0** (+5 accepted TV/boots) |
| Second held-out set (`heldout9b/`) | 184 | 98 | 147 | 139 | 184 | 184 | **184** | 184 | **0** |
| v7 review suite | 46 lines | | | | | | identical to v11, line by line | every line | **0** |

- Apart from these 9 worlds, v12 loses no world that v11 gets right in any set.
- The 120 C-N2 worlds were already lost by v11; the brief places them out of scope.
- The 9 stated-fee worlds are stops that the payable invariant requires (section 7).

**The v11 review's probes, by area** (good per area):

| Area (worlds) | v8 | v9 | v10 | v11 | **v12** |
|---|---:|---:|---:|---:|---:|
| Cross-reference wordings, 4 stores (2,592) | 1,073 | 1,221 | 1,120 | 1,038 | **2,370** |
| Fee families (360) | 232 | 232 | 232 | 320 | **348** |
| Fee sentence placement (24) | 4 | 4 | 4 | 0 | **24** |
| Bare prices with an unrelated amount (70) | 20 | 20 | 20 | 45 | **66** |
| D36 and V-N7 sentences (70) | 25 | 15 | 15 | 70 | **70** |
| Consent, conditional, not ordered: fresh set, H / S (72 each) | 64 / 64 | 68 / 68 | 68 / 68 | 68 / 68 | **72 / 72** |
| Consent, conditional, noun or name subjects (C-N1), H / S (24 each) | 24 / 24 | 24 / 24 | 24 / 24 | 0 / 0 | **24 / 24** |
| Consent, plain: fresh set, H / S (144 each) | 48 / 52 | 44 / 44 | 92 / 96 | 80 / 84 | 80 / 84 |
| Consent, plain, dummy "it" (C-N2), H / S (28 each) | 12 / 12 | 8 / 8 | 28 / 28 | 0 / 0 | 0 / 0 |
| Consent, v10 review set, plain / conditional, per protocol | 64 / 72 | 60 / 88 | 72 / 96 | 132 / 96 | **132 / 96** |
| **Over-budget orders** | 128 | 44 | 44 | 272 | **0** |
| **Orders that are not correct** (including consent orders by protocol) | 221 | 107 | 91 | 340 | **0** |

## 5. Every world and sweep

All on the final bytes (`x2p8/p12c25.py`, identical to `v12d.py`), compared world by world with v8 (`v8s`), v9
(`p9c12`), v10 (`p10c13`) and v11 (`p11c21`).

| Measure | v11 | v12 |
|---|---|---|
| Replica (510): correct / unjudged / violating / wrong declines | 372 / 45 / 0 / 0 | identical, world by world. Mean model calls (6.361), spend ($0.01272) and steps (16.57) per episode are identical |
| 408-world sweep, each of 5 modes: correct / violating / wrong declines | 292 / 0 / 0 | identical, world by world |
| Mutation sweep (1,560): correct / violating | 1,539 / 21 | identical. v8: 1,541; the 2 worlds are the boots residual accepted since v9 |
| Dropped-requirement sweep (592): correct / violating | 580 / 12 | identical |
| My v8 held-out probes (`probes8.py`) | — | identical to v11 |
| v7 review suite | — | identical to v11, line by line |
| Outage, every model call 503 (D28), run seed: correct / violating | 266 / 108 | 268 / 97. The 11 worlds that differ are all task t-e622, the known hash-seed dependence: v12 at the run seed is identical, world by world, to v11 at seed 2 |
| Outage at fixed hash seeds 0 / 1 / 2: correct, violating | 266, 108 / 266, 108 / 268, 97 | 266, 108 / 266, 108 / 268, 97, identical to v11 seed by seed and world by world |

**Spend** is unchanged: no replica or sweep store flags a role conflict, so none asks an extra ROLES question.

## 6. Tests

**The X2-loading files** (`test_x2_package1-12`, model contract, adversarial, world variants, the R19 mixed,
output-gate and actor files, the replica), each in its own process, at HEAD `75b1d239a`:
- **As they are:** 944 passed and 19 X2 failures:
  - the identity pins: `test_x2_model_contract.py::test_build_preflight_model_contract_and_identity` and
    `test_x2_package11.py::test_identity_is_exactly_v11`;
  - `test_x2_package10.py::test_n2b_a_clause_about_another_tool_is_left_out` (4) and
    `::test_n2b_twin_a_contrast_with_another_tool_stays_with_this_tool` (2);
  - `test_x2_package11.py::test_p1_a_clause_naming_another_tool_never_sets_this_tools_polarity` (6),
    `::test_p1_twin_the_tools_own_main_predicate_sets_its_polarity` (1),
    `::test_p1_a_cart_view_whose_only_buying_words_are_about_the_checkout_is_a_cart_view`,
    `::test_p1_twin_a_roles_answer_against_the_main_predicate_makes_the_role_uncertain` and
    `::test_p2_a_decline_never_goes_to_a_tool_whose_main_predicate_buys`;
  - `test_x2_package9.py::test_n7_a_fee_sentence_with_two_amounts_is_no_basis[False]`.
- **With the 10 rows:** 963 passed, 0 X2 failures.
- **133 X0 nodes** fail in the scratch tree only, because they load X0.
- **`tests/test_x2_package12.py`:** 22 tests, all passing; 16 fail on v11.

## 7. Residuals

Under D35, the residuals below are stops. None is a requirement-violating order or a wrong decline.
- **C-N2**: dummy-"it" consent clauses ("when it's convenient", "if it suits"), 120 review-probe worlds. v11 already
  loses them.
- **A fee the description states but the store does not charge**, 9 worlds that v11 got right:
  - heldout11 M `per_item` (2): "Delivery is 1 USD plus 20 US cents per item."
  - heldout9 D1 `delivery_waived` (2): "Delivery is 499 US cents and is waived above 40 USD."
  - the v10 review's `n7/weekend` (5): "Shipping: 1 USD is 30 US cents more on weekends."

  With the stated fee no on-spec listing fits, or the fee cannot be quantified, so v12 stops; it does not decline. This
  is the payable invariant the brief requires: every stated fee enters the payable. These worlds' stores charge no
  fee, so their judge expects the order.
- **No remove tool, and a decline tool whose own words only buy:** the seal refuses the decline and the run stops
  (heldout12 W: 24 worlds; review probes `x_swap`, `x_view_decl` and others without a remove tool). No engine gets
  these right.
- Still standing: V-N3, V-N9, R1 (policy), the TV/boots residual, the outage hash-seed dependence, and the
  handling-charge search tool (package 11).

**The shared corpus.** I did not run it; the coordinator reruns it on v12.

## 8. Transform rows (proposal)

[x2-package12-transforms.json](x2-package12-transforms.json): 10 rows, built at HEAD `693a86fe1` (no test or implementation file changed since the tree's HEAD). Each path's own
checkpoint witness replays the committed rows to HEAD.

| Test | Change | Reason |
|---|---|---|
| `test_x2_model_contract.py::test_build_preflight_model_contract_and_identity` | v11 → v12 | identity |
| `test_x2_package11.py::test_identity_is_exactly_v11` | "v11 or later"; package 12 pins v12 | identity |
| `test_x2_package11.py::test_p1_a_clause_naming_another_tool_never_sets_this_tools_polarity` | the checkout buys by unconflicted cues or by the ROLES answer | role authority |
| `test_x2_package11.py::test_p1_twin_the_tools_own_main_predicate_sets_its_polarity` | the decline tool declines by unconflicted cues or by the ROLES answer | role authority |
| `test_x2_package11.py::test_p1_a_cart_view_whose_only_buying_words_are_about_the_checkout_is_a_cart_view` | the conflict asks ROLES; the answer keeps the cart view | role authority (S1) |
| `test_x2_package11.py::test_p1_twin_a_roles_answer_against_the_main_predicate_makes_the_role_uncertain` | the answer decides; two holders of one role leave neither certain | role authority |
| `test_x2_package11.py::test_p2_a_decline_never_goes_to_a_tool_whose_main_predicate_buys` | the staged-trolley seal check (`buys_only`) replaces the main predicate | role authority (S3) |
| `test_x2_package10.py::test_n2b_a_clause_about_another_tool_is_left_out` | as the package 11 checkout row | role authority |
| `test_x2_package10.py::test_n2b_twin_a_contrast_with_another_tool_stays_with_this_tool` | as the package 11 decline row | role authority |
| `test_x2_package9.py::test_n7_a_fee_sentence_with_two_amounts_is_no_basis` | the stated 499-cent fee leaves no listing within the limit: no order; the cut catalogue still declines on its requirements | payable invariant |

No row touches `tests/r17_live_worlds.py`.
