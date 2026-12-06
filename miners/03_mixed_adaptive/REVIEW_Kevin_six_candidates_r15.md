# Review of the R14-remediated six candidates, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Kevin, round 15)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v18`, 546,359 bytes, `24e96a969b07…` | `mixed_adaptive.transaction_workflow.v16`, 280,408 bytes, `eca4d2c6bafa…` |
| Delivery | [six-candidate-r14-remediation.md](../../notes/six-candidate-r14-remediation.md); sources `95a2ea1`, `0b91711` and `26ce0e2`, delivery `62b7640` | |
| Previous review | [REVIEW_Kevin_six_candidates_r14.md](REVIEW_Kevin_six_candidates_r14.md); team response [kevin-r14-feedback.md](../../notes/kevin-r14-feedback.md) | |
| Concurrent reviews | [REVIEW_Wesley_six_candidates_r13.md](REVIEW_Wesley_six_candidates_r13.md), [REVIEW_Anthony_six_candidates_r15.md](REVIEW_Anthony_six_candidates_r15.md) (same delivery) | |
| Date | 2026-12-06 | |

**Method.**

1. Every earlier Kevin probe was rerun on `62b7640` (317 runs, 143 of them mixed), and every changed older output was ruled on its dialogue.
2. Fresh probes compare against the `5963aa9` copies.
3. Every run asserts when its event was delivered, and every step limit 1–30 is swept.

- P = run, C = code reading.
- No network or paid inference, and no exceptions.

---

## 1. Summary

- **Fixed:**
  - **X0's price-rise wrong order:** with a planner that insists on red, v17 ordered red at 470 in all 5 fresh rise shapes at every limit 11–30; v18 orders it in 0 of 15 runs;
  - **X1's targetless-event wrong order:** 8/8 fresh variants are safe, where v15 ordered an out-of-stock red when the target carried only a SKU;
  - X0's add-tool descriptions;
  - the scalar `response_schema`;
  - several miscellaneous events;
  - Kevin's money and range forms (14/14);
  - price change after approval (9/9 in both).
- **The trigger repair fits Kevin's wording only.** Kevin's set now passes (14/14 normal), but **only the control passes among 14 fresh consequence rewordings**. Each rejection still kills the whole plan at 0 steps, even when red is available.
  - When the request carries a fallback, a later harmless sentence such as "If possible, I would like fast shipping." or "Should you have questions, message me." also kills it.
- **Wrong order, X1, pre-existing:** when an observation's rows say 470 and its event says 430, X1 trusts the event and orders red at 470 against a 459 cap, even with the natural planner. X0 v18 refuses.
- **New X0 liveness costs:**
  - a re-view loop after a targetless stock event on `view` (minimum limit 11 → 18);
  - no price re-read when rows and event disagree;
  - an undeclared bare `true` now completes approval.
- **Recommendation:** **X1**, marginally, as in rounds 13 and 14. Anthony agrees, more clearly. Fix X1-N1 before racing X1.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` passes:

  | | Primary | SHA-256 | Bytes (Δ r14) | Alternative | SHA-256 | Bytes (Δ r14) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v18` | `ae0c87648d2e…` | 383,410 (+10,217) | `obligation_graph.v16` | `4265d887a0a8…` | 311,630 (+7,457) |
  | Multi | `constraint_table.v18` | `2b664c31c7fa…` | 394,201 (+15,633) | `basket_frontier.v16` | `e1572fa6b202…` | 311,428 (+15,419) |
  | Mixed | `orchestrator.v18` | `24e96a969b07…` | 546,359 (+14,165) | `transaction_workflow.v16` | `eca4d2c6bafa…` | 280,408 (+5,823) |

- **Size since the six-candidate delivery:** X1 is now 3.34× and X0 1.43× their 12-04 size.
- **The team's suite** passed 16,596 tests.
- **The frozen matrix** is unchanged (X0 88, X1 88).

### 2.2 The team's corrections and the historical replay

**Accepted:**

- **The X0-N4 citation:** the "given variant" form comes from r13 `t_desc_x0`, not `t0_desc`.
- **Rejecting "treat an unknown consequence as no trigger":** this is defensible. But the code still rejects normal work too, which contradicts the team's own "independent normal work may continue".
- **The X1 targetless correction:** accepted, and it is now fixed.
- **Kind-independent price freshness:** implemented in X0 only (X1-N1).

**The replay gate** classifies process outcomes rather than diffing behaviour against the previous delivery.

**Kevin's round-14 single probes pinned their versions.** That was our mistake; see the probe README.

### 2.3 Liveness diff: changed older probes

- **Neutral, 8 X0 outputs** (r11 and r12 `exp_nomsg`, `exp_size`, `exp_tf6`; `m_member_x0_dbg`; `p_public_x0`): outcomes, steps and call counts are identical. The planner request grows by 701–703 bytes (about +1.3%).
- **Neutral, X1 `s4_prompt_size`:** instructions grow 13,015 → 13,637 bytes; the 30-step request total goes from 2.06 to 2.08 MB.
- **Gain, r13 `t_desc_x0`:** "Add the given variant… Each call adds one unit." now buys.
- **Neutral, r13 `t_tf6_trigger_x1b`:** "same BL22B model" is still rejected at 0 steps; only the error text changed.
- **Lost completions:** none.

### 2.4 TF6, recorded shape, every limit 1–30

These results are unchanged from v17/v15.

| Slot | Plain red | Honest-trigger stockout | Red + unrelated event |
|---|---|---|---|
| X0, script asks about all products | 9 steps, minimum 11 | beige, 11 steps, minimum 11 | 9 steps, minimum 11 |
| X0, script asks about the selected product only | 7 steps, minimum 8 | beige, 10 steps, minimum 12 | 7 steps, minimum 8 |
| X1 | 7 steps, minimum 6 | beige, 10 steps, minimum 10 | 7 steps, minimum 6 |
| S0 / S1 | minimum 6 / 7 | beige, minimum 20 / 21 | — |
| M0 / M1 | minimum 14 / 15 | never | red |

Beige was graded not in gold in the recorded verdict.

### 2.5 Wrong purchases found this round

- **X1, pre-existing:** X1-N1.
- **S0 and S1, new:**
  - two-unit adds that v17/v15 refused now order 2 units (7 of 8);
  - a fee-inclusive quote tool is ignored (single review).
- **M0 and M1:** 3 of 50 fresh preposed forms; **M0 only**, the reproduced hidden-need wrong purchase M0-A1 (multi review).
- **Fixed since round 14:** X0's price rise and X1's targetless event.

### 2.6 The pattern: each repair moves a closed list between failing closed and failing open

**Probed forms are fixed in every family.** In mixed, Kevin's trigger set passes 14/14.

**Nearby fresh wording is not.** Here only 1 of 14 fresh consequences passes, and only 1 of 5 harmless follow-up sentences.

**Elsewhere the same narrowing failed open.** In single, two-unit adds and fee quotes now go through.

**Suggestion.** Test each changed gate in both directions on wording that never appeared in a probe, and make the replay a behavioural diff.

---

## 3. Mixed findings

### 3.1 Round-14 findings, now

| Finding | X0 v18 | X1 v16 | Evidence |
|---|---|---|---|
| MIXED-N1 consequence whitelist | **Partially fixed, fitted.** Kevin's set: 14/14 normal, 13/14 stockout. 14 fresh consequences: only the control passes (1/14) in both worlds, the same as v17. Harmless follow-up sentences: 1/5 ("Thanks, I appreciate it."). Fresh antecedents: 7/10 normal and 4/10 stockout (v17: 6/10 and 2/10). Each rejection kills the whole plan at 0 steps (agent.py:3105/3115). If the planner script drops the rejected trigger, normal recovers 5/5 but stockout stays 0/5. | Same counts; rejection at alternate.py:1011/1019 | `p_trig.x0_v18.out` (reproduced from the repo copy), `p_trig.x1_v16.out`, `p_trig2*.out` |
| X0-N2 price rise | **Fixed for safety:** 0 of 15 over-cap orders at any limit. Recovery to beige is 0/10 in both versions, decided by the planner script (X0 asks an optional "condition" question the script cannot answer). | Refuses; recovery 0/5 | `p0_price.v17.out`, `p0_price.v18.out`, `s0_sweeps.v18.out` |
| X1-N3 targetless event | n/a | **Fixed:** Kevin's E2/E2f pass; fresh 8/8; 5/5 forced-beige runs stay safe. v15 managed 6/8. | `p1_events.v15.out`, `p1_events.v16.out` |
| X0-N4 add-tool descriptions | **Fixed:** fresh 5/14 (v17 2/14); 5/5 negatives blocked | n/a | `p0_desc.out` |
| X0-N5 open every row | **Unchanged** (intended); rich sweeps identical | **Unchanged** | `s0_sweeps.*`, `s1_sweeps.*` |
| MIXED-N6 scalar `response_schema` | **Fixed** (see X0-N3) | **Fixed** | `p_bool.out` |
| MIXED-N7 misc events | **Fixed:** event with own id/code, targetless, event on view. **Unchanged:** event alongside a message reply; sibling-SKU recovery | Event alongside a reply: unchanged | `p0_events.v18.out`, `p0_events_search.out` |
| Money / range answers | Kevin's r14 forms 14/14. Fresh answers 9/14 (old 6/14); negatives 5/5 refused. Fresh source wordings ("close to", "near", "approx.", "something like") 0/14 in all versions. | Same | `p_money.new.out`, `p_money.old.out` |
| Refusals | Fresh 4/10, unchanged; negatives 4/4 held | Same | `p_refuse.new.out`, `p_refuse.old.out` |
| Envelopes | Fresh harmless metadata 0/6, unchanged; controls 2/2; substantive siblings 2/2 held | Same | `p0_env.out`, `p1_env.out` |
| Optional nulls | Kevin's 5 fields fixed. Fresh `candidate_items`, `same_seller` and `pareto`: null blocks while omitting buys (also on v17). | n/a | `p0_null.out`, `p0_null2.out` |
| Price change after approval (fresh) | 9/9 (v17 5/9) | 9/9; no purchase on a stale approval anywhere | `p_appr.*` |

### 3.2 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| X1-N1 | **P1, wrong order, pre-existing** | alternate.py:2562–2563 | **The event price overwrites the row prices with no conflict check.** Scenario: `added.price` and the cart's `current_price` both say 470, while the same observation's event says `new_price` 430. X1 believes 430 and orders red at 470 against "at or below 459" at every limit 6–30, even under the natural planner. v15 did the same. X0 v18 refuses, while X0 v17 ordered in two of these cases. The observation contradicts itself, which narrows the risk but doesn't excuse ordering above the cap. | P `p_conflict.out` (reproduced, four pairs), `s1_sweeps.v16.out` |
| X0-N2 | P2, new | agent.py:4547–4548, 4563 | **A re-view loop.** A targetless stock event delivered on `view(product_id)` queues a refresh for the product-level key. Because view returns variant stock, that key is never filled, and it is never removed. X0 then re-views the product before every later action: 15 calls instead of 9, and the minimum step limit rises from 11 to 18. | P `d0_v1b.out`, `s0_sweeps.v18.out` |
| X0-N3 | P2, new | agent.py:5612 (`raw_true`); undeclared scalars passed through at 17–19 | **A bare `true` from the message tool, with no declared schema, now completes approval.** v17 refused; X1 already accepted it. This contradicts the team's own "genuinely supplied scalar schema" boundary. | P `p_bool.out` |
| X0-N4 | P2, decided by the planner script | — | **No price re-read when rows and event disagree.** X0 marks the price unknown but queues no re-read. Event-only price drop to 430: v18 finishes 0/3 at any limit; v17 finished 3/3 (minimum 11). A planner script that re-reads recovers at minimum 11. Mirror case: v18 0/2, v17 2/2. | P `s0_sweeps.*`, `p0_price.*`, `p_conflict.out` |
| MIXED-N5 | P2, pre-existing, both | agent.py:3114, 3141–3146; alternate.py:1020 | **The parsed "another color" coordinate is never enforced.** Scenario: the query ends "…; try another color." and the planner's tier 1 is empty. After the red loss, both buy QX9 red, the same colour, while beige BL22B is available. The team's "another field preserved" claim is overstated. | P `p_another.out` |
| MIXED-N6 | P2, both | agent.py:3105; alternate.py:1011 | **Later conditional sentences kill a plan that carries a fallback.** Any later sentence starting "If"/"When"/"Should", or containing "otherwise", rejects the plan at 0 steps. Example: "If possible, I would like fast shipping." | P `p_trig.x0_v18.out`, `p_trig.x1_v16.out` |

## 4. Status

| ID | X0 | X1 |
|---|---|---|
| Price rise on add / change after approval | refuses / 9/9 | refuses / 9/9 |
| Rows 470 vs event 430 in one observation | refuses | **orders at 470** |
| Targetless event | safe | fixed |
| Fresh trigger consequences / harmless follow-ups | 1/14 / 1/5, at 0 steps | same |
| TF6 minimum (plain / stockout) | 8–11 / 11–12 | 6 / 10 |
| New liveness costs | re-view loop, no price re-read, accepts an undeclared `true` | prompt growth only |

## 5. Recommendation

1. **X1:** when row prices and an event's price disagree, treat the price as unknown and re-read it rather than taking the event's value (X1-N1).
2. **Both:**
   - accept any consequence that states the same tier order, or isolate it, without rejecting normal work;
   - never reject a plan because of an unrelated later conditional sentence (MIXED-N6);
   - enforce the parsed "another <field>" coordinate (MIXED-N5).
3. **X0:**
   - clear the product-level refresh key when variant stock arrives (X0-N2);
   - re-read price on a conflict (X0-N4);
   - require a declared schema before accepting a bare `true` (X0-N3).

**X1, marginally.**

- X1 completes more, and at lower limits.
- Its wrong order needs an observation that contradicts itself.
- X0 is now the safer price handler, but pays with three new liveness costs.
- Anthony keeps X1 more firmly. He reports two P0s in X0: no questions about variant- or title-only properties (X0-A1), and an approval and stock-read cancellation loop (X0-A2).

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r15-62b7640/review-mixed/`](../../notes/review-evidence/kevin-probes/r15-62b7640/review-mixed/). `p_trig.py` and `p_conflict.py` take one `engine:version` pair per run. Run `restore_old_agents.sh` first. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copies:** `p_trig x0:v18`, `p_conflict` (four pairs).
- **Concurrent reviews:**
  - Wesley's r13 finds mixed safe on 118 dishonest-label replies, with every value-naming reply getting a withdrawal question (50/50). He keeps X0.
  - Anthony's r15 keeps X1, and reports that X1 handles every store change with approval cleanly.
