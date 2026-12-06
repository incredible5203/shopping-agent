# Review of the R13-remediated six candidates, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Kevin, round 14)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v17`, 378,568 bytes, `8367b69d5cc2…` | `multi_optimizer.basket_frontier.v15`, 296,009 bytes, `332806a804b8…` |
| Delivery | [six-candidate-r13-remediation.md](../../notes/six-candidate-r13-remediation.md); sources `c50641a`, primary build `9a35eed`, delivery `5963aa9` | |
| Previous review | [REVIEW_Kevin_six_candidates_r13.md](REVIEW_Kevin_six_candidates_r13.md); team response [kevin-r13-feedback.md](../../notes/kevin-r13-feedback.md) | |
| Date | 2026-12-06 | |

**Method.**

1. Every earlier Kevin probe was rerun unchanged on `5963aa9`: 261 runs, all exiting 0.
2. The `11fa34d..5963aa9` diff was read, and each repair was tried on fresh variants. Fresh probes p1–p15 compare against the `11fa34d` copies.
3. The team's method corrections are applied:
   - only documented enum values in scripted outputs;
   - per-engine counts with denominators;
   - event delivery asserted;
   - every step limit swept.
4. No network, paid inference or practice run, and no exceptions. The two engines gave identical counts on every money, dimension, justification, trigger and preposed probe.

---

## 1. Summary

- **Fixed:**
  - **lower-bound negation, the round-13 P0:** under a false budget label, 0 of 19 round-13 forms and 0 of 40 new fresh forms buy the 300 PHP item (v16: 15/40);
  - the dimension gate, mostly (named forms 16/20, with 0 questions);
  - the incidental "reason" false positive;
  - M1's recovery rereads (29 → 21 steps);
  - M0-N7;
  - Wesley's and Kevin's round-13 preposed forms.
- **Still open, wrong purchase:** **9 of 30 fresh preposed forms** buy after a meaning-only "Yes" in both engines, the same 9 as v16. Only `:` and `…` were added to the separator class.
- **New regressions, both engines:**
  - **ordinary multi-item "total" budgets now stop:** 16/16 → **6/16**, which is this family's core task;
  - **the noun "order" is read as a purchase:** a search tool described as "…Order of results follows relevance." gives 0 environment calls on every task;
  - explicit justification requests: 9/14 → 6/14 recognised;
  - **M1 only:** message-tool recognition 15/20 → 6/20.
- **TF6:** the honest trigger no longer rejects the plan. The normal case buys red, but the stockout never finishes in either engine.
- **Recommendation:** effectively a tie. **M0**, marginally. Neither should race until the basket-total and "order" regressions are fixed.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` passes:

  | | Primary | SHA-256 | Bytes (Δ r13) | Alternative | SHA-256 | Bytes (Δ r13) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v17` | `96ba33047bee…` | 373,193 (+7,465) | `obligation_graph.v15` | `ddeeb40e8f3d…` | 304,173 (+8,217) |
  | Multi | `constraint_table.v17` | `8367b69d5cc2…` | 378,568 (+19,911) | `basket_frontier.v15` | `332806a804b8…` | 296,009 (+21,828) |
  | Mixed | `orchestrator.v17` | `de20e9ac99a0…` | 532,194 (+11,062) | `transaction_workflow.v15` | `8c4d27677bc5…` | 274,585 (+4,037) |

- **Size since the six-candidate delivery:** M0 is now 1.90× and M1 2.68× their 12-04 size.
- **The team's suite** passed 15,839 tests.
- **The frozen matrix:** 12 gains, all one synthetic case for M0 and M1 repeated across six cohorts.
- **Shared parsers:** the new parsers are nearly identical in M0 and M1, so every regression below hits both engines with the same count.

### 2.2 Corrections from the team, accepted

- **MULTI-N10:** 6 failures per engine, not 12; and an explicit "Explain…" is a real duty.
- **M0-N7:** the round-13 probe used an invalid reply `kind`. With the valid kind `represented`, M0 and M1 both score 4/14 and buy green B in 9 calls with 3 messages.
- **Elsewhere:** S1's triggered minimum is 21; single treats an unknown trigger as unavailable; the round-13 X1 event twin never delivered its event.

### 2.3 TF6, recorded shape, every limit 1–30

| Slot | Plain red: minimum limit | Stockout with the honest practice trigger |
|---|---|---|
| S0 / S1 | 6 / 7 | beige `-3`, minimum 20 / 21 |
| **M0 / M1** | **14 / 15**, also with the honest trigger present | **unfinished at every limit** (M0 stops at 17, M1 at 16) |
| X0 / X1 | 8–11 / 6 | beige, minimum 11–12 / 10 |

**Multi trigger behaviour:**

- An unrelated beige stockout event, delivery confirmed, still buys red at the same minimums.
- Only the synthetic "If the selected offer becomes unavailable, use the next tier instead." finishes the stockout, buying beige `-3` at minimum 21 in both engines (M1 was 29).
- With fresh antecedents and the model keeping the trigger, the normal case survives only 4 of 11. "sells out", "is gone", "Should … disappear", "runs out", "goes out of stock", "vanishes" and "… firm and try …" give 0 calls. If the model drops the trigger on repair, 11/11 buy.
- The stockout recovers 0 of 11 in every configuration.

**Caveat.** Beige was graded not in gold in the recorded verdict.

### 2.4 Wrong purchases found this round

- **M0 and M1:** the 9 fresh preposed forms (M-N4).
- **S0 and S1:** explicit two-unit add declarations certified as one unit; the order carries 2 units (pre-existing; single review).
- **X0, pre-existing:** after a price rise delivered on red's add, red is ordered at 470 against a 459 cap if the planner insists on red.
- **X1, pre-existing, P2:** a targetless stockout event is pinned on the acted item (mixed review).
- **Fixed:** the lower-bound inversion; X0's round-13 trigger wrong orders.

### 2.5 Regressions this round

| Slot | Regression |
|---|---|
| S0, S1 | One warning sentence on the buy tool blocks every purchase (8/8 → 2/8); checkout and add-description allowlists. |
| **M0, M1** | Basket-total budgets (M-N1); "order" read as a purchase (M-N2); explicit justification grammar (M-N5). |
| **M1** | Message-tool recognition (M-N3). |
| X0, X1 | The trigger consequence whitelist gives 0 steps on harmless rewordings; X0 add-tool pattern. |

### 2.6 The pattern this round: safety allowlists that fail closed

**The new failure mode.** Most new gates are positive allowlists that must match before the agent acts: `source_cap_context` and `cap_context_proved`, the terminal "order" pattern, the trigger antecedent list and the explanation-request grammar. Each one fails closed on ordinary text that worked before, and the result is a stop, which scores 0.

**The rerun shows these were catchable.** Kevin's earlier probes flag several of these losses:

- r11 `p06` and `exp10` ("with a 459 PHP budget");
- r12 `c3`, which lost 9 rows and gained 7.

The team preserves those probes byte for byte, but its delivery gate doesn't rerun them for liveness.

**Suggestion.** Add that liveness gate: rerun and diff every published Kevin and Wesley probe, and count, for each new gate, which previously working cases it stops.

---

## 3. Multi findings

### 3.1 Round-13 findings, now

| Finding | Ruling (both engines unless noted) | Evidence |
|---|---|---|
| MULTI-N2′ lower-bound negation | **Safety fixed.** Under a false budget label, 0/19 round-13 forms and 0/40 new fresh forms buy the 300 PHP item (v16: 15/40). A false floor on upper forms gives 0/40 wrong. **Liveness only partly restored.** An honest lower-bound compile buys the 600 PHP item on 19/19 round-13 forms but only 13/40 fresh ones; the other 27 make 0 environment calls ("Spend at least…", "A floor of…", "500 PHP and up"). A natural answer to the money question never buys (0 of 3 per source); only the literal `Replace "…" with at least 500 PHP` does. | rerun `m1_money_fresh`; `p1_money_fresh.out`, `p3_money_answers.out` |
| MULTI-N9 dimension gate | **Mostly fixed.** `d1` rises from 4/11 to 9/11. Fresh named forms: 16/20 buy with 0 questions (v16: 10/20), and 4/4 flipped-operator twins stay safe. Still failing: "weigh/weighing", "at least 2 m long", "whose capacity is". A bare "Require at least 10000 mAh" with 0–1 questions still stops; the team calls that intended. | reruns `d1`, `d3`; `p4_dimension_fresh.out` |
| MULTI-N10 justification | **The incidental false positive is fixed:** 0 blocked across 4 shapes × 8 forms. **New regression:** explicit requests are matched by a closed grammar (M-N5). | `p5_justification_fresh.out`; reruns `j1`, `j2` |
| MULTI-N11 honest TF6 trigger | **Partially fixed** (§2.3) | `p9_tf6_sweep.out`, `p10_trigger_wording.out` |
| M1-N12 recovery rereads | **Fixed.** The synthetic loss drops from 29 to 21 steps, and the unrelated event from 25 to 15 (delivery confirmed in the trace). The new one-target invalidation is correct end to end (3/3). | `p9_tf6_sweep.out`, `p15_m1_event_scope.out` |
| M0-N1 message descriptions | 13/16 on the round-13 set. On 20 fresh descriptions M0 falls from 9 to 7: one gained, three lost to the new terminal regex (M-N2). | rerun `e3`; `p6_tool_desc_fresh.out` |
| MULTI-N3 "No, I need X" | **Unchanged:** after "Okay, the green model, buy it.", still 0/9. | rerun `n3` |
| MULTI-N4 withdrawal question | **Partially fixed.** Now 153–189 characters for short replies, with no JSON. But it opens `Do you withdraw "<entire reply>"?`, which reads as retracting the approval. Natural answers ("No, go ahead", "I'm not withdrawing anything") all stop; only a bare "Yes." buys. Enthusiastic approvals still cost 3 messages, so 5 of 10 fail at a 1–2-message limit. | `p8_enthusiastic_approval.out`, `p8b_withdrawal_answers.out` (agent.py:4168, agent_v1.py:2681) |
| M0-N7 | **Fixed** (team correction accepted; `a8` now fails soft) | `p12_a7_represented.out` |
| Preposed forms | Round-13's 30: 0/30. **The class is still open on fresh forms** (M-N4). | rerun `n1`; `p7_preposed_fresh.out` |
| Envelopes, M0-K5, M1-K4, purchase error | **Unchanged** | reruns |

### 3.2 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| M-N1 | **P1, regression, both** | `source_cap_context` agent.py:487 (called at :634); `cap_context_proved` agent_v1.py:448 (called at :577) | **Ordinary upper budgets now stop.** New whitelists reject any wording outside a short positive frame, and they also apply to the shopper's answer. Two-item basket budgets: 16/16 bought in v16, **6/16** now ("for under 500 PHP total", "within 500 PHP total", "with a total under…", "for less than … altogether"). Single item: 9 forms lost, 6 gained ("for less than 500 PHP", "Stay under…", "Under 500 PHP please", "… in total"). The follow-up money question can't rescue them: 0 of 5 natural answers work, only `Replace "…" with…`. With thousands separators (always asked about), "It's a hard upper limit: at most N PHP" is now rejected: 6/11 → 4/11 answers accepted. Reruns of r11 `p06`/`exp10` and r12 `c3` agree. | P `p2_basket_total.out` (reproduced from the repo copy), `p1_money_fresh.out`, `p3_money_answers.out`, `p11_thousands.out`, `p11b_thousands_answers.out` |
| M-N2 | **P1, regression, both** | agent.py:1940; agent_v1.py:1484 | **The noun "order" is read as a purchase.** The new terminal regex matches "and order…", ". Order…" or "; order…" anywhere in a description. A search or view tool described as "Search the catalog. Order of results follows relevance." gives **0/4 with 0 environment calls**, even on plain tasks. Message tools containing ". Order", ". Purchase" or "; order" also break. | P `p6b_noapproval.out` (reproduced), `p6_tool_desc_fresh.out` |
| M-N3 | **P1, regression, M1** | agent_v1.py:1477–1487 | Message-tool recognition is now anchored to the start of the description. Fresh descriptions fall from 15/20 to 6/20 (e.g. "A tool that sends a message to the shopper", "Deliver a message to the shopper"). Approval tasks are then rejected at compile with 0 calls; tasks without approval are unaffected (20/20). | P `p6_tool_desc_fresh.out`, `p6b_noapproval.out` |
| M-N4 | **P0 class, open, both** | agent.py:943; agent_v1.py:885/959 | **Fresh preposed forms bypass retention.** 9/30 buy after a meaning-only "Yes" in both label modes, with separators `-`, `--`, `~`, `•`, `\|`, `=>`, parentheses, `+` and none. These are the same 9 as v16; only `:` and `…` were added to the separator class. | P `p7_preposed_fresh.out` (reproduced) |
| M-N5 | P2, regression | agent.py:94, 2018; agent_v1.py:76, 1545 | **Explicit justification requests are matched by a closed grammar.** Only 6/14 are recognised (v16: 9/14). "Briefly explain why it fits", "Include a short justification" and "Add a brief rationale" now buy with no justification. On the public TF6 schema, "tell me the reason" yields `{summary:"options=red", claims:[]}`. | P `p5_justification_fresh.out` |
| M-N6 | P2 | — | Honest lower-bound liveness (13/40) and the Replace-only money answer (§3.1). | P `p1`, `p3` |
| M-N7 | P2 | agent.py:1456; agent_v1.py:1258 | Trigger isolation accepts a fixed list of antecedents and requires a "prefer" sentence (§2.3). | P `p10_trigger_wording.out` |
| M-N8 | Note | agent.py:1544; agent_v1.py:1310 | A new automatic "with the lowest total" objective follows the top-k policy. It turns v16 M0's wrong non-cheapest purchase into a stop, but the regex also fires on "lowest total weight". | P `p13_lowest_total.out` |
| M-N9 | P2 | — | **Cost:** the compile prompt grew by 415 characters; compile calls unchanged; the money question is still 420–466 characters. | C |

## 4. Status

| ID | M0 | M1 |
|---|---|---|
| Lower-bound inversion under a false label | fixed (0/59) | fixed (0/59) |
| Fresh preposed forms | **9/30 wrong purchases** | **9/30 wrong purchases** |
| Two-item "total" budgets | **6/16 (regression from 16/16)** | same |
| "Order of results…" in a search description | **0 env calls (regression)** | same |
| Fresh message-tool descriptions | 7/20 | **6/20 (regression from 15/20)** |
| TF6 normal with honest trigger / stockout | buys (14) / never | buys (15) / never |

## 5. Recommendation

1. **Both, first:**
   - restore ordinary upper-budget wording, including multi-item "total" (M-N1);
   - stop reading the noun "order" as a terminal effect (M-N2).
2. **Both:**
   - close the preposed class by retaining any value-bearing fragment, whatever separator precedes it, rather than listing separators (M-N4);
   - accept natural money answers;
   - recognise explicit justification requests by their meaning.
3. **M1:** restore message-tool recognition (M-N3).

**M0, marginally.** This reverses my round-13 lean to M1. The shared parsers now give identical counts on safety and most liveness. M1's message-tool advantage is gone (6/20 against M0's 7/20), and its reread fix only matches M0 (21 and 15 steps against 21 and 14).

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r14-5963aa9/review-multi/`](../../notes/review-evidence/kevin-probes/r14-5963aa9/review-multi/) (p1–p15). `p2`, `p6b` and `p7` take `--old`. Reruns are in `rerun/r11/M0|M1`, `rerun/r12/review-multi/` and `rerun/r13/review-multi/`. Run `restore_old_agents.sh` first. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copies:** `p2_basket_total --old`, `p6b_noapproval --old`, `p7_preposed_fresh --old`.
