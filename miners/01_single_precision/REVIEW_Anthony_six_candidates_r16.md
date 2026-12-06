# Review of the R15-remediated six candidates, single precision: S0 `agent.py` and S1 `agent_v1.py` (Anthony, round 16)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v19`, 403,697 bytes, `13ac3680eda8…` | `single_precision.obligation_graph.v17`, 329,240 bytes, `1bd6938830b7…` |
| Delivery | [six-candidate-r15-remediation.md](../../notes/six-candidate-r15-remediation.md); sources `14962e8c`, `73beee99`; primary build `1745670d`; six-file build `07fe5082`; delivery `497a90f0` | |
| Previous reviews | [REVIEW_Anthony_six_candidates_r15.md](REVIEW_Anthony_six_candidates_r15.md), [REVIEW_Kevin_six_candidates_r15.md](REVIEW_Kevin_six_candidates_r15.md), [REVIEW_Wesley_six_candidates_r13.md](REVIEW_Wesley_six_candidates_r13.md) | |
| Live result | The submitted S0 v19 (agent free, Git `45208916`) scored 0.0 in qualifying. See [anthony-review.md](../../notes/submissions/primary-v19-4520891/anthony-review.md) | |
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
  - product-fact hidden needs are now asked about (S-A1, except whole-row bindings and title-only properties);
  - a product-fact need stated in a refusal is adopted (S-A2);
  - S1 recovers from a refused proposal in the cart flow (S1-A1);
  - S1's internal ids are gone (S1-A2), and S0's cart churn is gone (S0-A1).
  - **Still open:** named-item decline (S-A3), alphabetical question ties (S-A5) and plain product-fact field names (S-A6). Required unslotted arguments (S-A4) now get a diagnostic.
- **The live world exposes four P0 classes that round 15 didn't touch.** They are the same in the submitted and current S0, and in S1:
  - the compile rejects every honest "can't represent this" answer about the universal boilerplate, mostly without telling the repair why (S-L1);
  - a whole-collection binding of `listings_set` discovers no product (S-L2);
  - a literal "US cents" budget never matches unit-less prices (S-L3);
  - an explanatory tail on a need disclosure blocks the order (S-L5).

  The cheapest-objective and decline coverage gate (S-L4) adds a fifth class, shared by all six files.
- **No wrong purchase** in any probe.
- **Recommendation:** keep **S0**, narrowly. Neither file can qualify on a live-shaped world until S-L1 to S-L5 are addressed.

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

## 3. Single findings

### 3.1 Round-15 findings, row by row

| Finding | Ruling | Evidence | Note |
|---|---|---|---|
| S-A1 product-fact hidden need never asked | **partly fixed** | P `r15-rerun/single/h01_hidden_needs.v19.out`: A facts at budget 1/2/unstated WRONG 6/6 → right 6/6, 1 question; A3s and C right. Still wrong: A3r (whole-row binding) 4/4 and title-only 6/6. P `h04_tf5_shape_facts.v19.out`: wrong 12 → wrong 2 plus stop 10 | The h04 stops are a safer 0, not a fix. The shopper states 27 inches, the engine asks 'Do you withdraw the additional condition in "the screen size must be 27 inches"?', gets "No." and stops with `approved_offer_not_certified_under_retained_conditions`. This is the S-L5 mechanism; the scripted reply omitting "inches" may contribute (possible artefact). h04 at budget 2 without a hint is still wrong: both questions go to display and model (S-A5 class) |
| S-A2 product-fact need in a refusal | **fixed** at budget ≥ 2 | h01 B facts at budget 2/unstated stop → right 4/4; B3 stop → right 4/4; d05 §1 `@product.connectivity` right | The plain field name still stops (S-A6). Budget 1 still stops on budget |
| S1-A1 S1 stops after a refusal in the cart flow | **fixed** | d05 §2 with cart tools: stop 4/4 → right 4/4 (15 steps, 2 messages); h01 F unstated: S1 right | F at budget 2 stops in both (budget) |
| S-A3 natural decline wording | **open** | t02 unchanged | Worse live: "Nothing found? Just say so" never declines (S-L4) |
| S-A4 unslotted required argument | **partly fixed**: diagnostic only | t02 §4 unchanged with a scripted repeat; C: the diagnostic now lists `missing_required_arguments` and their schema (S0 665–670, S1 524–529) | Whether a real repair converges is untested |
| S-A5 alphabetical question tie-break | **open** | h01 G at budget 1: wrong 2/2 | — |
| S-A6 plain field name for a product fact | **open**, per the team's ruling A6 | h01 D stop 2/2; d05 plain `connectivity` stops | S0 now spends an approval message on the other item, then refuses it (11 steps) |
| S1-A2 internal id in shopper text | **fixed** (C) | `new:1:` strings 2 → 0; `spoken_target` 3251–3257, used at 3830 | The original rows now finish before that question |
| S0-A1 cart churn after a refusal | **fixed** | h01 F at budget 2: S0 14 → 8 steps; B options/variant attributes at budget 1: 10 → 7 steps with `approval_message_reserve_unavailable` | — |

### 3.2 Live-world findings

Line numbers are current S0/S1 unless marked "submitted".

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| S-L1 | **P0**, 0 steps | S0 `compile` 623–866: silent returns at 626–629 (`complete:false`), 634–648, 651–652, 686–691, 719–720, 722–724, 765–770, 855–856; generic repair text at 5337; misleading money diagnostic 703–705. S1: the same deviations, with only the exception string passed to the repair | **Honest compile choices about the universal boilerplate are rejected, mostly with no diagnostic, so the one repair can't converge.** Rejected: `complete:false`; the decline sentence targeting `decline` (S0's reserved targets are only budget/objective/questions_limit/stock/steps); stock, step or message clauses targeting `in_stock`/`max_steps`/`messages`; a finish role outside the enum; a one-character quote slip. If `questions_limit` isn't exactly 3, "Total of 3 messages" is classed as a money operand and the repair gets `unowned_financial_unit`. Any silent row reproduces the live signature: 2 calls, 0 steps. | P `single/a04_compile_deviations` (18 deviations × 30 goals × 3 engines: reject 30/30 each); `a05_live_signature` (2 calls / 0 steps, submitted and current). **Controls:** the honest flat contract compiles 30/30; the decline sentence as `context`, or omitted, is accepted |
| S-L2 | **P0**, search-only stop | S0 `observe` fallback walk 1507–1519 (submitted lines) knows only `products/items/results/records` | **If the observe answer binds the whole `listings_set` collection, or returns no rows, no product is discovered.** The replay gives the two live SINGLE call sequences exactly: glasses, then stop; dining room sets, dining room set (refinement at 4593–4607), then stop. | P `a05_live_signature` part 2 with the released rows. **Control:** per-row paths `["listings_set", i]` go on to `detail_product` (5–6 steps). S1 searches the dining goal once, so the live trace is S0's |
| S-L3 | **P0**; the first half depends on the guessed descriptions | S0 `payable_total` 1972–2047 (unit compared at 2042); `observe_cost` takes a unit only from `unit_path`; record currency 1526–1533. S1 `payable_proof` 1083, 1119 | **The literal `money_unit:"US cents"` never matches unit-less prices (nothing is proposed) or the unit-less `grand_total_cost` (nothing is ordered after staging).** | P `a06_post_compile`: world A, 0 stagings; with the unit on records only, both stop after the trolley view. **Controls:** a cart total with a currency buys; `money_unit:""` with no unit anywhere buys |
| S-L4 | **P0**, 9/30 goals plus every no-fit goal | S0 `observe_coverage` 1646 (the guarantee must say products/items/entries) and 1666 (`has_more` must be a bool); `optimum_ready` 2185; `decline` 5264–5296. S1 equivalent | **On the live search shape, coverage is never proven.** Cheapest goals never finish, and no-fit goals never decline. Relaxing to `global:false` buys the local cheapest, which is wrong. | P `a06`: B rows stop; B-ack-local buys p01@300 (wrong). **Control:** an enumeration world (boolean flag, "Returns all matching products"): S1 buys p05, and all engines decline the no-fit goal |
| S-L5 | **P0**, the hidden-need class | S0 `residual_conditions` 3399 → `recover_pending` 4417 → `finish` refuses 5183–5187. S1 `omitted_conditions` 2826 → `recover` 3803 | **A need disclosure with an explanatory tail ("…, and I cannot bend on this.", "…, much as the tide tables do.") keeps the tail as a withdrawable condition.** The engine asks the shopper to withdraw it, gets a non-answer, and never orders. This costs one of the three messages. | P `a07_reply_templates`: 6/8 templates give no finish on 2 goals × 3 engines. **Controls:** no tail (T0) and "The rule of my counter is that…" (T7) buy with 1 message. The templates are real ORO shopper wording from released public feedback for another miner (`winners/research/child-public`), not from this qualifying run |
| S0-L6 | P0 if the acknowledgement shape is real (guessed) | S0 `observe` fallback 1507–1519 with `if "id" in node` (submitted), `record_product` 1365–1436 | A cart acknowledgement `{id, item_count}` is read as a product: the staged listing is overwritten with price and stock None, the candidate vanishes, and there is no order. | P `a06` B-unit stops, B-ack buys; P `a03` trace: proposals `[p42]` → `[]`. S1 buys in both |
| S1-L7 | P1 if the mode argument is real (guessed) | S1 protocol 293 advertises `selectors`; `configure` 518–531 and `arguments` 652–662 use only `args` | A mode bound through `selectors` fails compile on 30/30 goals (2 calls, 0 steps), and `selectors` would never be sent anyway. | P `a01_compile_sweep` 30/30 `invalid_tool_paths`. **Control:** the mode in `args` compiles 30/30 and shops (`a02`) |
| S0-L8 | P2 (a required count is guessed) | S0 `sync_cart` 4813 | A swap removes a line without its count argument, raising a schema `ValueError` that ends the episode. | P `a03` (enumeration control, cola) |
| S0-L9 | P2 | S0 `finish` → `sync_cart` before `optimum_ready` | S0 puts a not-yet-optimal candidate into the trolley before optimality can be proved, then stops: wasted steps and a stray cart line, no order. | P `a02`, `a06`: cola p01, sweater p11 |

### 3.3 Notes

- **The money grammar is not a SINGLE cause.** S0's `money_operators` recognises all 30 budget sentences with `money_unit:"US cents"`, and the honest contract compiles 30/30 on submitted and current S0 (P `a01`, `a04` D0).
- **Limits are respected.** At most 2 messages and 12 steps were used, so the 3-message and 38-step limits never bound.
- **The live compile output is still unknown.** S0 emits no `last_compile`, and the log bundle was `ARTIFACT_NOT_FOUND`. Emitting the compile rejection reason and a contract excerpt per episode would settle which S-L1 row fired.

## 4. Status

| Area | S0 | S1 |
|---|---|---|
| Round-15: facts-level hidden needs; refusal with a fact need | asked; adopted at budget ≥ 2 | same |
| Round-15: refusal in the cart flow | recovers | **now recovers** |
| Round-15: named-item decline, alphabetical ties, plain fact field | open | open |
| Live: honest boilerplate representations at compile | **rejected, mostly silently** | **rejected** |
| Live: `listings_set` bound as a whole | no products discovered | same |
| Live: "US cents" budget vs unit-less prices | nothing bought | nothing bought |
| Live: cheapest goals, no-fit decline | never finish | never finish |
| Live: need disclosure with a tail | no order | no order |
| Wrong purchases | none | none |

## 5. Recommendation

1. **Both, before any further submission:**
   - accept the boilerplate as context the runtime already enforces, or give it legal targets; diagnose every compile rejection (S-L1);
   - discover rows inside an observed collection (S-L2);
   - settle how a stated budget unit meets unit-less prices (S-L3; AGENTS.md forbids currency aliases, so this needs an explicit rule).
2. **The project rule:** decide the coverage rule for cheapest and decline against the qualifying threshold (S-L4, §2.2).
3. **Both:** treat an explanatory tail on a disclosed need as part of the answer, not a new condition (S-L5).
4. **Round-15 leftovers:** S-A3, S-A5, S-A6.

**Keep S0, narrowly.** Both engines share every live P0. S1's guessed-schema `selectors` failure and S0's guessed acknowledgement overwrite roughly offset each other. S0 still finishes the plain flows in fewer steps.

## Appendix

- **Probes:** [`notes/review-evidence/anthony-probes/r16-497a90f0/single/`](../../notes/review-evidence/anthony-probes/r16-497a90f0/single/) (live-shaped) and `r15-rerun/single/` (round-15 probes on the current files). Run `sh restore_submitted.sh` first to recreate the submitted bytes from Git. How to run them is in the [probe README](../../notes/review-evidence/anthony-probes/README.md).
- **Reproduced from the repository copy:** `single/a05_live_signature.py`.
- **Concurrent reviews.** These arrived while this file was being written and were read only for this note. [REVIEW_Wesley_six_candidates_r14.md](REVIEW_Wesley_six_candidates_r14.md) reviewed the same delivery on reply handling and money. Kevin's and Wesley's zero-score reviews (`notes/submissions/primary-v19-4520891/REVIEW_Kevin_zero_scores.md`, `REVIEW_Wesley_zero_scores.md`) independently reach the same live causes: template sentences rejected at compile, unit-less prices, unprovable cheapest, no decline, and none of it changed in `497a90f0`. Wesley keeps **S0**, as this review does.
