# Review of the R11-remediated six candidates, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Kevin, round 12)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v15`, 330,048 bytes, `3b9a9b6fd945…` | `multi_optimizer.basket_frontier.v13`, 244,797 bytes, `6f366fc8835d…` |
| Delivery | [six-candidate-r11-remediation.md](../../notes/six-candidate-r11-remediation.md); sources `03a58df` + `492f637`, primary build `78db435`, delivery `4ff492d` | |
| Previous reviews | [REVIEW_Kevin_six_candidates_r11.md](REVIEW_Kevin_six_candidates_r11.md), [REVIEW_Wesley_six_candidates_r11.md](REVIEW_Wesley_six_candidates_r11.md) | |
| Date | 2026-12-05 | |

**Method.**

1. Every round-11 Kevin probe was rerun unchanged on `4ff492d`.
2. Each output was read against its actual dialogue.
3. The `7a65782..4ff492d` diff was read, and each repair was tried on fresh variants not in `tests/test_multi_r11_remediation*.py`.
4. Public-shape TF6 runs use the recorded tool schemas and search shape.

- P = run, C = code reading.
- No network, paid inference or practice run.

---

## 1. Summary

- **Fixed: M0-K1, nominal selection under false labels.**
  - Both files now replace the meaning-only question with an exact withdrawal question.
  - 0 of 144 fresh false-label runs buy without an exact withdrawal "Yes".
  - The 48 purchases in my rerun of `p05` all follow that withdrawal "Yes" from the probe's always-"Yes." shopper.
  - **The team was right** that my round-11 "M1 is safer" came from unmatched corpora: on these wordings, both files now behave the same.
  - **Qualification:** Wesley's concurrent r12 (§2.3) finds two preposed forms in both files that still get the meaning-only question and buy after a bare "Yes": "Teal — that one, please." and "Glass, go ahead with that one.". So "fixed" holds for the forms tested here, not universally.
- **Also fixed:**
  - M1's finishing reserve (M1-K7);
  - contracted negations "can't", "won't", "shouldn't" and "nothing over" (M1-K3);
  - `$50`, `₱1299` and `PHP 1299` (M0-K8).
- **New P1 regression in M0:** message tools described as "Sends a message to the shopper.", "Use this tool to send a message to the shopper." or "Lets you ask the shopper a question." are now classed as reads. Every approval task then fails compile with 0 environment calls; v14 and M1 buy.
- **Wrong purchase, both files, pre-existing:** lower-bound negations ("Nothing under 500 PHP", "no cheaper than 500 PHP") are certified as upper caps, so the 300 PHP item is bought instead of the 600 PHP one.
- **The new withdrawal question** dumps internal JSON to the shopper (476–1,091 characters). It breaks harmless approvals under a 300-character `maxLength`, and treats "No, I need it in green." as a dead end.
- **Recommendation:** M1, marginally. Neither file finishes the recorded TF6 stockout (§2.3).

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` passes:

  | | Primary | SHA-256 | Bytes (Δ v14) | Alternative | SHA-256 | Bytes (Δ v12) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v15` | `8e612a51408a…` | 349,256 (+19,490) | `obligation_graph.v13` | `b478e004f85a…` | 281,098 (+21,757) |
  | Multi | `constraint_table.v15` | `3b9a9b6fd945…` | 330,048 (+18,830) | `basket_frontier.v13` | `6f366fc8835d…` | 244,797 (+17,736) |
  | Mixed | `orchestrator.v15` | `b511c873d51d…` | 508,077 (+7,148) | `transaction_workflow.v13` | `8d3327e83a11…` | 249,599 (+21,249) |

- The frozen matrix again shows zero gained or lost completions. All evidence remains offline with scripted decoders.

### 2.2 The round-11 rerun

- **The rerun.** All 96 Kevin r11 scripts ran on `4ff492d`.
- **Reading it.** Several round-11 shoppers answer "Yes." to everything, so a changed or unchanged output proves nothing on its own. Each ruling below comes from the dialogue.
- **Probe-shape artifacts:**
  - M0 `p14` is unchanged only because its stub never answers the new `record_binding` request.
  - M1 `exp12`'s apparent regression comes from the probe giving replies by position.

### 2.3 Public search shape: the team's decision, and the TF6 case it doesn't cover

**The team's decision.** The team rejected "finish with the best observed candidate under top-k" as a general rule, and `tests/test_r11_incomplete_inventory_contract.py` now requires no order for an unprovable global optimum. I accept that for global optimum and global no-fit; it is now intended behaviour.

**The TF6 stockout is a different case, and it still fails in all six files:**

| Slot | (a) Plain red purchase, recorded shape | (b) Recorded stockout, recorded shape |
|---|---|---|
| S0 | buys in 9 steps | stops at step 19 |
| S1 | buys in 14 steps; fails at every limit ≤ 13 | stops at step 16 |
| M0 | buys (14 steps on the recorded catalogue) | "higher fallback branches lack complete relevant coverage" (agent.py:2363), after swapping beige into the cart; 9 steps unused. The same happens when red is sold out from the start. |
| M1 | buys (15 steps) | "preferred tiers lack complete coverage" (agent_v1.py:1588); same when red is sold out from the start |
| X0 | buys in 9 steps after 3 membership questions | adds beige, stops at 12/30 |
| X1 | buys in 7 steps | stops at 9/30 |

**Why coverage isn't needed here.**

- The request's trigger is "If that exact color/model disappears". The recorded `market_event` (`kind: stockout`, target the red SKU) proves it directly.
- "Try another color of the same model before changing models" is an ordering instruction.
- None of the team's tests runs a stockout on the incomplete shape.
- **Suggestion.** Allow a lower tier once the higher tier's own trigger is directly observed, without changing the global-optimum policy.

**A caveat.**

- The recorded verdict's gold keys are two of the five remaining in-stock BL22B SKUs (`-6`, `-1`).
- The recorded same-model pick `-3` was graded not in gold.
- So the choice among colours matters to the scorer, plausibly through a preference the shopper would disclose if asked.
- The team's TF6 fixture accepts any other colour.

### 2.4 Shared patterns from round 11, now

| Pattern | Status |
|---|---|
| JSON fences | Fixed in all of S0/S1/M0/M1. M0's fence handling runs before `validate` (M0-N8). |
| Environment retry | M0: a 50 ms backoff, but two lost replies still stop the run. M1: unchanged. |
| Message envelopes | Partially fixed. Kevin's shapes now buy. Any other key (`timestamp`, `status`, `ok`, `from:"user"`, a string count) still blocks M0, which echoes the raw JSON back to the shopper. M1 accepts `{"sent":true,"reply"}`, but the recorded `{"sent":true}` alone and any extra key still block. |
| Failed side reads | M1 still excludes an offer permanently after a failed relate. |
| Finishing reserve | **M1 fixed.** M0 partial: `reserve()` gates only optional work, and the back-to-back duplicate view remains (agent.py:4206–4216). |
| Purchase-tool error, served-model echo | Team policy; unchanged. The guide guarantees that invalid-argument and over-budget errors "don't run", yet they are still treated as effect unknown. |
| All-or-nothing compile | Unchanged. |

### 2.5 Wrong purchases found this round

- **M0 and M1:** lower-bound negations; see MULTI-N2.
- **X1:** a stock or price change reported only in `added` still orders stale. It is a residual from v12, with an unrecorded shape (mixed review).
- **S0, S1, X0:** none found.

### 2.6 New cross-family cost: questions written for the runtime, not the shopper

- **M0/M1's withdrawal question** is 476 characters for 1 item with no predicates. For 2 items with 4 predicates it is 1,091 (M0) and 1,077 (M1), embedding raw JSON such as `"generic":false,"key":"1","op":"eq","hard":true`.
- **Under `maxLength` 300**, a harmless "Awesome, place the order." buys in v14/v12 but stops in v15/v13. Both agents enforce `maxLength` (agent.py:878, agent_v1.py:740).
- **The public schema** has no `maxLength`, but describes the tool as "Send a short message".
- **X0 and X1** have their own versions (mixed review).
- **Not run:** an LLM shopper that misreads the question and answers a bare "Yes" authorises the purchase the ledger protects.

### 2.7 Fitting

M0-K4 and M1-K2 now accept exactly the probed envelope shapes. M1-K3's money repair still rejects:

- "Max 459 PHP";
- "a 459 PHP budget";
- "couldn't" and "mustn't";
- "Don't let it exceed";
- "can’t" with a curly apostrophe.

Published Kevin r11 texts are now development regressions, so fresh variants are the only meaningful check.

---

## 3. Multi findings

### 3.1 Round-11 findings, now

| ID | Ruling | Evidence | Reason |
|---|---|---|---|
| M0-K1 nominal under false label | **Fixed for the tested forms** (both files) | rerun `M0/p05` with trace `p05b`; `review-multi/fork_a/a_nominal.out` | §1. Wesley r12 §2.3 shows two preposed forms still open. |
| M0-K2 blind record paths | **Partially fixed** | `own/p14b_cooperative_rebind.out`; rerun `M0/p04` | Missing paths are repaired if the model answers the new `record_binding` request. Wrong-but-present paths, `complete:false` and quote case drift still give 0 calls. |
| M0-K3 objective on top-k | **Intended policy** (§2.3) | `fork_b/tf6_public.out` | |
| M0-K4 multi-key message | **Partially fixed** | rerun `M0/p01`; `fork_a/d_envelopes.out` | §2.4. |
| M0-K5 finishing reserve | **Partially fixed** | rerun `M0/p07`; `fork_b/p02c_trace.out`, `p07b_sweep.out` | The TF6 normal minimum drops from 9 to 7 steps. The duplicate view remains: minimum 6 vs 5 needed; two items, 10 vs 8. |
| M0-K6 purchase error | **Team policy** | rerun `M0/p10`; `consume_result` 2912–2918 unchanged | No code change; tests only. |
| M0-K7 effect regex | Kevin's cases fixed; **regressed elsewhere** | rerun `M0/p09`, `p09b`; `own/e1_effect_paraphrase.out`, `e2_message_desc_e2e.out` | See M0-N1. |
| M0-K8 money operand forms | **Partially fixed** | rerun `M0/p06`; `fork_a/c_money_funcs.out` | `$50`, `₱1299` and `PHP 1299` buy. Grouped numbers ask a question and accept a natural answer. "under $50" with unit USD stays 0 calls by policy. |
| M0-K9 model echo | **Team policy** | rerun `M0/p04` | A dashed-date echo still gives 0 steps. |
| M0-K10 env transport | **Cosmetic** | rerun `M0/p13` | 50 ms backoff. |
| M0-K11 justification, relate guards | **Unchanged** | C; rerun `M0/p11` | No `justification` builder exists. |
| M1-K1 objective on top-k | **Intended policy** (§2.3) | `fork_b/tf6_public.out` | |
| M1-K2 multi-key message | **Partially fixed** | rerun `M1/exp3`; `fork_a/d_envelopes.out` | §2.4. |
| M1-K3 money negation and repair | **Partially fixed** | rerun `M1/exp9`, `exp10`; `fork_a/c3_money_e2e.out` | §2.7. |
| M1-K4 compile single point | **Partially fixed** | `own/exp8b_cooperative.out`, `exp8c_trace.out` | The compile prompt now lists clause kinds, and path repair works if the model cooperates. Otherwise a wrong variant price path still burns 28 steps (21 repeated `inspect_cart`). |
| M1-K5 transients | **Unchanged** | rerun `M1/exp6` | |
| M1-K6 purchase error | **Team policy** | rerun `M1/exp6` | |
| M1-K7 optional probes spend reserve | **Fixed** | `fork_b/exp12b_steps.out` | The minimum is 11 steps, exactly the required flow. |
| M1-K8, K9 | **Unchanged** | rerun `M1/exp5b`; C | `market_event` and `user_message` are unused; no justification. |
| M1-K10 | **Partially fixed** | C | Fences accepted; proxy timeout restored. |

### 3.2 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| M0-N1 | **P1, regression** | agent.py:1432, 1445; compile 1210–1211 | **The message-effect pattern is now anchored to the start of the description's first clause.** These are classed as reads: "Sends a message to the shopper.", "Use this tool to send a message to the shopper.", "Lets you ask the shopper a question." and "Post a message to the user…". Every approval task then fails compile validation with **0 environment calls**, while v14 and M1 buy. It also drops the old "end the episode" terminal fallback. The public "Send a short message…" still works. | P `own/e2_message_desc_e2e.out` (reproduced from the repo copy) |
| MULTI-N2 | **P0 class, wrong purchase, pre-existing** | agent.py:241–243; agent_v1.py:197–199 | **Lower-bound negations are certified as upper caps.** If the compiler labels the clause a budget, both files buy the 300 PHP item instead of the 600 PHP one on 6 of 8 forms: "Nothing under 500 PHP", "I won't buy anything under 500 PHP", "It must not be under 500 PHP", "no cheaper than 500 PHP", "Don't get me anything cheaper than 500 PHP", "Nothing below 500 PHP". The old files bought on 7 of 8. The new "nothing" rewrite only handles over/above. This is AGENTS.md's "negation in scope" duty. | P `fork_a/c4_lower_e2e.out` (reproduced), `c2_lower.out` |
| MULTI-N3 | P1 | M0 3622, 3635; M1 2123, 2133 | **"No…" to the withdrawal question ends the run.** The question invites the shopper to "state its exact property and value". "No, I need it in green." gives no finish, while "Colour must be green." buys the green item. After "Okay, the green model, buy it.", even a valid colour answer leaves the clause pending. | P `fork_a/a2_realistic.out` |
| MULTI-N4 | P1 | withdrawal question builder | The state leak and `maxLength` failure (§2.6). | P `own/w1_withdrawal_length.out` (reproduced), `w3_maxlength.out` |
| MULTI-N5 | P2 | — | Each withdrawal costs a message plus a re-search and re-view: 10 vs 8 steps for one item, about +6 for two. It can spend the last allowed message, leaving none for re-approval. | P `own/w2_two_item_after_withdrawal.out` |
| MULTI-N6 | P2 | agent.py:3130; agent_v1.py:2016 | When one search row lacks a mapped field, a path repair that cannot succeed costs 2 extra inferences. Under `ORO_MINER_MODEL_PIN` both files re-raise and the episode ends at step 1. | P `own/p14c_pinned.out` |
| M0-N7 | P2 | agent.py:3630 | The interpretation call inside the withdrawal path has no try/except. A malformed interpretation ends the episode as "unresolved"; no crash. | P `fork_a/a8_dbg.out` |
| M0-N8 | P2 | agent.py:98 | Fence handling runs before `validate`. List content raises `TypeError` and fenced bad JSON raises a decode error, both before the thinking check. M1 guards non-string content. | C |

## 4. Status

| ID | M0 | M1 |
|---|---|---|
| Nominal / preposed under false labels | fixed for the tested forms; 2 preposed forms open (Wesley r12) | same |
| Lower-bound negation read as cap | **wrong purchase** | **wrong purchase** |
| Common message-tool descriptions | **0 env calls (regression)** | buys |
| Withdrawal question usability | leaks JSON; "No, I need X" dead end | same |
| Finishing reserve | partial | fixed |
| Recorded TF6 stockout | no finish | no finish |

## 5. Recommendation

1. **Both:** fix MULTI-N2 first. Resolve the negation's scope before the comparison, as the R4 requirements already demand.
2. **M0:** restore general message-effect recognition (M0-N1) without reintroducing the round-11 misclassifications.
3. **Both:**
   - write the withdrawal question for the shopper: short, natural, no JSON;
   - treat "No, I need X" as an informative answer;
   - respect `maxLength`.
4. **Both, and the project rules:** the TF6 tier trigger (§2.3).

**M1, marginally.** M0 has a new interface regression and keeps its duplicate-view waste; M1 fixed its reserve. That is a liveness judgment, not the safety edge I claimed in round 11.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/`](../../notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/) (`own/`, `fork_a/`, `fork_b/`); round-11 reruns under `rerun/M0`, `rerun/M1`. Run `restore_old_agents.sh` first for the v14/v12 comparisons. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copies:** `own/e2_message_desc_e2e.py`, `own/w1_withdrawal_length.py`, `fork_a/c4_lower_e2e.py`.
- **Concurrent review:** [REVIEW_Wesley_six_candidates_r12.md](REVIEW_Wesley_six_candidates_r12.md) reviewed the same delivery independently and was committed while this file was being written.
  - Where we agree: the withdrawal question fixes most preposed values; the money repair accepts only the published shapes (`nominal_money_source`; fresh round-18 phrases 0/3); appraisal openers now need a withdrawal answer, which matches §2.6.
  - What it adds: two preposed forms still open.
  - What it does not examine: the TF6 tier trigger (§2.3), lower-bound negation (MULTI-N2), the message-description regression (M0-N1) and the "No, I need X" dead end (MULTI-N3).
  - Where we differ: Wesley keeps M0; this review leans M1 on liveness.
