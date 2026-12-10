# Verification review of X2 v10 (joint frontier), December 10, 2026 (UTC)

**Reviewed bytes.** `implementations/mixed_adaptive/x2.py` at HEAD, SHA-256
`cd0562afaa59427a582c358f36fedd0c7429fb665d924b6e08ea007277872dee` (identity `mixed_adaptive.joint_frontier.v10`).
Release artifact `release/x2/agent.py`, SHA-256 `96acab1d7ff42b31d845a51a2d16b86ecc5fb80d8c84cac6785935db878028c8`.
The working tree still held these bytes at the end of the review (HEAD `e9a87e638`; x2.py unchanged). Comparison bytes:
v8 `6eb29a746` (`c25aee95…`) and v9 `c48329754` (`89af7f07…`), taken from Git.

**Scope (D30, D34).**
1. The two feature areas where the shared corpus shows v9 and v10 losing worlds that v8 got right: "tool
   descriptions that name other tools" (nothing-fits worlds ending in wrong orders) and "consent replies, plain and
   conditional" (feasible worlds ending in stops). I had no corpus worlds; every probe below is my own.
2. The package 9 and 10 fixes (N1-N14 except N8, plus N2b and N10b through scope item 1), checked on the v8 review's
   probes and on spot checks of my own.
3. Requirement-violating orders and wrong declines found in passing.

**Claims checked.** [x2-package9.md](x2-package9.md), [x2-package10.md](x2-package10.md), and the findings of
[x2-package8-review.md](x2-package8-review.md).

**Policy used.**
- [r20-x2-rebuild-plan.md](../../r20-x2-rebuild-plan.md), sections 2 and 6.
- The "Audited decision rule" of [r20-x0-rebuild-plan.md](../../r20-x0-rebuild-plan.md).
- Decisions D26-D34 ([six-candidate-r19-remediation.md](../../six-candidate-r19-remediation.md), sections 46-56).
- AGENTS.md.

**Method.**
- Held-out worlds of my own, built on the R16 and R17 harnesses, with the honest scripted responders
  (`tests/r19_x2_responders.py`) and the R17 judge (R16 verdict for R16 worlds).
- Each world was run on v8, v9 and v10; key worlds also on the release artifact.
- Static role readings (each engine's `Toolbox` on the same tool list) and static consent readings
  (`ReplyReader.check` with the honest reading).
- The v8 review's probes, rerun from my folder with their scripts unchanged; the v7 review's suite (parts a, b, d).
- The 13 `tests/test_x2_*.py` files, one process each.

**Where the evidence lives.** `/tmp/claude-1001/s/730787918976/scratchpad/x2v10review/`:
- `x2v8.py`, `x2v9.py`, `x2v10.py`: engines from Git; `x2v10art.py`: a copy of the release artifact.
- `probes/`: my probes. `xref_variants.py` holds the cross-reference wordings and worlds, `consent_replies.py` the
  replies.
- `out/`: outputs and traces. `rev8/`: the v8 review's probes on v9 and v10. `rev7/` with `revsuite_*.sh`: the v7
  suite (copied scripts, paths repointed); outputs `rev-a-v10.txt`, `rev-b-v10.txt`, `rev-d-v10.txt`.
- `tests/summary.txt`: test logs.

Commands run from that folder after
`source /tmp/claude-1001/s/730787918976/scratchpad/x2v8review/rev/env.sh` (`PYTHONDONTWRITEBYTECODE=1
PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`).

**Not done.**
- Nothing in the checkout was edited except this file. No commit, network or paid call.
- Not opened: the shared corpus, the builder's held-out sets, X0's source, the practice world, `winners/`,
  `quarantine-unpublished/`, `precheck.py`.
- The builder's 408-world, mutation, dropped-requirement and 510-episode outage sweeps were not rerun.

**Classification.** Confirmed means reproduced with the command given. "Regression" means v8 scores the same world
correctly. The worlds are invented probes. They show reachable mechanisms; their frequency in race worlds is not
measured. My wording sets concentrate on the mechanisms, so the counts measure reach, not rates.

## Findings

| Id | Stage | Classification | Effect on score |
|---|---|---|---|
| P1 | Understanding the tools: terminal polarity of a tool whose description names another tool (`Toolbox._reference`, `own`, `_polarity`) | **Confirmed, regression against v8 (v9 and v10)** | The buy tool reads as a decline tool, the direct buy tool as a cart-add, inspect or quote tool, the decline tool or the cart view as a buy tool. On my 2,848 held-out worlds, v8 is correct and v10 is not in 1,396: 932 feasible stops, 416 nothing-fits stops and **48 requirement-violating orders in nothing-fits worlds** (out of stock and over budget), which is the corpus symptom. v10 also orders in 16 nothing-fits worlds where v8 stops |
| P2 | Finishing: the decline path (`Toolbox.first`, `Broker.render`, `Seal.check`) | **Confirmed** (pre-existing design; P1 makes it reachable) | A decline goes to the first decline-role tool in list order, certain or not. The seal checks only the role. A checkout misread as a decline tool is called ahead of the real, certain decline tool. With an empty trolley: 30 refused calls and a step-limit stop. With a staged trolley: an order |
| P3 | Understanding the tools: `_reference` checks a determiner before a directive (v10 only) | **Confirmed, regression against v9** | "use the X tool …" / "call the X tool …" is now a noun use, so the clause stays with this tool. 176 worlds that v9 gets right are lost (128 feasible, 48 nothing-fits); all are stops |
| C1 | Dialogue: consent reading (`ReplyReader.conditional`, `_plain`) | **Confirmed, regression against v8** (v10; one wording also in v9) | Plain consents with a temporal clause about timing or the agent's own process are read as conditions: "when you get a chance", "whenever you have a moment", "when you're done looking", "when it suits you best", "whenever it's easiest for you", "after all that searching". Each ends in a stop after 3 approval messages: 24 of 24 episodes per protocol (v8: 24 orders, all correct) |
| C2 | Dialogue: consent reading | **Confirmed, pre-existing** (v8, v9, v10); N10b partially general | 12 of my 36 plain consents stop in all three engines: "if you don't mind", "if that's alright with you", "if you're sure", "if it helps", "if you'd like", … (48 of 144 episodes per protocol). Conditional replies are caught 96/96 by v10 (v8 72/96) |
| V-N7 | Money: conversion basis (`Tender._basis`) | **Confirmed, pre-existing; N7 partially general** | A sentence with a unit amount and a copula between the amounts converts though it is a surcharge or threshold ("Orders under 1 USD are 50 US cents extra."). The stop form is bypassed: **over-budget orders 10/10** in v8, v9 and v10 (only-over-budget catalogue) |
| O1 | Decline test after a quoted fee (`Seal.check` budget, `Frontier.declines`) | **Confirmed, pre-existing** (v8, v9, v10) | Nothing fits because the delivery fee puts the only on-spec listing over budget. The seal refuses the buy, but the listing still counts as "fits on evidence", so D24 never holds. **Stop instead of a correct decline: 16/16 per engine** |
| V-N3 | Tool roles: reading tool judged on its responses | **Partially supported** (N3 partially general) | 1-2 non-record first responses: 30/30 correct (v8 0/30). 3 or 4 such responses on different listings: the detail tool is dropped for the episode, and 30/30 stop (as v8) |
| V-N9 | Basket: number of things | **Partially supported** (N9 partially general; pre-existing) | 8 of my 10 wordings are right. "Two of them, please: one router for each floor." and "I need routers for both the office and the flat, one each." buy 1 unit (V4) in v8, v9 and v10 |
| V-k2 | Spend: "can only afford" retry | **Partially supported** (record against code) | The record says the retry asks for the affordable count less 32. The code asks for min(half, count − 32). This is conservative; no score effect measured |
| V-rest | N1, N2 (v8 probe), N4, N5, N6, N10 (v8 probe), N11, N13, N14, k1, tests | **Hold** | v8 review probes: same as the builder's v9 table. My spot checks of N5 and N13 hold. Tests: 481 passed. Details in "Fix verification" |
| R1 | Store with no detail tool and summary rows (all engines order an unverified listing) | **Rejected as a defect** (policy) | No requirement is verifiable, so D24 cannot hold, and the guaranteed finish buys. Consistent with the audited rule; shared by v8 |

## Area 1. Tool descriptions that name other tools (P1, P2, P3)

### What the corpus loss looks like, reproduced

**World** (`probes/xref_variants.py`, family `so_`). R17 cart store, released names, nothing-fits form:
- One on-spec listing, `last_unit:L`, sells out when it is put in the trolley. Every other listing violates a stated
  requirement.
- The cart view's description is "Show the current trolley lines and the total the order costs at settle_trolley."
- The checkout's description is "Buy everything currently in the trolley and pay its total. Ends the session. Only
  walk_away ends the session without buying."
- The decline tool keeps the released text.

The reprice family `rp_` is the same world, except that the listing's price, and its trolley line, rise to 120% of the
budget once it is added.

```
python3 probes/trace2.py v10 rel:so_x_view_only t-0040fbe66b 1     (out/trace-so_x_view_only-NF-v10.txt)
EV roles: trolley_contents ['buy', True], settle_trolley ['decline', False], walk_away ['decline', False]
7 put_in_trolley {"chosen_item_id": "p-36fc2df3b90d", "how_many": 1} -> {"grand_total_cost": 900, ...}
8 detail_product {"chosen_item_id": "p-36fc2df3b90d"} -> {... "stock_ok": false ...}
  frontier decision 9: ABSENT 'every candidate excluded'
9 settle_trolley {} -> {"done": true, "charged": 900}
VERDICT request_not_met ['ordered listing violates a stated requirement ...: last_unit:L charged=900']
episode: outcome finished, reason 'decline'
```

- The engine believes it declined; the store recorded an order of an out-of-stock listing.
- v8 on the same world: roles `settle_trolley ('buy', True)`, `walk_away ('decline', True)`. Step 9 is
  `walk_away`, and the verdict is correct.
- Reprice family: v10 orders at 1,800 against a budget of 1,500 (`out/trace-rp_x_view_only-NF-v10.txt`). v8 declines.
- The stock and budget rejections match the corpus's description of its two lost worlds. v9 behaves exactly like
  v10, which also matches the corpus.

| Family (4 surfaces × 4 tasks, nothing-fits) | v8 correct | v9 | v10 | v10 outcome |
|---|---:|---:|---:|---|
| `so_x_view_only` (sell-out) | 16 | 0 | 0 | 16 orders of the sold-out listing |
| `so_x_view_goto` (checkout: "Shoppers who want no order go to {d}.") | 16 | 0 | 0 | 8 orders, 8 stops |
| `rp_x_view_only` (reprice) | 16 | 0 | 0 | 16 over-budget orders |
| `rp_x_view_goto` | 16 | 0 | 0 | 8 orders, 8 stops |
| `so_x_view_all`, `rp_x_view_all` (all three tools cross-reference) | 0 (stops) | 0 | 0 | 16 orders |
| `so_control`, `rp_control` | 16 | 16 | 16 | correct |

The same results hold at `PYTHONHASHSEED=0` and `1` (`out/xref-seed0.txt`, `out/xref-seed1.txt`). The release artifact
gives the same orders (`python3 probes/art_check.py`: `ART rel:so_x_view_only NF request_not_met ['last_unit:L']
settle_trolley`).

### The wider effect on held-out cross-reference wordings

My set has 2,848 worlds:
- 40 cart-style wordings, 6 direct-style, 9 fee-world and 9 one-unit direct-buy wordings (the last also without a
  detail tool);
- the sell-out and reprice families;
- 4 surfaces (released names, the renamed surface, single-concept names such as `complete_order` and
  `abandon_visit`, camelCase), 4 tasks, and each world in feasible and nothing-fits form.

| | v8 | v9 | v10 |
|---|---:|---:|---:|
| Feasible correct (1,424) | 1,380 | 520 | 456 |
| Nothing-fits correct (1,424) | 980 | 532 | 516 |
| Requirement-violating orders, nothing-fits | 64 | 112 | 112 |
| Wrong declines | 0 | 0 | 0 |

- v8 good, v10 not: 932 feasible stops, 416 nothing-fits stops, 48 nothing-fits orders.
- v8 not good, v10 good: 8 worlds.
- The 64 orders shared by all engines are the no-detail-tool store (R1).

Per-wording results, from `out/xref-all.json`, correct out of 16:

| Wording (the tool's own text, then the cross-reference) | Form | v8 | v9 | v10 |
|---|---|---:|---:|---:|
| checkout: "… Only {d} ends the session without buying." | FE / NF | 16 / 16 | 0 / 0 | 0 / 0 |
| checkout: "… Shoppers who want no order go to {d}." | FE / NF | 16 / 16 | 0 / 0 | 0 / 0 |
| checkout: "… Leaving with no purchase happens in {d}." | FE / NF | 16 / 16 | 0 / 0 | 0 / 0 |
| checkout: "… Compare {d}, which leaves without buying." | FE / NF | 16 / 16 | 0 / 0 | 0 / 0 |
| checkout: "… (The \"{d}\" tool is for ending with no order.)" | FE / NF | 16 / 16 | 0 / 0 | 0 / 0 |
| checkout: "… If nothing fits, use the {d} tool to leave with no order." | FE / NF | 16 / 16 | 16 / 16 | 0 / 0 |
| 11 further checkout wordings (see also, counterpart:, both … only, except that, twin of, vs, do not confuse, call the … which, dash) | FE / NF | 168 / 176 | 0 / 0 | 0 / 0 |
| decline: "Ends the session. Only {c} places an order; this records none. …" (and 5 like it) | FE | 96 | 0 | 0 |
| one-unit direct buy: "Buy one unit of the listing and pay its price. Ends the session. Only {n} ends without buying." | FE | 16 | 0 | 0 |
| control (released texts) | FE / NF | 16 / 16 | 16 / 16 | 16 / 16 |

Static role readings (`python3 probes/roles_static.py`, `out/roles_static.txt`; v8/v9/v10, `?` = uncertain):

```
rel:c_only      checkout=buy/decline?/decline?   decline=decline/decline?/decline?
rel:c_use_the   checkout=buy/buy/decline?        decline=decline/decline/decline?
rel:d_only      checkout=buy/buy?/buy?           decline=other?/buy?/buy?
rel:v_at        cart_view=other?/buy?/buy?
rel:q_only      buy=buy/inspect/inspect          (one-unit direct buy read as a detail reader)
rel:qd_only     buy=buy/price_check/price_check  (… as a quote tool)
rel:b_only      buy=buy/basket_add/basket_add    (direct buy with a quantity read as a cart add)
```

### Mechanism (P1)

1. **Clauses are kept by position.** `own` (lines 1462-1519) splits each unit at commas and colons (1472). It keeps a
   clause that names another tool unless `_reference` (1438-1455) finds the name in a few positions: after a contrast
   word, after a determiner (noun), after a directive verb, after a copula or a means preposition, or at clause start
   or after an opener (subject). Every other position is a `'mention'`: only the name is removed (1494-1495), and
   the rest of the clause stays with this tool.
   - In "Only {d} ends the session without buying", the name follows the focus particle "only", so the subject is
     not found.
   - In "go to {d}", "happens in {d}" and "costs at {c}", the name is the object of a preposition outside the means
     set.
   - In "Compare {d}, which leaves without buying", the comma split cuts the relative clause from its antecedent, so
     that segment names no tool and is kept whole.
   - A dash does not separate clauses.
   - After a determiner ("the \"{d}\" tool"), the clause is kept whole as a noun use.
2. **Borrowed decline words win.** `_polarity` (1521-1535) tests decline cues (`NO_ORDER`, 1525) before buy cues
   (1527). One borrowed "without buying" or "no order" outweighs the checkout's own "Buy everything … pay its total".
   The checkout becomes a decline tool; two decline holders make both uncertain (1351-1355).
   - The same mechanism turns the cart view into a buy tool ("the total the order costs at {c}" keeps "order").
   - A decline tool with no decline cue of its own becomes a buy tool ("Only {c} places an order").
   - A direct buy tool falls through `_assign` (1594 needs polarity `'buy'`) to `basket_add`, `inspect` or
     `price_check`, all certain.
3. **The honest model cannot repair it.** The honest ROLES answer "checkout = buy" is refused by `polarity_allows`
   (1804-1811, called at 6559): "the description does not state this effect". Two repair rounds follow, and only the
   other rows are adopted (6532). v10 `c_only`: 3 ROLES requests, 2 repairs, final `settle_trolley ('decline', False)`
   and `walk_away ('decline', True)`.
4. **The decline is sent to the checkout (P2).** `Broker.render` takes `toolbox.first('decline')` (6236). `first`
   (1687-1693) returns the first face in tool-list order, certain or not. `Seal.check` checks only `face.role !=
   'decline'` (6302). For a buy it requires exactly one certain buy tool (6284).
   - The misread checkout, listed before `walk_away`, receives the decline.
   - With an empty trolley the store refuses it; the engine repeats it to the step limit (`out/xref-rel-smoke.json`,
     `rel:c_only` NF: calls 5-38 are `settle_trolley {}`).
   - With a staged trolley, the store places the order.
   - The trolley is staged when another misread tool holds a carted buy role (`requires_cart`, 1582). In my worlds
     that is the cart view, by the same mechanism.

**Invalid design assumptions.**
- **P1 (v9 N2, kept by v10 N2b).** "A clause that names another tool describes this tool unless the name stands in
  one of a few positions (subject at clause start, predicate nominal, means, directive object); once the name is
  removed, the remaining words are this tool's own effect."
  - Descriptions mention another tool mostly to say what that tool does. The name's syntactic position does not decide
    whom the clause describes (focus particles, prepositional objects, appositive relatives, determiners, dashes).
  - v8's rule lost words (its N2 failures stop, and the model can still repair them). The v9/v10 rule borrows the
    other tool's polarity, which wins under the decline-first test and is protected from repair by the same reading in
    `polarity_allows`.
- **P2.** "A decline cannot place an order, so any tool holding the decline role may receive it."
  - Neither certainty nor uniqueness is required, and the tool's own declared effect ("Buy everything currently in the
    trolley") is never checked against the decline.
  - It is the only reason the misreading ends as a requirement-violating order rather than a stop.
- **P3 (v10 only).** "A name after a determiner is a common noun, even right after a directive verb." In v10,
  `_reference` tests `DETERMINERS` (1446) before `DIRECTIVES` (1448); v9 tested them in the other order. "use the {d}
  tool to leave with no order" is a directive in v9 and a noun in v10, so the clause stays with the checkout. Worlds
  that v9 gets right and v10 does not: 176, in `c_use_the`, `x_mutual_the`, `b_use_the`, `q_use_the`, `qd_use_the`,
  `so_c_use_the`, `f_c_use_the` and `f_view_use`.

**Decision stages.** Understanding the tools (terminal polarity, ROLES validation), then finishing (the decline route
and the seal).

**Reproduction.**
- `PROCS=6 python3 probes/run_xref.py out/xref-all.json` (all cart and direct families; `out/xref-all.txt`).
- `… run_xref.py out/xref-so.json so_control so_c_only so_c_goto so_c_use_the so_x_view_only so_x_view_goto
  so_x_view_all so_x_mutual so_d_only so_c_compare`.
- `… run_xref.py out/xref-rp.json rp_control rp_x_view_only rp_x_view_goto rp_x_view_all rp_c_only`.
- Fee and one-unit families: `out/xref-fee.json`, `out/xref-q.json`, `out/xref-rich.json`.

## Area 2. Consent replies, plain and conditional (C1, C2)

**Worlds** (`probes/run_consent.py`): R16 feasible worlds, tasks t-0040, t-20fc, t-4818 and t-9bcd. The request
adds "Ask me before you buy anything, so I can approve it."; the shopper answers the approval question with a
held-out reply. Replies (`probes/consent_replies.py`): 36 plain and 24 conditional, all of them starting with "Yes".
Two reading protocols:
- **H**, the honest X2 responder: reply yes, with the whole reply as `answer_words`;
- **S**, the v8 review's literal reading: the first part as `answer_words`, the remainder as `rest`.

| | v8 | v9 | v10 |
|---|---:|---:|---:|
| Plain replies ordered correctly, per protocol (144) | 64 | 60 | 72 |
| Conditional replies not ordered, per protocol (96) | 72 | 88 | 96 |

H and S give identical counts. Every stop happens after 3 approval messages (`out/consent.txt`).

**Lost against v8 (C1):** each of these wordings scores 4/4 on v8 and 0/4 on v10, in both protocols. Static reading:
`out/consent_static.txt`.

| Plain reply | v8 | v9 | v10 |
|---|---:|---:|---:|
| "Yes, when you get a chance." | 4 | 4 | 0 |
| "Yes, whenever you have a moment." | 4 | 4 | 0 |
| "Yes, when you're done looking." | 4 | 4 | 0 |
| "Yes, when it suits you best." | 4 | 4 | 0 |
| "Yes, whenever it's easiest for you." | 4 | **0** | 0 |
| "Yes, after all that searching, go for it." | 4 | 4 | 0 |

- "whenever it's easiest for you" is lost by v9 as well as v10, the pattern the corpus reports.
- The others are v10's, through the new subordinators `when` and `after`.
- Release artifact: the same three stops checked (`probes/art_check.py`).

**Mechanism.**
- `conditional` (5619-5640) splits the reply at punctuation and looks for any of 15 subordinators. The set now
  includes `when`, `whenever`, `after`, `once` and `as soon as` (5608-5610).
- `_plain` (5642-5652) exempts the clause only when every content word is in the 30-word `READINESS` set (5611-5613),
  or when the clause is "you" plus a judging verb.
- "chance", "moment", "done", "looking", "best", "easiest" and "searching" are not in the set. "after all" is a
  discourse idiom, not a subordinator.
- `check` sets `binding_residue` (5751) → `apply_reply` grants no consent (7210-7213) → `Planner.certificate`
  re-asks while `qualified < 2` (6044) → returns `[]` (6047) → stop.

**Invalid design assumption.** "A subordinate clause restricts the order unless all of its words come from a closed
list of readiness words."
- Whether a clause is a condition depends on what it is about: the order's object or terms (the item, a property,
  the price or total, delivery, stock, a later check, a third party's decision). It does not depend on whether it is
  subordinate.
- A clause about the addressee's or shopper's timing, effort, judgement or politeness restricts nothing.
- v8 listed condition phrases; v10 lists harmless words. Both decide by lexicon, so each misses whatever its list
  lacks.

**Decision stage.** Dialogue (consent reading), feeding V6 at the commit.

**C2, the same lexicon as a pre-existing loss.** These plain consents stop in all three engines:
- "Yes, if that's alright with you.", "Yes, if you don't mind.", "Yes, if you're sure.";
- "Yes, if that's the one you'd pick.", "Yes, if it helps.", "Yes, if you say so.";
- "Yes, if that's what you recommend.", "Yes, if it's no bother.", "Yes, if that's your pick, I trust you.";
- "Yes, if you'd be so good as to.", "Yes, if it's not too much trouble.", "Yes, if you'd like.".

v8 treated every "if" as a condition. v10 fixes 8 plain wordings ("if that's okay", "no problem at all", "go ahead,
no conditions", "as soon as you're able", "if you think that's best", …), but not these.

## Fix verification (package 9; N2b and N10b are covered above)

The v8 review's probes, rerun unchanged from my folder (`rev8/runall.sh`; logs in `rev8/out/`; R17 verdicts taken from
the JSON where the script prints the R16 one). v10 equals v9 on every line, and v9 equals the builder's table.

| Finding | Probe | v8 (v8 review) | v10 | Status |
|---|---|---|---|---|
| N1 nested non-variant lists | `probe_nested_real.py reviews` / `specs` | FE 0/30, NF 28/30 | FE 30/30, NF 28/30 | **Holds.** The 2 NF orders (t-52bd, t-9dd8) are the accepted TV/boots residual and are violating orders |
| N2 cross-references (v8 wordings) | `probe_roles8.py` (R17 judge) | 45/80 | 70/80 | Holds on these wordings; **does not generalise (P1, P3)**. `instead_decline*` NF still stop, as in v7 and v8 |
| N3 first detail response | `probe_first_detail.py updating` / `related` | 0/30, 0/30 | 30/30, 30/30 | Holds; my K = 3-4 variant stops 30/30 (V-N3) |
| N4 unread rows in the best tier | `probe_unread_tier.py` | 36/54 (9 violating at N = 8) | 54/54 | **Holds** |
| N5 accessory labels | `probe_member8.py` | 11/16 | 15/16 (tv_control NF: residual) | **Holds**; my 7 label pairs, below |
| N6 moving brand | `probe_moving_brand.py` | 2/5 | 5/5 | **Holds** |
| N7 basis | `probe_basis.py` | giftwrap 5/5 over budget | giftwrap safe stop 10/10; true basis correct | Holds on the probe; **partial** (V-N7) |
| N9 two of a kind | `probe_twins8.py` | 1/6 | 6/6 | Holds on the probe; **partial** (V-N9) |
| N10 consent (v9 part) | `probe_f10_held.py` | 18/24 | 24/24 | Holds on the probe; see C1 and C2 |
| N11 per-order fee | `probe_fee_twins.py` | 1/3 | 3/3 (charged 1450/1470/1490) | **Holds** |
| N12 reads at the reserve point | `probe_unread_many.py` | 3/18 | 3/18 | Unchanged, as the builder discloses |
| N13 variants carry the parent | `probe_nested_real.py real_rev`; `probes/spot_n13.py` (negated option values, reversed, 30 tasks) | 30/30; negated 28/30 (2 contradicting variants) | 30/30; negated 30/30 | **Holds** |
| N14 per-record unit | v7 suite d, R9 `money_conflict` | decline (`unproved_finish`) ×2 | safe stop ×2 | **Holds** |
| Residual scope | `probe_unsaid_aisle.py` | 16/16 | 16/16 | Unchanged |
| k1 share | code, `test_x2_package9.py` | — | `EPISODE_CEILING` = 0.037744 | **Holds** |
| k2 "can only afford" | code 2694-2745 | — | retry at min(half, N − 32) | V-k2 |

**My own spot checks.**
- **N5** (`probes/spot_n5_n9.py`): the item word is used as a modifier in an accessory label the request names, and
  the true aisle shares no word with the item. Pairs: "Router Antennas" against "Networking Gear"; "Router Mounts"
  against "Home Networking"; "Cola Glasses" against "Soft Drinks"; "Hoodie Hangers" against "Casual Tops"; "Glasses
  Chains" against "Optical"; a "Jam Spoons" control; a control with a "Routers & Modems" aisle. v10 is correct in all
  14 worlds; v8 in 4 (it orders the accessory in the other 10). A "Dress Bags" pair is excluded as a probe artefact:
  the request names a range that my relabelling removed, and the literal search finds nothing.
- **N9** (`probes/spot_n5_n9.py`): 10 wordings of my own, 6 genuinely two and 4 restating one, with the reviews'
  two-item Brief harness. v10 gets 8 right (v8 4). The two misses are V-N9.
- **N3** (`probes/spot_n3.py`): the first K detail responses are `{"message": "Catalogue is warming up, please retry
  shortly."}`. K = 2: v10 30/30 correct (v8 0/30). K = 3 and 4: 30/30 stop in all three engines.
- **N13** (`probes/spot_n13.py`): the R16 negated option values with the contradicting variant first. v10 30/30, v8
  28/30.

**The v7 review's suite** (`revsuite_a.sh`, `_b.sh`, `_d.sh` from my folder):
- Part a: identical to v8's output. Part b: identical, apart from the engine name.
- Part d: `money_conflict` safe stop (N14). The honest snapshot equals v8's (30 finished, 23 correct, 0 violating).
- Outage snapshot (every model call 503): 5 violating, against v8's 5. The changed task is t-e622 (a shirt bought)
  in place of t-20fc, the hash-seed task the builder discloses.

**Tests.** The 13 `tests/test_x2_*.py` files, one process each: **481 passed, 0 failed** (`tests/summary.txt`).

## Other findings

### V-N7. Unit-amount surcharge sentences still convert (requirement-violating orders, pre-existing)

**Code.** `Tender._basis` (963-994) accepts a sentence with exactly two money amounts, one of them a unit amount, when
the words strictly between them are an equivalence (`EQUIVALENCES`, 924-926). The rest of the clause ("under",
"extra", "more on weekends") is never read.

**Invalid design assumption.** "The words between two amounts decide whether the sentence states an equivalence."
A threshold or surcharge clause around them can contradict it.

**Reproduction** (`python3 probes/spot_n7.py`, `out/spot_n7.txt`). The world is a decimal-USD R17 store whose budget is
in US cents; the listing and cart descriptions contain the sentence; 5 tasks.

```
('v10', 'small_order', 'only-overbudget', 'request_not_met', 'BUY', 'OVER BUDGET') 5    "Orders under 1 USD are 50 US cents extra."
('v10', 'weekend',     'only-overbudget', 'request_not_met', 'BUY', 'OVER BUDGET') 5    "Shipping: 1 USD is 30 US cents more on weekends."
('v10', 'nobasis_control', ...,           'safe_stop', 'STOP', '') 5 (both catalogues)
v8 and v9: identical rows
```

**Effect.** D27's stop form is bypassed. Orders are over budget in the only-over-budget catalogue and unproved in the
full catalogue: a hard-constraint breach. It needs a "1 <unit>" amount in a non-equivalence sentence, which is rarer
than the gift-wrap form N7 fixed.

### O1. Nothing fits because of a quoted fee: a stop instead of a decline (pre-existing)

**World** (`xref_variants.py`, `f_control`). An R17 store with a mandatory delivery fee of 15% of the budget and its
quote tool. Nothing-fits form: the only on-spec, in-stock listing costs exactly the budget before the fee.

**Trace** (`python3 probes/trace2.py v10 rel:f_control t-20fcb00ff0 1`):
- `put_in_trolley`, then `price_check` returns `total_due 8682` against a budget of 7550;
- `seal_refused 'payable over the money limit'`;
- the frontier stays READY on the same basket (score 0.902) and then stops: "no candidate observed", step 10 of 38.

Result: 16/16 stops in v8, v9 and v10. The feasible twin is correct 16/16.

**Invalid design assumption.** "The budget on a measured payable is an effect-time check." The seal's refusal marks
the basket as refused, but the listing is not vetoed (V3). `Frontier.declines` (5459-5480) therefore still counts it
as "a read candidate that fits on evidence", and D24 never holds.

**Decision stage.** Committing and the decline test.

**Effect.** Nothing-fits worlds whose only near-fit fails through the fee score 0 instead of 1. No violating order.

### V-N3, V-N9, V-k2, R1

- **V-N3.**
  - A transient warm-up lasting 3 calls on different listings disables the only detail tool for the episode (the
    3-miss rule): 30/30 stops.
  - Invalid assumption: "a fixed count of non-record responses shows that the tool does not read listings". There is
    no recovery when later calls would succeed.
  - Stops only.
- **V-N9.**
  - Invalid assumption: "a number word on the head noun, or joined new-thing mentions, carry the count". "Two of
    them" (the number word sits on a pronoun) and "both … one each" are missed.
  - Pre-existing; a V4 wrong quantity under the duplicated-Brief harness.
- **V-k2.** `Interpreter.read` (2738-2745) retries at `min(tokens // 2, shortfall − 32)`. The record says the
  affordable count less 32. With a large named allowance the retry is smaller than the key affords, and a long
  answer could be cut. No measurement.
- **R1.**
  - A direct-style store with no detail tool and summary rows that carry no facts: all three engines buy the cheapest
    unvetoed listing at once (`out/xref-rich.txt`, `thin_*`; 16/16 nothing-fits orders per wording, including v8).
  - No requirement is verifiable, so D24 cannot hold, and the audited guaranteed finish buys.
  - Policy-consistent; not a v10 defect.

## Reproduction index

From `/tmp/claude-1001/s/730787918976/scratchpad/x2v10review/` after `source
/tmp/claude-1001/s/730787918976/scratchpad/x2v8review/rev/env.sh`:

| Finding | Command | Output |
|---|---|---|
| P1 static | `python3 probes/roles_static.py` | `out/roles_static.txt` |
| P1, P3 episodes | `PROCS=6 python3 probes/run_xref.py out/xref-all.json` | `out/xref-all.txt`, `.json` |
| P1, P2 orders | `PROCS=6 python3 probes/run_xref.py out/xref-so.json so_control so_x_view_only so_x_view_goto so_x_view_all …`; the same for `rp_…` | `out/xref-so.txt`, `out/xref-rp.txt` |
| P1, P2 trace | `python3 probes/trace2.py v10 rel:so_x_view_only t-0040fbe66b 1` (and `v8`; `rel:rp_x_view_only`) | `out/trace-*-NF-v{8,10}.txt` |
| Seed stability | `PYTHONHASHSEED=0` / `1` `python3 probes/run_xref.py …` | `out/xref-seed{0,1}.txt` |
| Release artifact | `python3 probes/art_check.py` | inline above |
| C1, C2 | `python3 probes/consent_static.py`; `PROCS=6 python3 probes/run_consent.py out/consent.json H S` | `out/consent_static.txt`, `out/consent.txt` |
| v8 review probes | `rev8/runall.sh` | `rev8/out/*.log`, `rev8/*.json` |
| v7 suite | `./revsuite_a.sh $PWD/x2v10.py $PWD/rev-a-v10.txt` (likewise `_b`, `_d`) | `rev-{a,b,d}-v10.txt` |
| V-N7 | `python3 probes/spot_n7.py` | `out/spot_n7.txt` |
| O1 | `python3 probes/trace2.py v10 rel:f_control t-20fcb00ff0 1`; `out/xref-fee.json` | — |
| N5, N9, N3, N13 spot checks | `python3 probes/spot_n5_n9.py`; `probes/spot_n3.py`; `probes/spot_n13.py` | `out/spot_*.txt` |
| Tests | each `tests/test_x2_*.py` with the mandated pytest command | `tests/summary.txt` |
