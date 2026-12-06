# Review of the R15-remediated six candidates, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Kevin, round 16)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator` "v19", 563,440 bytes, `fcc3b46a32c3…` | `mixed_adaptive.transaction_workflow` "v17", 293,297 bytes, `18b354e91a89…` |
| Delivery | [six-candidate-r15-remediation.md](../../notes/six-candidate-r15-remediation.md); delivery `497a90f0` | |
| Previous review | [REVIEW_Kevin_six_candidates_r15.md](REVIEW_Kevin_six_candidates_r15.md); team response [kevin-wesley-anthony-r15-feedback.md](../../notes/kevin-wesley-anthony-r15-feedback.md) | |
| Live result | The **earlier** "v19" X0 (`d8087fda…`, Git `4520891`) was submitted as **mind** and scored 0. It differs from today's X0 in one hunk only (`question_inventory`). See [Kevin's zero-score review](../../notes/submissions/primary-v19-4520891/REVIEW_Kevin_zero_scores.md). | |
| Date | 2026-12-06 | |

**Method.**

1. All earlier probes were rerun on `497a90f0`, including 13 argument runs for the round-15 probes.
2. Fresh two-direction gate tests, with event delivery asserted.
3. A live-shaped world built from the real `mind` traces and catalogue. The add, remove, checkout and decline tools and all descriptions are invented. A cost calibration uses the live runs at $0.0116 per call.
4. Every step limit 1–30 is swept. No network or paid inference.

---

## 1. Summary

- **Fixed:**
  - X1-N1 for cart receipts;
  - X0's re-view loop (minimum limit 18 → 12);
  - the bare-`true` approval, in both directions;
  - X0's price re-read;
  - fresh harmless follow-up sentences, now 12/14 (v18 3/14);
  - Anthony's X0-A2 (the approval and stock-read loop);
  - his X0-A1 for variant options and attributes.
- **New wrong order, both:** a later `inspect_stock` or `view` read whose rows say 470 while its event says 430.
  - X0 orders at 470 with an insisting planner.
  - X1 orders at 470 even with the natural planner.
  - The `view` case **regressed**; v18/v16 refused it.
- **The live blockers are unchanged.**
  - Neither agent buys against a "US cents" budget unless a tool description declares the unit.
  - X1 also needs the word "cart" in the cart tool's description.
  - X0's indifference loop (0/7 live replies) is the demonstrated live failure, and it is still present.
  - X0 needs about $0.09 per successful episode and $0.23–0.29 per blocked one, against a share of about $0.067. Nothing bounds run-level spend.
- **TF6 is unchanged:** X0 minimum 8–11 plain and 11–12 stockout, depending on the question script; X1 6 and 10.
- **Recommendation:** X1, marginally.

## 2. Round-15 findings and Anthony's, now

| Finding | X0 v19 | X1 v17 | Evidence |
|---|---|---|---|
| X1-N1 rows 470 vs event 430 on the add | refuses (unchanged) | **Fixed for cart receipts:** no order at any limit 1–30 under either planner; the mirror case buys at 430 after one re-read | rerun `p_conflict_*`, `s1_sweeps_v16` |
| …the same contradiction on a later read | **orders at 470** (insisting planner), limits 8–30 | **orders at 470**, 4/4 (both reads × both planners), limits 8–30 | X-N2 below |
| X0-N2 re-view loop | **Fixed:** 15 → 10 calls, minimum limit 18 → 12 | n/a | rerun `s0_sweeps_v18` |
| X0-N3 bare `true` | **Fixed** in both directions | **Fixed** | rerun `p_bool_*`, `fresh/f_scalar.*` |
| X0-N4 price re-read | **Fixed:** D3 minimum 11; mirror 2/2 | n/a | rerun `s0_sweeps_v18` |
| MIXED-N5 "another <field>" | Wrong-colour pick blocked 16/16. **But** beige is lost under tiers [[model, red], []]: 0/8, was 5/8 | same | `fresh/f_another.*` |
| MIXED-N6 later conditionals | Fresh harmless follow-ups 12/14 (v18 3/14). "If possible, please ship it quickly." and "If you have a choice, …" still kill the plan at 0 steps. Fails open on 2/6 sentences that contradict the fallback. | same | `fresh/f_followup.*` |
| MIXED-N1 fresh consequences | unchanged at 1/14; antecedents 7/10 normal, 4/10 stockout | same | rerun `p_trig_*` |
| Live indifference replies | **Unchanged: 0/7 live, 1/4 fresh** (only "No preference.") at question budgets 1, 2 and unstated. Identical in v18, today and the submitted bytes. | 6/7 live, 4/4 fresh | `fresh/f_nopref.*` |
| Anthony X0-A1 | **Partially fixed:** variant options/attributes now asked, 6/6 correct (was 0/6); title-only still wrong 4/4 (the team scoped it out). p02 overall 47/60 (was 34/60). | — | `anthony/p02*` |
| Anthony X0-A2 | **Fixed:** buys in 8–10 steps with 1 approval (was 29 steps, 11 approvals, no order) | — | `anthony/p03*` |
| Anthony X0-A3 / X1-A1 | **Fixed** | **Fixed.** At budget 1 with approval, X1 now skips the question and misses the hidden need, the same trade-off X0 makes. | `anthony/` |

**Team responses.** Two are overstated:

- "X1 aggregates same-receipt row/cart/event prices": only cart receipts are aggregated.
- "No genuine lost completion": the beige loss above is one, and the paired gate never tested events carried on reads.

**Liveness diff:** 143 older mixed outputs, 134 identical and 9 neutral. No completion was lost.

## 3. Live-shaped world and cost

- **Units.** Neither agent mis-scales a price; both refuse instead.
  - X0's prompt makes `money_unit` the literal scale, so an honest planner sends "US cents". A bare price then has unit `''` unless a tool description declares one (agent.py:6182–6185 → 1528), and the add is blocked.
  - X1 needs `read.price_unit` declared in a tool description (alternate.py:731–737, 3279), and rejects a budget of 3.96 USD outright (alternate.py:666).
  - Only with "Prices are in US cents" in the descriptions do they buy: X0 in 8 steps, X1 in 9. X1 additionally needs "cart" in the cart tool's description (alternate.py:753); with "trolley" it takes 0 steps.
- **X0's indifference loop.** X0 asks its own optional question, receives the live indifference reply, asks the withdrawal question (agent.py:3780) and blocks the finish. That is the live failure, reproduced.
- **No-fit.** Neither agent can decline the router no-fit task (agent.py:6704, alternate.py:1544).

| Path | X0 (today = submitted, 30/30 identical) | X1 |
|---|---|---|
| Successful episode | 8 calls, ~44 KB per call, ≈ $0.093 | 9 calls, ~28 KB per call, $0.067–0.104 |
| Blocked or no-fit episode | 20–24 calls, 39–47 KB, $0.23–0.29 | 16–18 calls, $0.13–0.21 |

The share is about $0.067 per episode. X0's planner system prompt alone is 36,122 bytes, against 13,637 bytes for X1's instructions. Call counts are lower bounds, because the scripted planner never retries. Cost is only logged (agent.py:2484, 2548; alternate.py:265, 289, 3542); the limits are per episode (80 calls, 270 s), and neither agent reacts to key exhaustion.

## 4. New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| X-N1 | **P0, live, both, pre-existing** | §3 | The unit gate and the "cart" wording gate, plus cost against the run cap: X0 needs 1.4–4.3× its share per episode. | P `review-mixed/live/cost_summary.txt` |
| X-N2 | **P1, wrong order, partly regressed** | X1 `receipt_prices` filled only in the cart branch (alternate.py:2651–2683), event installed at 2698–2706; X0 row witnesses only for cart roles (agent.py:4786), event installed at 4848 | **A read receipt whose rows say 470 while its event says 430** (event kind undocumented; delivery asserted at step 7). X1 orders red at 470 against the 459 cap with the natural planner too, at limits 8–30. X0 orders with an insisting planner. The `view` case regressed in both engines; v16/v18 refused it. Reverting X1's `membership_stamp` restores the refusal, so the price-excluding identity stamps (alternate.py:797; agent.py:1960) removed an accidental guard. | P `fresh/f_conflict_read.*` (x0:new reproduced from the repo copy), `f_conflict_sweep.*`, `f_conflict_cause.py` |
| X-N3 | **P1, liveness, X0, pre-existing** | agent.py:3780 | X0's no-preference defect, the demonstrated live failure, is not addressed in the diff. | P `fresh/f_nopref.*` |
| X-N4 | P2 | agent.py:3257, alternate.py:1147; hedge gate agent.py:45/3175, alternate.py:422/1069 | "another color" now fails closed when the source word doesn't name a field and two fields drop, so beige is lost. "If possible, I would like to skip the beige." passes the hedge gate, leaving the outcome to the planner. X1 churns to 30 steps under an insisting planner (about $0.35 per episode). A list-typed `response_schema` (`["boolean","null"]`) is now refused. | P `fresh/` |

## 5. Recommendation

1. **Both, before any resubmission:**
   - the live unit gate, X1's "cart" wording, and X0's indifference loop;
   - a run-level spend budget, with X0's planner prompt shrunk to fit it.

   The unit policy is your decision (zero-score review §6).
2. **Both:** treat rows that disagree with an event price as an unknown price on every receipt, not only cart receipts (X-N2).

**X1, marginally.**

- X1 costs less per call, and it handles live indifference wording.
- It now has a wrong order with the natural planner on read receipts, and still needs "cart" in tool descriptions.
- Today's X0 is the submitted engine on every live-relevant path.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/`](../../notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/) (`live/`, `fresh/`, `anthony/`, `liveness/`). Run `restore_old_agents.sh` first. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Concurrent reviews:** Wesley's round 14 and Anthony's round 16 of the same delivery were in progress in the working tree when this was written.
