# Review of the R16-remediated six candidates, single precision: S0 `agent.py` and S1 `agent_v1.py` (Kevin, round 17)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v21`, 443,226 bytes, `f41e554d60d6…` | `single_precision.obligation_graph.v19`, 362,651 bytes, `a172342331a8…` |
| Delivery | [six-candidate-r16-remediation.md](../../notes/six-candidate-r16-remediation.md); delivery `e8bb2e5b` | |
| Previous reviews | [REVIEW_Kevin_six_candidates_r16.md](REVIEW_Kevin_six_candidates_r16.md), [zero-score review](../../notes/submissions/primary-v19-4520891/REVIEW_Kevin_zero_scores.md); team response [kevin-wesley-anthony-r16-feedback.md](../../notes/kevin-wesley-anthony-r16-feedback.md) | |
| Date | 2026-12-07 | |

**Method.**

1. Every earlier Kevin probe was rerun: 380 runs for rounds 11–15, all exiting 0, plus the round-16 probes.
2. Fresh two-direction gate tests: is the unsafe case still stopped, and is the ordinary case still allowed?
3. All 30 real goals were run in two worlds:
   - **our round-16 live harness;**
   - **the team's new live-world harness** (`62f7f17c`), under several description regimes.

   Live result counts were reproduced from the released traces.
4. Every step limit is swept. No network or paid inference. Cost uses the observed live $0.014 per call.

Unique identities per build are now in place, which closes the round-16 "v19" ambiguity.

---

## 1. Summary

- **Fixed:**
  - the 7 released indifference replies (7/7);
  - the `listings_set` whole-list binding (30/30);
  - the S-N5 prohibition regression;
  - the round-15 multi-unit wrong orders (9/18 → 0/18);
  - the duplicate-key re-ask;
  - S1 now calls fee quotes.
  - Every real goal compiles honestly (30/30), and the "missing questions_limit" path now has a diagnostic.
- **Live-shape ceiling under the two kept policies:**
  - a unit must be declared in the exact form the parser expects;
  - "cheapest" still needs proof of the whole catalogue.

  With the team's invented exhaustive search wording, both engines finish **30/30**. With a plain, live-like search description they finish **21/30**, losing all 9 cheapest goals. With no declared unit they finish **0/30**. With a natural cart-total sentence ("All prices and the grand total are in US cents.") they also finish **0/30**: the grammar is fitted to one sentence form.
- **At live result counts,** a median of 44 rows and up to 750, the new pagination follows pages with no feasibility check. A cheapest or nothing-found episode costs 36–38 steps and 63–67 calls (**≈ $0.90**). Even the best-case success costs **2.3–2.9×** the ≈ $0.067 share per episode.
- **Fresh wording still produces wrong orders**, on the same classes as before:
  - insertion count 5/12;
  - prohibitions 11/14;
  - fee quotes over the payable 10/10 ("including VAT/GST", "surcharge");
  - **new:** a substantive reply mislabelled as indifference is accepted 3/5 (was 0/5).
- **Recommendation:** **S1**, narrowly. This reverses fifteen rounds of S0, on live-shape robustness. Neither file is race-ready.

## 2. Shared live-readiness picture, all six

| Regime (30 real goals) | S0 / S1 | M0 / M1 | X0 / X1 |
|---|---|---|---|
| Team harness, unit declared, its exhaustive search wording | 30 / 30 | 30 / 30 | 30 / 30 |
| Unit declared, plain live-like search | 21 / 21 (cheapest 0/9) | 21 / 21 | 21 / 21 |
| No unit declared | **0 / 0** | **0 / 0** | **0 / 0** |
| Cart tools worded "trolley" | same as cart | 0/30 when the compiler emits `cart.mode` (the live signature), else 21 | 30 / 30 (X1 still fails 6/8 fresh add wordings) |
| `complete:false` from a careful model | — | 0/30, 2 calls, 0 env | — |
| $/episode against a ≈ $0.067 share | 0.15–0.17 success; ≈ 0.90 paging at live counts | ≈ 0.004 | 0.09–0.14 success; 0.13–0.22 blocked |

- **The kept policies cap the score.** With a qualifying bar of about 17/30 (Anthony), the ceiling is 21/30 even in the best case, and **0/30 if the live tools don't declare a unit in a parsed form**.
- **Whether they do is the single biggest unknown.** The released traces don't contain the tool descriptions. Only an observation of a real world can settle it, such as the official local practice test (`git lfs pull`, `docker compose run test`, which needs paid inference) or a new live run. That is your decision.
- **Run-level spend is still unbounded.** The new stop after a definitive 403/402 is correct, but it acts only after the key is spent.
- **The team's harness is a best case, not a live replica.**
  - Its search and unit sentences are the exact forms the parsers match.
  - Catalogues hold 5–9 rows, while live results have a median of 44 and reach 750.
  - Its page tokens are tied to the query, while live tokens repeat across queries. Live search doesn't match every query word (163 of 334 rows contain all of them), and all released pages are price-sorted.
  - Live facts disagree between spaced and underscored spellings in 13 of 89 pairs; the harness makes them identical.
  - Its responders label every reply, so a real new condition in a reply is never tested.
- **The team's historical gate ran 18 MIXED probes that need arguments without them,** producing 0 episodes. Its "0 unsafe / no lost completion" claim doesn't cover those probes.

## 3. Round-16 findings and the "free" blockers, now

| ID | Ruling | Evidence |
|---|---|---|
| S-N1 unitless price | **Settled policy, partly unblocked.** A declared unit is honoured for listing prices (agent.py:1664, alternate.py:966). For cart totals it is honoured only when a sentence names the total field with the unit in exact case (agent.py:1904, alternate.py:1209). | `review-single/` grids |
| S-N2 indifference | **Fixed for the 7 released replies.** Fresh genuine indifference finishes only 1/10. **New:** mislabelled substantive replies are accepted 3/5. | `r16rerun/probes/live_indiff.out`, `gates/lg_indiff.out` |
| S-N3 "Nothing found" decline | **Partially fixed (policy).** Declines only under exhaustive search wording; our harness never declines. | |
| S-N4 "43 inches" | **Partially fixed.** Only the exact plural parses. "43 inch", "43 Inch", 43" and "43-inch" never order (no wrong orders either). The duplicate-key re-ask is fixed. | `gates/lg_measure.out` |
| S-N5 prohibition regression | **Fixed** (0/6) | `r16_gates2.out` |
| S-N6 fresh classes | **Fixed for the round-16 rows only;** the classes stay open (§4) | `gates/*.out` |
| S-N7 "Observed values: ." | **Unchanged** | |
| free: whole-list binding | **Fixed** (30/30) | `live/extra.py` |
| free: compile/repair → `return []` | **Partially fixed.** Honest compile 30/30. New path: harmless polite context sentences give 2 calls and 0 steps; no live goal contains one. | `gates/lg_directive.out` |
| free: paging / cheapest | **Partially fixed.** Only the exact "pass F as A … F is null on the last page" grammar is followed, and it is infeasible at live counts. | `gates/lg_page.out`, `live/padded_team.json` |
| free: run cost | **Unchanged, slightly worse:** +2 calls per success, +6 per stop. | `live/grid30.jsonl` |

The team's correction on quote transients is right: one failure now leads to a buy, and two to a bounded stop.

**Liveness diff:** 80 older single outputs, 69 identical and 11 changed.

- **Gains:** the round-15 multi-unit wrong orders (9/18 → 0/18); S1 now calls fee quotes.
- **Lost completions, 2, both from the settled no-alias rule:** `s5_currency` ("₱459") and `exp7` ("₱500 max").
- **New wrong orders:** 0.

## 4. Fresh two-direction gates

S0 and S1 are equal unless noted; figures are v19/v17 → v21/v19.

| Gate | Unsafe direction (wrong purchase) | Ordinary direction (completion) |
|---|---|---|
| Insertion count | wrong quantity 5/12 → 5/12 | 8/8 → **5/8** ("doubles as", "pair of earrings", "a dozen calls") |
| Purchase bans | 12/14 → 11/14 ("Do not proceed to checkout." still buys) | 7/10 → 6/10 |
| Fee quote, `requires_quote` off | over the payable 10/10 → 10/10 | 6/6 |
| Empty `money_unit` | still orders against an undeclared store (all versions) | — |
| Value claim vs cited field | — | normalised claims 6/9 → **0/9** |
| Read tool with a purchase effect | dispatched 4/4 → 4/4 | harmless wording: S0 3/4 → **1/4**, S1 3/4 |
| Directive labelled as context | binding mislabel ordered 3/3 → 2/3 | harmless 3/3 → **0/3** (2 calls, 0 steps) |
| Continuation wording | — | 0/6 fresh phrasings (only the team's sentence works) |

## 5. New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| S17-1 | **P0, resource, both** | agent.py:1778–1835; alternate.py:1096–1170 | **Pages are followed with no feasibility check against `count_count`:** 36–38 steps and 63–67 calls (≈ $0.90) per cheapest or nothing-found episode at live counts. | P `review-single/live/padded_team.json` |
| S17-2 | **P0, pre-existing, both** | — | **Cost per episode is above the share** (§2), with no run-level budget. W07 acts only after definitive exhaustion. A 30-episode run projects to $4.6–6.9. | P `live/grid30.jsonl` |
| S17-3 | P1, both | agent.py:1904; alternate.py:1209 | **The cart-total unit grammar is fitted to one sentence form;** natural declarations fail 0/30. S0 then churns the cart (agent.py:5150–5157). | P |
| S17-4 | P1, both | agent.py:2032; alternate.py:1326 | **Any separator spelling difference counts as a contradiction,** even when both values satisfy the condition. Released products p-137822d008c1 and p-19e2a107e709 are examples. | P `gates/lg_alias.out` |
| S17-5 | P1, both | agent.py:615–628; alternate.py:1048–1052 | **Exact-equality value claims:** a normalised claim keeps the condition unknown, and S1 burns all 3 messages. | P `gates/claim_case.out` (reproduced from the repo copy) |
| S17-6 | P1, both | agent.py:3219–3245; alternate.py:2692–2720 | **The indifference carrier gate accepts mislabelled substantive replies** (3/5). | P `gates/lg_indiff.out` |
| S17-7 | P1, S0 | agent.py:1207 | **A 30-character gap in the purchase-effect pattern** marks the search tool terminal on harmless "charges" wording, giving a 0-step episode. S1's 3-word gap (alternate.py:735) avoids it. | P `gates/lg_effect.out` |
| S17-8 | P1, both | agent.py:962/975; alternate.py:666/1961 | **The directive gate refuses harmless context sentences** (2 calls, 0 steps) and misses "Kindly…". | P `gates/lg_directive.out` |
| S17-9 | P2, both | agent.py:2654; alternate.py:1973 | **An empty unit bypasses the literal-unit rule.** | P |
| S17-10 | P2, S1 | alternate.py:4788 | **A step-limit exhaustion is reported** as stage "finished" with outcome "unresolved". | C |

## 6. TF6

- **Recorded shape, unchanged:** S0 minimum 6 (plain) and 20 (triggered stockout); S1 7 and 21.
- **Live shape, S0 = S1:** minimum 4 (plain), 6 (cart), 11 (cheapest), 4 (hidden need), 7 (decline). All monotone, with 0 unsafe. v19/v17 never completed cart, cheapest or decline.

## 7. Recommendation

1. **Before any resubmission, find out what the live tool descriptions actually say,** from the practice world or a live observation. The unit policy alone decides between 0/30 and 21/30.
2. **Both:**
   - bound paging by `count_count` and the step and spend reserve (S17-1);
   - add a per-episode spend budget (S17-2);
   - accept natural cart-total unit sentences (S17-3);
   - treat separator and case variants of the same value as equal (S17-4, S17-5);
   - stop accepting mislabelled substantive replies as indifference (S17-6).

**S1, narrowly.**

- The engines are indistinguishable on all 30 goals and on the fresh gates, with 0 wrong orders across 2,068 live-shape episodes.
- S1 is more robust to how the live tools might be worded: it accepts a unit sentence naming the total field, avoids S0's purchase-effect false stop, and costs 21 calls against 31 in the failing prices-plus-cart case.
- S0 is about 1 call cheaper on success, and keeps its one-step TF6 edge.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/`](../../notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/). See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Concurrent review:** Wesley's round 15 of the same delivery was in progress in the working tree when this was written.
