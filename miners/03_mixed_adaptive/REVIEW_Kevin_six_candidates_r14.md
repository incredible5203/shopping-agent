# Review of the R13-remediated six candidates, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Kevin, round 14)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v17`, 532,194 bytes, `de20e9ac99a0…` | `mixed_adaptive.transaction_workflow.v15`, 274,585 bytes, `8c4d27677bc5…` |
| Delivery | [six-candidate-r13-remediation.md](../../notes/six-candidate-r13-remediation.md); sources `c50641a`, primary build `9a35eed`, delivery `5963aa9` | |
| Previous review | [REVIEW_Kevin_six_candidates_r13.md](REVIEW_Kevin_six_candidates_r13.md); team response [kevin-r13-feedback.md](../../notes/kevin-r13-feedback.md) | |
| Date | 2026-12-06 | |

**Method.**

1. Every earlier Kevin probe was rerun unchanged on `5963aa9`: 261 runs, all exiting 0.
2. The `11fa34d..5963aa9` diff was read, and fresh probes compare against the `11fa34d` copies.
3. The team's method corrections are applied:
   - every event twin asserts the step on which its event was delivered;
   - every read twin asserts that the read happened;
   - every step limit 1–30 is swept.
4. No exception escaped in any run.

- P = run, C = code reading.
- No network, paid inference or practice run.

---

## 1. Summary

- **Fixed:**
  - **X0-N1, misattributed event.** Red's stock stays true after a QX9 event delivered at step 8, and the plain red purchase completes in 9 steps; v16 never finished at any limit.
  - **X0-N2, unopened visible rival.** This generalises: a colourless title, a rival visible only in `filter`, and the round-13 shape all block, where v16 bought beige in all three.
  - **MIXED-N3, duplicate money question,** in both files.
- **New regression, both files:** the trigger's **consequence** must now fully match a short whitelist.
  - Harmless rewordings v16/v14 handled now reject the whole plan at 0 steps, even when red is available: "…same model first.", "…before switching models.", "keep my budget…".
  - X0's normal-world completions: 5/14, against 8/14 on v16.
- **Pre-existing wrong orders found:**
  - **X0:** after a price rise delivered on red's add, red is ordered at 470 against "at or below 459" if the planner sticks with red. X1 refuses.
  - **X1, P2:** a targetless stockout event is pinned on the item just added.
- **Most other repairs match the round-13 probe wording only:** money answers, refusals, nulls and envelopes.
- **Recommendation:** **X1**, marginally, as in round 13. Fix the consequence whitelist in both before racing either.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` passes:

  | | Primary | SHA-256 | Bytes (Δ r13) | Alternative | SHA-256 | Bytes (Δ r13) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v17` | `96ba33047bee…` | 373,193 (+7,465) | `obligation_graph.v15` | `ddeeb40e8f3d…` | 304,173 (+8,217) |
  | Multi | `constraint_table.v17` | `8367b69d5cc2…` | 378,568 (+19,911) | `basket_frontier.v15` | `332806a804b8…` | 296,009 (+21,828) |
  | Mixed | `orchestrator.v17` | `de20e9ac99a0…` | 532,194 (+11,062) | `transaction_workflow.v15` | `8c4d27677bc5…` | 274,585 (+4,037) |

- **Size since the six-candidate delivery:** X1 is now 3.27× and X0 1.39× their 12-04 size.
- **The team's suite** passed 15,839 tests.
- **The frozen matrix:** unchanged for X0/X1. Its 12 gains are a single synthetic multi case.

### 2.2 Corrections from the team, accepted

- **The round-13 X1 event twin** added beige directly, so the QX9 event never arrived; it was not event-ingestion evidence.
- **The cited X1 MIXED-N7 script** never performed the read.
- **X0-N1's debug fixture** allowed a two-line checkout that the real tool rejects. The team's fresh one-line control still bought beige wrongly on v16, and v17 refuses it.

This round's twins assert delivery and reads explicitly.

### 2.3 TF6, recorded shape, every limit 1–30

Results use the honest practice trigger.

| Slot | Plain red | Stockout | Red + unrelated event (delivery asserted) |
|---|---|---|---|
| X0, script asks about all 3 products | 9 steps, minimum 11 | beige, 11 steps, minimum 11 | 9 steps, minimum 11 (v16: never) |
| X0, script asks about the selected product only | 7 steps, minimum 8 | beige, 10 steps, minimum 12 | 7 steps, minimum 8 |
| X1 | 7 steps, minimum 6 (skips views at 6) | beige, 10 steps, minimum 10 | buys red, 7 steps, minimum 6 |
| S0 / S1 | minimum 6 / 7 | beige, minimum 20 / 21 | — |
| M0 / M1 | minimum 14 / 15 | **never** | buys red |

- **Below X0's minimum,** its step reserve withholds a planned question, and the scripted harness then spends steps on empty searches.
- **X1 is identical to v14.**
- **Caveat:** beige was graded not in gold in the recorded verdict.

### 2.4 Wrong purchases found this round

- **X0:** X0-N2 below, pre-existing and conditional.
- **X1:** X1-N3 below, pre-existing; the shape is outside `oro_event_v3`.
- **M0 and M1:** 9 of 30 fresh preposed forms buy after a meaning-only "Yes" (multi review).
- **S0 and S1:** explicit two-unit add declarations are certified as one unit (single review).

### 2.5 Regressions this round

| Slot | Regression |
|---|---|
| S0, S1 | One warning sentence on the buy tool blocks every purchase (8/8 → 2/8). |
| M0, M1 | Two-item "total" budgets 16/16 → 6/16; "Order of results…" in a search description gives 0 env calls. |
| **X0, X1** | The trigger consequence whitelist (MIXED-N1). |
| **X0** | Two add-tool descriptions; every search row must be opened before a fallback (X0-N5, intended). |

### 2.6 The pattern this round: safety allowlists that fail closed

**The failure mode.** Most new gates across the families are positive allowlists: here, the trigger consequence and the single-unit add pattern. They fail closed on ordinary wording that worked before, and the result is a stop.

**The rerun shows these were catchable.** Kevin's earlier probes flag several of these losses when rerun, and the team preserves those probes but doesn't rerun them as a liveness gate.

**Suggestion.** Rerun and diff every published Kevin and Wesley probe before delivery, and count, for each new gate, which previously working cases it stops.

---

## 3. Mixed findings

### 3.1 Round-13 findings, now

| Finding | X0 | X1 | Evidence |
|---|---|---|---|
| X0-N1 misattributed event | **Fixed.** Delivery asserted at step 8; red stays true and h3-r becomes false. The plain red purchase completes in 9 steps. With the team's one-line control, v16 bought beige and v17 refuses. The round-13 debug fixture is now mainly blocked by the new cart-reconciliation guard (agent.py:6298), so it isn't event evidence. | n/a | `t0_tf6_sweep.out`, `t0_n1_oneline.out` (reproduced from the repo copy) |
| X0-N2 unopened visible rival | **Fixed, and generalises.** An opened out-of-stock rival still buys, which is correct. | safe (unchanged) | `t0_rivals.out` |
| MIXED-N3 duplicate money question | **Fixed:** one question, and it buys for 459 and 470 answers | **Fixed** | rerun `t_dupmoney_*` |
| MIXED-N4 trigger wording | **Partially fixed, and regressed for consequences** (MIXED-N1) | same | `t_trig.out` (reproduced) |
| X0-N5 (r13) add-tool descriptions | **Partially fixed.** The 4 reported now recover. Fresh positives: 6/14, against 4/14 on v16; 4/4 negatives blocked. Two regressions (X0-N4). | n/a | `t0_desc.out` |
| X1-N6 must open every row | n/a | **Unchanged.** Opening only the BL22B rows never finishes; opening all rows needs a limit of 17. | `t1_rich_sweep.out` |
| MIXED-N7 loss first seen by a read | Pre-add read: unchanged (stops). A post-add read with a target now buys beige. | Unchanged. The new twin asserts the event on the pre-add read (step 6); stops in v14 and v15. | `t1_read_loss.out`, `t0_events.out` (E4d) |
| MIXED-N8′ ranges / refusals / questions | **Partially fixed, fitted.** The exact round-13 forms pass. 7 fresh positive answers buy 0/7 under "around 30 credits" in both engines and all 4 configurations: ranges with ", please", "Somewhere between", "Anywhere from", "25-32", "Max 32", "I can go up to 32", "Keep it under 33". The 7 that pass also passed on v16. "for about / roughly 30 credits" source wordings: 0/14 in both versions. Fresh refusals: X0 2/10, X1 1/10. The membership label and JSON qualifiers are fixed. "Do you withdraw exactly these unresolved arguments 'Yup'…" is still asked. | same | `t_around_fresh.out`, `t_around_fresh_old.out`, `t_retain_fresh.out` |
| Envelopes | The leak of envelope JSON to the shopper is fixed. Fresh harmless keys still block, unless a non-public `response_schema` describes them as "transport/delivery metadata". | still blocks | reruns `t_env_*` |
| Optional nulls | The 13 enumerated fields are fixed. 5 fresh fields still reject null in v16 and v17: `semantic_updates`, `rule_corrections`, `procedure_updates`, `procedure_drops`, `binding_questions`. | n/a | `t0_null.out` |

### 3.2 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| MIXED-N1 | **P1, regression, both** | agent.py:3104; agent_v1.py:1024 | **The trigger's consequence must fully match a short whitelist, or the plan is rejected at compile with 0 steps.** Rejected now, though v16/v14 bought in both the normal and stockout worlds: "…same model first.", "…firm and try another…" (no semicolon), "keep my budget…", "…before switching models.", and "I strongly prefer the red BL22B, but if that exact…". Of 5 fresh antecedents, 2 keep normal work ("If the red BL22B sells out", "If it disappears"); "is no longer available", "runs out" and "In case…" still give 0 steps. X0's normal-world completions: 5/14 against 8/14 on v16; X1 shows the same pattern. | P `t_trig.out` (reproduced from the repo copy, run once per engine/version pair) |
| X0-N2 | **P1, conditional wrong order, pre-existing** | agent.py:4532 | **A price rise is ignored.** The recorded add shape carries `added.price` 470, cart `current_price` 470 and event `new_price` 470, against "at or below 459 PHP". If the planner sticks with red, X0 orders it at 470, in v16 and v17, under every label tested (`price_change`, `price_increase`, `price_spike`, `repriced`, no event). X0's belief stays at 459: it ignores `added`/`current_price`, and those labels miss its regex. An `inspect_stock` after the add prevents it. X1 refuses. | P `t0_price.out` (reproduced, `new v16`), `t0_price2.out` |
| X1-N3 | P2, wrong order, pre-existing | agent_v1.py:2482, 3180 | **A targetless stockout event is pinned on the acted item.** The event is delivered on red's add while red is still in stock (the cart line says `in_stock: true`). With the trigger, X1 then buys beige, in v14 and v15. This contradicts the team's "missing target must not authorize the loss shortcut". The shape is not in `oro_event_v3`. X0 v17 stays safe, and recovers once products are re-viewed. | P `t1_events.out` (E2/E2f) |
| X0-N4 | P2, regression | `single_unit_operation`, agent.py:6067/6077 | "Add one unit of the selected variant to the cart." and "Add the given variant to the cart. Each call adds one unit." bought on v16, and now block every add. | P `t0_desc.out` |
| X0-N5 | P2, liveness, intended | agent.py:3156/3166 | On the 10-row recorded-like catalogue, X0 must now open every search row before any fallback. Opening only the BL22B rows never finishes (v16 bought at limit 17); opening all rows needs limit 23. X1 already behaved this way. | P `t0_rich_sweep.out` |
| MIXED-N6 | P2, both, non-public field | agent.py:17; agent_v1.py:391 | If the message tool declares a non-object `response_schema` (e.g. `{type:"string"}`), every reply is discarded. v16/v14 bought. | P `t0_schema.out`, `t1_schema.out` |
| MIXED-N7 | P2 | — | **X0:** an event with its own `id`/`code`, or with no target, wipes attribute validity. X0 recovers only after re-viewing products (+3 steps), whereas v16 recovered from a stock-only re-read. **X0:** an event on `view` is flattened into product attributes, so it asks "requirement for contract version?". **Both:** a `market_event` alongside a message reply blocks the episode (envelope). | P `t0_events*.out` |

## 4. Status

| ID | X0 | X1 |
|---|---|---|
| Misattributed event / unopened rival (round 13) | fixed / fixed | n/a / safe |
| Duplicate "around N" question | fixed | fixed |
| Trigger consequence rewording | **0 steps (regression)** | **0 steps (regression)** |
| Price rise on the add (recorded shape) | **orders at 470 if the planner insists** | refuses |
| Targetless stockout event | safe | **buys beige with the trigger** |
| TF6 stockout, honest practice trigger | beige, minimum 11–12 | beige, minimum 10 |

## 5. Recommendation

1. **Both:**
   - accept any consequence that states the same tier order, or treat an unrecognised consequence as no trigger, rather than rejecting the plan (MIXED-N1);
   - accept fresh money and range answers.
2. **X0:**
   - read `added.price`, cart `current_price` and any event `new_price` as price freshness, whatever the event's `kind` (X0-N2);
   - restore the two add descriptions (X0-N4).
3. **X1:** never pin a targetless event on the acted item (X1-N3).

**X1, marginally.**

- X0's X0-N2 needs only a plausible price event, and X0 adds two add-tool regressions plus the open-every-row cost.
- X1's wrong order needs an event shape outside `oro_event_v3`.
- Both share MIXED-N1.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r14-5963aa9/review-mixed/`](../../notes/review-evidence/kevin-probes/r14-5963aa9/review-mixed/).
  - `t0_price.py` takes `new v16`.
  - Run `t_trig.py` once per pair: `x0:new`, `x0:v16`, `x1:new`, `x1:v14`.
  - Reruns are in `rerun/r11/X0|X1`, `rerun/r12/review-mixed/` and `rerun/r13/review-mixed/probes/`.
  - Run `restore_old_agents.sh` first. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copies:** `t_trig` (all four pairs), `t0_price new v16`, `t0_n1_oneline`.
