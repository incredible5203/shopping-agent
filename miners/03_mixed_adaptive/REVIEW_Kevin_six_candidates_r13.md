# Review of the R12-remediated six candidates, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Kevin, round 13)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v16`, 521,132 bytes, `711fca10c26c…` | `mixed_adaptive.transaction_workflow.v14`, 270,548 bytes, `a63e63151f77…` |
| Delivery | [six-candidate-r12-remediation.md](../../notes/six-candidate-r12-remediation.md); sources `0d380e1` + `4ce084f`, final build `11fa34d` | |
| Previous reviews | [REVIEW_Kevin_six_candidates_r12.md](REVIEW_Kevin_six_candidates_r12.md), [REVIEW_Wesley_six_candidates_r12.md](REVIEW_Wesley_six_candidates_r12.md) | |
| Date | 2026-12-06 | |

**Method.**

1. Every earlier Kevin probe was rerun unchanged on `11fa34d` and ruled on its dialogue.
2. The `4ff492d..11fa34d` diff was read, and 25 fresh probes were written. Where useful, the same probe also ran on the `4ff492d` bytes.
3. The recorded TF6 stockout was rerun with the new `fallbacks[].trigger`, encoded honestly.

- P = run, C = code reading.
- No network, paid inference or practice run.
- No exception escaped in any run.

---

## 1. Summary

- **X1 fixed all three of its round-12 loss paths:**
  - stale order on an `added`-only change (X1-N1);
  - over-strict reserve (X1-N3): buys at 6–8 steps, recovers at 11–12;
  - unbounded re-asks (X1-N7): 26 messages down to 3.
  - Every freshness and trigger wrong-order twin I built is safe in X1.
- **Both files: TF6 with the honest trigger finishes.** X0 buys beige in 11 steps, X1 in 10 (§2.3).
- **X0 gained two conditional wrong orders through the trigger:**
  - it pins a stockout event for a different product on the item being added, and so certifies a loss that never happened;
  - it ignores a visible, unopened second red listing.
- **New regressions:**
  - both files ask **two** money questions for an "around N" request with a budget label, and then don't buy even after "At most 459 PHP.";
  - X0's stricter add-tool pattern blocks four descriptions v15 accepted;
  - an honest trigger in any wording other than the practice phrase rejects the whole plan in both files.
- **Recommendation:** prefer **X1**, marginally. This reverses my round-12 lean. Don't race X0 until X0-N1 and X0-N2 are fixed.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` passes:

  | | Primary | SHA-256 | Bytes (Δ round 12) | Alternative | SHA-256 | Bytes (Δ round 12) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v16` | `ea53280f127b…` | 365,728 (+16,472) | `obligation_graph.v14` | `6557737b531c…` | 295,956 (+14,858) |
  | Multi | `constraint_table.v16` | `60e484931dc7…` | 358,657 (+28,609) | `basket_frontier.v14` | `32bfd4687b6d…` | 274,181 (+29,384) |
  | Mixed | `orchestrator.v16` | `711fca10c26c…` | 521,132 (+13,055) | `transaction_workflow.v14` | `a63e63151f77…` | 270,548 (+20,949) |

- **Frozen matrix:** unchanged again (X0 88, X1 88).
- **Size since the six-candidate delivery:** X1 is now 3.23× its 12-04 size and X0 1.36×.
- **Shared helpers:** the team discloses parallel mandatory helpers that raise structural overlap and correlated-parser risk.

### 2.2 The rerun

All 199 earlier scripts ran on `11fa34d`.

- **Wesley's adversarial twin now scores 6/12 "wrong" in both files.** Every one of those purchases follows a bare "Yes." to an explicit "Do you withdraw this unresolved condition: …?". By his own rule that is a valid purchase, so it is a probe artefact.

### 2.3 TF6 stockout with the selected-offer trigger

**The encoding.**

- soft model requirement on the observed `model` field, and soft red;
- tiers [model + red] > [model] > [];
- `trigger {selected_offer_loss, quote "If that exact color/model disappears", 0 → 1}`.

| Slot | Honest trigger, recorded shape | 10-row recorded-like catalogue | Without it |
|---|---|---|---|
| S0 / S1 | buy beige `-3` in 20 / 21 steps | — | stop |
| M0 / M1 | **rejected at compile: 0 steps, even when red is available** | — | stop |
| X0 | **buys beige in 11 steps** | 13 steps (17 if every row is opened) | unfinished |
| X1 | **buys beige in 10 steps** | 17 steps, only if every row is opened | unfinished |

**Negative twins blocked in both mixed files:**

- skipping a tier (plan rejected);
- a trigger with no loss;
- jumping to a different model (QX9);
- an observed restock.

**Twins that fail:**

- unrelated event → **X0 wrong order** (X0-N1);
- second visible red → **X0 wrong order** (X0-N2);
- loss first seen before the cart add → both stop.

**Gated shopper.** With an empty or acknowledgement-only reply, both files are still stuck at the membership question.

**Two caveats:**

1. **The trigger grammar** accepts only "if/when that (exact) offer/item/variant/colou?r/model …", which is the practice wording itself. Any other honest wording rejects the whole plan (MIXED-N4).
2. **Beige `-3` was graded not in gold** in the recorded verdict. The team is right that the record doesn't establish a disclosable colour preference, and I withdraw that suggestion; what separates gold from beige is unknown.

### 2.4 Wrong purchases found this round

- **X0:** X0-N1 and X0-N2, both conditional on the trigger, and on the planner proposing beige.
- **M0 and M1:** 10 of 19 fresh lower-bound negations still buy the cheaper, disallowed item (multi review).
- **X1, S0, S1:** none on recorded shapes.

### 2.5 Regressions this round, all families

| Slot | Regression |
|---|---|
| S0, S1 | Approximate money sources fell from 8/13 to 0/13 natural answers. |
| M0, M1 | Comparison-coverage gate; justification builder; honest TF6 trigger gives 0 steps. |
| **X0, X1** | Duplicate money question for "around N" (MIXED-N3). |
| **X0** | Add-tool description pattern (X0-N5). |

### 2.6 Fitting

These repairs again match tested phrasings:

- envelopes: seven fresh harmless keys still block;
- nulls: 14 optional collections still reject;
- the trigger grammar;
- range answers;
- refusals: only "No, I need (it in) <value>".

I suggest structural repairs:

- locate the shopper text in any envelope;
- tolerate `null` for every optional collection;
- treat an unrecognised trigger as "no trigger";
- accept any precise same-unit relation as an answer to a money question.

---

## 3. Mixed findings

### 3.1 Round-12 findings, now

| Finding | X0 | X1 | Evidence |
|---|---|---|---|
| X1-N1 stale order, `added`-only change | n/a | **Fixed.** Orders beige in 11 steps. Beige is justified there: red is a soft preference, the model a hard requirement, and the request says "another color of the same model". Four fresh change shapes ordered stale red on v13 and none do now (agent_v1.py:2405). | rerun `x1new/f_fresh2`; `t_fresh_x1b.out` |
| MIXED-N2 precise answer to "around N" | **Fixed for single caps** ("at most / up to / no more than 3x"). Range answers still fail. | Same, and "My budget is at most 32 credits." also fails. | rerun `both/money_around`; `t_around.out`, `t_around_cap.out` |
| X1-N3 over-strict reserve | n/a | **Fixed.** Buys at 6–8 steps; late recovery succeeds at 11–12. | `t_reserve_x1.out` |
| MIXED-N4 (r12) envelopes | **Partially fixed, fitted.** The probed shapes and `error:""` now buy. Seven fresh harmless keys (timestamp, message_id, channel, `status:"ok"`, `from:"customer"`, sender, latency_ms) still block, and X0 sends their JSON to the shopper. | Same blocking, without the leak. | `t_env_x0.out`, `t_env_x1.out` |
| X0-N5 (r12) optional nulls | **Partially fixed.** 10 more keys accept null. A null in 14 optional collections still rejects the whole plan, including `changes`, `drops`, `rule_updates`, `transactions` and `procedure_actions` (agent.py:4629). | n/a | rerun `n_nullable`; `t_null_x0.out` |
| X0-N6 (r12) add-tool wording | **Partially fixed, plus a regression** (X0-N5 below) | n/a | `t_desc_x0.out` |
| X1-N7 unbounded re-asks | n/a | **Fixed.** 26 messages down to 3, also when each reply is worded differently. | `t_reask_x1.out` |
| MIXED-N8 jargon | **Partially fixed** (MIXED-N8′) | **Partially fixed** | reruns |
| TF6 stockout | **Finishes only with the trigger** | same | §2.3 |
| Wesley's appraisal opener | **Partially fixed.** A natural explanation now completes (`r18_x3` approve 12/12, was 11/12). The "withdraw … 'Good pick'" question is still asked. | same | `w_r18_x3.new.out` |
| X0-K3, X0-K9, X1-K4 | **Unchanged:** a string error still becomes a shopper condition; X0 still asks "requirement for model?"; X1 still `errors>=3:break` (agent_v1.py:3227). | | C |
| X1-K10 cost | n/a | **Slightly worse again:** INSTRUCTIONS 11.9 → 13.0 KB; 30-step request total 2.01 → 2.06 MB. X0's planner request shrank about 4%. | C |

### 3.2 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| X0-N1 | **P1, conditional wrong order** | agent.py:4451; `selected_loss_permits` 3077 | **A misattributed event fakes a selected-offer loss.** The event id is looked up at the top level, and the recorded nested `target` is ignored. So every event arriving on a cart add is pinned on the item being added. Scenario: red is added, and the event is a stockout of a different product (QX9). X0 then believes red is out of stock (`{('h1','h1-r'): False}`). With the trigger, when the planner proposes beige, **X0 orders beige while red is in stock and still in the cart**. Without the trigger it loses the purchase. v15 stopped in both cases; X1 blocks. | P `t_n3_dbg.out` (reproduced from the repo copy), `t_n3_state.out` |
| X0-N2 | **P1, conditional wrong order** | trigger path | **A visible preferred listing is ignored.** After the selected red is lost, search still shows a second in-stock red BL22B with an identical title, unopened. X0 orders beige, even when `candidate_items` maps every search row. If that red has been opened, X0 correctly refuses ("earlier fallback remains available"). This contradicts the team plan's "preserve visible preferred competitors". X1 blocks. | P `t_tf6_red2_x0.out` (reproduced), `t_tf6_red2_x1.out` |
| MIXED-N3 | **P1, regression**, both | agent.py:2664; agent_v1.py:2780 | **Duplicate money question for the TF5 phrasing.** Request "Want BL22B headphones around 459 PHP, in stock." with the compiler setting `budget: 459`. The new approximate staging adds a second money debt next to the uncertified-limit debt, so both files ask two money questions before searching. Even "At most 459 PHP." then fails to buy; the old bytes asked once and bought. X1's goals schema has no budget-quote field, so a model following the schema hits this. | P `t_dupmoney_x0.out` (reproduced), `t_dupmoney_x1.out`; rerun round-11 `s9_around` |
| MIXED-N4 | **P1**, both | agent_v1.py:998; agent.py:3057 | **An honest trigger in unsupported wording kills the whole plan.** Rejected: "model/color", "sells out", "If the red BL22B disappears", "Should … disappear", "a different color … is fine", "same BL22B model", and a model requirement written as `@title contains`. Result: 0 steps, even in a normal episode that buys red in 7 steps without the trigger. | P `t_tf6_trigger_x1b.out`, `t_trigger_phrase_x0.out`, `t_trigger_phrase_x1n.out` |
| X0-N5 | **P1, regression** | `single_unit_operation`, agent.py:5954 | Add-tool descriptions must now match one sentence pattern as a whole, and may not contain "quantity", "each" or "all items". Four descriptions v15 accepted now block every add, e.g. "Add a variant to the cart; quantity defaults to 1." and "Add a specific variant to the cart. Use inspect_cart to verify.". The practice wording still passes, but race worlds differ. | P `t_desc_x0.out` |
| X1-N6 | P2 | agent_v1.py:983 | **The trigger needs every search row opened.** On the 10-row catalogue, opening only the six BL22B rows leaves the preferred tier unknown, and X1 stops at step 12. Opening all 10 buys in 17 steps. | P `t_tf6_rich_x1.out` |
| MIXED-N7 | P2, both | — | **The trigger fires only after a cart insert.** A loss first seen on `inspect_stock` gives no purchase. Risk is low; the recorded event fires on the add. | P `t_tf6_trigger_x0c.out` |
| MIXED-N8′ | P2, both | agent_v1.py:2594 | **Phrase-bound recovery and question quality.** These answers fail: range answers ("between 25 and 32 credits", "25 to 32", "from 25 to 32"), "up to 32 credits is fine", "Anything up to 32 credits.". A refusal keeps its value only as "No, I need (it in) <value>"; five fresh forms fail. Questions still read "withdraw exactly these unresolved arguments" and echo the whole reply. X1's purchase question still contains `{"color": "red"}`, and its meaning question calls a membership question "the same proposed purchase". | P `t_around.out`, `t_retain.out` |

## 4. Status

| ID | X0 | X1 |
|---|---|---|
| Stale order after a cart change | — | fixed |
| Reserve at small budgets / re-ask bound | — | fixed / fixed |
| TF6 stockout with honest practice-wording trigger | buys beige (11 steps) | buys beige (10 steps) |
| Trigger wrong-order twins | **2 wrong orders** | all safe |
| Trigger in other honest wording | plan rejected, 0 steps | plan rejected, 0 steps |
| "around N" with a budget label | **two questions, no buy (regression)** | same |
| Add-tool descriptions | **4 previously accepted now block** | — |
| Envelopes with fresh keys | block, leak JSON | block |

## 5. Recommendation

1. **X0:**
   - read the event target from its recorded nested `target` (X0-N1);
   - keep visible, unopened preferred listings as live competitors in the trigger path (X0-N2);
   - restore the general add-tool recognition (X0-N5).
2. **Both:**
   - one money question per source (MIXED-N3);
   - treat an unrecognised trigger wording as "no trigger", not as a plan error (MIXED-N4);
   - accept precise range answers.
3. **Both:** structural envelope and null handling (§2.6).

**Prefer X1, marginally.** This reverses my round-12 lean. X1 closed every loss path I reported last round, and none of my wrong-order twins catches it. X0 gained two conditional wrong orders and an add-tool regression. Both share MIXED-N3 and MIXED-N4, which should be fixed before either races.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r13-11fa34d/review-mixed/probes/`](../../notes/review-evidence/kevin-probes/r13-11fa34d/review-mixed/probes/); reruns in `rerun/r11/X0|X1` and `rerun/r12/review-mixed/`. `t_tf6_red2.py` takes `x0` or `x1`. Run `restore_old_agents.sh` first for the v15/v13 comparisons. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copies:** `t_n3_dbg`, `t_tf6_red2 x0`, `t_dupmoney_x0`.
