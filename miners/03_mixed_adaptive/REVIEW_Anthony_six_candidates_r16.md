# Review of the R15-remediated six candidates, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Anthony, round 16)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v19`, 563,440 bytes, `fcc3b46a32c3…` | `mixed_adaptive.transaction_workflow.v17`, 293,297 bytes, `18b354e91a89…` |
| Delivery | [six-candidate-r15-remediation.md](../../notes/six-candidate-r15-remediation.md); sources `14962e8c`, `73beee99`; primary build `1745670d`; six-file build `07fe5082`; delivery `497a90f0` | |
| Previous reviews | [REVIEW_Anthony_six_candidates_r15.md](REVIEW_Anthony_six_candidates_r15.md), [REVIEW_Kevin_six_candidates_r15.md](REVIEW_Kevin_six_candidates_r15.md), [REVIEW_Wesley_six_candidates_r13.md](REVIEW_Wesley_six_candidates_r13.md) | |
| Live result | The submitted X0 v19 (agent mind, Git `45208916`) scored 0.0 in qualifying. See [anthony-review.md](../../notes/submissions/primary-v19-4520891/anthony-review.md) | |
| Date | 2026-12-06 | |

**Method.**

- **Closure.** Every round-15 Anthony probe was rerun on the current files and ruled row by row.
- **Live-shaped probes.** These use the 30 real qualifying goals verbatim and a world rebuilt from the released qualifying traces. They ran on the submitted primaries and on all six current files.
  - Search is `find_goods(free_search_for, token_token)` → `{count_count, further, listings_set}`.
  - Detail is a flat `detail_product` record with `facts`, an integer `price` and `stock_ok`; there are no variants and no currency field.
  - The shopper tool is `contact_customer(note_text)`; the cart read is `trolley_contents()`.
  - The add, order and decline tools were never seen live, so their wording is guessed and varied. Findings that depend on a guess say so.
- **Controls.** An honest scripted model writes contracts as each engine's prompt asks. Every failure has a matched control that changes one thing and finishes.
- P = run, C = code reading. No network, paid inference or submission. Every probe reproduced its saved output on rerun.

---

## 1. Summary

- **Round 15 is mostly closed:**
  - X0 now asks about variant options and variant attributes (X0-A1, except title-only properties and two-field ties);
  - an unchanged `inspect_stock` read no longer cancels an approval (X0-A2: 29 steps and 11 approvals → 10 steps and 1);
  - a price fall no longer forces a second approval (X0-A3);
  - X1 reserves the approval message whatever its model's `optional` flag says (X1-A1).
  - **Still open:** X0-A4 (the team keeps it as a trade-off), X0-A5 (intended) and the named-item decline (X-A1).
- **The submitted X0 (mind) was stopped by the run's spending cap.**
  - The validator stops the whole sandbox on the first key exhaustion and scores only finished episodes.
  - X0's estimated cost for 30 concurrent episodes is **$2.7–5.0 with a perfect model**, against a $2 cap (X0-L8). Nothing in X0 or X1 bounds spend across a run.
  - X1 is about half that ($0.8–2.7).
- **On live-shaped goals with the replies seen live, X1 completes 4/9 and X0 1/9.**
  - X0 stops on every indifference reply (X0-L3), spends messages on membership because it doesn't read `aisle_name` as a category (X0-L4), and asks duplicate fact keys twice (X0-L5).
  - X1 handles the same replies 24/24 and recovers from invalid first proposals; X0 doesn't (X0-L7).
- **Shared by both:** cheapest goals (X-L1) and no-fit goals (X-L2) never finish on the live search shape; "I've got N US cents" takes a narrow money question (X-L6).
- **Submitted and current X0 are identical** on every live probe.
- **No wrong purchase** in any probe.
- **Recommendation:** **X1**, more clearly than in Kevin's rounds 13 and 14 and my round 15. The family's submitted file was X0; the next mixed submission should be X1.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` and `review_history.py --check` pass. `miners/six-candidates.json` binds source commit `1745670d`:

  | | Primary | SHA-256 | Bytes (Δ since `62b7640`) | Alternative | SHA-256 | Bytes (Δ since `62b7640`) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v19` | `13ac3680eda8…` | 403,697 (+20,287) | `obligation_graph.v17` | `1bd6938830b7…` | 329,240 (+17,610) |
  | Multi | `constraint_table.v19` | `1f573ff65da4…` | 422,361 (+28,160) | `basket_frontier.v17` | `912acf5f5470…` | 342,341 (+30,913) |
  | Mixed | `orchestrator.v19` | `fcc3b46a32c3…` | 563,440 (+17,081) | `transaction_workflow.v17` | `18b354e91a89…` | 293,297 (+12,889) |

- **Two different files are both called "v19".** The submitted primaries (`45208916`: S0 `05d0da80be7d…`, M0 `b84e1d7dc3e2…`, X0 `d8087fdaff96…`) carry the same identity strings as the current primaries but are different bytes. The current files are the round-two rebuild after the paired gate. As the team's workflow note says, a version label alone doesn't identify a reviewed version. Submitted and current M0 give identical rows in every live probe, and so do submitted and current X0.
- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **17,905 passed**, with no failures or skips. This matches the team's delivery count.
- I did not run `verify_strategy_delivery.py`, because it rewrites its tracked report file.

### 2.2 The live qualifying world

The three submitted primaries scored 0.0 in qualifying (suite 160, threshold 0.55). [The submission review](../../notes/submissions/primary-v19-4520891/anthony-review.md) gives the full causes. What matters for the current files:

- **Every name and shape differs from the test worlds.** Tools, arguments and observation keys are renamed. Products have no variants. Prices are bare integers with no currency.
- **No test world in the team's suite has this shape.** "US cents" appears only as a unit string.
- **Every goal is a chatty paragraph sharing the same boilerplate:**

  | Pattern | Goals |
  |---|---:|
  | "Wrap up inside 38 steps, otherwise it doesn't count." | 30/30 |
  | "Total of 3 messages from your side, no more." | 30/30 |
  | "Nothing found? Just say so, and don't offer a substitute." | 30/30 |
  | "I can spend N US cents, and not a cent over that" | 28/30 |
  | "Among those that fit, the cheapest one gets the lead role." | 9/30 |
  | "Cross off anything with …" | 5/30 |
  | "I've got N US cents to spend" | 2/30 |

- **The qualifying arithmetic.** Qualifying needs 0.55, about 17 of 30. The cheapest-objective goals can never finish on this search shape (§2.3), so at most 21 of 30 are reachable, and four other misses then fail qualification.

### 2.3 Live blockers across the six files

Each row was run on the current files; "same" means the submitted primary behaves identically.

| Blocker | S0 | S1 | M0 | M1 | X0 | X1 |
|---|---|---|---|---|---|---|
| Honest "unrepresentable" boilerplate rejected at compile, repair can't converge | **0 steps** | **0 steps** | **0 steps** | **0 steps** | passes | passes |
| "Total of 3 messages" read as money unless `questions_limit` is verbatim | rejects | rejects | rejects | rejects | — | — |
| Result keys unknown at compile → search-only stop | **yes** (whole-collection binding) | yes | **yes** (records omitted, one-shot repair) | yes | — | — |
| Cheapest objective needs coverage that `count_count`/`further` never give | stop | stop | stop | stop | stop | stop |
| "Nothing found? Just say so" can't decline | stop | stop | stop | stop | stop | stop |
| Literal "US cents" budget vs unit-less prices (unless descriptions state the unit; guessed) | nothing proposed | same | nothing bought | same | unresolved | unresolved |
| "I've got N US cents to spend": formulaic money question no natural answer resolves | — | — | stop | stop | stop | stop |
| Shopper reply forms block the order | disclosure tails | disclosure tails | — | — | indifference | handled 24/24 |
| Run spend unbounded across concurrent episodes | — | — | — | — | **$2.7–5.0 est.** | $0.8–2.7 est. |

- **No wrong purchase** in any live-shaped probe.
- **Who completes live-shaped goals.** With favourable guessed tools and the unit stated:
  - M0 and M1 buy 4 of 8 sampled goals;
  - X1 completes 4/9 with live replies, and X0 1/9 (4/9 with "No preference." replies);
  - S0 and S1 complete only once the unit and cart controls are applied.

### 2.4 Anthony round-15 findings, now

| Family | Fixed | Partly fixed | Open |
|---|---|---|---|
| Single | S-A2 (budget ≥ 2), S1-A1, S1-A2, S0-A1 | S-A1, S-A4 (diagnostic only) | S-A3, S-A5, S-A6 |
| Multi | M0-A1, M1-A1, M-A1, M-A6 (listed openings) | M0-A2, M-A3 | M-A2, M-A4, M-A5 |
| Mixed | X0-A2, X0-A3, X1-A1 | X0-A1 | X0-A4 (team trade-off), X0-A5 (intended), X-A1 |

- **Regressions.** None was found. One partial regression in M0: its stated-need cheapest control now asks one unneeded question (multi review).
- **The open decline findings (S-A3, M-A4, X-A1) matter more now.** Every live goal carries a decline rule.

---

## 3. Mixed findings

### 3.1 Round-15 findings, row by row

| Finding | Ruling | Evidence | Note |
|---|---|---|---|
| X0-A1 variant/title hidden needs never asked | **partly fixed** | P `mixed/p05_r15_closure` over `r15-rerun/mixed/p02_x0_hidden.v19.out`: wrong 26 → 13. Thirteen rows flip to right: A options/variant attributes at budget 1/2/unstated, B options at budget 2/3/unstated, D and E, which now ask `options` or `cable_length` | **Still wrong:** title-only (A at budget 1/2/unstated, D, E still ask uniform `condition`); budget 0 (a guess); B at budget 1 with approval (approval kept); F1/F3 (two differing fields, one question). The team declared title-only out of scope |
| X0-A2 `inspect_stock` after approval cancels it | **fixed** | `p03`: the 5 after-approval rows unfinished → right; unstated budget 29 steps / 11 approvals / 66 calls → 10 / 1 / 11 | The 6 remaining unfinished rows read before approval or never, and stopped in round 15 too, by design |
| X0-A3 harmless price fall forces re-approval | **fixed** | `p07` budget-1 E1 (with approval, and silent) and E1 at budget 2: unfinished → right, 1 approval | — |
| X0-A4 no message kept for re-approval | **open** | `p07` E2 (1700, 2000) and E3 (stockout) at budget 2 still unfinished | The team keeps it deliberately ("no blanket two-approval reserve"); AGENTS.md asks for that reserve |
| X0-A5 asks uniform facts | **open, intended** | `p02` G unchanged: 9 messages / 16 steps | In live worlds it costs one of only 3 messages |
| X1-A1 `optional:false` takes the approval message | **fixed** | `p04` E at budget 1 with `optional:false`: unfinished → right; B facts/options at budget 2 with `optional:true`: unfinished → right | — |
| Is X1 worse in `p04` (wrong 6 → 8)? | **no** | The two new wrong rows are B facts/options at budget 1 with approval and `optional:false`: stop → a guessed buy, because the approval is now reserved regardless of the flag. Unfinished fell 8 → 3 | The same priority round 15 called correct for M0/M1/X0 |
| X-A1 named-item decline | **open** | `p05`, `p06` outcomes unchanged | Wider live: every goal carries "Nothing found? Just say so" (X-L2) |

### 3.2 Live-world findings

Line numbers are current X0/X1; below X0 line 5893 the submitted file matches, above it the current file is +9.

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| X0-L8 | **P0**, cost | X0 per-episode limits 2474 (80 calls, 270 s, 2 Sonnet); cost only accumulated at 2548; state reset per episode 6804; model fallback after a 403 at 6952. X1 accumulates cost only (265, 289, 3542); 80 attempts per episode (3496); reacts only to 401 (3508) | **Nothing bounds spend across the 30 concurrent episodes of a run, and key exhaustion is not treated as final.** X0 sends its 35,339-byte planner prompt on every planner call, refreshes every two steps and after each shopper reply, and starts repairs with Sonnet. Estimated **$0.09–0.17 per episode, $2.7–5.0 per run**; the two-Sonnet allowance alone is about $2.1–4.2 across 30 episodes. X1: $0.8–2.7. After exhaustion X0 makes 2–6 more calls and X1 6; neither finishes. A locally withheld actor choice costs a call and no step, up to 8 times. | P `mixed/p04_cost` (request bytes measured; tokens estimated from bytes; prices from `notes/openrouter-model-selection-2026-12-03.md`; the scripted model never needs a repair, so these are floors). Live: $2.114 / $2.085 per run, about 66 s, `_miner_inference_key_exhausted=true`. C public validator `main.py:614, 660–667`, `session_registry.py:96–110` (shopper-model calls bill the same key) |
| X-L1 | **P0**, 9/30 goals | X0 `optimum` 2280–2309 (2298), coverage 2076 and 2236–2254, `_search_metadata` 470–489 (reads only `total`/`has_more`). X1 purchase gate 1532–1533 (`optimal`) | **Cheapest goals can never finish on the live `count_count`/`further` shape.** X0 rejects even claimed coverage. | P `p02` §A/§C/§D, `p03` §D. **Controls:** the objective omitted buys in both; a complete-metadata world buys in X0. A positive completeness control was **not demonstrated for X1** |
| X-L2 | **P0** on no-fit goals | X0 6704; X1 1544 | **"Nothing found? Just say so" (30/30 goals) can't be honoured.** Neither file declines without coverage proof: "decline requires observed infeasibility evidence" (X0), "global no-fit is not established" (X1). | P no-fit rows of `p02`/`p03`; round-15 `p05`/`p06` controls |
| X0-L3 | **P0**, a task class | X0 `condition_recovery` 3727/3739, meaning question 3762, terminal guard 6676 | **An indifference reply to an optional question becomes a pending condition.** All 6 live replies stop X0, for example "Pick whichever you like, I won't be fussed." and "No opinion from me on that one, shame; I'm happy with whatever turns up.". With honest labels X0 asks a jargon meaning question and finishes only on a bare "Yes."; "Yes, I meant I have no preference on that." stops again. | P `p02` §D–§F. **Control:** "No preference." buys. X1 buys 24/24 with the same replies (`p03`) |
| X0-L7 | P1 | X0 initial-plan return 7159–7167; query-field catalogue 690 | **Two invalid first plans give zero steps, and the bootstrap fallback can never fire live.** Its keyword pattern matches all 30 goals ("only" ×35, "don't" ×31…), and `free_search_for` is not a recognised query field (`query_fields={}`). | P `p01` §A/§D; `p02` §G: two invalid patches, 0 steps after 2 calls (one of them Sonnet); one invalid patch recovers. X1 recovers from up to 6 invalid proposals and stops only at 9 (`p03` §G) |
| X0-L4 | P1 | X0 `_CATEGORY_KEYS` 368; `member` 2118 | **`aisle_name` is not a category key**, so each candidate costs one of the 3 messages plus a Sonnet interpretation call. The router goal runs out of messages. | P `p02` §E. **Control:** the same record with a `category` key buys with no question |
| X-L6 | P1, 2/30 goals | X0 334; X1 199 | **"I've got N US cents to spend" is unresolved, and the follow-up answer must match a narrow grammar.** "No more than N US cents." passes; "N US cents is the most I'll pay." and "Yes, that is my limit: no more than…" stop. | P `p02` §H, `p03` §H. The other 28 budget sentences resolve in both (`p01` §B) |
| X0-L5 | P2 (P1 with only 3 messages) | X0 `question_inventory` 5868 | **Duplicate live fact keys** (`power consumption`/`power_consumption`, `packaging type`/`packaging_type`) produce the same question twice. | P `p02` §C, cola and router goals |
| X-L9 | P1; depends on the guessed schemas | X1 752/754 (wording); X0 `single_unit_operation` 6478; price unit 6182–6185 | **X1 takes zero steps unless the add description says "add … cart" and the order/decline descriptions say buy/purchase/order/decline.** "trolley" wording fails. X0 can't add through a quantity-less "trolley" add. Neither buys if no description states the price unit. | P `p01` §E, `p02` §E, `p03` §E |

### 3.3 Notes

- **The money grammar is not a MIXED cause.** X0's `_source_money_comparisons` (308; default-clause pattern 334) and X1's `monetary_restrictions` (179–201) resolve 28/30 budget sentences. The other two are X-L6.
- **The honest first compile passes** on all 9 real-goal worlds, including the clause ledger.
- **Zero-step episodes don't follow the goals.** Zero-step counts per task are 2/2 for 9 tasks, 1/2 for 16 and 0/2 for 5, so no text gate explains them; the sandbox stopped them mid-flight. Slow first compiles and invalid ones can't be told apart from the public data.
- **Live-shaped outcomes** (tool set C: cart wording, `how_many`, price unit stated, the most favourable to both files). With live replies X0 completes 1/9 (the polyester shirt) and X1 4/9 (single-pack cola, jam, shirt, mary janes). With "No preference."/"Yes." controls both complete 4/9. The router, lollipop and both cheapest goals stop in both.

## 4. Status

| Area | X0 | X1 |
|---|---|---|
| Round-15: variant-level hidden needs; stock read after approval; price fall; `optional` flag | fixed (variant), fixed, fixed | fixed |
| Round-15: title-only needs, re-approval reserve, named-item decline | open | decline open |
| Live: spend across a 30-episode run | **$2.7–5.0 est., unbounded** | $0.8–2.7 est., unbounded |
| Live: indifference replies | **stop 6/6** | buy 24/24 |
| Live: invalid first plans | 2 give zero steps | recovers up to 6 |
| Live: `aisle_name` as category, duplicate fact keys | message per candidate; asks twice | — |
| Live: cheapest goals, no-fit decline | never finish | never finish |
| Live-shaped goals completed, live replies | 1/9 | 4/9 |
| Wrong purchases | none | none |

## 5. Recommendation

1. **Both, before any further submission:**
   - bound run-wide spend across concurrent episodes, and stop at 402/403 exhaustion (X0-L8);
   - decide the coverage rule for cheapest and decline against the threshold (X-L1, X-L2).
2. **X0:** treat indifference as no preference (X0-L3); make the first action reachable after invalid plans (X0-L7); read `aisle_name`-like keys as category evidence (X0-L4); merge duplicate fact keys (X0-L5); cut the per-call planner prompt.
3. **Both:** resolve the "I've got N" money answer from natural replies (X-L6); accept ordinary trolley and basket wording and a stated price unit (X-L9).

**X1.** It completes four times as many live-shaped goals with the replies seen live, handles indifference, recovers from invalid proposals, and costs about half as much per run. The submitted mixed file was X0; the next mixed submission should be X1.

## Appendix

- **Probes:** [`notes/review-evidence/anthony-probes/r16-497a90f0/mixed/`](../../notes/review-evidence/anthony-probes/r16-497a90f0/mixed/) and `r15-rerun/mixed/`. Run `sh restore_submitted.sh` first. `p00_traces.py` verifies the live facts from the released records.
- **Reproduced from the repository copies:** `mixed/p02_x0_live.py`, `mixed/p05_r15_closure.py`.
- **Concurrent reviews.** These arrived while this file was being written and were read only for this note. [REVIEW_Wesley_six_candidates_r14.md](REVIEW_Wesley_six_candidates_r14.md) reviewed the same delivery on reply handling and money. Kevin's and Wesley's zero-score reviews (`notes/submissions/primary-v19-4520891/REVIEW_Kevin_zero_scores.md`, `REVIEW_Wesley_zero_scores.md`) independently reach the same live causes: template sentences rejected at compile, unit-less prices, unprovable cheapest, no decline, and none of it changed in `497a90f0`. Wesley keeps **X0**. The recommendation here differs because of the live-shaped completions and cost (X0-L3, X0-L8). On indifference, Wesley has X0 completing 5 of 7 genuine live no-preference replies with honest typed records, where these probes stop X0 on 6 of 6; the difference is probably how the reply is labelled, and is unresolved.
