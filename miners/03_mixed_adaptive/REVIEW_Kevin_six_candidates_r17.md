# Review of the R16-remediated six candidates, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Kevin, round 17)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v20`, 604,719 bytes, `aea6ead76886…` | `mixed_adaptive.transaction_workflow.v18`, 313,133 bytes, `8083a622d8c1…` |
| Delivery | [six-candidate-r16-remediation.md](../../notes/six-candidate-r16-remediation.md); delivery `e8bb2e5b` | |
| Previous reviews | [REVIEW_Kevin_six_candidates_r16.md](REVIEW_Kevin_six_candidates_r16.md), [zero-score review](../../notes/submissions/primary-v19-4520891/REVIEW_Kevin_zero_scores.md); team response [kevin-wesley-anthony-r16-feedback.md](../../notes/kevin-wesley-anthony-r16-feedback.md) | |
| Date | 2026-12-07 | |

**Method.**

1. Every earlier probe was rerun: 178 older mixed outputs, the 25 round-16 outputs, and Anthony's X0 probes.
2. Fresh two-direction gate tests, with event delivery asserted.
3. All 30 real goals were run on the team's live-world harness, and three goals from the real catalogue on our round-16 harness.
4. Cost is estimated two ways: at $0.0116 per call, and at $0.263 per request-MB.
5. Every step limit 1–30 is swept. No network or paid inference.

---

## 1. Summary

- **Fixed:**
  - **X0 now handles all 7 released indifference replies,** at question budgets 1, 2 and unstated (was 0/7). That was the demonstrated live failure of the submitted `mind`.
  - X-N2 on `view` and `inspect_stock`: no order at 470 at any limit, and the true-430 mirror now buys after one re-read;
  - X1 accepts "Add/Put a listing into the trolley";
  - "another colour" T2 8/8;
  - X0's bytes per call fall by a third (44 → 30 KB);
  - both stop after one request following a definitive 403/402.
- **Live shape:**
  - **30/30** for both on the team harness with a declared unit;
  - **21/30** with a plain search description, losing all 9 cheapest goals;
  - **0/30** with no declared unit.
  - X0 completes the cheapest goals only when the search description contains the exact phrases its parser expects; X1 fails them all.
  - Cost is still above the ≈ $0.067 share on most paths: X0 success $0.089–0.141, blocked $0.13–0.22. A 30-episode run projects to $1.9–4.2 if every episode succeeds, and $3.4–6.6 if they block. Nothing bounds run-level work.
- **New wrong order, X0 (finding A):** when the planner omits the reply, "Pick whichever you like, I've got no separate mic." makes X0 buy the webcam without a microphone, at limits 9–30. The previous version was safe. Disabling the new `scoped_indifference` restores 5/5 safe outcomes.
- **Pre-existing wrong order, both (finding B):** a price rise seen only on a later compare or search read leads to an order at 470 against 459. X1 does this on search rows even with the natural planner.
- **Recommendation:** **X0**, marginally, **once finding A is fixed**. This reverses rounds 13–16: X0 has caught up on live-shape liveness. Neither file is race-ready.

## 2. Shared live-readiness picture

See the single review's §2 for the table across all six slots, the team-harness fidelity notes and the policy cost.

The team's historical gate ran 18 MIXED probes that need arguments without them, producing 0 episodes. These included `p_appr`, `p_conflict`, `s0`/`s1_sweeps` and our live `one.py`. Its "0 unsafe / no lost completion" claim therefore doesn't cover them.

## 3. Round-16 findings and the "mind" blockers, now

| Finding | X0 | X1 |
|---|---|---|
| X-N1 unit gate (policy kept) | 0/30 with no declared unit; it stops safely with `no_progress_stop` after using all 3 messages (agent.py:6622–6625) | 0/30, unresolved (alternate.py:769–775) |
| X-N1 "cart" wording | not applicable; all 9 fresh wordings work | **Partially fixed:** "Add/Put a listing into the trolley" passes 30/30, but 6/8 fresh add wordings and 2/3 checkout wordings still give 0 steps (alternate.py:788, 795–798) |
| X-N1 cost | 44 → 30 KB per call; blocked episodes 20–24 → 14–19 calls; still above the share | about the same |
| X-N2 on `view`/`inspect_stock` | **Fixed** | **Fixed**; with an insisting planner it churns add/remove until step 30 |
| X-N2 on other reads | **Still open** (finding B) | **Still open** for search rows without an event (finding B) |
| X-N3 live indifference | **Fixed on the released replies** (7/7); fresh wordings 2/8, plus finding A | 6/7 live, 6/8 fresh, unchanged |
| X-N4 | "another colour" T1 1/8 and T2 8/8 (were 0/8 and 5/8); list-typed `response_schema` accepted | same |
| mind: key exhaustion | 1 request after a definitive 403/402, then stop (was 2–4); **no run-level bound** | 1 request (was 6) |
| mind: 36 KB planner | the first compile still sends 36.1 KB; routine refreshes 14.5–24.2 KB | 13.6 KB |
| mind: optional questions | blocked episodes still spend 3/3 messages; one asks "requirement for collar type?" although the goal states the collar | 0–1 messages |
| mind: `aisle_name` membership | a `category_path` binding, otherwise one identity question per order (agent.py:6601, 2984, 3028) | membership blocker |
| mind: cheapest coverage | only with the exact sentences the parser expects (agent.py:2191) | same (alternate.py:2822) |

**Team claims.** Partly false: that the mandatory fresh read before purchase is reconciled (finding B), "no genuine lost completion", and "0 unsafe". True: the ~69% payload reduction (67% measured) and the exhaustion stop.

**Liveness diff.**

- 178 older outputs: 137 identical, 41 changed.
  - Neutral (25): fewer planner calls, label changes, guard text.
  - Gains: `p_trig` C14/C17 in both, `p_money` "My limit is 32 credits.", and `exp_crash` making one fewer search.
- **Lost:**
  - X1 `p_appr`, price 30 → 25 or 35 delivered by event, 2 of 9 cases (finding E);
  - X0 `t0_rich_sweep` with BL22B-only rows: minimum limit 12 → 14 (disclosed).
- The round-16 probes are all fixes or gains, and Anthony's 112 X0 outcomes are identical.

## 4. Live shape and cost

| Regime | X0 now | X0 at `497a90f0` = submitted | X1 now | X1 at `497a90f0` |
|---|---|---|---|---|
| (a) unit declared, team harness | 30/30, 12.1 calls, 27.9 KB, $0.141 / $0.089 | 0/30, 17.2 calls, 34.6 KB, $0.200 / $0.157 | 30/30, 12.5 calls, $0.145 / $0.089 | 19/30 |
| (a) our harness, shirt goals | order in 8 calls, 29.8 KB, $0.093 / $0.062 | order in 8 calls, 44.3 KB | order in 9 calls, $0.104 / $0.068 | same |
| (a) our harness, router no-fit | stop, 19 calls, $0.220 / $0.169 | stop, 24 calls, $0.278 / $0.294 | stop, 18 calls | same |
| (b) no unit | 0/30, 17.5 calls, $0.203 / $0.129 | 0/30 | 0/30, 19.2 calls | 0/30 |
| (c) "trolley" wording | 30/30 | 0/30 | 30/30 | 0/30 at 0 steps |
| Live indifference reply (our harness) | orders in 9 calls | no finish, 21 calls | orders in 10 calls | — |

Blocked episodes escalate to 2 Sonnet and 3 Luna calls in both engines.

## 5. New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| A | **P1, regression, wrong order, X0** | `scoped_indifference` agent.py:4473; rationale clause at 386 | **When the planner omits or mislabels the reply, an indifference cue absorbs a co-occurring real need.** "Pick whichever you like, I've got no separate mic." or "Any of them will do, I'm on calls all day with no headset." makes X0 buy the webcam without a microphone, at limits 9–30. `497a90f0` makes no wrong buy at any limit. Disabling the function, a one-line diagnostic patch that is not committed, restores 5/5 safe outcomes. | P `review-mixed/fresh17/f_nopref17.x0_2.out` (reproduced from the repo copy), `f_nopref17_sweep2.out`, `f_nopref17.x0_2_noscoped.out` |
| B | **P1, wrong order, pre-existing, both** | X0 agent.py:5195 (needs `id_path`; the TF6 compare tool takes `product_ids`); X1 alternate.py:3489 (skips search rows for listings already opened) | **A price rise seen only on a later non-view read leads to an order above the cap:** BUY at 470 against 459, limits 8–30. X0 does this on compare receipts (with the event delivered) and on search, with an insisting planner. X1 does it on a search row with no event, even under the natural planner. Both order straight after the search, with no fresh read. | P `fresh17/f_conflict17c.*`, `f_search_sweep17.*`, `f_compare_sweep17.*` |
| C | P1, both | agent.py:3509; alternate.py:1146; hedge prefix agent.py:54 | **Follow-ups that reorder the fallback are matched by a keyword list, and sentences not starting with "if" are never examined.** Fresh contradicting follow-ups ("…hang on until it's restocked.", "Ideally, I'd wait…") still lead to beige after the loss: X0 6/6, X1 5/6. X0 newly fails open on "If feasible…". Harmless fresh follow-ups pass only 4/7; the other 3 stop at 0 steps. | P `fresh17/f_followup17.*` |
| D | P1, process | — | Harness fidelity and the 18 probes run without arguments (§2). | — |
| E | P2, lost completion, X1 | — | A stale row at 30 plus an event at 25 or 35: X1 re-reads, then stops unresolved at step 9. `497a90f0` bought after fresh approval. | P `appr/p_appr17.py` |
| F | P2 | — | X1's add/checkout vocabulary is still narrow. X0 accepts the negated description "Does not add…" as an add tool. | P `team/vocab_x1.jsonl` |
| G | P2, cost | — | X1 churns to 30 steps (≈ $0.35) under an insisting planner; blocked episodes escalate models; X0 asks optional questions when blocked. At tight limits (4–7), X0's new finishing reserve buys without asking a question, so a hidden need is missed. | P |

## 6. TF6

Unchanged from `497a90f0`:

- X0 asking about all products: minimum 11 for plain, stockout and unrelated-event runs.
- X0 asking about the selected product only: minimums 8, 12 and 8.
- X1: minimums 6, 10 and 6.

## 7. Recommendation

1. **X0:** an indifference cue must not discharge a co-occurring need when the reply's label is omitted or wrong (A).
2. **Both:**
   - treat a price rise on any read, including compare and search, as an unknown price until it is re-read (B);
   - examine every follow-up sentence that can reorder the fallback, not only "if" sentences (C).
3. **Both:**
   - shrink X0's first-compile prompt;
   - stop optional questions in blocked episodes;
   - add a per-episode spend budget.
4. **Before resubmission:** settle the live unit question by observation (single review §2).

**X0, marginally, once A is fixed.**

- X0 now handles the live indifference wording, finishes 30/30 on the team harness and is a third cheaper per call.
- X1 is unchanged on indifference, only partly fixed on trolley wording, and orders wrongly on search rows under the natural planner.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/`](../../notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/) (`fresh17/`, `appr/`, `team/`, `live/`). See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Concurrent review:** Wesley's round 15 of the same delivery was in progress in the working tree when this was written.
