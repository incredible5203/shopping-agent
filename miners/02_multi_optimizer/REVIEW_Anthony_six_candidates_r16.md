# Review of the R15-remediated six candidates, multi-attribute optimization: M0 `agent.py` and M1 `agent_v1.py` (Anthony, round 16)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v19`, 422,361 bytes, `1f573ff65da4…` | `multi_optimizer.basket_frontier.v17`, 342,341 bytes, `912acf5f5470…` |
| Delivery | [six-candidate-r15-remediation.md](../../notes/six-candidate-r15-remediation.md); sources `14962e8c`, `73beee99`; primary build `1745670d`; six-file build `07fe5082`; delivery `497a90f0` | |
| Previous reviews | [REVIEW_Anthony_six_candidates_r15.md](REVIEW_Anthony_six_candidates_r15.md), [REVIEW_Kevin_six_candidates_r15.md](REVIEW_Kevin_six_candidates_r15.md), [REVIEW_Wesley_six_candidates_r13.md](REVIEW_Wesley_six_candidates_r13.md) | |
| Live result | The submitted M0 v19 (agent win, Git `45208916`) scored 0.0 in qualifying. See [anthony-review.md](../../notes/submissions/primary-v19-4520891/anthony-review.md) | |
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
  - M0 continues discovery after "No preference." (M0-A1);
  - M1 no longer asks about its own objective fields (M1-A1);
  - "anything but" and "either … or" answers are accepted (M-A1: 9/9 and 6/6);
  - the five request openings now compile (M-A6).
  - **Partly fixed:** single-criterion objectives (M0-A2: cheapest 2/3) and ordinary cart wording (M-A3: still needs the word "cart").
  - **Still open:** title-only properties (M-A2), named-item decline (M-A4) and redundant questions (M-A5).
- **The live world stops both engines before any action.**
  - **M-L1:** an honest contract that marks the boilerplate "Wrap up inside 38 steps" or "Nothing found? Just say so" unresolved is rejected, and the repair is told to preserve exactly that.
  - **M-L2:** "Total of 3 messages" is read as a money operand unless `questions_limit` is verbatim.
  - **M-L4:** both reproduce the live search-only stops exactly.
- **Past compile:** cheapest goals (M-L6) and no-fit goals (M-L7) never finish, and unit-less prices are never bought unless a description states the unit (M-L5).
- **The money grammar is not the gate.** M0's `verified_money_relation` fails 30/30 budget sentences, but the budget check that compile actually uses reads 28/30 as inclusive caps.
- **Submitted and current M0 are identical** in every live row. M0 and M1 tie on every live probe.
- **No wrong purchase** in any probe.
- **Recommendation:** a tie. Neither file can qualify on a live-shaped world until M-L1, M-L2 and M-L4 to M-L7 are addressed.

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

## 3. Multi findings

### 3.1 Round-15 findings, row by row

| Finding | Ruling | Evidence | Note |
|---|---|---|---|
| M0-A1 direct buy stops discovery after "No preference." | **fixed** | P `r15-rerun/multi/p02_hidden_multi.v19.out`: S3 direct at budget 3/4/unstated, wrong with 2 messages → right with 3; S3 with approval at budget 4, stop → right; S10 direct wrong → right with 5 | M1 was already right |
| M0-A2 single-criterion objective never asks | **partly fixed** | P `p05_hidden_answers.v19.out` B: lowest weight 0/3 → 3/3; cheapest 0/3 → 2/3. At budget 1 M0 still buys `sa@300` after asking about weight | M1 is also wrong at budget 1 (unchanged). The stated-need control now spends a message it didn't before (M0-L9) |
| M1-A1 M1 asks about its own objective coordinates | **fixed** | `p02` S8 (hidden need, exhaustive) at budget 1/2: wrong → right with 1 message; `p05` B lowest weight at budget 1: wrong → right | — |
| M-A1 `ne`/`one_of` answers never accepted | **fixed** | `p05` A: `ne` 0/9 → 9/9 and `one_of` 0/6 → 6/6 per engine, 1 message | — |
| M-A2 title-only property never asked | **open** | `p01_hidden_location.v19.out` unchanged: title-only 0/7 in both | The team lists it as a remaining limit |
| M-A3 quantity-less cart wording | **partly fixed** | `p03_tool_surfaces.v19.out`: T5a, T7a, T7b fail → OK in both | Still needs the literal word "cart" and a product noun in the order description (M-L8) |
| M-A4 named-item decline | **open** | `p03` D1/D2 still stop with "no verified feasible basket" | Worse live: every goal has a decline rule (M-L7) |
| M-A5 redundant question after the need decides | **open** | `p02` S6 rows unchanged: 2 messages where 1 suffices | — |
| M-A6 "Want a / Need a / Looking for a … within N" | **fixed** for the listed openings | `p02` S9: 5/5 openings, 0 steps → buy in 11 steps, both engines | Residue: "I've got N US cents to spend" (M-L3) |

### 3.2 Live-world findings

Line numbers are current M0/M1.

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| M-L1 | **P0**, 0 steps | M0 `_validate_contract` 1988–1989 (`complete` not true, or `unresolved`), 2198–2199, 2211–2212 (a clause of kind `unresolved`); the repair instruction "Preserve explicit incomplete coverage, unresolved needs…" at 4152. M1 1817, 1944–1945 | **Universal boilerplate has no honest legal representation.** M0's clause targets are budget/objective/same_seller/question_limit/money_bounds plus ids. Its prompt says to mark anything unrepresented incomplete or unresolved, and doing so rejects the compile. The repair then asks the model to keep that entry, so the second attempt is rejected too. M1 offers `max_steps`, `decline_scope` and `stock` targets, but the same gate rejects an unresolved entry. This reproduces the live signature: 0 steps, exactly 2 calls, `agent_stopped`. | P `multi/p01_compile_gate`: F1 (`complete:false` plus the step sentence), F2 (the nothing-found sentence in `unresolved`) and C1 (the step clause as kind `unresolved`) are each 0/8 goals in all three engines. **Controls:** sentence omitted (F0), kind `procedure` (C0), kind `context` (C2): each 8/8 |
| M-L2 | **P0**, 0 steps | `financial_unit_scope` 241 (M1 208) | **If `questions_limit` is null or its quote isn't verbatim, the word "Total" in "Total of 3 messages…" makes the money scope raise.** The budget then falls to the money-debt route, whose tentative record also fails, so no monetary diagnostic is offered and the compile is rejected twice. | P `p02_money_30`: `questions_limit` null raises on 30/30 goals in all engines; P `p01` Q0 0/8. **Control:** F0 8/8 |
| M-L3 | P1, 2/30 goals | M0 `clarify_money` 3926–3968 (`negated`/`lower` checks at 3963/3968 fire on "not a cent over"); M1 3314–3345 | **"I've got N US cents to spend" takes the money-debt route.** Compile is accepted after the monetary repair. The agent asks one long formulaic question that no natural answer resolves: "At most 167 US cents.", "Upper limit: 167 US cents.", a restatement, its own readback form. It stops after 1 step with 2 messages unused. Only `Replace "<quote>" with at most N US cents` buys. | P `p03_money_debt`: 0/7 natural replies per engine per goal. **Control:** "I can spend N US cents" buys in all three |
| M-L4 | **P0**, search-only stop | M0 `repair_record_routes` 4165 (no repair when records are omitted), 4184 and 4205 (the one-shot repair is used up by an empty first result); M1 3101–3103 | **The model can't know `listings_set`/`name`/`stock_ok` before the first observation.** With records omitted, the detail action omitted or TF6-style keys guessed, the engines replay the two live MULTI sequences exactly, with no `detail_product` call: cola, I want a cola, (single pack), stop; long phrase, dining room set, item quote, solid, stop. | P `p05_live_rows` with the released rows. **Matched pair:** a first query returning 0 rows stops search-only; a first query returning rows buys, on both goals in all engines |
| M-L5 | **P0**; depends on the guessed descriptions | M0 2624 (`unit_literal`), 3197 (money unit unknown) | **With integer prices and no unit text anywhere, nothing is ever bought.** M0 adds to the trolley speculatively first, leaving it non-empty; M1 repeats `trolley_contents` reads. | P `p04_post_compile` U. **Control:** "Prices are in US cents." in the descriptions buys |
| M-L6 | **P0**, 9/30 goals | M0 2763 (pagination needs a boolean `has_more`), 3427; M1 2708 | **Cheapest goals never finish on paged keyword search.** Inventory is never proven complete, the `further` token is never passed back as `token_token`, and dropping the objective is blocked as an unresolved request revision. | P `p04` O. **Control:** the objective sentence removed buys |
| M-L7 | P1 on no-fit goals | M0 3389; M1 2689 | **"Nothing found? Just say so": with no fitting product both engines stop silently**, with 0 messages and the decline tool unused even when present. | P `p04` D |
| M-L8 | P1; depends on the guessed descriptions | M0 2230–2249; M1 1972–1978 | **A quantity-less cart validates only if the cart-view description contains the word "cart" and the order description a product noun.** "trolley" wording, "Put one unit…" or "everything in the cart" reject the compile in all three engines (0 steps, 2 calls). | P `p04` K. **Controls:** "cart" wording with an order-by-id tool buys; a quantity argument (`how_many`) buys |
| M0-L9 | P2 | M0 discovery | The stated-need cheapest control now asks one unneeded question (9 → 10 steps), which the team acknowledges ("one more discovery question"). | P `r15-rerun/multi/p05_hidden_answers.v19.out` |

### 3.3 Notes

- **The money grammar is not the cause.** `verified_money_relation` returns None for all 30 budget sentences (P `live/money_gate`). But the check the compile actually uses (`bound_strictness`, with the `(can|may) (spend|pay)` fallback at 673; M1 `money_operator` 719) reads 28/30 as inclusive caps. An honest flat contract compiles on the first attempt for all 8 sampled goals in all three engines.
- **Inference accounting.** Sixty calls per run fits every episode having a rejected first compile, with the two search-only episodes accepting a records-less or detail-less repair. This is an inference from run totals.
- **Limits are respected.** At most 1 of 3 messages and 12 of 38 steps were used.

## 4. Status

| Area | M0 | M1 |
|---|---|---|
| Round-15: direct buy, objective coordinates, `ne`/`one_of`, openings | fixed | fixed |
| Round-15: single-criterion objective at budget 1 | 2/3 | wrong at budget 1 |
| Round-15: title-only, named-item decline, redundant question | open | open |
| Live: honest boilerplate at compile | **rejected, repair told to preserve it** | **rejected** |
| Live: "Total of 3 messages" without a verbatim `questions_limit` | rejected | rejected |
| Live: result keys unknown at compile | search-only stop | same |
| Live: unit-less prices, cheapest, no-fit | never finish | never finish |
| Live-shaped goals completed (favourable tools, unit stated) | 4/8 | 4/8 |
| Wrong purchases | none | none |

## 5. Recommendation

1. **Both, before any further submission:**
   - accept the boilerplate as context, or add targets, and stop telling the repair to preserve a rejected entry (M-L1);
   - bind "Total of N messages" to `questions_limit` before any money scope (M-L2);
   - discover result keys from the first observation and allow a record repair after an empty first result (M-L4).
2. **The project rule:** decide the coverage rule against the threshold (M-L6, M-L7), and how a stated budget unit meets unit-less prices (M-L5).
3. **Both:** resolve the "I've got N" money question from a natural answer (M-L3); accept ordinary trolley or basket wording (M-L8).
4. **Round-15 leftovers:** M-A2, M-A4, M-A5.

**A tie.** M0 and M1 give identical outcomes on every live probe, and round 15 closed each one's own findings. Neither has a measured advantage to justify switching the family's submitted file.

## Appendix

- **Probes:** [`notes/review-evidence/anthony-probes/r16-497a90f0/multi/`](../../notes/review-evidence/anthony-probes/r16-497a90f0/multi/), `live/money_gate.py`, and `r15-rerun/multi/`. Run `sh restore_submitted.sh` first. `lw.py` imports Wesley's round-7 `h7` runner read-only.
- **Reproduced from the repository copy:** `multi/p05_live_rows.py`.
- **Concurrent reviews.** These arrived while this file was being written and were read only for this note. [REVIEW_Wesley_six_candidates_r14.md](REVIEW_Wesley_six_candidates_r14.md) reviewed the same delivery on reply handling and money. Kevin's and Wesley's zero-score reviews (`notes/submissions/primary-v19-4520891/REVIEW_Kevin_zero_scores.md`, `REVIEW_Wesley_zero_scores.md`) independently reach the same live causes: template sentences rejected at compile, unit-less prices, unprovable cheapest, no decline, and none of it changed in `497a90f0`. Wesley keeps **M0**; this review finds the pair tied on every live probe.
