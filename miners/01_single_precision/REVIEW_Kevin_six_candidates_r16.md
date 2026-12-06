# Review of the R15-remediated six candidates, single precision: S0 `agent.py` and S1 `agent_v1.py` (Kevin, round 16)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm` "v19", 403,697 bytes, `13ac3680eda8…` | `single_precision.obligation_graph` "v17", 329,240 bytes, `1bd6938830b7…` |
| Delivery | [six-candidate-r15-remediation.md](../../notes/six-candidate-r15-remediation.md); sources `73beee99`, builds `1745670d`/`07fe5082`, delivery `497a90f0` | |
| Previous review | [REVIEW_Kevin_six_candidates_r15.md](REVIEW_Kevin_six_candidates_r15.md); team response [kevin-wesley-anthony-r15-feedback.md](../../notes/kevin-wesley-anthony-r15-feedback.md) | |
| Live result | The **earlier** "v19" S0 (`05d0da80…`, Git `4520891`) was submitted as **free** and scored 0. See [Kevin's zero-score review](../../notes/submissions/primary-v19-4520891/REVIEW_Kevin_zero_scores.md). Today's S1 is byte-identical to the S1 at `4520891`. | |
| Date | 2026-12-06 | |

**Method.**

1. All earlier Kevin probes were rerun on `497a90f0`. The r14 and r15 single drivers ran from copies with only their version assertions removed.
2. Fresh two-direction gate tests: is the unsafe case still stopped, and is the ordinary case still allowed?
3. A live-shaped world was built from the released qualifying traces, with 5 real goals of 448–796 characters (4 of them not cheapest). The add, checkout and decline tools are invented. Honest ideal scripted model outputs; the submitted bytes run on the same grid.
4. Every step limit 1–30 is swept. No network or paid inference.

---

## 1. Summary

- **Every probed round-15 form is fixed:**
  - two-unit adds 0/8;
  - fee quotes 0/6;
  - prohibitions 0/14;
  - "nah/nope" consent;
  - the lost checkout form;
  - the `requires_quote` loop.
- **Fresh wording still produces wrong purchases:**
  - fresh two-unit declarations order 2 units 6/18, and the round-15 negatives still do 9/18;
  - fresh fee-inclusive quote tools are demoted, buying at 459 against a 559 payable: S0 7/10, **S1 10/10**;
  - fresh prohibitions still buy 8/14;
  - **new regression:** "Do not buy anything, and the same goes for checkout." now buys.
- **Neither engine can finish a real live-shaped task with a faithful encoding (0/5), and neither can the submitted bytes.**
  - The "US cents" budget against unitless prices blocks every purchase silently.
  - All 7 live indifference replies are rejected.
  - "Nothing found? Just say so" never declines.
  - Unit-bearing facts ("43 inches") never parse.
- **TF6 is unchanged:** S0 minimum 6 (plain) and 20 (triggered stockout); S1 7 and 21.
- **Recommendation:** keep **S0**, narrowly. Neither file is race-ready.

## 2. Round-15 findings and Anthony's, now

| ID | Ruling | Evidence |
|---|---|---|
| S-N1 two-unit adds | **Partially fixed.** Probe forms 0/8 (were 7/8). Round-15 negatives still order 2 units 9/18 ("x2", "(2)", "qty 2", "couple", "Count per call"). Fresh: 6/18 wrong quantity ("twofold", "duo", "dozen", "batches of 3", "in twice", "doubles up"). An unrelated word in the same clause (same/next/stock/previous…) turns the count check off: 3/6 wrong (agent.py:4913, alternate.py:3432). Single-unit descriptions are still allowed 11/12. | `review-single/r16_gates_mu.out` |
| S-N2 fee-inclusive quote | **Partially fixed, and the team's correction is right.** My round-15 harness bound charges to a scalar. With list-form charges, a kept quote tool is fee-aware: S0 buys at 459 and refuses 559; S1 only when the tool has a quantity argument. What remains is demotion of fresh fee-inclusive descriptions, where the tool is never called: S0 7/10, S1 10/10 (alternate.py:544 demotes any description lacking total/payable/final/quote). | `r16_gates_quote.out`, `r16_quote_control.out` |
| S-N3 prohibitions | **Partially fixed, with a regression** (S-N5 below). Probe forms 0/14. Fresh bans still buy 8/14 ("paused", "cannot be made", "out of service", "suspended until…", "No purchase is permitted"). Harmless warnings 12/12. | `r16_gates_buy.out`, `r16_gates2.out` |
| S-N4 nah/nope | **Fixed.** Fresh refusals with the label forced to Yes: 0/16 buy (v18/v16: 2/16). | `r16_gates2.out` |
| S-N5 checkout wording | **Fixed.** Fresh checkout 4/10 (was 1/10); extra or partial-effect checkouts accepted 0/4. | `r16_gates_buy.out` |
| S0-N6 `requires_quote` loop | **Fixed:** 30 → 7–16 steps. | |
| Anthony S-A1 product-fact hidden needs | **Partially fixed.** His h01 wrong buys 18 → 11; the rest are q=0, title-only, whole-row binding or alphabetical order. h04: 6 wrong → 5 stop and 1 wrong. | `anthony_patched/` |
| S-A2 / S1-A1 | S-A2 fixed only when the reply names `@product.field`. S1-A1 fixed (4/4). | |
| S-A3 / S-A4 | **Unchanged.** S-A4 now names the missing argument, but still stops at step 0. | |

**Liveness diff:** 80 older single outputs, 65 identical and 15 changed. With honest shoppers there is no genuine lost completion; one r11 S0 row changes only under the always-"Yes." shopper. The team's paired behavioural gate is a real improvement. Details: `review-single/liveness_diff.out`.

## 3. Live-shaped world

| Check | S0 / S1 / submitted S0 (identical) |
|---|---|
| Faithful compile of real goals, full clause coverage | accepted, 30/30 |
| "US cents" budget against unitless prices | **0/5, blocked silently** (no block event, no decline). S0: agent.py:1993 `convert(price,'','us cents')` returns None, so `payable_total` is None. S1: alternate.py:1319 `aligned(..., 'US cents')` returns None. Declaring the unit in tool descriptions still gives 0/5: the trolley's line price or total is unitless. |
| End to end, non-cheapest goal | Never with the faithful encoding. Only with an unfaithful `money_unit ""` and a "No preference." shopper: 3/4. With the live indifference wording: 1/4. |
| Live indifference replies (7 distinct) | **0/7** even with ideal labels; "No preference." passes. The agent then asks "Do you withdraw the additional condition…" and ends unresolved (S0 agent.py:2959; S1 alternate.py:2556). |
| "Nothing found? Just say so." | never declines: 6/6 runs stop with about 31 steps unused |
| Facts such as "43 inches" | `number('43 inches')` is None, so the TV goal always stops. Duplicate fact keys ("packaging type"/"packaging_type") repeat a question and burn 1 of 3 messages. |

The team's own 30-goal test expects `money_unit "US cents"`, but its products carry "credits", so a unitless price is never tested.

## 4. New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| S-N1 | **P0, live, both, pre-existing** | agent.py:1993; alternate.py:1319 | The unitless-price gate (§3). It applies to all 30 qualifying goals, and the submitted bytes have it too. | P `review-single/live_shape.out`, `live_gate*.out` |
| S-N2 | **P0, live, both** | agent.py:2959; alternate.py:2556 | Live indifference replies are rejected (0/7). | P `live_indiff.out` |
| S-N3 | P1, live | — | The "Nothing found? Just say so" decline never fires. | P `live_decline.out` |
| S-N4 | P1, live | — | Unit-bearing fact strings never parse; duplicate fact keys burn messages. | P `live_shape.out` |
| S-N5 | **P1, regression** | agent.py:5028; alternate.py:3581 | "Do not buy anything, and the same goes for checkout." is refused by v18/v16 and **bought** by v19/v17: any of same/again/already/second reclassifies a ban as a repeat warning. "Orders are disabled again today." buys on every version. | P `r16_gates2.out` |
| S-N6 | P1 | §2 | Fresh S-N1/S-N2/S-N3 wrong purchases. | P `r16_gates_{mu,quote,buy}.out` |
| S-N7 | P2, new, S0 | agent.py:4371 | The follow-up clarification shows an empty "Observed values: ." for parent-owned facts. Both engines also re-ask a property the request already constrains via `@title` (+1 message). | P |

## 5. Recommendation

1. **Both, before any resubmission:** the live blockers S-N1 to S-N4. The unit decision is yours (see the zero-score review §6).
2. **Both:** fix the S-N5 regression, and close the multi-unit, fee-quote and prohibition classes structurally rather than adding more probed phrasings.

**Keep S0, narrowly.**

- The engines are indistinguishable on the live shape and on most fresh gates.
- S0 keeps its one-step TF6 edge.
- S1 is worse on fee quotes, but now recovers from cart refusals.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r16-497a90f0/review-single/`](../../notes/review-evidence/kevin-probes/r16-497a90f0/review-single/). The live harness is `live16.py` and `goals16.py`. Reruns are in `rerun/`. Run `restore_old_agents.sh` first. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Concurrent reviews:** Wesley's round 14 and Anthony's round 16 of the same delivery were in progress in the working tree when this was written.
