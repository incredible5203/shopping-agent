# Review of the R15-remediated six candidates, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Kevin, round 16)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table` "v19", 422,361 bytes, `1f573ff65da4…` | `multi_optimizer.basket_frontier` "v17", 342,341 bytes, `912acf5f5470…` |
| Delivery | [six-candidate-r15-remediation.md](../../notes/six-candidate-r15-remediation.md); delivery `497a90f0` | |
| Previous review | [REVIEW_Kevin_six_candidates_r15.md](REVIEW_Kevin_six_candidates_r15.md); team response [kevin-wesley-anthony-r15-feedback.md](../../notes/kevin-wesley-anthony-r15-feedback.md) | |
| Live result | The **earlier** "v19" M0 (`b84e1d7d…`, Git `4520891`) was submitted as **win** and scored 0. See [Kevin's zero-score review](../../notes/submissions/primary-v19-4520891/REVIEW_Kevin_zero_scores.md). | |
| Date | 2026-12-06 | |

**Method.**

1. All earlier probes were rerun on `497a90f0`.
2. Fresh two-direction gate tests.
3. A live-shaped world uses the real tool names and shapes and all 30 real goal texts. The add, checkout and decline tools and all descriptions are invented, with 3 compile retries per variant. Honest scripted model outputs; the submitted M0 runs on the same grid.
4. Every step limit 1–30 is swept. No network or paid inference.

---

## 1. Summary

- **Every verdict change in the 121 older multi outputs is a gain:**
  - preposed wrong purchases → ok;
  - basket, cheapest top-k and objective stops → buys;
  - explanation requests → full;
  - trigger wording → red.

  There are no lost completions and no new wrong orders in the corpus.
- **Anthony's M0-A1 (the hidden-need wrong purchase) is fixed,** and so are M-A1, M-A6 and M1-A1.
- **New wrong-purchase classes on fresh wording:**
  - **N1, both:** re-check wording ("check this before changing models") skips the ordered-source guard, so both buy the non-preferred-model red on TF6 when the compiler omits the fallback (6/6; v18/v16 stopped);
  - **N2, M0:** a negator just before a real "cheapest" deactivates it, and M0 buys a non-cheapest item 2/6;
  - **N3, M1:** "Olive is best for me." passes as a meaning-only Yes and M1 buys.
- **Live shape: the current files behave exactly like the submitted bytes.**
  - A trolley-worded checkout tool fails compile twice with 0 world calls, the qualifying signature.
  - No stated unit means 0/30 right.
  - `complete:false` means 0/30.
  - At best, 17–18 of 21 non-cheapest goals finish, and the 9 cheapest goals never do.
- **Recommendation:** M0, marginally. Neither should race until the live blockers are fixed.

## 2. Round-15 findings and Anthony's, now

| ID | Ruling (v18/v16 → v19/v17) | Evidence |
|---|---|---|
| F1 "If … before changing" | **Partially fixed, plus N1.** `guard_simple` 0 → 1/6 (only the quoted sentence). r11 `exp5`/`exp5b` recover 15/18 rows. Fresh harmless conditionals: M0 1/12, M1 6/12. The raise still precedes the represented-fallback skip (agent.py:1721–1722, alternate.py:1578–1579). "before switching" is fixed. | rerun `tf6/`; `gates/g1.out` |
| F2a incidental "cheapest" | **Partially fixed, plus N2.** Kevin's 12: 0 → 9/12. Fresh 8: M0 2/8, M1 3/8. | `gates/g2.out` |
| F2b honest "lowest total" | **Partially fixed.** Kevin's 18: 5 → 7/18. Fresh 8: 2 → 5/8. | `gates/` |
| F3 preposed | **Fixed on Kevin's 50; M1 residual** (N3). Fresh 15: M0 0 wrong, M1 1. | `gates/g3.out` |
| F4 read tools with purchase effects | **Mostly fixed:** 4 → 0 unsafe; fresh 1/6 ("Each search buys the top result."). New false stop: "Check out the facts with view." (agent.py:1766). | `gates/` |
| M-N1 basket totals | **Partially fixed.** With bare answers ("Under 500 PHP."): 7 → 20/22. With "…in total." answers: 7/22. | rerun `money/` |
| M-N2 / M-N3 descriptions | **Partially fixed.** Search and view 6 → 13/20. Message with approval 5 → 9/16 (M0) and 7/16 (M1). | |
| M-N5 explanation requests | **Partially fixed:** fresh 20 → 4/20 (M0) and 5/20 (M1). | |
| Anthony M0-A1 | **Fixed:** S3/direct 0/3 → 3/3; S10/direct 0/2 → 2/2. | `anthony/` |
| Anthony M0-A2 | **Partially fixed.** Lowest weight 3/3. Cheapest 2/3: at q=1 the question goes to weight (M1 too). | `anthony/` |
| Anthony M-A1, M-A6, M1-A1 | **Fixed** | `anthony/` |
| Anthony M-A3 cart wording | **Fixed for the literal word "cart" only** (agent.py:2249, alternate.py:1976). See the live shape. | `live/` |

## 3. Live-shaped world

The three slots, M0, M1 and the submitted M0, gave identical counts in every variant.

| Variant | Compile accepted | Right orders |
|---|---|---|
| Invented add/checkout tools say "trolley", contract uses `cart.mode:variant_membership` | **0/30** (2 calls, 0 env: the live signature) | 0 |
| Same, without the cart mode | 26/30 | 18/30 |
| Descriptions don't state a unit | 25/30 | **0/30** |
| `complete:false` | 0/30 | 0 |
| Descriptions state "Prices are in US cents.", direct-buy tool | 25/30 | 17–18/30 |

- **The trolley repair messages:** M0 "variant cart membership needs matching quantity-less add and order contracts"; M1 "single-variant cart declaration is not grounded".
- **Units:** a unit is accepted only from a record path or a verbatim tool-description quote (agent.py:2624). With no unit stated, every budgeted task stops with "no verified feasible basket".
- **"…not a cent over"**, which is in essentially every goal: after an honest source-debt repair, 0/8 natural answers are accepted, because the new negation check rejects it (agent.py:3968, alternate.py:3346–3348).
- **Cheapest goals** all stop, even with an "exhaustive" description. The live search returns a `further` cursor, but completeness needs a boolean `has_more` (agent.py:2744, alternate.py:2142).

## 4. New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| N1 | **P0 class, wrong order, both** | `reverification_conditional` agent.py:1666 (called at :1720); `recheck_only` alternate.py:1554 (:1577) | Consequences such as "check the beige / review the alternatives / check this before changing models" skip the ordered-source guard. On TF6, with the fallback omitted by the compiler, both buy the non-preferred-model red in normal and stockout runs, 6/6; v18/v16 stopped. This reopens the order class the team's paired gate flagged as a release blocker. | P `gates/g1.out` part B |
| N2 | **P0 class, M0** | `superlative_governor` agent.py:1830, :1921 | A negator shortly before a real cheapest request ("not fussy about colour just the cheapest") marks it inactive. With the objective omitted, M0 buys the non-cheapest item 2/6. M1's `superlative_active` (alternate.py:1688) uses a wider negator window. | P `gates/g2.out` |
| N3 | **P0 class, M1** | `appositive_values` alternate.py:1128 | "Olive is best for me." is accepted as a meaning-only Yes, and M1 buys. | P `gates/g3.out` |
| N4 | **P1, live, both, pre-existing** | agent.py:3539–3545; alternate.py:2806–2811 | Only the literal "no preference" clears a preference answer. "No opinion from me on that one, shame; I'm happy with whatever turns up." and "Pick whichever you like, I won't be fussed." trigger a withdrawal question, then a stop. M0 now asks discovery questions more often, so it is more exposed. | P `live/p2_nopref.out` |
| N5 | **P1, live** | §3 | The cart-literal gate, the unit gate, "not a cent over" and the boolean-`has_more` requirement. | P `live/p1_dining.out` (reproduced from the repo copy), `live/p3_*.out` |
| N6 | P2 | §2 | The "check out" phrasal false stop and the "buys" effect miss. | P |

## 5. Recommendation

1. **Both, before any resubmission:** the live blockers in §3, the cart vocabulary, the units, the money negation and paging, plus N4. The unit and top-k policies are yours to decide (zero-score review §6).
2. **Both:** N1, by scoping the re-check exemption to sentences that don't express a fallback order.
3. **M0:** N2. **M1:** N3.

**M0, marginally.** This reverses my round-15 lean to M1.

- Anthony's M0-A1, the reason for that lean, is now fixed.
- M0's remaining wrong order (N2) depends on the compiler omitting the objective, whereas M1's (N3) doesn't.
- M0 keeps its one-step TF6 edge (14 against 15).

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r16-497a90f0/review-multi/`](../../notes/review-evidence/kevin-probes/r16-497a90f0/review-multi/) (`live/`, `gates/`, `anthony/`, `liveness/`). Run `restore_old_agents.sh` first. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Concurrent reviews:** Wesley's round 14 and Anthony's round 16 of the same delivery were in progress in the working tree when this was written.
