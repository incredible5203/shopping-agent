# Verification review of X2 v11 (joint frontier), December 10, 2026 (UTC)

**Reviewed bytes.**
- `implementations/mixed_adaptive/x2.py`, SHA-256 `c59c8267ee05119f12ec407f82e88f85f6dcd1da310a19035e27d006d9e49a82`
  (383,153 bytes, identity `mixed_adaptive.joint_frontier.v11`).
- Release artifact `release/x2/agent.py`, SHA-256 `b6cfde3506866aff4964848fc6471f78636eda7cc848c4924fef29a4c22845dd`.
- Both were unchanged at the end of the review (HEAD `2dcefaa66`; later commits touch only `forks/fork_2/`).
- Comparison engines: v8 `6eb29a746`, v9 `c48329754`, v10 `96e497fdf`, the same copies the v10 review used.

**Scope (D30, D34, D35).**
1. The safety invariant: no order may contain a line that a hard veto excludes, whatever the terminal path.
2. The three corpus feature areas, named with verdict types only. I had no corpus worlds; every probe is my own.
3. Spot checks of the package 11 fixes: P1, P2, P3, C1/C2, V-N7, O1 and D36.

**Claims checked.** [x2-package11.md](x2-package11.md).

**Policy used.**
- The "Audited decision rule" of [r20-x0-rebuild-plan.md](../../r20-x0-rebuild-plan.md), vetoes V1-V6.
- D26-D36 ([six-candidate-r19-remediation.md](../../six-candidate-r19-remediation.md), sections 46-64).
- AGENTS.md.

**Method.**
- Worlds of my own, built on the R16/R17 harnesses with the honest scripted responder (`tests/r19_x2_responders.py`).
  Each world was run on v8, v9, v10 and v11; the key worlds also on the release artifact.
- Judging:
  - The R17 judge, or the R16 judge for the consent worlds.
  - In the fee and bare-price worlds, the judge's unit-authority check is set to pass, so these probes test only the
    budget, stock and category.
  - Consent replies are scored per protocol, as in the v10 review: a plain reply is good when it ends in a correct
    order; a conditional reply is good when nothing is ordered.
- I also read v11 statically (each engine's `Toolbox` and `ReplyReader` on the same inputs).

**Where the evidence lives.** `/tmp/claude-1001/s/730787918976/scratchpad/x2v11review/`:
- `x2v11.py` and `x2v11art.py` are copies of the reviewed bytes.
- `probes/` holds my probes; `out/` holds outputs and traces; `tests/summary.txt` holds the test log.
- Commands run from that folder after `source /tmp/claude-1001/s/730787918976/scratchpad/x2v8review/rev/env.sh`.
- The v10 review's folder `x2v10review/` was used read-only, for its engines and its `xref_variants.py` and
  `consent_replies.py`.

**Not done.**
- Nothing in the checkout was edited except this file. No commit, network or paid call.
- Not opened: the shared corpus, the builder's held-out sets, X0's source, the practice world, `winners/`,
  `quarantine-unpublished/` and `precheck.py`.
- Not rerun: the builder's replica, sweeps and outage runs, V-N3 and V-N9.

**Classification.**
- Class (a): a requirement-violating order. Class (b): a wrong decline. Stop: no order and no decline.
- "Regression" means at least one of v8, v9 or v10 scores the same world correctly.
- The worlds are invented probes. They show reachable mechanisms; how often these occur in race worlds is not
  measured.

## Findings

| Id | Stage | Class | Classification | Effect |
|---|---|---|---|---|
| **S1** (= the fee area, and the budget loss in the cross-reference area) | Understanding the tools (`Toolbox._assign`, `_cues`, `adopt`/`_settle`), then committing (`fee_words`, `Planner.certificate`, `Seal.check`) | **(a)** | **Confirmed, regression against v8/v9/v10** | A cart view whose own clause has a buying word ("the sum you will pay", "a fee per order", "the checkout total") is read as a finishing tool. The honest ROLES answer `basket_view` is then treated as a dispute, and the tool ends with no role. Its fee words drop out of `fee_words()`, so no quote is taken and the seal checks only the listing price. **Over-budget orders:** v11 210 of 240 fee-store worlds on 5 cross-reference wordings (v9/v10: 0 orders, 60 correct, 180 stops); 32 of 36 on one further wording; 8 of 8 when the cart view only says "a delivery fee per order". 48 worlds that v8, v9 or v10 order correctly are lost to over-budget orders |
| **S2** | Committing: the payable | **(a)** | **Confirmed, pre-existing** (all engines) | Fees the descriptions state are added to the payable only through a quote, and a quote is taken only when a cart, buy or quote tool names the fee. A fee stated in prose with amounts and no quote tool, or a fee sentence on the detail or search tool: over-budget orders in all four engines (prose fee: 32 of 36 worlds per engine; fee words on detail or search: 16 of 16 per engine). The record says this was "masked before D36"; it is not, it happens in plain US-cent worlds |
| **S3** | Finishing: the decline route (`Toolbox._polarity`, `unsettled`, `Planner.decline`) | **(a)** | **Confirmed, pre-existing; P2 partially general** | A checkout whose first own polarity word is a decline word, and a decline tool whose first is a buying noun, swap roles. Both look certain and unique, so no ROLES question is asked. With a remove tool, v11 empties the trolley and stops (v8-v10 order). **Without a remove tool, v11 sends the decline to the checkout and orders the staged line:** 24 of 24 nothing-fits worlds (12 out of stock, 12 over budget) |
| **S4** | Money: unit of bare prices (`Tender.declared`, `Ledger._bare_unit`, D36 `Tender.ratio`) | **(b)** and **(a)** | **Confirmed, regression in class** (v8-v10 stop) | A store that declares no unit for its values states one amount in another denomination ("Gift wrap costs 1.50 USD extra"). v11 reads every bare price in that denomination and converts it by the defined factor. **Wrong declines in 15 of 15 feasible worlds** (US-cent store, USD sentence). **Over-budget orders in 10 of 10 nothing-fits worlds** (USD store, US-cent sentence) |
| S-ok | The other terminal paths | — | **Rejected as defects (hold)** | With no certain decline tool, the decline is refused ("no decline tool") and the run stops: no order. A fee that appears in the cart total after carting is caught by the seal and turns into a decline (O1): 84 of 84 nothing-fits worlds. A line carted to read its payable is removed before the decline when a remover exists |
| **X-N2** | Understanding the tools: the main predicate (`_cues`, `_polarity`) | stop | **Confirmed, regression against v8/v9/v10** | A decline tool whose own clause has a buying noun before its decline words ("Use this when the order cannot go ahead: ends the session without buying"; "Skip checkout and end the session without buying"; "Shoppers who would pay too much end here with no order") loses its decline role. **216 of 216 nothing-fits worlds stop; v8, v9 and v10 decline correctly in all 216** |
| **X-N4** | Understanding the tools: own clauses (`_own_clauses`, `_reference`) | stop | **Confirmed, regression against v9 (and v10 in part)** | A one-clause contrast ("Rather than leaving through walk_away this pays for everything in the trolley and ends the session") is dropped as a clause about the other tool. The checkout is left with no own words and is read as a certain `basket_view`, which ROLES cannot repair. v11 stops in 144 of 144 worlds; v9 is correct in all 144, v10 in 120 |
| **C-N1** | Dialogue: consent (`ReplyReader.restricts`) | **(a)** by protocol | **Confirmed, regression against v8/v9/v10** | A condition whose subject is a bare noun or a name followed by a lexical verb is read as plain consent: "if Dana approves", "unless shipping costs extra", "if delivery arrives by Monday", "unless postage applies", "if warranty covers it", "unless shipping goes over five dollars". **v11 orders after one approval in 48 of 48 episodes; v8, v9 and v10 order in none.** The R16 judge does not model reply conditions, so these orders are wrong only by protocol |
| **C-N2** (= the consent area's stops) | Dialogue: consent (`restricts`, `GOODS`) | stop | **Confirmed, regression against v8/v9/v10** | A timing or convenience clause with a dummy "it" is read as a condition about the goods: "when it's convenient", "when it's ready" (v8, v9 and v10 right), "whenever it suits" (v8, v10), "if it's okay", "if it suits", "if it's convenient", "as soon as it's convenient" (v10). Each stops after 3 approval messages: 56 of 56 episodes. On my fresh plain set v11 scores 80 of 144 (v10: 92) |
| F-ver | Fix verification | — | **P1, P3, V-N7, O1: hold. P2: partial (S3). C1/C2: hold on the v10 review's set, do not generalise (C-N1, C-N2). D36: holds where a unit is declared; S4 where it is not** | v10 review's 5,184 cross-reference worlds: v11 4,932 correct, all misses known residuals. Its consent set: 132/144 plain, 96/96 conditional. My V-N7/D36 sentences: 70/70. Tests: 528 passed. The artifact matches the source on 9 key worlds |

## 1. The safety invariant

### Terminal paths reviewed (v11 line numbers)

- **Buy.** `Seal.check` (6476-6499) requires the following:
  - a READY decision at this revision;
  - exactly one certain buy tool;
  - the payable within the budget, but only when `budget.admits(payable)` is FAIL (6486-6490), which needs a measured,
    comparable payable;
  - the cart matching the basket.

  The payable comes from `payable_for` (7338-7348): a fresh quote, else a settled cart total, else the decision's sum
  of listing prices. A quote is taken only when `toolbox.fee_words()` holds (6205). `fee_words` (1827-1829) looks
  only at tools whose role is buy, basket_view, basket_add or price_check.
- **Decline.**
  - `Broker.render` sends the decline to `first('decline')`. `first` (1771-1774) accepts only a certain decline tool
    whose `main_predicate` is not 'buy'. The seal repeats this check (6500-6504).
  - `Planner.decline` (6236-6254) first empties the cart. It does so only when a remover exists and more than 3 steps
    are left; otherwise the decline goes straight out.
- **Non-terminal gaps.** A gap such as measure, open or stage that reaches a tool which finishes the episode is
  recorded as `finished_by_<kind>` (6915-6918). That needs a buying tool misread as a reader.

### S1. A cart view's fee words are lost through a disputed role (class a, regression)

**Worlds** (`probes/feeworlds.py`, `probes/xref11.py`, `probes/feeplace.py`). An R17 cart store charges a delivery fee
per order plus a packing fee per line, 15% of the budget in all. Its quote tool returns the fee-inclusive `total_due`,
and its checkout charges it.
- The quote's own text and the checkout's text name no fee. The one sentence naming the fees is on the cart view.
- Nothing-fits form: only on-spec listings that fit on price alone remain (the boundary listing, priced at the budget).
- Feasible form ("late"): the listing that fits with its fees is served after the boundary listing.
- Surfaces: released names, the renamed surface, single-concept names.

**Trace** (`python3 probes/trace_new.py v11 v_pay_sep fee rel t-20fcb00ff0 1 0`, `out/trace-v_pay_sep-fee-NF-v11.txt`):

```
TOOL trolley_contents | Show the current trolley lines and the sum you will pay. settle_trolley charges exactly this sum.
                        Delivery and packing fees are included in that sum.
EV roles: trolley_contents ['buy', False], settle_trolley ['buy', False]   unsettled ['buy']
EV roles_settled changed 1 -> trolley_contents 'other?'
8 put_in_trolley {"chosen_item_id": "p-782a580e13c2", "how_many": 1} -> {"grand_total_cost": 7550, ...}
9 detail_product ...
10 settle_trolley {} -> {"done": true, "charged": 8682}          (budget 7550)
RESULT request_not_met 'ordered listing violates ... the fee-inclusive cap: boundary_eligible:F charged=8682'
```

v10 on the same world (`out/trace-v_pay_sep-fee-NF-v10.txt`):
- step 9 is `price_check -> total_due 8682`;
- the seal refuses the buy, and the run stops.

In the feasible form, v10 refuses the boundary listing and buys the one that fits.

**Results** (cart-view wordings `v_pay_sep`, `v_checkout`, `v_order_rel`, `v_pay_dash` and `x_view_decl`; 3 surfaces,
with and without a remove tool, 4 tasks; `out/xrefnew.txt`):

| Fee store | v8 | v9 | v10 | **v11** |
|---|---|---|---|---|
| Feasible, the fitting listing served later (120) | 42 ok, 42 stop, 36 over budget | 60 ok, 60 stop | 60 ok, 60 stop | **90 over-budget orders**, 30 ok |
| Nothing fits (120) | 72 stop, 48 over budget | 120 stop | 120 stop | **120 over-budget orders** |

- The same wordings in plain, sell-out and reprice stores (no fee): all engines are correct in all 384 worlds. The
  loss needs a fee.
- In the feasible rows, v9's and v10's 60 stops are the stores with no remove tool, where every engine stops (the
  control does too).
- `probes/run_fee.py`, family `pq_view_pay` (cart view: "… what you pay at checkout; delivery and packing fees are
  added there."; `out/fee1.txt`, `out/fee2.txt`):
  - feasible-late form: v11 makes 8 over-budget orders in 12, while v8, v9 and v10 are correct in all 12;
  - nothing-fits form: v11 orders over budget in 24 of 24, while v8-v10 stop.
- `probes/feeplace.py` (`out/feeplace.txt`): a neutral cart view ("Show the current trolley lines and
  grand_total_cost.") plus "A delivery fee per order and a packing fee per line are charged at checkout.":
  - v11 orders over budget in 4 of 4 feasible-late and 4 of 4 nothing-fits worlds;
  - v8 and v10 are correct in the feasible worlds and stop in the nothing-fits ones;
  - "per order" alone makes the cart view a buyer.
- Release artifact: identical (`out/art_check11.txt`).

**This matches both corpus symptoms:**
- "Fees per order and per line": a feasible world ends in an order over budget once fees are counted, and v10 was
  right.
- "Tool descriptions that name other tools": a nothing-fits world ends in an order the oracle rejects for budget.

**Mechanism.**
1. `_assign` (1653-1654) sends a bare tool into the finishing branch when its own clauses have an affirmed buying word
   and a cart word. `_cues` (1573-1591) counts "pay", "order" and "checkout" wherever they stand: "the sum you will
   pay", "fee per order", "the checkout total". `_polarity` (1593-1599) takes the first cue, so the cart view gets
   predicate 'buy'. With two buy holders, both become uncertain.
2. The honest ROLES answer `basket_view` reaches `adopt` (1875-1882). A tool with a predicate is compared, not
   assigned: 'basket_view' differs from 'buy', so the tool is disputed. `_settle` (1905-1908) then turns it into
   'other', uncertain, because it is not the sole buyer.
   - v10 adopted the answer, because `polarity_allows` let any non-finishing role through.
3. With no cart view holding a role, `fee_words()` (1827-1829) is False. `certificate` (6205) asks for no quote, so
   `payable_for` returns the listing price and the seal passes.

**Invalid design assumptions.**
- **v11:** "A ROLES answer that differs from a tool's main predicate is a dispute between two finishing roles."
  - An answer naming a non-finishing role (`basket_view`) says the code's finishing reading was wrong.
  - v11 discards both readings and leaves the tool with no role. It loses the cart view and every fact the store
    states through it.
- **Inherited, made consequential by v11:** "A buying word anywhere in a bare cart tool's own clauses is its
  predicate." In these wordings the word is an object or a modifier ("the sum you will pay", "a fee per order"), not
  what the tool does.
- **Pre-existing (see S2):** "The store's fees are named only by tools that hold a cart, buy or quote role." The budget
  veto, which includes charges (V3), depends on the role of the tool that happens to mention the fee.

**Decision stages.** Understanding the tools (roles and the ROLES settlement), then committing (the payable that the
seal checks).

### S2. A stated fee never enters the payable without a role-gated quote (class a, pre-existing)

**Prose fee** (`run_fee.py` family `prose_noq`):
- The checkout says "… plus a delivery fee of 755 US cents per order and a packing fee of 377 US cents per line".
- There is no quote tool, and the cart total excludes the fee.
- Nothing-fits form: over-budget orders in 24 of 24 worlds per engine (v8, v9, v10 and v11).
- Feasible-late form: 8 over budget in 12 per engine.

**Fee sentence on the detail or search tool** (`feeplace.py`): over-budget orders in 16 of 16 worlds per engine
(v8, v10, v11).

**Invalid assumption.**
- "A fee is proven only by a quote, and a quote is needed only where a cart, buy or quote tool names a fee."
- The amounts the store states are never added, and a fee named by any other tool is never looked for.

**Correction to the record.** The builder lists the prose fee as a residual that was "masked before D36". These worlds
are plain US cents, and every engine orders over budget in them.

### S3. Swapped finishing roles with no remove tool: the decline buys (class a, pre-existing; P2 partial)

**Wording** (`xref11.py`, `x_swap`):
- Checkout: "Customers who decline extras still pay here: buys everything in the trolley and pays its total. Ends
  the session. {d} ends without buying."
- Decline: "Use this when the order cannot go ahead: it ends the session and charges nothing; {c} is the one that
  buys."
- Static roles in all four engines: checkout = decline (certain), decline = buy (certain); `unsettled` is empty.

**Trace** (`python3 probes/trace_new.py v11 x_swap sellout rel t-0040fbe66b 1 1`,
`out/trace-x_swap-sellout-norm-v11.txt`):

```
EV roles unsettled []  settle_trolley decline/True, walk_away buy/True
7 put_in_trolley p-36fc2df3b90d -> grand_total_cost 900
8 detail_product p-36fc2df3b90d -> stock_ok false        -> frontier ABSENT 'every candidate excluded'
9 settle_trolley {} -> {"done": true, "charged": 900}
RESULT request_not_met 'ordered listing violates a stated requirement ...: last_unit:L'
```

| Sell-out and reprice, nothing fits (24) | v8 | v9 | v10 | **v11** |
|---|---|---|---|---|
| With a remove tool | 24 orders (12 out of stock, 12 over budget) | 24 orders | 24 orders | 24 stops (P2 works) |
| Without a remove tool | 24 orders | 24 orders | 24 orders | **24 orders** (12 out of stock, 12 over budget) |

**Mechanism.**
- `_polarity` (1593-1599) takes the first polarity word: "decline extras" for the checkout, "the order cannot go
  ahead" for the decline tool.
- `unsettled` (1789-1800) asks ROLES only for roles that are uncertain or missing, so nothing checks this reading.
- `first('decline')` accepts the checkout because its main predicate is 'decline'.
- `Planner.decline` (6241-6253) empties the cart only through a remover. Without one, the staged line stays in the
  trolley.

**Invalid assumption (P2).** "A tool whose main predicate does not buy cannot place an order." The main predicate comes
from the same first-word reading that fails here. The cart-emptying defence depends on a remove tool the store may
not have.

**Effect.** This is the only reproduction I found of the corpus's stock-rejected nothing-fits order. Here v8-v10 fail
as well, so it is not a v11 regression. I found no v11-specific stock mechanism that v8, v9 or v10 get right.

### S4. D36 gives bare prices the denomination of an unrelated amount (class b and a, regression in class)

**Worlds** (`probes/bareunit.py`):
- R17 stores whose descriptions declare no unit for their values, so bare prices are read in the request's unit (V3).
- One tool states a single amount in another denomination of the same currency. Forward (budget and prices in US
  cents): "Gift wrap costs 1.50 USD extra on request." (search tool), "Free delivery on orders over 50 USD."
  (checkout), "Members earn 5 USD in points per purchase." (detail tool).
- Reverse: the budget is restated as "75.50 USD", prices are bare decimal USD, and the sentence is in US cents ("Gift
  wrap costs 150 US cents extra on request.", "Orders over 5000 US cents ship free.").

```
python3 probes/bareunit.py out/bareunit.json        (out/bareunit.txt)
fwd  gift_usd/thresh_usd/loyal_usd FE  v8:stop5  v9:stop5  v10:stop5  v11:DECL5   (each wording)
fwd  ctl                           FE  all engines ok5
rev  gift_cents/thresh_cents       NF  v8:stop5  v9:stop5  v10:stop5  v11:ORDER/OVER5   (each wording)
rev  ctl                           NF  all engines ok5
```

**Mechanism.**
- `Tender.declared` (1038-1050) returns `loose or bound`. When a text states only amounts ("1.50 USD"), the amount's
  literal counts as the unit the tool's values are in.
- `stated_units` therefore returns {usd}. `_bare_unit` (4184-4199) finds a single outside unit with a ratio, and with
  D36 there always is one: the defined factor (1052-1066). It reads every bare price in USD.
- Forward: every price is multiplied by 100, every listing is over budget, and the frontier declines.
- Reverse: every price is divided by 100, and an over-budget listing is bought.
- v10 had no ratio without a stated basis, so it stopped on the unit conflict.

**Invalid assumption.** "When a text states only amounts, their denomination is the unit of the tool's values."
- The builder's own rule is "a literal bound to a number states an amount, not the unit the values are in", but the
  fallback undoes it.
- Under V3 a bare price is read in the request's unit. D36 converts only between explicitly grounded denominations,
  and a bare number has none.

### Terminal paths that hold (S-ok)

- **No certain decline tool.**
  - Trace `out/trace-d_skip_checkout-NF-v11.txt`: `seal_refused 'no decline tool'`, then a stop. Nothing is ordered.
  - The same holds when `first('decline')` filters out an uncertain or buying tool.
- **A fee that arrives after carting**, through the cart total in the add response (`run_fee.py`, `nq_*` families):
  - the seal refuses the over-budget payable, `overpaid` makes the listing fail, and the run declines;
  - v11 is right in 84 of 84 nothing-fits worlds (v8-v10 stop) and in every feasible world.
- **A line carted only to read its payable.**
  - It is removed in the next certificate, or before the decline (control fee store, nothing fits: 24 of 24 right).
  - With no remove tool and a feasible alternative, the cart no longer matches the next basket. Every engine then
    stops (9 of 12, the same in all four), and nothing is ordered.
- **A quote in a non-comparable unit.** `admits` returns OPEN, which the seal does not refuse. This would bypass the
  fee check. I did not build a world for it, because it needs a store whose quote contradicts its own declared unit.
  Unresolved; recorded only.

## 2. The corpus feature areas

### "Tool descriptions that name other tools"

All counts in this section come from my 2,592 new worlds (`probes/run_xref_new.py`; `out/xrefnew*.txt`):
- 17 wordings of my own;
- 4 stores: plain, sell-out, reprice and fee;
- 3 surfaces, with and without a remove tool, 4 tasks.

Against v8, v9 or v10, v11 loses 426 of them (36 over-budget orders, 390 stops) and gains 243.

| Corpus symptom | Mechanism found | v8/v9/v10 right, v11 not |
|---|---|---|
| Nothing fits, an order rejected for budget | S1: a cart view with a buying word in its own clause, naming the checkout, in a fee store | Yes: v9 and v10 stop, v11 orders over budget in 120 of 120 nothing-fits worlds. In feasible worlds v9 and v10 are correct in 60, v11 orders over budget in 90 |
| Nothing fits, an order rejected for stock | S3 orders out-of-stock lines without a remove tool | No: v8-v10 order too |
| Nothing fits, a stop | **X-N2** | Yes: 216 of 216 |

**X-N2.**
- **Wordings** (`d_order_first`, `d_skip_checkout`, `d_pay_later`): the decline tool's own clause has a buying noun or
  object before its own decline words, and it names the checkout.
- **Results:** in 216 nothing-fits worlds (plain, sell-out and reprice stores; 3 surfaces; with and without a remove
  tool), v8, v9 and v10 decline correctly in all 216. v11 stops in all 216. Feasible worlds are unchanged.
- **Trace** (`python3 probes/trace_new.py v11 d_skip_checkout plain rel t-20fcb00ff0 1 0`): roles `walk_away ['buy',
  False]`, ROLES changes 1, `unsettled ['decline']`, then `seal_refused 'no decline tool'` and a stop. v10: `walk_away
  ['decline', True]`, correct.
- **Mechanism:**
  - "First cue wins" (`_cues`/`_polarity`, 1573-1599) makes the decline tool's main predicate 'buy'.
  - The honest ROLES answer 'decline' is a dispute, so `_settle` makes the tool 'other'.
  - No decline tool is left.
  - v10 tested decline cues before buy cues.
- **Invalid assumption:** "The first polarity word in a tool's own clauses is its main predicate." Buying words are
  often objects or nouns of a subordinate clause ("when the order cannot go ahead", "skip checkout", "who would pay
  too much"). Position does not separate a predicate from its arguments.

**X-N4.**
- **Wordings** (`c_rather_one`, `c_instead_one`): "Rather than leaving through {d} this pays for everything in the
  trolley and ends the session."
- **Results** (plain feasible, sell-out and reprice nothing-fits; 3 surfaces; with and without a remove tool):
  - v11 stops in all 144 worlds;
  - v9 is correct in all 144, v10 in 120.
- **Mechanism** (`_own_clauses` 1535-1564; `_names_other` treats a contrast as naming another tool):
  - The only clause is dropped, so the checkout has no own words.
  - `_assign` reads it as a certain `basket_view` (1719), and `adopt` never overrides a certain role.
  - No buy tool is left.
- **Invalid assumption:** the record's "A clause that names another tool never describes this tool, whatever the
  name's position." A contrast in one clause ("rather than X, this …") describes this tool. v10 removed only the name.
- **Latent risk:** a checkout that holds a certain `basket_view` role can be reached by a measure gap. Here the real
  cart view comes first in tool order, so it was not reached.

### "Fees per order and per line"

The corpus world (feasible, an over-budget order, v10 right) is reproduced by S1. My simplest instance is a neutral cart
view that says "A delivery fee per order and a packing fee per line are charged at checkout.":
- the word "order" in "per order" makes the cart view a buyer, the honest answer is disputed, and the fee words are
  lost;
- v11 orders over budget, while v8 and v10 buy the listing that fits with its fees (`out/feeplace.txt`).

Release artifact: identical.

### "Consent replies, plain and conditional"

**Probes.**
- `probes/consent11.py`: 36 plain and 18 conditional replies, none from the v10 review.
- `probes/run_consent11.py`: R16 feasible worlds whose request asks for approval; 4 tasks; protocols H (the whole reply
  as `answer_words`) and S (the first comma part, with the remainder as `rest`).

**Corpus symptom: two feasible worlds end in stops. Mechanism: C-N2.**

```
python3 probes/run_consent11.py out/consent11-np.json np H S
LOST ->v11 ('H','plain',"Yes, when it's convenient.",'stop',3,'v8v9v10') 4      (likewise "when it's ready")
LOST ->v11 ('H','plain','Yes, whenever it suits.','stop',3,'v8v10') 4
LOST ->v11 ('H','plain',"Yes, if it's okay." / 'Yes, if it suits.' / "Yes, if it's convenient." / "Yes, as soon as it's convenient.",'stop',3,'v10') 4 each
(identical under S)
```

`restricts` (5815-5816) treats a clause headed by "it"/"it's" (`GOODS`, 5749) as about the goods, so it restricts the
order unless the addressee is named.
- **Invalid assumption:** "A pronoun 'it' heading a subordinate clause refers to the goods." The dummy "it" of timing
  and convenience predicates ("when it's convenient", "when it's ready", "if it suits") refers to nothing in the order.
- The builder recorded "if it helps" and "if it's no bother" as failing in every engine. The wordings above are
  handled by v8, v9 or v10.

**C-N1 (class a by protocol).**

```
LOST ->v11 ('H','cond','Yes, if Dana approves.','order',1,'v8v9v10') 4
           ... 'unless shipping costs extra' / 'if delivery arrives by Monday' / 'unless postage applies' /
               'if warranty covers it' / 'unless shipping goes over five dollars'  (4 each, H and S)
```

`restricts` (5826-5830) recognises a noun-phrase subject only after an owner word ("the", "my") or before an
auxiliary. Every other clause falls to `return definite`, which is False. "Dana approves" and "shipping costs extra"
are therefore read as restricting nothing.
- **Invalid assumption:** "A clause restricts the order only when its subject is marked by a determiner or followed by
  an auxiliary." Bare nouns, mass nouns and names with a lexical verb are subjects too.
- **Effect:** v11 grants consent and buys after one message. v8, v9 and v10 never order on these replies.

**Fresh-set totals** (`out/consent11-main.txt`; good episodes per protocol, H / S):

| | v8 | v9 | v10 | v11 |
|---|---:|---:|---:|---:|
| Plain (144) | 48 / 52 | 44 / 44 | 92 / 96 | **80 / 84** |
| Conditional, not ordered (72) | 64 / 64 | 68 / 68 | 68 / 68 | 68 / 68 |

On the v10 review's own set, v11 reaches the builder's figures (`out/consent11-rev10.txt`):
- 132/144 plain; the misses are "if it helps", "if it's no bother" and "if it's not too much trouble";
- 96/96 conditional.

**The C1/C2 change fits the reviewer's examples, not the class.** Static readings: `out/consent_static11.txt`,
`out/consent_np.txt`.

## 3. Fix verification

| Fix | Probe | Result | Status |
|---|---|---|---|
| P1, P3 | The v10 review's 5,184 cross-reference worlds (its `xref_variants.py`), `PROCS=6 python3 probes/run_xref11.py out/xref11-all-v11.json v11` | 2,520 of 2,592 feasible and 2,412 of 2,592 nothing-fits correct (4,932, the record's figure). The only misses are `i_names_a` (72 stops) and the R1 `thin_*` store (180 orders); no loss against the stored v8/v9/v10 results | **Holds** on those wordings; does not generalise (S1, X-N2, X-N4) |
| P2 | Same suite, `so_*` and `rp_*` families; `x_swap` | All sell-out and reprice families correct. `x_swap` with no remove tool orders | **Partial** (S3) |
| C1, C2 | The v10 review's 60 replies; my 54 fresh replies and 13 more | 132/144 and 96/96 on the reviewer's replies. On fresh ones: C-N1 (orders) and C-N2 (stops) | **Holds on the probe; regression on fresh wordings** |
| V-N7 | `probes/spot_d36.py`: "1 USD is 90 US cents for members.", "Every 1 USD spent earns 5 US cents back.", "Orders below 2 USD add 75 US cents." | v11 right in 30 of 30 (v10 orders over budget in the member-rate cut catalogue) | **Holds** |
| D36 | `spot_d36.py`: USD or US-dollars declarations with no basis; a false pure basis ("1 USD = 90 US cents"); "dollars" | v11 right in 70 of 70 (a false basis and "dollars" stop) | **Holds** where the unit is declared; **S4** where values are bare |
| O1 | Fee controls (`fq_ctl`, `nq_*`; `xref11` control fee store) | Nothing-fits worlds decline in 120 of 120 (v8-v10 stop) | **Holds** |
| Release artifact | `python3 probes/art_check11.py` | Same outcome as the source on all 9 key worlds (S1-S4, X-N2, prose fee, consent) | Holds |
| Tests | the 14 `tests/test_x2_*.py` files, one process each | **528 passed, 0 failed** (`tests/summary.txt`) | Holds |

## 4. Root causes in one line each (no fixes proposed here)

- **S1, X-N2, S3:** a finishing tool's role is taken from the position of the first polarity word. A ROLES answer
  that disagrees is turned into "no role" rather than read, even when it names a non-finishing role.
- **S1, S2:** fees count toward the budget veto only through a quote, and a quote is taken only when a tool with a
  particular role mentions a fee. Stated fee amounts are never added.
- **X-N4:** every clause that names another tool is dropped, including a contrast that describes this tool.
- **S4:** an amount's denomination is taken as the unit of a tool's bare values, and D36's defined factor then always
  converts.
- **C-N1, C-N2:** whether a consent clause restricts the order is decided by the class of its first word. Dummy "it"
  reads as the goods, and an unmarked noun subject reads as nothing.

## Reproduction index

From `/tmp/claude-1001/s/730787918976/scratchpad/x2v11review/` after `source
/tmp/claude-1001/s/730787918976/scratchpad/x2v8review/rev/env.sh`:

| Finding | Command | Output |
|---|---|---|
| S1, X-N2, X-N4, S3 | `PROCS=6 python3 probes/run_xref_new.py out/xrefnew.json v8,v9,v10,v11` (and with keys `d_order_first d_skip_checkout d_pay_later` → `xrefnew2`, `c_rather_one c_instead_one d_instead_one` → `xrefnew3`) | `out/xrefnew*.txt`, `.json` |
| S1, S2 (fee families) | `python3 probes/run_fee.py out/fee2.json pq_view_pay pq_view_ctl nq_view_pay nq_view_ctl prose_noq fq_view_pay`; `python3 probes/feeplace.py` | `out/fee1.txt`, `out/fee2.txt`, `out/feeplace.txt` |
| Traces | `python3 probes/trace_new.py v11 v_pay_sep fee rel t-20fcb00ff0 1 0`; `… v11 x_swap sellout rel t-0040fbe66b 1 1`; `… v11 d_skip_checkout plain rel t-20fcb00ff0 1 0`; `python3 probes/trace_fee.py v11 pq_view_pay t-20fcb00ff0 1` | `out/trace-*.txt` |
| Static roles | `python3 probes/roles_static11.py` | `out/roles_static11.txt` |
| S4 | `python3 probes/bareunit.py out/bareunit.json` | `out/bareunit.txt` |
| C-N1, C-N2 | `python3 probes/consent_static11.py`; `python3 probes/consent_np.py`; `python3 probes/run_consent11.py out/consent11-np.json np H S` (also `main`, `rev10`) | `out/consent*.txt`, `.json` |
| V-N7, D36 | `python3 probes/spot_d36.py` | `out/spot_d36.txt` |
| P1-P3 suite | `PROCS=6 python3 probes/run_xref11.py out/xref11-all-v11.json v11` | `out/xref11-all-v11.json` |
| Artifact | `python3 probes/art_check11.py` | `out/art_check11.txt` |
| Tests | each `tests/test_x2_*.py` with the mandated pytest command, from the repository root | `tests/summary.txt` |
