# Review of the R10-remediated six candidates, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Kevin)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v14`, 500,929 bytes, `3445c544ac46…` | `mixed_adaptive.transaction_workflow.v12`, 228,350 bytes, `6aa5082c0528…` |
| Delivery | [six-candidate-r10-remediation.md](../../notes/six-candidate-r10-remediation.md) and its [post-build follow-up](../../notes/six-candidate-r10-remediation/mixed-post-build/assessment.md); sources `4ad7cb3`, primary build `04dc3f3`, seal `7a65782` | |
| Previous review | [REVIEW_Wesley_six_candidates_r10.md](REVIEW_Wesley_six_candidates_r10.md) | |
| Date | 2026-12-05 | |

**Method.**

- I read each file in full, independently of Wesley's corpus. For X0 I prioritised `run_episode`, `guard`, `_apply`, inference, compile and the finish paths.
- Probes drive `agent_main` through a stubbed proxy.
  - X0 reuses the team's ideal scripted planner from `tests/test_mixed_r3_remediation.run_recorded_tf6`.
  - X1 uses a scripted model that follows its INSTRUCTIONS.
- The worlds use the **public TF5/TF6 tool schemas and recorded observation shapes**, with search returning only `{action, results}`.
- P marks a run; C marks code reading; S marks a simulated clock.
- No network, paid inference or practice run.
- **Scope.**
  - This review concentrates on whether an episode **finishes**, and finishes correctly, in a public-shaped world.
  - The documented MIXED residual ("Green, get that one." under a false act-only label) was not retested.

---

## 1. Summary

- **Protocol plumbing is careful in both files.** Step numbering, replay of the same step after a lost response, `replayed` and the step-mismatch check all match the server. 189 malformed observations raised no uncaught exception in X0.
- **Both files: objective, fallback and decline tasks cannot finish** on public-shaped search (§2.2). The team's TF6 regression passes only because its world injects `complete/total` and searches with an empty query.
- **Both files: a named product kind is bought only after the shopper confirms the listing.**
  - With no message tool, or an acknowledgement-only message tool, neither buys.
  - X1 also accepts only a narrow list of Yes phrasings.
- **X1, wrong purchases:** it orders at a changed price, and on a stockout shown only in the cart rows, because nothing re-reads stock and price after a cart change.
- **X0, crash:** a `null` optional plan field escapes `agent_main` as `AttributeError` at the first buy.
- **Recommendation:** keep **X0**, conditional on fixing X0-K4. Neither file is race-ready; see §5.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` passes. The six files match `miners/six-candidates.json`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v14` | `deca9ab42e68…` | `obligation_graph.v12` | `d5ebb77cbe18…` |
  | Multi | `constraint_table.v14` | `eb6788bdfb29…` | `basket_frontier.v12` | `3d3001d73a82…` |
  | Mixed | `orchestrator.v14` | `3445c544ac46…` | `transaction_workflow.v12` | `6aa5082c0528…` |

- I did not run `verify_strategy_delivery.py`, because it rewrites its tracked report file.

### 2.2 P0, all six: public-shaped search cannot finish objective, fallback or decline tasks

**The public contract.**

- TF5/TF6 `search` says "Returns up to 10 products"; `filter` says "Returns up to 10 candidates".
- The recorded search observation has only `action`, `results` and `returned`.

**The team's fixture.** [`tests/r3_tf6_world.py:75-76`](../../tests/r3_tf6_world.py) adds `total` and `complete: True` ("declared-complete offline catalog").

| Slot | Real search shape | With `complete/total` added |
|---|---|---|
| S0 | "cheapest": no finish at 13/30. TF6 stockout: no finish at 12/30 | buys |
| S1 | TF6 stockout/different-model, "cheapest": no finish. Decline: stops at 4/30 | buys |
| M0 | cheapest / TF5 not-dominated: stops after 5 steps | — |
| M1 | cheapest, TF5 Pareto, TF6 stockout and decline all stop | buys |
| X0 | TF6 stockout: no finish ("earlier fallback inventory: 1"), after removing red and adding beige, with 18 of 30 steps unused. TF5 with the money clause removed: "an optimum needs scoped observed inventory coverage" (coverage 1934/1943, 2136–2154; optimum 2197; fallback 2965–2967; decline guard 5919) | buys only with injected flags and `query:''` |
| X1 | TF6 stockout with the team's `fallbacks` encoding: stuck at 9/30, `feasible(beige)=None`. "cheapest": never buys (`optimal` 929–934, tiers 897–899, decline 1203–1207, `inventory_complete` 2519–2526) | buys only with `query:''` and fabricated `complete:true` |

**This is the project's own policy** (AGENTS.md, and the round-2 decisions). Under 0/1 scoring it guarantees 0 on these families in worlds shaped like the public recordings. TF5 is a not-dominated ranking task, and TF6's recorded scenario is the stockout fallback.

**Suggestion.**

- **Decide the rule explicitly.** One bounded alternative: after the listed queries and pages are exhausted, or a reserve is reached, finish with the best verified candidate among observed inventory. Decline only when every observed candidate hard-fails.
- **Either way, add the recorded search shape to the regression worlds.**

### 2.3 Other patterns shared across families

| Pattern | Slots (P = run, C = code) | Effect |
|---|---|---|
| Initial plan/goals are all-or-nothing | all six (P) | X0: 15 of 17 plausible single slips reject the whole first patch. X1: one paraphrased quote gives 0 env calls after 8 inference calls. |
| Message observation shapes | S1, M0, M1, X0 (P) | Extra keys block approval. X0 also treats message-tool **errors** as shopper statements. |
| A failed side interpretation stays pending | S0, S1, X1 (P) | One unrelated listing blocks the purchase. |
| No effective finishing reserve | S0, S1, M0, M1, X1 (P/C) | The last steps go elsewhere. |
| Served-model echo must equal the slug or slug-`YYYYMMDD` | M0, X1 (C) | Never checked live. |
| Description-wording gates on cart/buy tools | S1, M0, X0 (P) | A reworded "Add a variant to the cart." blocks purchase. |

### 2.4 Wrong purchases found this round

- **X1:** X1-K1.
- **M0:** the R10-01 repair is incomplete; 48 wrong purchases on fresh phrasings (multi review).
- **S0, S1, M1, X0:** none found, apart from the documented MIXED residual, which was not retested.

### 2.5 What current validation does and doesn't show

**Every result in the repository is offline with scripted decoders.** No practice or live run exists. The frozen 96-instance matrix has not moved since it was created (X0 88, X1 88).

**Size since the six-candidate delivery (`36a046b`, about 29 hours):**

| | X0 | X1 |
|---|---:|---:|
| `36a046b` | 382,512 | 83,876 |
| `7a65782` | 500,929 | 228,350 |
| growth | 1.31× | 2.72× |

**Prompt size.**

- X0's `_PLANNER` is about 32K characters, assembled from many `+=` appendices. Each planner request is 40–80 KB.
- X1's request grows from 26 KB to 96 KB by step 30 on recorded TF5 observations, about 490K input tokens per episode.

Whether a non-thinking Haiku-class model complies with these protocols has never been measured.

---

## 3. X0 findings (`agent.py`)

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| X0-K1 | P0 | §2.2 | Ranking, fallback-recovery and decline tasks cannot finish on the public search shape. | P `exp_tf6`, `exp_tf5_cov` |
| X0-K2 | P0 | `member()` 2008–2033; `generic:true` rejected for named kinds at 1747 | **A named kind can be bought only after the shopper confirms each listing.** With no message tool it never adds to cart: unfinished after 4 steps. With an acknowledgement-only message tool (`{"sent": true}`, as in the recorded TF6) it is unfinished even in the normal case. Each candidate also costs one step and one question from the stated budget. | P `exp_nomsg` |
| X0-K3 | P0 | `_reply_value` 14–22; observe 5571; `condition_recovery` 3368 | **Reply parsing by shape, and environment refusals treated as the shopper.** `{"reply":"Yes.","questions_remaining":4}`, `{"shopper":"Yes."}` and `{"from":"shopper","text":"Yes."}` all end unfinished. An error observation from the message tool is stored as a shopper condition. The agent then sends "Do you withdraw this unresolved condition: {"error":…}?", which leaks environment text to the shopper. If over-budget messages are refused, purchase of a confirmed in-budget item is blocked permanently. | P `exp_msgmeta`, `exp_msgerr`, `exp_msgerr2` |
| X0-K4 | P0, crash | `guard` 5950, from `run_episode` 6425 | **A `null` optional field crashes `agent_main`.** `"variant_bindings": null` passes `validate_patch`. At the first buy, `self.plan.get('variant_bindings', {}).get('path')` raises `AttributeError`, which escapes `agent_main` (trace `agent_main` 6518 → `run_episode` 6425 → `guard` 5950). The guard call at 6425 has no try; the one at 6465 catches only ValueError/KeyError/TypeError. With the key omitted, the same plan buys. The same `.get(k, {}).get` pattern on nullable fields appears at 2194, 2224, 2244, 2965, 5910 and 5933. | P `exp_crash` (reproduced from the repo copy); C for the other sites |
| X0-K5 | P1 | `single_unit_operation` 5726 | For quantity-less cart tools, adding depends on a regex over phrases like "Add a specific variant to the cart". Each of 4 rewordings, such as "Add a variant to the cart.", blocked every add. | P `exp_desc` |
| X0-K6 | P1 | 6373; 4977/5009 | Single slips that each reject the first plan include `record_bindings: null` (the prompt nudges toward this before anything is observed), `candidate_items: null`, "headphone" vs "headphones", a paraphrased procedure quote and `op:"<="`. Two failed refreshes (up to 4 calls) end the episode at step 0. The bootstrap fallback is skipped if the query contains any of about 20 common words (before, must, only, do not, confirm, ask…), and both public queries contain one. A later patch with only some `roles` replaces all of them, so the buy tool becomes unknown. | P `exp_strict`, `exp_roles` |
| X0-K7 | P1 (simulated) | 6140/6352 | **Time budget.** About 1.5 inference calls per env step (32 calls in 20 steps with 3 extra products). The team's 11-step stockout fixture fails at 25 s per call; realistic 15–20-step episodes need an average of 12–15 s per call. In the last third of the steps, the inference timeout drops to 15 s and planner `max_tokens` to 2500. A refresh that times out after a cart change leaves `must_refresh` set, which blocks the buy. | S `exp_time` |
| X0-K8 | P1 | 6439, 6448/6471, 6379, 6483 | **Exits with no order:** 8 consecutive locally withheld actions, 3 actor failures, an unresolved initial plan, or any delivery error. In K1–K3 these fire with many steps unused while a best verified candidate exists. | P (above) |
| X0-K9 | P2 | — | Optional field questions ask about things the request already states. In TF5 it asked about refresh rate, screen size and category, spending steps and question budget. | P `exp_tf5` |
| X0-K10 | P2 | `_PLANNER` 2285–2300, 2429 | **Contradictory prompt sections:** three coverage specifications (2287, 2293, 2295), each claiming precedence; the operator list omits `contains`, which the runtime and tests use; "exact Python character offsets" at 2300 vs "runtime derives offsets" at 2429; "Return only the concise JSON patch" while roles and other keys are replaced wholesale. | C |
| X0-K11 | P2 | 2362; parser | `tool_choice:"auto"` makes a text-only reply a failure, and a code fence is stripped only when it starts at position 0. | C |

## 4. X1 findings (`agent_v1.py`)

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| X1-K1 | **P0, wrong purchase** | fresh read only after an approval duty 1198–1202; `market_event` kinds 2638–2645; cart rows unread 2537–2544 | **Buys on stale price or stock after a cart change.** The real TF6 `add_to_cart` observation carries `added.in_stock`, `cart[].in_stock/current_price` and a `market_event` (`oro_event_v3`, with `old_price`/`new_price`). X1 handles only the event kinds `stockout`/`out_of_stock` and never reads the cart rows. (a) With a `price_change` event (459 → 499 PHP) on add, it orders at 499 against "at or below 459". The schema has the price fields, but no recording shows that kind, so this case is plausible. (b) With a stockout shown only in `added` and `cart[]`, it orders an out-of-stock SKU. Those fields are all recorded, so this case is strong. AGENTS.md requires a refresh after cart changes. | P `s6_price_event` (reproduced from the repo copy), `s6b_stockout_no_event` |
| X1-K2 | P0 | §2.2 | Objective, lower fallback tiers and decline cannot finish on the public search shape. | P `s1_tf6_baseline`, `s1b_empty_query`, `s2_objective` |
| X1-K3 | P0 | 783–785; `sentence_vote` 1814–1816, 2577–2579; 1979 → 2078–2116 → 1485–1488 | **A named-kind purchase needs a membership Yes from a narrow list.** With no message tool or `questions_limit=0` it never buys. "Yes, that works.", "Yep, that one meets my needs.", "Yes, exactly.", "Exactly.", "Right.", "Definitely." and "Indeed." all leave it stuck. "Correct." buys only if the model sends no `responses`; with an honest yes-label it creates a permanent `source_arguments` pending entry that blocks purchase. This over-blocking is the opposite of the known preposed-value defect, not the same issue. | P `s3_membership`, `s3c_pending`, `s3d_oneword` |
| X1-K4 | P1 | 2718–2721; goals 502–573; 469–470 | **Abandons instead of recovering.** Three refused rounds hit `break` with no finish; every stuck run above ended this way within 6–10 of 30 steps. Diagnostics are terse ("purchase proof is incomplete or infeasible"). Goals are validated all-or-nothing: one paraphrased quote, or `USD` for "$50", gives 0 env calls after 8 inference calls, 2 of them Sonnet. Re-sending goals with `459.0` instead of `459` is rejected, and the episode dies after 1 step. | P `s10_compile_all_or_nothing`, `s5_goal_echo` |
| X1-K5 | P1 | 2257–2279 | **"around N PHP" (the TF5 shape) blocks purchase even at price == N**, with `budget:null`, `budget:N` or `financial_unknown`. The natural reply "Around 459 PHP is fine, a little over is okay." is not parsed. | P `s9_around` |
| X1-K6 | P2, crash | `accepts` 238; caught tuples 1321, 2716; setup guard 2677–2679 | A schema `pattern` that Python's `re` cannot compile (such as `\p{N}`) raises `re.error`, which escapes `agent_main` after step 1. The setup guard returns `[]` with zero calls for a tool entry not in `function` form, a null tool, or a string `max_steps`. | P `s8_pattern_crash`, `s7_setup_swallow` |
| X1-K7 | P2 | 2448/2456 | `pending['interpretation:N']` is never removed. One oversized observation of an unrelated product blocks the purchase. Reads that cannot be interpreted also skip the repeated-read guard; one run looped 26 views. | P `s11_interpretation_pending` |
| X1-K8 | P1 (needs a live call) | 288–290 | `result['model']` must equal the slug, optionally plus `-\d{8}`; otherwise the model is disabled for the episode. A dated echo such as `-2026-09-01` would disable Haiku and Luna on the first call. | C |
| X1-K9 | P2 | 1157, 1162 | The finish reserve applies only when the model sets `optional:true`, but the INSTRUCTIONS schema shows `optional:false`. Nothing forces a finish near `max_steps`. | C |
| X1-K10 | P2 | — | One full-context call per step, about 490K input tokens per TF5-length episode. A refused proposal is re-sent up to 3 times, including to Sonnet. Latency against the 270 s deadline is unmeasured. CPU is about 25 ms per step. | P `s4_prompt_size`, `s4b_cpu` |
| X1-K11 | P2 | — | `definite_rejection` is a dead parameter. Three overlapping reply grammars (`sentence_vote`, `conversational_vote`, `transaction_act`). INSTRUCTIONS is 8 appended paragraphs. | C |

## 5. Status

| ID | X0 | X1 | Evidence |
|---|---|---|---|
| Objective / fallback / decline, real shape | no finish | no finish | §2.2 |
| Named kind without a message tool | never buys | never buys | P `exp_nomsg`, `s3` |
| Natural membership/approval Yes phrasings | shape-dependent | 7 common phrasings stuck | P `exp_msgmeta`, `s3d` |
| Stale price/stock after a cart change | not observed | **wrong purchase** | P `s6`, `s6b` |
| Uncaught exception escapes `agent_main` | `null` optional field | uncompilable schema `pattern` | P `exp_crash`, `s8` |
| "around N" | — | blocked even at N | P `s9` |
| Documented preposed-value residual | open (not retested) | open (not retested) | R10 remediation |

## 6. Recommendation

1. **X0:**
   - make every nullable plan field safe at the use sites (5950, plus 2194, 2224, 2244, 2965, 5910, 5933), and catch exceptions from `guard` at 6425;
   - keep message-tool errors out of the shopper channel.
2. **X1:**
   - after any cart change, read the returned `added`/`cart[]` stock and price, and treat any `market_event` with `new_price`/`in_stock_after` as a freshness change, whatever its kind.
3. **Both, and the project rules:**
   - decide §2.2, and the per-listing membership confirmation for named kinds when no message tool exists;
   - add the recorded search shape, and an acknowledgement-only message tool, to the regression worlds.
4. **Both:** accept multi-key message observations by locating the shopper text; replace the hard `break` after refused rounds with a bounded finish or decline.

**Keep X0 as the family's candidate, conditional on X0-K4.** X1-K1 is the more dangerous defect, because it produces wrong orders rather than stops.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r11-7a65782/X0/`](../../notes/review-evidence/kevin-probes/r11-7a65782/X0/) and [`…/X1/`](../../notes/review-evidence/kevin-probes/r11-7a65782/X1/). How to run them is in the [probe README](../../notes/review-evidence/kevin-probes/README.md). X0's outputs are combined in `results.txt`.
- **Reproduced from the repository copies:** X0 `exp_crash`, X1 `s6_price_event`.
- **Concurrent review:** [REVIEW_Wesley_six_candidates_r11.md](REVIEW_Wesley_six_candidates_r11.md) reviewed the same delivery independently and arrived while this file was being written.
  - Where we agree: the preposed-value residual is still open in both files.
  - What it adds: an LED completion regression ("Go for LED on that one." now fails).
  - What it does not examine: the public search shape (§2.2), cart-row freshness (X1-K1) or the `null`-field crash (X0-K4).
