# Review of the R11-remediated six candidates, single precision: S0 `agent.py` and S1 `agent_v1.py` (Kevin, round 12)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v15`, 349,256 bytes, `8e612a51408a…` | `single_precision.obligation_graph.v13`, 281,098 bytes, `b478e004f85a…` |
| Delivery | [six-candidate-r11-remediation.md](../../notes/six-candidate-r11-remediation.md); sources `03a58df` + `492f637`, primary build `78db435`, delivery `4ff492d` | |
| Previous reviews | [REVIEW_Kevin_six_candidates_r11.md](REVIEW_Kevin_six_candidates_r11.md), [REVIEW_Wesley_six_candidates_r11.md](REVIEW_Wesley_six_candidates_r11.md) | |
| Date | 2026-12-05 | |

**Method.**

1. Every round-11 Kevin probe (96 scripts, all six slots) was rerun unchanged on `4ff492d`.
2. Each changed or unchanged output was read against its actual dialogue, because some round-11 shoppers answer "Yes." to everything.
3. The `7a65782..4ff492d` diff was read, and each repair was tried on fresh variants that are not in `tests/test_single_r11_remediation.py`.
4. Public-shape TF6 runs use the recorded tool schemas, with search returning only `{action, results, returned}`.

- P = run, C = code reading.
- No network, paid inference or practice run.
- The team's decisions are taken from [the R11 update plan](../../notes/six-candidate-r11-update-plan.md).

---

## 1. Summary

- **Fixed:**
  - S1's cart oscillation (S1-K1) and its optional-node stop (S1-K3). S1-K3 also holds for `maxLength` 90/120, `minLength`, `pattern`, `questions_limit` 0 and an extra required argument.
  - S0's small-step waste (S0-K9).
  - Environment retry, JSON fences and the shared proxy timeout in both files.
  - No crashes and no wrong purchases in any probe. The money safety controls held: 101 is not bought, strict bounds are honoured, lower bounds and wrong amounts are rejected.
- **Partially fixed, by fitting the probed shape:**
  - variant facts (S0-K1);
  - money restatements and ranges (S0-K2, S1-K8);
  - empty-cart identity (S0-K6);
  - quote-role thrash (S0-K7);
  - add/buy tool wordings (S1-K4);
  - failed-observe debt (S0-K4, S1-K5).
  - The published sentences pass; nearby natural variants fail (§3).
- **New:**
  - S1 now reads products in lexicographic id order. On the recorded TF6 search, the red BL22B ranked 1st is read 8th. The plain purchase takes 14 steps and fails at every limit from 6 to 13.
- **Still no finish on the recorded TF6 stockout** in either file (§2.3). That case does not need a catalog-completeness proof.
- **Recommendation:** keep **S0**.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` passes:

  | | Primary | SHA-256 | Bytes (Δ v14) | Alternative | SHA-256 | Bytes (Δ v12) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v15` | `8e612a51408a…` | 349,256 (+19,490) | `obligation_graph.v13` | `b478e004f85a…` | 281,098 (+21,757) |
  | Multi | `constraint_table.v15` | `3b9a9b6fd945…` | 330,048 (+18,830) | `basket_frontier.v13` | `6f366fc8835d…` | 244,797 (+17,736) |
  | Mixed | `orchestrator.v15` | `b511c873d51d…` | 508,077 (+7,148) | `transaction_workflow.v13` | `8d3327e83a11…` | 249,599 (+21,249) |

- The frozen 576-run matrix again shows zero gained or lost completions. All evidence remains offline with scripted decoders.

### 2.2 The round-11 rerun

- **The rerun.** All 96 Kevin r11 scripts ran on `4ff492d`; two exited nonzero. Both open a sibling script by a relative path and pass when run from their own folder.
- **"Changed" does not mean "fixed".** In M0 the count of 48 purchases is unchanged, but each now follows a legitimate exact-withdrawal question that the always-"Yes." shopper accepts. So M0-K1 is **fixed**, not unchanged.
- **Ruling.** The per-family tables below rule each finding on its dialogue, not on the diff alone.

### 2.3 Public search shape: the team's decision, and the TF6 case it doesn't cover

**The team's decision.**

- The team rejected "finish with the best observed candidate under top-k" as a general rule.
- `tests/test_r11_incomplete_inventory_contract.py` now *requires* no order for "cheapest" when a cheaper item is unreturned.
- I accept that decision for global optimum and global no-fit. It remains the single largest forfeited task family, and it is now intended behaviour.

**The TF6 stockout is a different case, and it still fails in all six files.**

| Slot | (a) Plain red purchase, recorded shape | (b) Recorded stockout, recorded shape |
|---|---|---|
| S0 | buys in 9 steps; any limit ≥ 6 | stops at step 19 (`fallback_ready` 857) |
| S1 | buys in 14 steps; **fails at every limit ≤ 13** (§3, S1-N1) | stops at step 16 (`tiers_proved` 1294) |
| M0 | buys (14 steps on the recorded catalogue) | "higher fallback branches lack complete relevant coverage" (2363), after swapping beige into the cart; 9 steps unused |
| M1 | buys (15 steps) | "preferred tiers lack complete coverage" (1588) |
| X0 | buys in 9 steps after 3 membership questions | adds beige, then stops at 12/30 ("earlier fallback inventory: 1", 2989) |
| X1 | buys in 7 steps | stops at 9/30; `feasible(beige)=None` because `inventory_complete` is false (942) |

**Why coverage isn't needed here.**

- The request says: "If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models."
- The trigger is that exact item disappearing. The recorded `market_event` (`kind: stockout`, target the red SKU, `in_stock_after: false`) proves it directly. The targeted search had already returned the red BL22B.
- "Try another color … before changing models" is an **ordering** instruction. Choosing tier 1 over tier 2 satisfies it.
- The demand for global coverage of the preferred tier comes from the AGENTS.md rule, not from the shopper.
- **Suggestion.** Allow a lower tier once the higher tier's own trigger is directly observed, without changing the global-optimum policy.

**A caveat that matters more than the coverage rule.**

- The recorded verdict's `minimal_relaxation_keys` are two specific BL22B SKUs (`-6`, `-1`) out of the five remaining in-stock ones.
- The recorded run's same-model, in-stock, within-budget pick `-3` was graded `final_in_gold: false`, with `chosen_level: null`.
- So some discriminator decides among same-model colours, plausibly a colour preference the shopper would disclose if asked. Neither the agents nor the team's TF6 fixture handle it; the fixture accepts any other colour.
- Removing the coverage demand alone would not have scored the recorded episode.

### 2.4 Shared patterns from round 11, now

| Pattern | Status |
|---|---|
| JSON fences | Fixed in S0, S1, M0 and M1. X0 now also strips a fence after leading whitespace. M0's fence handling runs before `validate` (P2). |
| Environment retry | S0: 3 deadline-bounded attempts. S1: two transients now recover. M0: a 50 ms backoff, but two lost replies still stop the run. M1: unchanged. |
| Message envelopes | Partially fixed everywhere. The probed shapes now work; any other metadata key still blocks (`status`, `timestamp`, `ok`, `error:null`, `role`, a string count). S0 asks `{sent, reply}` three times and never orders. S1 needs a description quote containing "shopper" plus every path key, so the public "Send a short message to the shopper." can never bind `reply`. |
| Failed side extraction | Relation failures are now scoped in S0 and S1. A failed **observe** of an irrelevant listing still blocks (S0 stops at 7 steps; S1 on `null` conversions). X1: reads bounded, but one malformed unrelated read still blocks. M1: the offer is still excluded permanently. |
| Finishing reserve | Fixed in S0 and M1. S1 is fixed for the round-11 probes, but see S1-N1. M0 is partial (a back-to-back duplicate view). **X1 is over-corrected into a regression** (mixed review). |
| All-or-nothing compile; served-model echo check | Unchanged. The team holds the echo check pending live evidence. |
| Shared proxy timeout | Fixed in S0, S1 and M1. |

### 2.5 Wrong purchases found this round

- **M0 and M1:** "Nothing under 500 PHP", "no cheaper than 500 PHP" and four other lower-bound negations buy the 300 PHP item instead of the 600 PHP one (6 of 8 forms; the old files bought on 7 of 8). The verifier certifies an upper cap from a negated lower bound. This happens when the compiler labels the clause a budget (multi review).
- **X1:** when `add_to_cart` reports a stock or price change only in `added`, with no cart rows, it orders stale. This residual of X1-K1 is present in v12 too, and the shape is unrecorded (mixed review).
- **M0-K1 nominal selection:** fixed for the tested forms in both multi files; 0 of 144 fresh false-label runs buy without an exact withdrawal "Yes". Wesley's r12 finds two preposed forms still open.
- **S0, S1, X0:** none found.

### 2.6 New cross-family cost: withdrawal and meaning questions written for the runtime, not the shopper

- M0/M1's withdrawal question is 476 characters for one item, and about 1,080 for two items with four predicates. It embeds raw JSON (`"generic":false,"key":"1","op":"eq","hard":true`).
- If the message tool has `maxLength` 300, the harmless "Awesome, place the order." now stops; v14/v12 bought.
- X1 asks `Do you withdraw exactly these unresolved arguments ["Yup"] from your reply "Yup."?` after "Yup.", "Of course." or "Correct.".
- X0's membership questions dump attribute JSON. The money question asks for a "JSON-quoted complete relation".
- The real shopper is an LLM simulator. These questions cost a message and steps each, and risk misreading. A confused bare "Yes" to a withdrawal question authorises the very purchase the ledger was protecting; this is not run, only noted.
- "No, I need it in green." to M0/M1's withdrawal question ends the run, although the question invites a property statement (multi review).

### 2.7 Fitting

Several repairs enumerate the probed phrasings rather than generalize:

- X0's add-tool regex now lists Kevin's four phrasings; 7 of 7 fresh rewordings still block.
- S1's buy-tool wordings and S0's empty-cart description, money restatements and ranges (§3).

This is the same pattern Wesley called "fitted to published text". The published Kevin r11 texts are now development regressions, as the team notes, so fresh variants are the only meaningful check.

---

## 3. Single findings

### 3.1 Round-11 findings, now

| ID | Ruling | Evidence | Reason |
|---|---|---|---|
| S0-K1 variant facts | **Partially fixed** | `review-single/p_facts.out`; rerun `S0/s3_facts_objective` unchanged | `@product.FIELD` works (agent.py:1655), but only the observe prompt mentions it. The request prompt, which writes condition fields, never does, so a `model` condition still stops at 4/30. |
| S0-K2 money/range | **Partially fixed** | `p_money.out`, `p_range.out`, rerun `S0/s8` | Bare readbacks now resolve. These fail: "At most 100 credits, thanks!", "I can spend up to…", "My limit is…", "…is the maximum", and the source "…or so". Ranges work only for "budget/spend between A u and B u" answered exactly "At least A and at most B". "priced between…" still takes 0 steps. |
| S0-K3 objective/fallback/decline | **Intended policy** (§2.3) | rerun `S0/s1` B, `s3` G1/G2 | The TF6 stockout case is argued separately in §2.3. |
| S0-K4 failed extraction | **Partially fixed** | rerun `S0/s1` D buys; `p_failed_observe.out` | Relation failures are scoped (agent.py:3465). A failed observe of an irrelevant view still stops at 7 steps. |
| S0-K5 env transients | **Fixed** (409 stop intended) | rerun `S0/s6` | 3 deadline-bounded attempts (agent.py:1170). |
| S0-K6 empty cart | **Partially fixed** | `p_empty_cart.out` | Needs the new `cart_identity` field and a description matching "inspect/view/read … current … cart". "Inspect the cart." and "Return the contents of the cart." still fail. |
| S0-K7 `quote` role thrash | **Partially fixed** | rerun `S0/s7`; `p_quote_role.out` | Keyword demotion (agent.py:610). Descriptions containing final/total/quote still thrash for 22 steps and send 3 shopper messages. |
| S0-K8 currency symbol | **Unchanged, intended** | rerun `S0/s5` | The team chose no currency alias. |
| S0-K9 small step limits | **Fixed** | rerun `S0/s4`; `p_public_tf6.out` | Buys at 6+ steps. |
| S0-K10 timeouts/prompts | **Partially fixed** | C | Each env attempt is capped at 20 s. Prompts grew 11–28%. |
| S1-K1 cart oscillation | **Fixed** | rerun `S1/exp1b`, `exp9b`; `p_public_tf6_old.out` | v12 never bought the plain recorded-shape order; v13 does. |
| S1-K2 objective/fallback/decline | **Intended policy** (§2.3) | rerun `S1/exp1`, `exp2`, `exp13` | |
| S1-K3 declined node stops | **Fixed, generalizes** | rerun `S1/exp15`; `p_optional.out` | See §1. |
| S1-K4 tool wordings | **Partially fixed** | rerun `S1/exp11`, `exp11b`; `p_wording.out` | Add wordings are fixed. These still stop: "Check out the basket and place the order", "Checkout the cart.", "Place order.", "Finalize checkout", "Insert a SKU…" and "Add to cart.". |
| S1-K5 null conversions | **Partially fixed** | rerun `S1/exp6` | Relation debts are scoped (agent_v1.py:3484). The observe-null case is unchanged. |
| S1-K6 transients / 429 | **Partially fixed** | rerun `S1/exp3`, `exp4` | Two env transients now recover. Four 429s still give 0 steps. |
| S1-K7 path exceptions | **Fixed**, with S1-N4 | rerun `S1/exp5` | Now a clean compile-time stop rather than a mid-episode exception. |
| S1-K8 compile gates | **Partially fixed** | rerun `S1/exp12`, `exp8`; `p_money.out` | "?" and kind case are fixed. Courtesy and clausal restatements are still rejected. |
| S1-K9 `reply_text` envelopes | **Unchanged for public tools** | `p_envelope2.out` | §2.4. |
| S1-K10 | **Partially fixed** | C | Same as S0-K10. |

### 3.2 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| S1-N1 | P1 | agent_v1.py:3634, 3761 | **S1 reads product details in lexicographic product-id order, ignoring search rank.** On the recorded TF6 search, the red BL22B ranked 1st is read 8th. The plain purchase takes 14 steps and 22 inference calls, against S0's 9 and 12. It fails at every `max_steps` from 6 to 13, because `remaining:` reads have no finishing reserve. The team's "S1 normal 7–30" result comes from a 3-product fixture where `h1` happens to sort first. | P `p_public_tf6.out` (reproduced from the repo copy), `p_s1_read_order.out` |
| S-N2 | P1, pre-existing | agent.py:1746; agent_v1.py:1137, 1294 | **A TF6-style price rise of red to 499 PHP never finishes in either file, even with a declared-complete catalog.** Budget is not part of `check()`/`eligibility()`, so the over-budget red still counts as a feasible tier-0 rival and blocks the fallback. No wrong order. | P + C `p_txn.out` |
| S0-N3 | P1, pre-existing | agent.py:4556 | Six of eight fresh checkout wordings stop at 8 steps with the right item already in the cart: "Checkout the cart", "Complete the purchase of the cart contents", "Submit the order for everything in the basket", "Place order.", "Finalize checkout", "Purchase the cart". S1 fails 3 of the 8. | P `p_wording.out` |
| S-N4 | P2, regression | agent.py:604–607; agent_v1.py:483–487 | `paths: []` or `null` on the no-argument `inspect_cart` tool now fails compilation, giving 0 steps if the model repeats it on the one repair. v14/v12 bought. S0's repair message says only `invalid_tool_paths`. | P `p_paths.out` |
| S-N5 | P2 | agent.py:4419; agent_v1.py:3060 | **One-unit clause scoping.** Parenthesised text is dropped and the first matching clause wins. "Add a variant to the cart; quantity is not fixed." is newly accepted as one-unit. "Each call adds 2 units" was already accepted. This is a wrong-quantity risk from code reading only. | C, `p_wording.out` |
| S-N6 | P2 | prompts | Prompts grew 12–58%. On the recorded shape, S1 makes about 1.8× S0's inference calls. | P `p_public_tf6.out` |

## 4. Status

| ID | S0 | S1 |
|---|---|---|
| Plain recorded-shape TF6 | buys, ≥ 6 steps | buys, **fails ≤ 13 steps** |
| Recorded TF6 stockout | no finish (§2.3) | no finish (§2.3) |
| Cart oscillation / optional-node stop | — | fixed |
| Variant facts in request conditions | partially fixed | not observed |
| Natural money restatements | partial | partial |
| Price rise above budget on the preferred item | no finish | no finish |
| Crashes / wrong purchases | none | none |

## 5. Recommendation

1. **Both, and the project rules:** allow a lower fallback tier once the higher tier's own trigger is directly observed (§2.3). Then make TF6-style colour choices ask about colour preference rather than take any other colour.
2. **S1:** order reads by search rank or relevance, and reserve finishing steps for `remaining:` reads.
3. **Both:**
   - put budget into tier feasibility (S-N2);
   - generalize the money restatement, checkout-wording, empty-cart and envelope repairs beyond the published sentences;
   - accept `paths: []` on argument-free tools.
4. **S0:** expose `@product.FIELD` to the request prompt as well as the observe prompt.

**Keep S0.** It is the more economical and step-robust controller: it finishes from 6 steps with 12 inference calls on the recorded TF6 shape.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r12-4ff492d/`](../../notes/review-evidence/kevin-probes/r12-4ff492d/). Single probes are under `review-single/` (scripts in `probes/`). The round-11 reruns are under `rerun/S0`, `rerun/S1`. How to run them, including `restore_old_agents.sh`, is in the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copy:** `review-single/probes/p_public_tf6.py`.
- **Concurrent review:** [REVIEW_Wesley_six_candidates_r12.md](REVIEW_Wesley_six_candidates_r12.md) reviewed the same delivery independently and was committed while this file was being written.
  - Where we agree: the money repair covers the published phrases but not fresh ones (his round-18 0/3; my S0-K2/S1-K8 variants); no purchases under dishonest labels; keep S0.
  - What it adds: S0 and S1 now share an identical 166-word instruction passage.
  - What it does not examine: the TF6 tier trigger (§2.3), S1's id-order reads (S1-N1) or the budget-blind tier feasibility (S-N2).
