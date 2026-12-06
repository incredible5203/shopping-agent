# Review of the R14-remediated six candidates, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Kevin, round 15)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v18`, 394,201 bytes, `2b664c31c7fa…` | `multi_optimizer.basket_frontier.v16`, 311,428 bytes, `e1572fa6b202…` |
| Delivery | [six-candidate-r14-remediation.md](../../notes/six-candidate-r14-remediation.md); sources `95a2ea1`, `0b91711` and `26ce0e2`, delivery `62b7640` | |
| Previous review | [REVIEW_Kevin_six_candidates_r14.md](REVIEW_Kevin_six_candidates_r14.md); team response [kevin-r14-feedback.md](../../notes/kevin-r14-feedback.md) | |
| Concurrent reviews | [REVIEW_Wesley_six_candidates_r13.md](REVIEW_Wesley_six_candidates_r13.md), [REVIEW_Anthony_six_candidates_r15.md](REVIEW_Anthony_six_candidates_r15.md) (same delivery) | |
| Date | 2026-12-06 | |

**Method.**

1. Every earlier Kevin probe was rerun on `62b7640` (317 runs), and every changed older output was ruled on its dialogue.
2. About 3,000 fresh runs compare against the `5963aa9` and `11fa34d` copies.
3. Anthony's hidden-need probe `multi/p02_hidden_multi.py` was rerun on the delivered files and reproduces his saved output.

- P = run, C = code reading.
- No network or paid inference, and no exceptions or hangs.
- M0 and M1 gave identical counts except where a row says otherwise.

---

## 1. Summary

- **Every probed round-14 form is fixed:**
  - basket totals (6 → 16/16);
  - "Order of results" (0 → 4/4);
  - M1 message descriptions (6 → 20/20);
  - Kevin's 30 preposed forms (9 → 0/30);
  - explicit explanation requests and public `claims:[]`;
  - "lowest total" wrong purchases (M0 11/18, M1 9/18 → 0/18).
- **The same repairs on fresh wording fall well short of the probed rates:**
  - fresh two-item totals: 7/22 (v16 18);
  - fresh search descriptions with order/buy nouns: 5/20 (v16 20);
  - fresh explanation requests: 1/20.
- **New regressions, both engines:**
  - **F1:** any sentence starting "If"/"Should" that contains "before changing/switching" now raises before any environment call. Harmless conditionals go from 6/6 to 0/6, and r11 `exp5`/`exp5b` lose 15 of 18 TF6 rows.
  - **F2:** an incidental or negated "cheapest" becomes a pending objective debt (11/12 → 0/12), and honest "lowest total" compiles go from 11/18 to 5/18.
- **Wrong purchases still open:**
  - 3 of 50 fresh preposed forms in each label mode;
  - **M0 only:** Anthony's M0-A1 reproduces. With a direct-buy tool and three or more differing hidden properties, M0 stops asking after two questions with budget left and buys the wrong item; M1 asks all of them.
- **Recommendation:** **M1**, marginally. This reverses my round-14 lean to M0, because of the reproduced M0-A1 wrong purchase. Neither file should race until F1 and F2 are fixed.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` passes:

  | | Primary | SHA-256 | Bytes (Δ r14) | Alternative | SHA-256 | Bytes (Δ r14) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v18` | `ae0c87648d2e…` | 383,410 (+10,217) | `obligation_graph.v16` | `4265d887a0a8…` | 311,630 (+7,457) |
  | Multi | `constraint_table.v18` | `2b664c31c7fa…` | 394,201 (+15,633) | `basket_frontier.v16` | `e1572fa6b202…` | 311,428 (+15,419) |
  | Mixed | `orchestrator.v18` | `24e96a969b07…` | 546,359 (+14,165) | `transaction_workflow.v16` | `eca4d2c6bafa…` | 280,408 (+5,823) |

- **Size since the six-candidate delivery:** M0 is now 1.98× and M1 2.82× their 12-04 size.
- **The team's suite** passed 16,596 tests.
- **The frozen matrix** is unchanged (M0 92, M1 93).
- **Shared code:** Wesley counts identical helpers in M0 and M1 at 31 (9 in round 12), and shared constants at 102 (26). That is why every regression below hits both engines.

### 2.2 The team's corrections and the historical replay

**Accepted:**

- the canonical-filename control;
- the claims duty is conditional;
- the M-N8 extension;
- M-N6 is not a regression;
- the TF6 beige pick is not in gold.

**The replay gate** was built as a process-outcome classification, not as a behavioural diff against the previous delivery. Its own final replay shows r11 M1 `exp5` dropping to 0 environment steps, labelled `process_completed` (`notes/six-candidate-r14-remediation/historical-replay-final-3/0030.stdout`). That is the F1 regression.

**Kevin's round-14 single probes pinned their versions,** which also blocked the replay. That was our mistake; see the probe README.

### 2.3 Liveness diff: changed older probes

The full record is in `review-multi/liveness/adjudication.md`.

- **Gains, 8 rows:**
  - r11 `p06`: 2 ("for less than PHP 1299" / "₱1299", via the trailing-"for" strip, agent.py:548);
  - r11 `exp9`: 1;
  - r12 `e1` "Shopper chat:": 1;
  - r13 `j2`: 4 (grounded claims replace `claims:[]`).
- **Lost, 16 rows, all M1 TF6:**
  - r11 `exp5`: 6/9 (3 rows already stopped);
  - r11 `exp5b`: 9/9;
  - `exp1_tf6` case 3: 1 (beige fallback, not gold).
  - All come from F1: "preferred source values remain unrepresented", with 0 environment calls. M0 raises the same way on that compile (agent.py:1518).
- **New wrong purchases:** 0.
- **Neutral, everything else.** The withdrawal question gained 4 characters, and in `tf6_m1harness` M0 stops 4 steps earlier with no change in outcome.

### 2.4 TF6, recorded shape, every limit 1–30

Old and new are identical at every limit. Stockout delivery was asserted in every run that added red.

| Scenario | M0 v17 / v18 | M1 v15 / v16 |
|---|---|---|
| Plain, red available | red, minimum 14 | red, minimum 15 |
| Honest trigger, normal | red, 14 | red, 15 |
| Honest trigger, stockout | never; stops at 17 | never; stops at 16 |
| Synthetic selected-offer sentence | beige, 21 | beige, 21 |
| Unrelated beige event | red, 14 | red, 15 |

Single and mixed finish the honest-trigger stockout with beige, which the recorded verdict graded not in gold.

### 2.5 Wrong purchases found this round

- **M0 and M1:** F3 (preposed residual).
- **M0 only:** M0-A1, reproduced from Anthony's probe (§3.2).
- **S0 and S1, new:**
  - two-unit adds that v17/v15 refused now order 2 units (7 of 8);
  - a fee-inclusive quote tool is ignored, and red is bought over the quoted payable (single review).
- **X1, pre-existing:** when an observation's rows and event disagree, X1 orders at the higher row price (mixed review).

### 2.6 The pattern: each repair moves a closed list between failing closed and failing open

**Round 14:** gates failed closed on ordinary wording.

**Round 15:** each probed form is fixed, but the fix is the probed form, so fresh wording is still well below it:

- basket totals: 7/22 fresh against 16/16 probed;
- search descriptions: 5/20 against 4/4;
- explanation requests: 1/20 against 14/14.

**The new checks (F1, F2) are closed patterns again,** and they fail closed on harmless sentences.

**Suggestion.** Test each changed gate in both directions on wording that never appeared in a probe, and make the replay a behavioural diff.

---

## 3. Multi findings

### 3.1 Round-14 findings, now

| ID | Ruling (both engines unless noted) | Evidence (v17/v15 → v18/v16) |
|---|---|---|
| M-N1 basket-total budgets | **Partially fixed.** Kevin's 16: 6 → 16/16. Fresh two-item totals (22): v16 18, v17 3, v18 7. Fresh single-item caps (16): 12 / 5 / 7. Each stop is 2 compiles plus a money question, and natural answers rescue none, because the readback is accepted only when the source quote already parses (agent.py:3608, agent_v1.py:2931). Grouped thousands (r14 `p11`): still 6/12 (v16 12/12); fresh faithful answers 0 → 6/21. | rerun r14 `p2`; `money/p_basket.out`, `money/p_basket2.out`; `own/q4_thousands_answers.out` |
| M-N2 "order" noun read as a purchase | **Partially fixed.** Kevin's 4: 0 → 4/4. Fresh search/view descriptions (20): v16 20, v17 1, v18 5. Still 0 env calls: "Checkout is a separate tool.", "Order results by customer rating.", "Buy buttons are not shown.", "Order-related fields are omitted." | rerun r14 `p6b`; `own/q2_tool_desc_fresh.out`, `own/q2b_v16.out` |
| M-N3 M1 message descriptions | **Fixed on Kevin's 20** (M1 6 → 20, M0 7 → 20). Fresh (16): M1 v14 9, v15 5, v16 5; M0 v16 8, v17 5, v18 5. Four descriptions with order/purchase nouns have failed since round 13, e.g. "…Purchase approval questions go here.". | `own/q2_tool_desc_fresh.out` |
| M-N4 preposed forms | **Partially fixed; the P0 class is still open** (F3). Kevin's 30: 9 → 0/30 in every label mode. Fresh 50: v17 11 wrong, v18 **3 wrong**, in each label mode. | `own/q1_preposed_fresh.out` (reproduced from the repo copy), `own/q1b_trace.out` |
| M-N5 explanation requests | **Fixed for Kevin's 14 and for public `claims:[]`; open on fresh wording.** Fresh explicit requests: 1/20 in both v17 and v18 ("Also explain why it fits.", "Can you also justify it?", "Give a one-line reason."). The grammar was widened to exactly the probed forms (agent.py:94, agent_v1.py:76). Incidental forms: 10/10 correct. | `money/p_justify.out`, `money/p_reason_claims.out` |
| M-N6 lower-bound liveness | **Unchanged.** Fresh honest floors 6/24 (v17 6). Natural answers to the staged money question: 0 → 2/27. Safety holds: false cap 0/24 wrong. | `money/p_lower.out` |
| M-N7 trigger wording | **Regressed overall.** With the compiler keeping the trigger: 4 → 6/11 (r14 `p10`) and 4 → 6/21 fresh. With the compiler dropping it: 11 → 6/11 and 21 → 7/21 (F1). Stockout recovery 0/21, unchanged. | `tf6/trigger_variants.out` |
| M-N8 "lowest total" | **Safety fixed, new false stops.** Omitted-objective wrong purchases: M0 11/18, M1 9/18 → 0/18. False stops: F2. | `money/p_objective.out` |
| M-N9 cost | **Unchanged** on the ordinary path (compile prompt 10,596 / 6,906 characters). | `own/q3_cost.out` |
| MULTI-N3 "No, I need X" / MULTI-N4 withdrawal question | **Unchanged / partially fixed.** The question now names only the argument. "Yes, ignore that word and buy it" now buys; "No, please go ahead…" still stops. Enthusiastic approvals are still 5/10 at each 1–3-message limit. | reruns |
| Dimension, M1-N12, M0-N7, envelopes | **Unchanged** | reruns |

### 3.2 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| F1 | **P1, regression, both** | `retained_source_order` agent.py:1493–1518 (called at :1886); `source_order_cells` agent_v1.py:1295–1320 (:1553) | **Conditional sentences mentioning "before changing" now raise before any environment call.** What triggers it: (a) any sentence starting "If"/"Should" that contains "before changing/switching" raises, even before the skip for an already-represented fallback; (b) "before switching" can never validate, because the alternative pattern accepts only "before changing" (agent.py:1487, agent_v1.py:1289); (c) an omitted fallback requires the literal sentence "I (strongly) prefer (the) X"; (d) hard preference atoms count only when a validated fallback owns them. Runs: the harmless conditional "If the price looks wrong, check it again before changing anything." goes from 6/6 to **0/6**, with 0 env calls. TF6-shaped variants with red available and the fallback compiled without a trigger: 12 → 7/12. The fallback quote covering only the alternative command: 12 → 2/12. The exact TF6 query compiled with hard model and colour and no fallback (r11 `exp5`/`exp5b`): 15 → **0** of 18 rows. The exact recorded TF6 text with soft or fallback compiles still buys red. | P `tf6/guard_simple.out` (reproduced), `tf6/guard_check.out`; `liveness/exp5_both_engines.out`, `liveness/exp1_case3_cause.out` |
| F2 | **P1, regression, both** | `source_objective_contract` / `source_frontier_objective`: agent.py:1640 → :1737, :1602, :1634; agent_v1.py:1442 → :1482, :1404, :1436 | **(a) Incidental "cheapest":** any "cheapest" without a price-minimum objective becomes a pending debt. Incidental or negated uses ("It doesn't have to be the cheapest one.", "the cable needn't be the cheapest") complete 11/12 → **0/12**. **(b) Honest "lowest total" compiles** stop unless the prefix fits the cap grammar and the tail is bare, "price" or "cost": 11/18 → 5/18, e.g. "Pick the widget and cable pair with the lowest total cost", "go for the lowest total price", "the lowest total price for both". Gain: a basket "total power draw" now buys (0 → 2/2). | P `money/p_objective.out`, `money/p_cheapest_topk.out` |
| F3 | **P0 class, residual, both** | agent.py:829; agent_v1.py:988 | **Preposed values without a deictic.** 3 of 50 per label mode buy after a meaning-only "Yes": "That one (mauve).", "Mauve it is.", "Mauve for me.". The new fragment check skips fragments that start with "that/this", and value-only replies with no "that one" are never retained. Wesley's 50 value-naming replies found 0, with different wording. | P `own/q1_preposed_fresh.out` (reproduced), `own/q1b_trace.out` |
| M0-A1 | **P0 class, wrong purchase, M0 only** (Anthony's finding, reproduced) | M0 `clarify_hints` agent.py:4629–4686 | **With a direct-buy tool and three or more differing hidden properties, M0 stops asking after two questions with budget left and buys the wrong item.** Rerunning Anthony's `p02_hidden_multi.py` reproduces his saved output exactly. In S3/direct (no approval) at q=3, q=4 and unlimited, M0 asks colour and finish, never material, and buys `sax1`; M1 asks all three and buys `sbx1`. In S10/direct, M0 asks 2 of 5 and is wrong; M1 asks 5 and is right. With a cart tool both engines are right. His M0-A2 (single-criterion objective suppresses hidden-need questions) is in a different probe that was not rerun here. | P `anthony-probes/r15-62b7640/multi/p02_hidden_multi.out` (reproduced from his repo copy) |
| F4 | P2 | nominal exemption agent.py:1547; agent_v1.py:1349 | Read tools that declare a purchase side effect ("Purchase is automatic for the first result", "order will be placed for the top result", "Order is placed when you view it") are now dispatched: 4/6 (v17 0/6, v16 6/6). Such tools are contrived, but this contradicts "actual compound mutations retain all effects". | P `own/q2_tool_desc_fresh.out` |

## 4. Status

| ID | M0 | M1 |
|---|---|---|
| Probed round-14 forms | fixed | fixed |
| "If … before changing …" conditionals | **0 env calls (regression)** | same |
| Incidental "cheapest" / honest "lowest total" | **0/12 / 5/18 (regression)** | same |
| Fresh preposed forms | 3/50 wrong purchases | 3/50 wrong purchases |
| Hidden needs with a direct-buy tool, 3+ properties | **wrong purchase with budget left** | right |
| Fresh basket totals / search descriptions | 7/22 / 5/20 | same |
| TF6 normal / stockout | minimum 14 / never | minimum 15 / never |

## 5. Recommendation

1. **Both, first:**
   - scope `retained_source_order` to sentences that actually express a fallback, and never raise before checking that a fallback is already represented (F1);
   - treat incidental or negated "cheapest" as non-objective text, and accept "lowest total price/cost" in natural forms (F2).
2. **Both:** retain value-only replies such as "Mauve it is." as source arguments (F3).
3. **M0:** keep asking while the question budget allows, until each differing property is resolved or a purchase decision doesn't depend on it (M0-A1).
4. **Process:** test fresh wording in both directions, and make the replay a behavioural diff (§2.6, §2.2).

**M1, marginally.**

- The two engines are tied on every shared parser, safety family and liveness family, F1 and F2 included.
- M0 keeps a one-step TF6 edge (14 against 15).
- M0-A1, which I reproduced, is a wrong purchase specific to M0, and it outweighs that edge. Anthony reaches the same conclusion.
- Wesley keeps M0 on evidence that doesn't include hidden needs.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r15-62b7640/review-multi/`](../../notes/review-evidence/kevin-probes/r15-62b7640/review-multi/) (`own/`, `money/`, `tf6/`, `liveness/`). `own/q1_preposed_fresh.py` takes `--old`. Run `restore_old_agents.sh` first. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copies:** `tf6/guard_simple`, `own/q1_preposed_fresh --old`; and Anthony's `multi/p02_hidden_multi` from his own folder.
- **Concurrent reviews:**
  - Wesley's r13 finds a strict-money regression: 7 strict phrases now need a money question, after which natural answers complete 0/9. That matches the closed-list pattern in §2.6.
  - Wesley also finds M0 losing the `q12` stockout recovery.
  - Anthony's r15 adds M0-A2, M-A1 ("anything but X") and M-A6 ("Want a… within 500 PHP" stops at step 0).
