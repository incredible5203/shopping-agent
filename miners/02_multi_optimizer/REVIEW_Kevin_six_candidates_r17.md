# Review of the R16-remediated six candidates, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Kevin, round 17)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v20`, 443,669 bytes, `404aa9e2485e…` | `multi_optimizer.basket_frontier.v18`, 362,522 bytes, `8bfb7402aaec…` |
| Delivery | [six-candidate-r16-remediation.md](../../notes/six-candidate-r16-remediation.md); delivery `e8bb2e5b` | |
| Previous reviews | [REVIEW_Kevin_six_candidates_r16.md](REVIEW_Kevin_six_candidates_r16.md), [zero-score review](../../notes/submissions/primary-v19-4520891/REVIEW_Kevin_zero_scores.md); team response [kevin-wesley-anthony-r16-feedback.md](../../notes/kevin-wesley-anthony-r16-feedback.md) | |
| Date | 2026-12-07 | |

**Method.**

1. Every earlier probe was rerun: 121 older multi outputs, plus the 15 round-16 scripts.
2. Fresh two-direction gate tests.
3. All 30 real goals were run in our round-16 live harness and the team's live-world harness, in four regimes: unit declared, no unit, "trolley" wording, and `complete:false`.
4. Every step limit 1–38 is swept. No network or paid inference.

---

## 1. Summary

- **Fixed:**
  - N1 for the round-16 wordings: both now buy BL22B red when it is available, and stop after a delivered stockout;
  - N2;
  - N3;
  - N4: genuine indifference 18/18, and M1's dining probe 4/20 → 20/20;
  - "not a cent over" and "I've got N US cents" (natural answers 0/8 → 8/8);
  - the template sentences (an honest ledger compiles 30/30);
  - declared paging;
  - key exhaustion handled correctly in both directions.
- **Live shape, M0 = M1:**
  - **21/30** with a declared unit and plain search, losing the 9 cheapest goals;
  - **0/30** with no unit;
  - **0/30** when the compiler emits `cart.mode` with trolley wording, the unchanged live signature;
  - **0/30** with `complete:false`.
  - The cheapest goals are lost even under exhaustive wording at live counts: 48–188 pages exceed the 38-step limit.
  - Cost is fine at about $0.004 per episode.
- **New wrong-order classes:**
  - **NF1, both:** "Any width is fine, just make sure it's a roomy fit" labelled no-preference drops the requirement and buys the misfit, 11/12 (was 0/12);
  - **NF3, M0, with an honest model:** "Cross off anything with plug type 2 pin / material leather / sleeve length short" buys "2-pin", "genuine leather" and "short sleeve" items. That's 7/9, plus "jet black" 3/3, and the pattern appears in 5 of the 30 live goals;
  - **NF2, M0:** "The cheapest one usually suits me fine" is deactivated, and M0 buys the non-cheapest item 3/8.
- **Recommendation:** **M1**, reversing round 16. M0 gained two wrong-order classes, one of them with an honest model on live goal patterns. Neither file is race-ready.

## 2. Shared live-readiness picture

See the single review's §2 for the table across all six slots, the team-harness fidelity notes and the policy cost.

- With a declared unit and plain search, every family reaches 21/30.
- With no declared unit, all six reach 0/30.
- Whether the live tools declare a unit can only be settled by observing a real world.

## 3. Round-16 findings and the "win" blockers, now

| Item | Ruling and evidence |
|---|---|
| N1 re-check wording | **Fixed for the round-16 wordings.** The team's correction of our checker is right: in "normal", the old engines bought K2pro red, so N1 was already a wrong order there. The class is still open on fresh wording (NF4). |
| N2 / N3 | **Fixed.** On 10 fresh value statements, 0 wrong in either engine. A new M0 variant exists (NF2). |
| N4 indifference | **Fixed:** fresh genuine 18/18 (v19/v17 0/18). The fix introduced NF1. |
| N5 trolley | **Unchanged** when the compiler emits `cart.mode: variant_membership`: 0/30 compile, with 2 calls and 0 env calls (agent.py:2369–2386, alternate.py:2074–2078). Without the mode, 28/30 compile. |
| N5 unit | **Policy kept:** 0/30 when no unit is declared. |
| N5 money negation | **Fixed** (8/8), and goals 10 and 17 now compile first time. |
| N5 `further` cursor | **Partially fixed** (NF7). Page 2 is reached only when the description literally names both `further` and `token_token`. Wesley's cotton-hoodie goal is a cheapest goal, so it is forfeited regardless. |
| N6 | "Check out the facts" and "buys" are fixed; a fresh residual remains (NF6). |
| win: all-or-nothing compile | **Unchanged:** `complete:false` gives 0/30 with 2 calls. |
| win: template sentences | **Fixed:** M0 has `max_steps` and `decline_scope` targets; an honest ledger compiles 30/30. |
| win: "Nothing found? Just say so" | **Declines only under exhaustive search wording:** 30/30 with it, 0/30 with the plain description. |
| win: cost | **Fine:** 2–7 calls and about $0.004 per episode; $0.13–0.17 per run. |

**Liveness diff:** 121 older outputs, 112 identical and 9 changed, every change a gain or cosmetic. There are no lost completions and no new wrong orders. In the round-16 probes, g1's wrong-model orders go from 3 to 0. M1's real-cheapest with the objective omitted now stops by design.

## 4. Live shape

| Regime | Our harness, compile / right of 30 (current; previous) | Team harness, right of 30 |
|---|---|---|
| (a) unit declared | 28 / 21 (25 / 17) | 30 with its exhaustive search (cheapest via page 2); **21** with plain search |
| (b) no unit | 28 / 0 (25 / 0) | 0 |
| (c) trolley + `cart.mode` | 0 / 0 (0 / 0) | — |
| (c) trolley, no mode | 28 / 21 (26 / 18) | 30 exhaustive / 21 plain |
| `complete:false` | 0 / 0 | 0 (2 calls, 0 env) |

The cheapest goals are t-0040fbe66b, t-108fbf1075, t-19e695ad40, t-32cbbe307e, t-38edeb49f9, t-58da11237f, t-a9bf915ffc, t-b47de9595e and t-fc0b16b797.

## 5. New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| NF3 | **P0, wrong order, M0, honest model** | agent.py:2450–2456 | **A new closed-vocabulary rule passes `ne` exclusions before consulting the relate model.** "Cross off anything with plug type 2 pin / material leather / sleeve length short" buys "2-pin", "2 pins", "genuine leather", "leather upper", "short sleeve" and "short-sleeved": 7/9, plus "jet black" 3/3. Only exact spellings ("Leather", "Short") are declined. M1 declines 12/12. The pattern appears in 5 of the 30 live goals. | P `review-multi/gates/g_vocab_live.out` (reproduced from the repo copy), `gates/g_source.out` |
| NF1 | **P0, wrong order, both, omitted label** | agent.py:700–710 (used :3734); alternate.py:2878–2885 (used :2955) | **A requirement worded without a listed keyword, next to an indifference cue, is treated as indifference.** For example, "Any width is fine, just make sure it's a roomy fit". The need is dropped and both buy the misfit, 11/12 (previously 0/12). Controls containing a keyword stop 6/6. | P `gates/g_indiff2.out` |
| NF2 | **P0, wrong order, M0, objective omitted** | agent.py:1941–1942 | **"The cheapest one usually suits me fine" / "always wins" are marked inactive,** and M0 buys the non-cheapest item 3/8. M1: 0/8. | P `gates/g_obj_sel_eff.out` |
| NF4 | P1, both, pre-existing | agent.py:1753–1756; alternate.py:1609–1615 | **"I strongly prefer the red BL22B" alone, with no fallback, buys K2pro red** at step 10, even though BL22B red is the first search row. The guard protects only its exact wordings. Fresh loss wordings: wrong M0 6/8, M1 8/8. | P `gates/g_n1.out`, `gates/g_n1base.out` |
| NF5 | P1, both | agent.py:2338; alternate.py:2015 | **Narrative false stops:** sentences with "had to / must / got to / nothing else" false-stop 5/5, reproducing the live zero signature. A binding sentence labelled condition/preference/context with no target is ordered 3/3. "Skip anything black" with the predicate omitted is bought 4/4. | P `gates/` |
| NF6 | P1, both | — | **The read-tool effect grammar is incomplete:** purchase-bearing descriptions are dispatched by M0 4/8 and M1 5/8. M0 also false-stops on "purchases are made in a different step." | P |
| NF7 | P1, live | agent.py:2879–2893; alternate.py:2251–2257 | **Paging, completeness and declines depend on invented description sentences,** and are infeasible at live counts. | P |
| — | P2 | — | The trolley `cart.mode` gate is unchanged. M0 is non-monotone at step limit 8 on one trolley goal. M1 now redacts its stop reasons, which makes diagnosis harder. | P |

## 6. TF6

These results are byte-identical to the round-16 rerun:

- M0 minimum 14, M1 15, for plain, honest-trigger normal and unrelated-event runs;
- the stockout never finishes (stops at 17 and 16);
- the synthetic permission sentence buys beige at 21.

## 7. Recommendation

1. **M0:** check `ne` exclusions with the relate model or a normalised comparison before passing them (NF3); keep frequency phrasing about "cheapest" active (NF2).
2. **Both:**
   - an indifference cue must not absorb a co-occurring requirement (NF1);
   - the `cart.mode` trolley gate and `complete:false` must not end the episode at step 0.
3. **Before resubmission:** settle the live unit question by observation (single review §2).

**M1.** It has no new M1-only wrong order, while M0 gained two, one of them with an honest model on 5/30 live goal patterns. That outweighs M0's one-step TF6 edge.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-multi/`](../../notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-multi/) (`rerun16/`, `team/`, `gates/`, `liveness/`, `prev/`). See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Concurrent review:** Wesley's round 15 of the same delivery was in progress in the working tree when this was written.
