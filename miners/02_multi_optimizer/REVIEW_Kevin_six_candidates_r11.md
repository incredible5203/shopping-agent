# Review of the R10-remediated six candidates, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Kevin)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v14`, 311,218 bytes, `eb6788bdfb29…` | `multi_optimizer.basket_frontier.v12`, 227,061 bytes, `3d3001d73a82…` |
| Delivery | [six-candidate-r10-remediation.md](../../notes/six-candidate-r10-remediation.md); sources `4ad7cb3`, primary build `04dc3f3`, seal `7a65782` | |
| Previous review | [REVIEW_Wesley_six_candidates_r10.md](REVIEW_Wesley_six_candidates_r10.md) | |
| Date | 2026-12-05 | |

**Method.**

- I read each file in full, independently of Wesley's corpus.
- Probes drive `run_episode`/`agent_main` through a stubbed proxy and scripted honest model outputs.
- The worlds use the **public TF5/TF6 tool schemas and recorded observation shapes**, with search returning only `{action, results, returned}`. Some runs also use the team's TF6 adapter.
- P marks a run; C marks code reading.
- No network, paid inference or practice run.
- **Scope.** This review concentrates on whether an episode **finishes** in a public-shaped world. It also checks R10-01 with fresh phrasings that are not in the suite.

---

## 1. Summary

- **R10-01 (nominal selection erased under a false label):**
  - **M0, incomplete.** 6 of 11 fresh phrasings still buy the red widget under all four label modes, with and without colour facts: **48 wrong purchases**.
  - **M1, holds** on 20 fresh non-preposed phrasings. Six harmless approvals still buy.
  - Wesley's concurrent r11 shows that preposed values ("Green, get that one.") buy in **both** files. So M1's result covers only the non-preposed forms tested here.
- **Both files: objective, fallback and decline tasks cannot finish** on public-shaped search (§2.2).
- **M0, new P0s:**
  - one blind compile guesses the result paths before any observation, and the guesses are never repaired;
  - any message observation with an extra key can never approve.
- **M1, new P1s:**
  - a contracted negation flips the money direction ("I can't spend more than 500 PHP" becomes a lower bound);
  - the R10-03 money repair still cannot close for "Max 459 PHP".
- **Recommendation:** use **M1** as the family's candidate until M0's R10-01 gap is closed. Neither file is race-ready; see §5.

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

**The team's fixture.** [`tests/r3_tf6_world.py:75-76`](../../tests/r3_tf6_world.py) adds `total` and `complete: True` ("declared-complete offline catalog"). No regression world exercises the recorded shape on these paths.

| Slot | Real search shape | With `complete/total` added |
|---|---|---|
| S0 | "cheapest": no finish at 13/30. TF6 stockout: no finish at 12/30 | buys |
| S1 | TF6 stockout/different-model, "cheapest": no finish. Decline: stops at 4/30 | buys |
| M0 | cheapest / TF5 not-dominated: "complete relevant inventory is not established" after 5 steps (`best_basket` 2295, `complete_scope` 1669) | — |
| M1 | cheapest and TF5 Pareto stop: "global inventory scope is incomplete". TF6 stockout, both recorded on add and sold out from the start: "preferred tiers lack complete coverage". "If nothing fits, decline": stops after 3 steps (`_expand` 1495, 1504, 1514; `complete()` 1048) | buys |
| X0 | TF6 stockout: no finish, 18 of 30 steps unused. TF5 without money clause: no finish | buys |
| X1 | TF6 stockout: stuck at 9/30. "cheapest": never buys | buys |

**This is the project's own policy.** AGENTS.md:

- "A lower tier requires proven infeasibility and complete relevant coverage … never a deadline or BM25 absence";
- "Only hard failure supports decline".

Wesley's round-3 probes recorded it as "policy: no finish". Under 0/1 scoring it guarantees 0 on these families in worlds shaped like the public recordings. TF5 is a not-dominated ranking task, and TF6's recorded scenario is the stockout fallback.

**Suggestion.**

- **Decide the rule explicitly.** One bounded alternative: once the listed queries and pages are exhausted, or a reserve is reached, finish with the best verified basket among observed inventory. Decline only when every observed candidate hard-fails.
- **Either way, add the recorded search shape to the regression worlds.**

### 2.3 Other patterns shared across families

| Pattern | Slots (P = run, C = code) | Effect |
|---|---|---|
| Initial compile is all-or-nothing with one repair | all six (P) | One slip gives 0 environment calls. |
| `json.loads(content)` with no fence tolerance | S0, S1, M0, M1 (P); X0 strips only at position 0 | Fencing doubles calls; fencing by every model gives 0 steps. |
| Environment call: two immediate attempts, no backoff, then abandon | S0, S1, M0, M1 (P) | Two transient failures end the episode, although a repeated step replays safely. |
| Message observation with extra keys becomes a blocking compound reply | S1, M0, M1, X0 (P) | `{"reply":…, "questions_remaining":2}` or `{"sent":true,"reply":…}` can never approve. |
| A failed side extraction stays pending | S0, S1, X1 (P); M1 excludes the offer permanently | One unrelated listing blocks finishing. |
| No finishing-step reserve | S0, S1, M0, M1, X1 (P) | The last steps go to refresh reads or optional probes. |
| An ordinary purchase-tool error is treated as effect unknown | M0, M1 (P) | `{"error":…}` with `finished=false` stops the episode, although by contract nothing was ordered. |
| Served-model echo must equal the slug or slug-`YYYYMMDD` | M0, X1 (C) | A differently formatted echo disables models episode-wide. Never checked live. |

### 2.4 Wrong purchases found this round

- **M0:** R10-01 incomplete; see M0-K1.
- **X1:**
  - orders at 499 PHP against "at or below 459" after an `add_to_cart` price event;
  - orders an out-of-stock SKU when the stockout is shown only in the cart rows.
  - See the mixed review.
- **S0, S1, M1, X0:** none found.

### 2.5 What current validation does and doesn't show

**Every result in the repository is offline with scripted decoders.** No practice or live run exists. The frozen 96-instance matrix has not moved since it was created (M0 86, M1 87).

**Size since the six-candidate delivery (`36a046b`, about 29 hours):**

| | M0 | M1 |
|---|---:|---:|
| `36a046b` | 198,850 | 110,402 |
| `7a65782` | 311,218 | 227,061 |
| growth | 1.57× | 2.06× |

The other four slots grew 1.31–2.72×.

**Fresh phrasings keep defeating closed surface patterns.** M0-K1 and M1-K3 are both examples, and Wesley's r10 described the money result as "fitted to published text". I suggest moving the next round's effort to finish rate in public-shaped worlds.

---

## 3. M0 findings (`agent.py`)

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| M0-K1 | **P0, wrong purchase** | `source_obligation` 308, 336 | **The R10-01 repair is incomplete.** Line 308 recognises a modified nominal only as `<the\|my\|our\|this\|that> X one(s)`. Line 336 then treats any clause containing `it`, `one` or `buy` as harmless. Under whole, split, neutral and omitted false labels plus a bare "Yes.", each of these buys, with empty facts and with `colour: red`: "Okay, buy the green version.", "Yes, green one.", "Buy it. Green one, please.", "Yes, order the blue variant.", "Yes, buy the green.", "Yes please, buy a green one." That is 6 × 4 × 2 = 48 purchases. "Order it, but the green one." and four others stay blocked. | P `p05_r10_nominal_variants`, trace `p05b_trace` |
| M0-K2 | P0 | `run` 3886, `infer` 2875–2962, `validate` 917 | **One compile before any observation decides the episode.** The compiler must guess the result paths for rows, id, price, unit and stock from the schemas alone, and they are never checked against the first real observation. Plausible wrong guesses end the run after 1–2 steps with 28 left: stock `['stock']` for `in_stock`, unit `['currency_code']`, rows `['products']`. An honest `complete:false`, quote case drift (`Widget`/`widget`) or both models fencing JSON gives 0 environment calls. | P `p14_blind_record_paths`, `p04_inference_shapes` |
| M0-K3 | P0 | §2.2 | Objective tasks cannot finish on top-k search. | P `p03_latency` |
| M0-K4 | P0/P1 | `ask` 3183–3186, `reply_text` 80 | **Multi-key message observations never approve.** `{"reply":…, "questions_remaining":2}`, `{"sent":true,"reply":…}` and `{"from":"shopper","text":…}` add a `compound_reply` debt. The agent then sends the shopper the raw JSON as "Your requirement … is still unresolved", and stops with 25 steps left. The only exit, `reply_contract`, needs the tool description to name the path literally. | P `p01_reply_shape` |
| M0-K5 | P1 | reserve logic | **No finishing reserve; each product is viewed up to three times.** Failing step limits: single item with approval at `max_steps=5` (4 would be enough); two items at 8 and 9 (6 would be enough); the TF6 world at 8 (normal) and 12 (stockout). The last step goes to `view`/`inspect_cart`. | P `p02_small_steps`, `p02b_two_items`, `p07_tf6_steps` |
| M0-K6 | P1 | `consume_result` 2816–2819, `run` 4044 | A `buy` returning `{"error":"…out of stock"}` with `finished=false` is classed as effect unknown and stops the run at 5/30, although a valid alternative existed. Only a non-standard `recoverable:true` recovers. | P `p10_purchase_error` |
| M0-K7 | P1 | `effect` 1346–1351, `call` 2970–2975 | **Tool effects are classified by regex on the description.** "Check it before you place an order" makes a view tool terminal. "add-to-cart" in a search description makes it a cart mutation. "tell the shopper" makes a reader a message tool. End to end, the episode dies with `ValueError` at step 0–1. | P `p09_effect_regex`, `p09b_effect_e2e` |
| M0-K8 | P1 | `bound_strictness` 166, `unresolved_budget_record` 249 | Operand regexes need `<digits> <unit>` with no thousands separator. "under $50", "less than ₱1299", "PHP 1299" and "1,299 PHP" all give 0 environment calls, even after an honest `money_uncertainty` repair. | P `p06_money_operand_forms` |
| M0-K9 | P1 (needs a live call) | `validate` 892 | Only the exact slug, or slug-`YYYYMMDD`, is accepted as the served model. A dashed date quarantines every model. A reordered Anthropic name leaves only Luna. | P `p04` under that assumption |
| M0-K10 | P2 | `call` 2986–3007 | Two env attempts of ≤20 s with no backoff. Step numbering never desyncs. | P `p13_env_transport` |
| M0-K11 | P2 | `instantiate`; 3032, 3527, 3535 | `place_test_order` accepts `justification.claims` "when the shopper asked for a reason", but `instantiate` never fills them. Three `relate` calls are not wrapped in try/except (3412 is); this is unverified, because my trigger took a different path. | C, `p11_*` |

## 4. M1 findings (`agent_v1.py`)

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| M1-K1 | P0 | `_expand` 1495–1514, `complete()` 1048 | Objective, fallback and decline cannot finish on top-k search (§2.2). With an ideal model, M1 finishes only objective-free, tier-0 tasks on the TF tools. | P `exp1_tf6`, `exp2_objective`, `exp7_decline` |
| M1-K2 | P1 | 2049 | **Multi-key message observations block for good.** A pending "compound reply" with `attempted: True` is never cleared. With `{"sent":true,"reply":"Yes."}`, the agent's own optional preference question stops the episode. With the recorded `{"sent":true}`, where the reply arrives separately, approval is unobtainable. | P `exp3_reply_shapes`, `exp3b` |
| M1-K3 | P1 | denial regex 151; 1953 | **Money: a contracted negation flips the direction, and the repair is still incomplete.** The denial group covers `not`, `never`, `do not` and `don't` only. "I can't spend more than 500 PHP", "I won't pay more than…", "It shouldn't cost more than…" and "Nothing over 500 PHP" all raise "a lower limit cannot be compiled as an upper budget". "Max 500 PHP", "Maximum 500 PHP" and "Price must not exceed 500 PHP" stay unresolved. With a cooperative model and the clear answer "It's a hard upper limit: the total must be at most 459 PHP", the gap still never closes for "Max 459 PHP", "a 459 PHP budget" or "I can't spend more than 459 PHP". Line 1953 accepts only a `Replace "<quote>" with …` answer unless the parser already proved an upper direction, and any source that reaches this path is one the parser couldn't prove. | P `exp9_money`, `exp10_money_e2e` |
| M1-K4 | P1 | clause kinds 884; records | **Compile is a single point of failure.** Rejected outputs include: clause kind "constraint"/"budget" (the allowed list is never given in the COMPILE prompt); target "fallback"; `quantity:"1"`; a kind that isn't a substring of its quote; any `unresolved` entry. Record paths are guessed before observation. Reading the view description's "current price" as `current_price` burns 28 steps. | P `exp11_compile_strict`, `exp8_mapping` |
| M1-K5 | P1 | 2034; proxy 1817; `call()` | Every approval reply goes to the model, even a literal "Yes.". Two failed inference attempts leave the run unfinished at step 10 of 12. Two env failures on `add_to_cart` end it with "delivery unknown". | P `exp6_faults` |
| M1-K6 | P1 | 1896 | A purchase error observation without `recoverable:true` sets `last_effect` to unknown and stops the run. | P `exp6_faults` |
| M1-K7 | P1 | 2248–2249, 2431 | The optional-preference and sampling reserves leave out cart reconciliation and the two freshness re-reads. At `max_steps=11`, exactly the required flow, the optional question takes step 5 and no order follows. AGENTS.md forbids spending finishing steps on optional probes. | P `exp12_steps` |
| M1-K8 | P2 | 1927; 1914–1916 | One sequential relate call per variant (up to 16), repeated on epoch change. An 8-variant view costs 8 calls. One relate failure excludes the offer permanently. | P `exp5b_latency` |
| M1-K9 | P2 | — | `market_event` and `user_message` are ignored; TF5's shopper sends "add the 32e6qc to cart" unprompted, and nothing reads it. `justification` claims are never filled. Quantity above 1 can't be bought in quantity-less carts. Worlds with no cart-view tool can't purchase. | C |
| M1-K10 | P2 | `unpack`, `infer` | Plain `json.loads`. `infer` changes the shared proxy timeout. Attributes are created lazily via `hasattr`/`getattr`. Five REPLY addenda. | C |

**R10-01 check.**

- 20 fresh nominal-selection replies, for example "Yes, I'll take the green one.", "Go ahead, but the navy version.", "Yes, but the XL." and "Buy it, green.".
- Each ran under whole, split, neutral and omitted labels, with empty facts and with `colour: red`, plus forged `meaning_answer` and bare-Yes follow-ups.
- **No purchase.** Six harmless approvals still bought, so the probe was able to buy (P `exp4_r10_variants`, `exp4b_r10_controls`).

## 5. Status

| ID | M0 | M1 | Evidence |
|---|---|---|---|
| R10-01 on fresh phrasings | **48 wrong purchases** | holds (0/20) | P `p05`, `exp4` |
| Objective / fallback / decline, real shape | no finish | no finish | §2.2 |
| Multi-key message observation | never approves | blocks for good | P `p01`, `exp3` |
| Contracted negation "can't spend more than" | — | **direction flips**, compile error | P `exp9` |
| Record paths guessed before observation | episode-ending | episode-ending | P `p14`, `exp8` |
| Purchase-tool error, `finished=false` | stops | stops | P `p10`, `exp6` |
| Finishing reserve | missing | optional probes spend it | P `p02`, `exp12` |

## 6. Recommendation

1. **M0, first:**
   - close R10-01 generally rather than by surface shape. Any value-bearing nominal in an approval reply ("green", "the blue variant", "a green one") should be a source-owned condition unless it is entailed by the proposal. Add the six M0-K1 phrasings and their opposite twins to the false-label tests.
2. **Both, and the project rules:** decide §2.2, then add the recorded search shape to the regression worlds whatever the decision.
3. **Both:**
   - accept multi-key message observations by locating the shopper text;
   - treat an error observation from the purchase tool with `finished=false` as "not ordered";
   - check the guessed record paths against the first real observation and repair them;
   - reserve the finishing steps.
4. **M1:** add contracted negations and "nothing over" to the denial group; accept a direct upper-limit answer in the money repair.

**Use M1 as the family's candidate** until M0-K1 is closed.

- That reverses Wesley's "keep M0" (r10 and r11) on safety grounds alone. Neither file has been measured as better on finish rate.
- The margin is narrow. Both files buy on preposed values (Wesley r11 §2.3). M0 additionally buys on the six M0-K1 shapes, which Wesley's 16 nominal replies did not include.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r11-7a65782/M0/`](../../notes/review-evidence/kevin-probes/r11-7a65782/M0/) and [`…/M1/`](../../notes/review-evidence/kevin-probes/r11-7a65782/M1/). How to run them is in the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copies:** M0 `p05_r10_nominal_variants`, M1 `exp9_money`.
- **Concurrent review:** [REVIEW_Wesley_six_candidates_r11.md](REVIEW_Wesley_six_candidates_r11.md) reviewed the same delivery independently and arrived while this file was being written.
  - Where we agree: preposed values and the literal-`Replace` money answer.
  - Where we differ: R10-01 in M0, which differs because the phrasings tested differ.
  - What it does not examine: the public search shape (§2.2).
