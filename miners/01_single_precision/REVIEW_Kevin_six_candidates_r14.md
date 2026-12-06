# Review of the R13-remediated six candidates, single precision: S0 `agent.py` and S1 `agent_v1.py` (Kevin, round 14)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v17`, 373,193 bytes, `96ba33047bee…` | `single_precision.obligation_graph.v15`, 304,173 bytes, `ddeeb40e8f3d…` |
| Delivery | [six-candidate-r13-remediation.md](../../notes/six-candidate-r13-remediation.md); sources `c50641a`, primary build `9a35eed`, delivery `5963aa9` | |
| Previous review | [REVIEW_Kevin_six_candidates_r13.md](REVIEW_Kevin_six_candidates_r13.md); team response [kevin-r13-feedback.md](../../notes/kevin-r13-feedback.md) | |
| Date | 2026-12-06 | |

**Method.**

1. Every earlier Kevin probe was rerun unchanged on `5963aa9`: 261 runs, all exiting 0. Rulings come from the dialogues.
2. The `11fa34d..5963aa9` diff was read, and each repair was tried on fresh variants not in the new tests. The team's own new single tests pass on the miners, 106/106.
3. This round follows the method corrections the team made to round 13:
   - every step limit 1–30 is swept;
   - every event twin asserts that its event was delivered;
   - scripted model outputs use only documented enum values;
   - counts are per engine.
4. No network, paid inference or practice run, and no exceptions.

---

## 1. Summary

- **Fixed:**
  - S0's refresh loop (8 steps instead of 29);
  - consent alongside a money clause, on the published forms;
  - 4 of the 5 regressed approximate money sources;
  - empty-cart and quote-role on their published forms;
  - the published multi-unit declarations.
- **New regression, both files:** a single ordinary warning sentence on the order tool now blocks every purchase. Adding "Do not place more than one order." or "You cannot change the order afterwards." to the recorded TF6 order tool leaves 2 of 8 descriptions buying, against 8 of 8 before.
- **Still a wrong-quantity class, both files, pre-existing:** 10 of 15 fresh explicit two-unit add declarations ("(quantity 2)", "Each call adds 2 of the variant.", "Adds 2 copies.") are certified as one unit, so the order carries 2 units. The team rated this class P0.
- **The TF5 template still stops at step 1.** For "Want a red widget around 100 credits, in stock", where item and stock get their own clauses, 0 of 12 natural answers work; round 12 had 12/12.
- **Recommendation:** keep **S0**, narrowly. The two engines gave identical counts on every fresh matrix this round.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` passes:

  | | Primary | SHA-256 | Bytes (Δ r13) | Alternative | SHA-256 | Bytes (Δ r13) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v17` | `96ba33047bee…` | 373,193 (+7,465) | `obligation_graph.v15` | `ddeeb40e8f3d…` | 304,173 (+8,217) |
  | Multi | `constraint_table.v17` | `8367b69d5cc2…` | 378,568 (+19,911) | `basket_frontier.v15` | `332806a804b8…` | 296,009 (+21,828) |
  | Mixed | `orchestrator.v17` | `de20e9ac99a0…` | 532,194 (+11,062) | `transaction_workflow.v15` | `8c4d27677bc5…` | 274,585 (+4,037) |

- **Size since the six-candidate delivery:** the files are now 1.39× (X0) to 3.27× (X1) their 12-04 size.
- **The team's suite** passed 15,839 tests.
- **The frozen matrix** recorded its first change: 12 gains. All 12 are one synthetic case (`wording_field_order-1`) for M0 and M1, repeated across six cohorts.

### 2.2 Corrections from the team, accepted

The team's assessment of round 13 was right on these points:

- S1's triggered-stockout minimum is **21**, not 22. My sweep tried even limits only; this round sweeps every limit.
- `exact: true` with lowercase `bl22b` asks for literal equality, so it is not a defect.
- MULTI-N10's 12 failures spanned both engines, and an explicit "Explain…" is a real duty.
- M0-N7's probe used an invalid reply `kind`; with a valid one, M0 buys.
- The round-13 X1 event twin never delivered its event.
- The cited X1 MIXED-N7 script never performed the read.
- Single already treats an unrecognised trigger as unavailable rather than rejecting the plan.

### 2.3 TF6, recorded shape, every limit 1–30

Event delivery is asserted in every stockout purchase, and all results are monotone above their minimums.

| Slot | Plain red: minimum limit | Stockout with the honest practice trigger | Notes |
|---|---|---|---|
| S0 | 6 | beige `-3`, minimum 20 (20 steps / 30 calls) | Without the trigger: never. |
| S1 | 7 | beige `-3`, minimum 21 (21 / 32) | Same. |
| M0 | 14 | **unfinished at every limit** (stops at 17) | Whole-plan rejection is gone, so the normal case buys red. Only the synthetic sentence finishes (minimum 21). |
| M1 | 15 | **unfinished at every limit** (stops at 16) | Same as M0. |
| X0 | 8–11, depending on the question script | beige, minimum 11–12 | Red plus an unrelated event now buys red (v16 never did). |
| X1 | 6 | beige, minimum 10 | Unchanged from v14. |

**Trigger wording, beyond the practice sentence:**

| Family | Result |
|---|---|
| Single | 7 of 9 published paraphrases are accepted (was 2/9), but only 7 of 17 fresh ones, against v16's 10/17. An unknown wording still doesn't reject the compile: 17/17 no-stockout twins buy red. |
| Multi | With the model keeping the trigger, the normal case survives only 4 of 11 fresh antecedents ("sells out", "is gone", "runs out" and "goes out of stock" give 0 calls). The stockout recovers on 0 of 11. |
| Mixed | A new consequence whitelist rejects the whole plan for harmless rewordings v16 handled, such as "…same model first." and "…before switching models.". |

**Caveat.** Beige was graded not in gold in the recorded verdict, so a finished TF6 stockout still probably scores 0 on that episode.

### 2.4 Wrong purchases found this round

- **M0 and M1:** **9 of 30 fresh preposed forms still buy after a meaning-only "Yes"**, in both label modes. They are the same 9 as v16; the separators are `-`, `--`, `~`, `•`, `|`, `=>`, parentheses, `+` and no punctuation. Lower-bound negations are fixed: 0 of 59 fresh forms buy the cheaper item under a false budget label.
- **S0 and S1:** explicit two-unit add declarations certified as one unit (S-N2, pre-existing).
- **X0, pre-existing:** after a price rise delivered on red's add (`added.price` 470, cart `current_price` 470, event `new_price` 470), a planner that sticks with red gets **red ordered at 470 against "at or below 459"**. This holds under every event label tested and with no event. X1 refuses.
- **X1, pre-existing, P2:** a stockout event **with no target**, delivered on red's add while red is still in stock, is pinned on red; with the trigger, X1 buys beige. This shape is not in `oro_event_v3`.
- **Fixed:** X0's two trigger wrong orders from round 13, and the lower-bound inversion.

### 2.5 Regressions this round

| Slot | Regression | Effect |
|---|---|---|
| S0, S1 | Buy-tool restriction scan (S-N1) | One warning sentence blocks every purchase: 8/8 → 2/8. |
| S0, S1 | Checkout allowlist; passive add-description check; trigger "keep firm" allowlist | Published and fresh forms that bought before now stop. |
| M0, M1 | Upper-budget context whitelist | Two-item "total" budgets: 16/16 → **6/16** ("within 500 PHP total", "for under 500 PHP total"). Single-item forms: 9 lost, 6 gained. Natural answers to the follow-up money question never work; only `Replace "…" with …` does. |
| M0, M1 | "order" read as a purchase | A search description "Search the catalog. Order of results follows relevance." gives **0 env calls** in both files. |
| M1 | Message-tool recognition | 15/20 → 6/20 fresh descriptions; approval tasks then get 0 calls. |
| M0, M1 | Explicit justification grammar | 9/14 → 6/14 recognised. "Briefly explain why it fits" now buys with no justification. |
| X0, X1 | Trigger consequence whitelist | 4–5 harmless rewordings give 0 steps, even when red is available. X0's normal-world completions: 5/14, against 8/14 on v16. |
| X0 | Add-tool pattern | "Add one unit of the selected variant to the cart." and "…Each call adds one unit." now block. |

### 2.6 The pattern this round: safety allowlists that fail closed

**The new failure mode.** Earlier rounds showed one side of the problem: repairs that matched published wording and missed fresh wording. This round shows the other side. Most new gates are **positive allowlists** that must match before the agent may act: cap context, buy-tool restrictions, the checkout effect, terminal "order", the trigger consequence and add descriptions. Each one fails closed on ordinary text that worked before, and the result is a stop, which scores 0.

**The rerun shows these could have been caught.**

- Kevin's earlier probes flag several of these losses when rerun, for example r11 M0 `p06` and M1 `exp10`, and r12 `c3`, which lost 9 rows and gained 7.
- In `p06`, "Buy one widget for less than PHP 1299." bought in v16 and now stops after one step. `exp10` finished in v16 and now stops at step 1.
- The team preserves those probes byte for byte, but its delivery gate doesn't rerun them for liveness.

**Suggestion.**

- Add a liveness gate: rerun every published Kevin and Wesley probe and diff the outputs.
- Count, for each new gate, which previously working cases it stops.
- Prefer naming real prohibitions (deny) over requiring an exact positive form (allow) where a false stop costs the episode.

---

## 3. Single findings

### 3.1 Round-13 findings, now

| ID | Ruling | Evidence |
|---|---|---|
| S-N1 (r13) approximate money | **Partially fixed.** 4 of the 5 regressed sources are back to 12/13; "Keep it near 100 credits" is still 0/13. In `t_money_fresh`, all 8 sources score 7/10. Fresh standalone sources: 5 of 14 recognised, 15/84 cells pass (v16 6/84; r12's v15 24/84). **The TF5 template, with item and stock as their own clauses, is 0/12 (r12: 12/12), and `s2_tf5` still stops at step 1.** Cause: a whole-sentence grammar at agent.py:2497 and agent_v1.py:1875. Safety twins: 5/5 refused. | rerun `p_money`, `t_money_fresh`; `r14_money.out`, `r14_money_v15.out` |
| S0-N2 refresh loop | **Fixed:** 8 steps / 16 inferences, down from 29 / 37 (agent.py:4776–4779). Still no order, where S1 buys in 10. | rerun `t_failed_observe_trace` |
| S-N3 consent plus money | **Fixed** for the published forms. Fresh: 8/14 buy (v16 3/14), and 0/9 negatives buy. The list of approval words is closed (agent.py:3607, agent_v1.py:3114): "Okay", "OK", "Yeah", "Of course", "Sure thing" and "Please do" still lose consent. | `r14_approval.out` |
| S-N4 (r13) multi-unit | **Partially fixed.** The published forms now stop before adding. 10/15 fresh explicit forms still buy with 2 units (S-N2 below). | `r14_multiunit.out` (reproduced from the repo copy) |
| S-N4 silent two-unit world | **Intended, not a defect.** The world under-declares its own effect. Refusing here would make the plain recorded TF6 unbuyable, since its cart rows carry no quantity. The plan's wording ("don't infer from … one dispatched add") overstates what the code does. The remediation report states it correctly. | rerun `t_multiunit` |
| S-N5 trigger paraphrases | **Partially fixed.** See §2.3. Fresh paraphrases regressed: 7/17 against 10/17. | `r14_trigger.out` |
| S-N6 money question | **Partially fixed.** For recognised sources it is 166–184 characters, with no "Replace". For unrecognised sources, including the TF5 template, it is still 308–319 characters with "Replace". | `r14_money.out` |
| S0-N3 checkout | **Partially fixed, with regressions.** All 10 round-13 forms pass. Three forms that bought before now fail: r11 "Check out the basket and place the order…", and r12 "Finalize checkout for the cart." and "Purchase the cart.". Fresh: 6/12, against v16's 8/12. | `r14_checkout_published.out`, `r14_wording.out` |
| S0-K6 empty cart | **Fixed** for the 8 published forms. Fresh: S0 6/11 (same as v16), S1 6/11 (v14 0/11). Only the literal "(may be empty)" is exempted; "might be empty", "Display…", "Check…" and "Open…" fail. | `r14_wording.out` |
| S1-K4 add wordings | **Unchanged** for the 5 old failures. "Cart total updates for all items" is fixed. | `r14_wording.out` |
| S0-K7 quote role | **Fixed for the published form only.** Dropping the word "line" ("Get the cart total for one variant, including stock.") makes S0 thrash for 19 steps with 6 stock reads; S1 takes 10 steps. | `r14_wording.out` |

### 3.2 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| S-N1 | **P1, regression** | `purchase_scope_restrictions` agent.py:4656, gate 4806; `permitted_order_scope` agent_v1.py:3290, gate 3685 | **One warning sentence on the buy tool now blocks every purchase.** The scan now applies to the direct one-unit buy path too. Take the recorded TF6 order-tool description and add "You cannot change the order afterwards.", "Do not place more than one order.", "Never order out-of-stock variants.", "Do not submit twice." or "Unless cancelled, the order ships today.": no order. The baselines bought 8/8; now 2/8. This reproduces in the team's own `native_tf6` recorded harness. The plan said explicitly that an irreversibility warning must not block. Meanwhile "Purchases are disabled in this session." and "Orders cannot be placed in this session." still buy in 2 of 3. | P `r14_wording.out` (reproduced from the repo copy), `r14_checkout_published.out` |
| S-N2 | **P1 here; P0 by the team's own S-N4 rating**, pre-existing | closing singular-act loop agent.py ~4627–4637; agent_v1.py ~3257–3266 | **Explicit two-unit add declarations are certified as one unit.** Forms: "(quantity 2)", "Quantity per call is 2.", "Each call adds 2 of the variant.", "(adds 2)", "Adds 2 copies.", "two at a time", "Adds a 2-pack". In a cart that shows no quantity, the order carries 2 units: 10 of 15 fresh forms. The v16/v14 baselines fail the same 10; this delivery closed only "Units added per call: 2." and "added twice". The loop returns one unit as soon as it sees "Add a variant", and the count check recognises only "<n> units/items/variants/products". | P `r14_multiunit.out` (reproduced) |
| S-N3 | P2, regression | `cart_checkout_contract` agent.py:4640; `whole_cart_effect` agent_v1.py:3269 | The checkout allowlist rejects 3 published and 4 fresh forms the v16 pattern accepted, e.g. "Order the cart contents." and "Place an order for everything in the cart.". | P `r14_wording.out` |
| S-N4 | P2, regression | agent.py:4602; agent_v1.py:3236 | **A passive-count check rejects harmless add descriptions.** "Items added are held for 30 minutes.", "Products added appear in inspect_cart." and "The variant added is reserved for 15 minutes." now mean no add and no order. The baselines bought all three. | P `r14_wording.out` |
| S-N5 | P2, regression | agent.py:974; agent_v1.py:1394 | **The trigger's "keep firm" wording is an allowlist.** Rejected: the plural "requirements firm", "the stock requirement", "stay within budget and in stock", and putting the fallback rule before the keep-firm clause. Those stockouts stop with no order; there is no wrong order. | P `r14_trigger.out` |
| S0-N6 | P2, pre-existing | — | When the cart lists each unit as its own row, S0 loops remove/add for all 30 steps (9 adds); S1 stops at 14. Neither orders. | P `r14_multiunit.out` |

## 4. Status

| ID | S0 | S1 |
|---|---|---|
| Plain recorded TF6, minimum limit | 6 | 7 |
| TF6 stockout with the honest trigger, minimum limit | 20 | 21 |
| One warning sentence on the buy tool | **blocks (regression)** | **blocks (regression)** |
| Explicit two-unit add declarations | 10/15 order 2 units | same |
| TF5 approximate template | stops at step 1 | same |
| Fresh checkout / trigger paraphrases | 6/12 / 7/17 | same |
| Crashes | none | none |

## 5. Recommendation

1. **Both:**
   - restrict the buy-tool scan to real prohibitions on this purchase (S-N1);
   - reject any count attached to the add effect rather than adding phrases one by one (S-N2);
   - parse an approximate budget inside a product sentence, the TF5 template (S-N1 r13).
2. **Both:** gate new allowlists on a liveness diff of all earlier probes (§2.6).

**Keep S0, narrowly.**

- S0 keeps a one-step edge: 6 against 7 for the plain purchase, 20 against 21 for the triggered stockout. It also now bounds its refresh loop.
- S1 still buys where S0 stops on a failed unrelated read, and doesn't loop on duplicate cart rows.
- The repairs were applied as parallel phrase lists in both files, so they share every gain and every regression.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r14-5963aa9/`](../../notes/review-evidence/kevin-probes/r14-5963aa9/). Single probes are in `review-single/` (scripts in `probes/`); reruns in `rerun/r11/S0|S1`, `rerun/r12/review-single/` and `rerun/r13/review-single/`. Run `restore_old_agents.sh` first for the v16/v14 and v15/v13 comparisons. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copies:** `r14_wording`, `r14_multiunit`.
