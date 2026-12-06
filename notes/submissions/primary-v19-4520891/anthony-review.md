# Why free, win and mind scored zero: Anthony's review

| | |
|---|---|
| Submitted versions | free `06b15a8d-a3e6-7b9b-8000-30a38726712f` (S0), win `06b15a8f-5d86-7c97-8000-1191fc298807` (M0), mind `06b15a90-6e9f-76a1-8000-a4a644aeddb0` (X0) |
| Local bytes reviewed | Git `45208916`: S0 `05d0da80be7d…` 402,632 B; M0 `b84e1d7dc3e2…` 418,296 B; X0 `d8087fdaff96…` 562,631 B (the [ledger](ledger.json) qualifies the UUID-to-byte association) |
| Compared with | current delivery `497a90f0` (S0/M0/X0 v19 and S1/M1/X1 v17) |
| Team record | [zero-score analysis](zero-score-analysis/README.md) |
| Evidence | [`notes/review-evidence/anthony-probes/r16-497a90f0/`](../../review-evidence/anthony-probes/r16-497a90f0/) |
| Date | 2026-12-06 |

**Method.**

- **Real inputs.** Probes use the 30 real qualifying goal texts verbatim (`problems.json`) and a world rebuilt from the released traces of all three agents.
- **The world.** Search is `find_goods(free_search_for, token_token)` → `{count_count, further, listings_set}`, with four rows per page. `detail_product(chosen_item_id)` returns one flat record with `facts`, an integer `price` and `stock_ok`; there are no variants and no currency field. The shopper tool is `contact_customer(note_text)` → `{value}` and the cart read is `trolley_contents()` → `{grand_total_cost, lines_lines}`.
- **Guessed parts.** The add, order and decline tools were never called live, so their names, arguments and descriptions are guessed and varied in sweeps. Findings that depend on a guess say so.
- **Model and controls.** An honest scripted model writes each contract as the engine's own prompt and validator ask. Every failure has a matched control that changes one thing and finishes.
- **Replays.** The released search rows and live shopper replies are replayed where they exist.
- P = run, C = code reading. No network, paid inference or submission.
- Every probe was rerun and reproduced its saved output; the only differences were timing and the cost probe's prompt bytes, which carry `seconds_left`.

---

## 1. Summary

- **The live world looks nothing like the test worlds.**
  - Tools, arguments and observation keys are renamed, and products have no variants.
  - Prices are bare integers with no currency.
  - Every goal is a chatty paragraph with the same boilerplate. "Wrap up inside 38 steps", "Total of 3 messages from your side" and "Nothing found? Just say so, and don't offer a substitute." are in 30/30 goals. The cheapest objective is in 9/30 and "Cross off anything with …" in 5/30.
  - No test world in the team's suite has this shape. "US cents" appears only as a money-unit string; no test uses renamed search or detail tools, `listings_set`-style results, variant-less records or unit-less prices.
- **free and win were rejected at compile, twice, before any action.**
  - The live signature is 0 steps, about 2 inference calls, `agent_stopped`. An honest model reproduces it exactly whenever it marks the universal boilerplate as something the contract can't represent (§2.1).
  - The money grammar is **not** the cause. Both engines read "I can spend N US cents, and not a cent over" as an inclusive cap in 28/30 goals.
  - The exact live model output is unavailable, so which representation it chose stays unresolved.
- **The four search-only episodes are reproduced exactly** from the released rows (§2.2).
- **mind was stopped by the run's spending cap.**
  - The validator stops the whole sandbox on the first key exhaustion, scores only finished episodes, and bills the shopper model to the same run key (C public `subnet/validator/main.py:614, 660–667`, `session_registry.py:96–110`).
  - X0's estimated cost for 30 concurrent episodes is $2.7–5.0 **with a perfect model**, against a $2 cap (§2.3).
  - The 34 zero-step episodes are episodes that were still in their first planner calls when the sandbox stopped; they did not fail a gate.
- **A perfect compile would still have scored about zero here.** The same post-compile blockers hit all three families (§2.4):
  - cheapest goals can never finish on this search shape;
  - "Nothing found" can never decline;
  - unit-less prices never match a literal "US cents" budget unless a description states the unit;
  - common shopper reply forms block the order.
- **Qualifying needs 0.55, about 17 of 30.** The cheapest-objective policy alone forfeits 9 of 30, so at most four other misses are allowed. The team's own top-k coverage rule therefore nearly rules out qualifying in a world like this.
- **Every cause is still present in the current delivery**, with two exceptions, both in X1: it handles the live indifference replies and recovers from invalid proposals (§3). Submitted and current M0 give identical rows in every probe, and so do submitted and current X0.

---

## 2. Causes

### 2.1 free and win: the boilerplate can't be represented honestly

**What the live signature means.** Both engines compile one large contract before any world action. If the contract and one repair are rejected, the episode returns with no step and a normal exit code:

- S0: `compile()` 626–629 returns False with only a `blocked` event; `run()` returns at 5335–5341.
- M0: `_validate_contract` raises at 1967–1968; `run_episode` catches it.

The cost confirms the S0 path. $0.889 per 30-episode run is about $0.03 per episode, far more than two Haiku/Luna calls. SINGLE uses Sonnet only for a compile repair (C `chain` 235–243).

**What an honest model does with the boilerplate.** Every goal contains three sentences the contracts have no slot for:

- "Wrap up inside 38 steps, otherwise it doesn't count."
- "Total of 3 messages from your side, no more."
- "Nothing found? Just say so, and don't offer a substitute."

M0's clause targets are budget, objective, same_seller, question_limit and money_bounds, plus ids. S0's reserved targets are budget, objective, questions_limit, stock and steps. Both prompts say to mark the contract incomplete, or a clause unresolved, when something can't be represented.

| Honest choice for the step or decline sentence | S0 (30 goals) | M0 (8 goals) | Repair help |
|---|---|---|---|
| `complete:false`, or the sentence listed as `unresolved` | reject | reject | S0: none. M0: the repair instruction says "Preserve explicit incomplete coverage, unresolved needs…" (4105), so the repair is rejected too |
| target `decline`, `in_stock`, `max_steps` or `messages` | reject | — | S0: none |
| `questions_limit` null or not verbatim | reject | reject (30/30 raise) | misleading: "Total" is read as a money operand (`financial_unit_scope` 241; S0 703–705) |
| the sentence labelled `context`, or omitted (control) | **accept** | **accept** | — |

P `single/a04_compile_deviations` (18 deviations × 30 goals × 3 engines); `multi/p01_compile_gate` (8 goals × 8 representations × 3 engines); `multi/p02_money_30`. Each rejecting row gives exactly 2 inference calls and 0 steps (`single/a05_live_signature`, `multi/p01`).

- **The two reasons the repair doesn't converge.** S0 sets no `compile_error` for most of its rejections, so the repair receives only "The prior contract was incomplete…" (5337). M0's repair instruction asks the model to keep the very entry that was rejected.
- **The money check is not the gate.** M0's closed grammar `verified_money_relation` recognises 0/30 budget sentences (P `live/money_gate`). But the compile's actual budget check (`bound_strictness`, with the `(can|may) (spend|pay)` fallback at 673) reads 28/30 as an inclusive cap, and an honest flat contract compiles 8/8. S0's `money_operators` recognises 30/30 with `money_unit:"US cents"`.
- **The two "I've got N US cents to spend" goals** take the money-debt route instead. The agent asks one formulaic money question that no natural answer resolves (0/7 per engine). Only `Replace "<quote>" with at most N US cents` buys. Control: "I can spend N US cents" buys (P `multi/p03_money_debt`).

### 2.2 The four search-only episodes

**SINGLE (glasses, dining).** The compile passed, but the observe answer bound the whole `listings_set` collection rather than its rows. The fallback walk knows only `products/items/results/records` (S0 `observe` 1507–1519), so no product is ever discovered. The replay gives the live sequences:

- `prescription glasses`, then stop;
- `dining room sets`, `dining room set` (the item-kind refinement at 4593–4607), then stop.

Control: per-row paths `["listings_set", i]` go on to `detail_product`. S1 searches the dining goal only once, so the live trace fits S0 (P `single/a05_live_signature` part 2).

**MULTI (cola, dining).** The model sees no observation before compiling, so it can't know the result keys. When record routes are omitted, M0 attempts no repair (4165). Its one-shot repair is also used up by an empty first result (4184, 4205). The replay gives the live sequences:

- cola: `cola`, `I want a cola`, then stop;
- dining: long phrase, `dining room set`, item quote, `solid`, then stop.

Matched pair: if the first query returns rows the agent buys; if it returns none it stops search-only, on both goals in both engines (P `multi/p05_live_rows`).

### 2.3 mind: the run's spending cap, not a gate

- **The run.** Both runs show `_miner_inference_key_exhausted=true`, exit −1, $2.114 and $2.085, and about 66 s. Every episode is `budget_exhausted`.
- **What the validator does.** It passes `stop_event=registry.key_exhausted` into the sandbox. On exhaustion it records "scoring completed episodes only", and unfinished roster tasks count as zero. A 403 "key limit exceeded" or a 402 credit error counts as exhaustion. The shopper simulator's model client runs "on the miner-funded run key".
- **Zero-step episodes don't map to goals.** Zero-step counts are 2/2 for 9 tasks, 1/2 for 16 and 0/2 for 5. A text gate would fail both runs of the same task, so this is a stop in mid-flight, not a gate (P `mixed/p00_traces`).
- **X0's honest compile passes on all 9 real goals tried.** Its money check resolves 28/30 budget sentences (`_source_money_comparisons` 308/334).
- **Cost** (P `mixed/p04_cost`). These are estimates from request bytes and the only prices recorded in the repo (`notes/openrouter-model-selection-2026-12-03.md`); tokens were not measured, and the scripted model never needs a repair.
  - **X0** sends a 35,339-byte planner prompt with every planner call, refreshes the plan every two steps and after every shopper reply, and starts repairs with Sonnet. That is 5–23 calls per episode, about $0.09–0.17 per episode and **$2.7–5.0 for 30 episodes**.
  - **X1:** $0.8–2.7 for 30 episodes.
  - **Neither bounds spend across the run.** Limits are per episode: X0 80 calls, 270 s and 2 Sonnet; X1 80 attempts. Both only accumulate the cost they are told about. After exhaustion X0 tries another model and X1 retries; neither finishes.
- **Already-known defects confirmed.** The team's no-preference defect reproduces: all 6 live indifference replies stop X0, and "No preference." buys. Also:
  - X0 has no category key for `aisle_name`, so each candidate costs a membership message;
  - duplicate live fact keys (`power consumption` / `power_consumption`) make X0 ask the same question twice;
  - X0's bootstrap fallback can't fire, because its keyword pattern matches all 30 goals and `free_search_for` isn't a recognised query field.

### 2.4 After compile: the same blockers in every family

| Blocker | Goals | S0 | M0 | X0 | Control that finishes |
|---|---|---|---|---|---|
| Cheapest objective: `count_count` > rows and a `further` token never prove coverage; relaxing it buys the local cheapest (wrong) | 9/30 | stop | stop | stop | a declared-exhaustive search, or the objective removed |
| "Nothing found? Just say so": no decline without coverage; silent stop, decline tool unused | 30/30 (matters on no-fit) | stop | stop | stop | an exhaustive-enumeration world declines |
| Integer prices with no unit against `money_unit:"US cents"` (S0 also needs a cart total with a unit) | 30/30 | nothing proposed | nothing bought; M0 adds speculatively | — | "Prices are in US cents." in the descriptions (guessed); S0 `money_unit:""` |
| A disclosure reply with an explanatory tail ("…, and I cannot bend on this.") is kept as a withdrawable condition; the order is refused | hidden-need goals | stop (6/8 templates) | — | — | the same reply without the tail buys |
| An indifference reply becomes a pending condition | optional questions | — | — | stop (6/6) | "No preference." |

- **Grounding.** Rows 1, 2 and 4 rest on recorded shapes. Row 3 depends on whether the real descriptions state a unit, which is unknown.
- **The row-4 templates are real ORO shopper wording**, taken from released public feedback for another miner (`winners/research/child-public`); they did not occur in this run.
- **Evidence:** P `single/a06_post_compile`, `single/a07_reply_templates`, `multi/p04_post_compile`, `mixed/p02_x0_live`.
- **No wrong purchase occurred** in any probe across the three families.

---

## 3. Classification against the current delivery

Labels follow the [user-owned workflow](../../submission-review-workflow.md).

| Cause | free S0 → current S0 / S1 | win M0 → current M0 / M1 | mind X0 → current X0 / X1 |
|---|---|---|---|
| Honest boilerplate representation rejected; repair blind or told to preserve it | still_present / still_present | still_present / still_present (M1 has `max_steps`/`decline_scope` targets but the same gate) | not_applicable: honest compile passes / not_applicable |
| "Total of 3 messages" read as money when `questions_limit` isn't verbatim | still_present / still_present | still_present / still_present | not observed |
| Two invalid first plans give zero steps; bootstrap fallback unreachable | (compile path above) | (compile path above) | still_present / not_applicable (X1 recovers from up to 6) |
| Result keys unknown at compile; one-shot record repair | still_present / still_present | still_present / still_present | — |
| Run spend unbounded; key exhaustion not handled | not measured | not measured | still_present / still_present (lower volume) |
| Cheapest needs coverage the live search can't give | still_present / still_present | still_present / still_present | still_present / still_present |
| "Nothing found" can't decline | still_present / still_present | still_present / still_present | still_present / still_present |
| Literal "US cents" vs unit-less prices (depends on guessed descriptions) | still_present / still_present | still_present / still_present | unresolved / unresolved |
| Disclosure tails block hidden-need orders | still_present / still_present | not measured | — |
| Indifference reply becomes a pending condition | — | — | still_present / not_applicable (24/24 buy) |
| "I've got N US cents to spend" unresolved (2/30) | — | still_present / still_present | still_present / still_present |
| S1 ignores `selectors` for a mode argument (guessed schema) | — / still_present | — | — |
| Which compile representation fired live | unresolved | unresolved | — |

**Agreement with the team's analysis.** The team's "no scoring terminal completion" finding, compile-then-return mechanism, key-exhaustion account, no-preference defect and `listings_set` fragility all stand. This review adds four things:

- the gate class for free and win, with controls;
- exact replays of the four search-only episodes;
- the validator's stop-on-exhaustion semantics, and shopper-model billing to the run key, which together explain mind's zero-step episodes;
- the post-compile blockers and the qualifying arithmetic.

**Concurrent reviews.** [Kevin's](REVIEW_Kevin_zero_scores.md) and [Wesley's](REVIEW_Wesley_zero_scores.md) zero-score reviews arrived while this was being written. Read only for this note, they independently reach the same causes for free and win (the template sentences have no legal home in the compile contract; one repair can't converge) and the same post-compile blockers. One point differs: Wesley has X0 completing 5 of 7 genuine live no-preference replies with honest typed records, where these probes stop X0 on 6 of 6. That is probably the reply labelling, and stays unresolved here.

## 4. Still unresolved

- The live compile outputs, and which representation the models chose. No `last_compile` is emitted and the log bundle is `ARTIFACT_NOT_FOUND`.
- The live add, order and decline schemas, and whether any description states the price unit or completeness.
- Whether the $2 cap or account credit triggered exhaustion, and how much of the $2 the shopper model used.
- How the live shopper answers X0's meaning, membership and money questions.

## 5. Inputs for the consolidated plan

The user owns the plan. These are proposals, in priority order.

1. **Diagnostics first.** Emit the compile rejection reason and an excerpt of the rejected contract per episode, without keys. The next zero then names its gate. The team's P0 agrees.
2. **Boilerplate.** Give step limits, message caps and decline rules a legal representation, or accept them as context the runtime already enforces. Never instruct a repair to preserve the entry that caused the rejection.
3. **Spend.** Bound X0's spend across the concurrent episodes of a run, reserve finishing work, and treat a 402/403 exhaustion as a stop signal.
4. **Decide the coverage rule against the threshold.** As it stands it forfeits 9/30 goals here and every no-fit decline. Kevin raised this in rounds 11–13; the qualifying arithmetic makes it a submission decision, not just a policy preference.
5. **Unit-less prices.** Decide how a budget stated in "US cents" meets prices with no unit. AGENTS.md forbids currency aliases, so this needs an explicit rule.
6. **The family choice.** For the next submission, X1 completes the live-shaped mixed goals more often than X0 (4/9 against 1/9 with live replies) at about half the estimated cost.
