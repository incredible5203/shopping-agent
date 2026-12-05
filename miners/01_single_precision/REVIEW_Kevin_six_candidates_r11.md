# Review of the R10-remediated six candidates, single precision: S0 `agent.py` and S1 `agent_v1.py` (Kevin)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v14`, 329,766 bytes, `deca9ab42e68…` | `single_precision.obligation_graph.v12`, 259,341 bytes, `d5ebb77cbe18…` |
| Delivery | [six-candidate-r10-remediation.md](../../notes/six-candidate-r10-remediation.md); sources `4ad7cb3`, primary build `04dc3f3`, seal `7a65782` | |
| Previous review | [REVIEW_Wesley_six_candidates_r10.md](REVIEW_Wesley_six_candidates_r10.md) | |
| Date | 2026-12-05 | |

**Method.**

- I read each file in full, independently of Wesley's corpus.
- Probes drive `agent_main` through a stubbed proxy and scripted honest model outputs. The worlds use the **public TF5/TF6 tool schemas and recorded observation shapes**. In particular, search returns only `{action, results, returned}`.
- Each claim below is either run (P) or read from code (C).
- No network, paid inference or practice run.
- **Scope.**
  - Wesley's reviews concentrate on reply-label semantics and money phrasing. This review concentrates on whether an episode **finishes** in a public-shaped world: protocol, tool-schema assumptions, terminal gates, budgets and failure handling.
  - Issues settled in the [R10 assessment](../../notes/wesley-six-candidate-r10-assessment.md) are not repeated unless the repair is incomplete.

---

## 1. Summary

- **Protocol core is sound in both files.** Step numbering, replay, `finished`, model IDs, thinking-off controls and the 270 s inference guard behave correctly. S0 buys the plain TF6 case in 9 steps.
- **Whole task families cannot finish in a public-shaped world** (§2.2). This applies to both files:
  - cheapest/best/not-dominated objectives;
  - the TF6 stockout fallback;
  - decline.
  - The cause is that coverage proof needs `complete`/`total` flags that the recorded search never returns. The team's TF6 regression world injects them.
- **S0, new P0s:**
  - product-level `facts` are never visible on variant listings;
  - "around 12599 PHP" (the verbatim TF5 query) and "between X and Y" end the episode.
- **S1, new P0s:**
  - cart lines are swapped back and forth until steps run out, even on the team's own declared-complete fixture;
  - any declined work node ends the episode.
- **No wrong purchases** found in either file. Every loss is a stop, which scores 0 like a wrong order.
- **Recommendation:** keep **S0**. Neither file is race-ready; see §5.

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

**The team's fixture.** [`tests/r3_tf6_world.py:75-76`](../../tests/r3_tf6_world.py) returns `returned`, `total` and `complete: True`, and its docstring calls itself a "declared-complete offline catalog". No regression world exercises the recorded shape on these paths, so the 13,502 artifact-suite passes say nothing about them.

| Slot | Real search shape | Same probe with `complete/total` added |
|---|---|---|
| S0 | "cheapest" (`global` true or omitted): no finish at 13/30 steps (`optimum_ready` 1952). TF6 stockout: no finish at 12/30 (`fallback_ready` 806–825) | buys |
| S1 | TF6 stockout and different-model: no finish. "cheapest": no finish. Decline with every item over budget: stops at step 4/30 (`optimum` 1305, `tiers_proved` 1225, `prove_no_fit` 3293) | buys |
| M0 | cheapest / TF5 not-dominated: "complete relevant inventory is not established" after 5 steps (`best_basket` 2295, `complete_scope` 1669) | — |
| M1 | cheapest and TF5 Pareto stop. TF6 stockout: "preferred tiers lack complete coverage". Decline: stops after 3 steps (`_expand` 1495–1514) | buys |
| X0 | TF6 stockout: no finish, 18 of 30 steps unused. TF5 with the money clause removed: no finish (coverage 2136–2154) | buys |
| X1 | TF6 stockout: stuck at 9/30. "cheapest": never buys (`inventory_complete` 2519–2526) | buys |

**This is the project's own policy, not a slip.** AGENTS.md:

- "A lower tier requires proven infeasibility and complete relevant coverage of every higher tier, never a deadline or BM25 absence";
- "Only hard failure supports decline".

Under 0/1 scoring, the rule guarantees a 0 on these families in any world shaped like the public recordings. TF5 is itself a not-dominated ranking task, and TF6's recorded scenario is exactly the stockout fallback.

**Suggestion.**

- **Decide the rule explicitly.**
  - If it stays, record that these families are knowingly forfeited in top-k worlds.
  - If it changes, one bounded form is: after the listed queries and pages are exhausted, or a step/time reserve is reached, finish with the best verified candidate among observed inventory. Decline only when every observed candidate hard-fails.
- **Either way, add the recorded search shape to the regression worlds.**

### 2.3 Other patterns shared across families

| Pattern | Slots (P = run, C = code) | Effect |
|---|---|---|
| Initial compile is all-or-nothing with one repair | all six (P) | One slip by the non-thinking model gives 0 environment calls. Examples: a quote in a different case, `complete:false`, a null optional list, an unlisted clause kind. |
| `json.loads(content)` with no fence tolerance | S0, S1, M0, M1 (P); X0 strips a fence only at position 0 | If Haiku fences, every call fails over and doubles cost. If all models fence, 0 steps. |
| Environment call: two immediate attempts, no backoff, then abandon | S0, S1, M0, M1 (P) | Two transient 5xx end the episode, although the server replays a repeated step safely. |
| Message observation with extra keys becomes a blocking "compound" reply | S1, M0, M1, X0 (P) | `{"reply":…, "questions_remaining":2}` or `{"sent":true,"reply":…}` can never approve. |
| A failed side extraction leaves a pending entry that is never cleared | S0, S1, X1 (P) | One irrelevant listing's failed interpretation blocks the purchase for the whole episode. |
| No finishing-step reserve; probes or refresh reads spend the last steps | S0, S1, M0, M1, X1 (P) | Fails at step limits that would suffice for the plain flow. |
| Inference sets the shared proxy timeout that environment calls inherit | S0, S1, M1 (C) | Late in an episode an env call can get ≤1 s, or 0.1 s in S0. |
| Served-model echo must equal the slug or slug-`YYYYMMDD` | M0, X1 (C) | A differently formatted echo disables models episode-wide. Never checked live. |

### 2.4 Wrong purchases found this round

- **M0:** the R10-01 repair is incomplete. 6 of 11 fresh nominal phrasings buy red under all four false labels plus a bare "Yes." (48 purchases). See the multi review.
- **X1:**
  - orders at 499 PHP against "at or below 459" after an `add_to_cart` price event;
  - orders an out-of-stock SKU when the stockout appears only in the cart rows.
  - See the mixed review.
- **S0, S1, M1, X0:** none found. The documented MIXED preposed-value residual was not retested. M1's R10-01 repair held on 20 fresh phrasings.

### 2.5 What current validation does and doesn't show

**Every result in the repository is offline with scripted decoders.**

- No practice-world or live run exists.
- The frozen 96-instance matrix has not moved since it was created: S0/S1/X0/X1 88, M0 86, M1 87, through the common checkpoint, specialization and R10.

**Size since the six-candidate delivery (`36a046b`, 12-04 08:19), about 29 hours:**

| | S0 | S1 | M0 | M1 | X0 | X1 |
|---|---:|---:|---:|---:|---:|---:|
| `36a046b` | 212,740 | 128,688 | 198,850 | 110,402 | 382,512 | 83,876 |
| `7a65782` | 329,766 | 259,341 | 311,218 | 227,061 | 500,929 | 228,350 |
| growth | 1.55× | 2.02× | 1.57× | 2.06× | 1.31× | 2.72× |

Most of the growth is reply-semantics handling for published probe sentences. Wesley's r10 called the money result "fitted to published text", and this review again finds fresh phrasings that fail (M0 nominal selection, M1 contracted negation).

I suggest moving the next round's effort to finish rate in public-shaped worlds. One practice-world run would also settle three open questions:

- the served-model echo format;
- whether Haiku fences its JSON;
- how often the compile protocol validates first time.

That run uses paid inference, so it needs an explicit decision.

---

## 3. S0 findings (`agent.py`)

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| S0-K1 | P0 | `record_product` 1181–1193, `field` 1576–1600 | **Product `facts` are never readable on variant listings.** In the recorded shape `view` returns `{facts, variants:[…]}`. Parent facts reach a variant only if the tool description declares them "shared/invariant", and TF5/TF6 never do. So a hard `model == BL22B` on `facts.model` ends unfinished at 4/30 steps, while the same condition on `@title` buys. A Pareto objective on refresh rate/size has no candidates. | P `s3_facts_objective` (F1/F2, E5) |
| S0-K2 | P0 | compile 568–578, 643–649; `clarify_initial_money` 2302, 2337; `run` 4505–4509 | **Approximate budgets and ranges end the episode.** The verbatim TF5 "around 12599 PHP" fails compile twice whether decoded as cap 12599 or honestly as no cap: 0 steps. With the partial-money protocol, the natural reply "Around 12599 PHP is my target; I can stretch a little" hits `break`. "between 10000 PHP and 12599 PHP" takes 0 steps on every path. No message tool, or `questions_limit` 0, also ends at `break`. | P `s2_tf5`, `s8_between` |
| S0-K3 | P0 | §2.2 | Objective, fallback and decline need a coverage proof the public search never gives. | P `s1_tf6` (B vs B′), `s3` (G1–G3) |
| S0-K4 | P1 | `extract` 508–512; `pending_blocks` 3263–3283 | A failed relation call on an irrelevant listing leaves `evidence:*` pending for good. The verified item is not bought: one wasted question, then a stop at 8/30. | P `s1_tf6` (D) |
| S0-K5 | P1 | `send` 1110–1142; proxy at 393 | Two back-to-back 502s, or one 409, on one step raise `ValueError`. It is swallowed, and the episode ends at step 1. | P `s6_env_transient` |
| S0-K6 | P1 | `sync_cart` 4149–4161, `observe_cost` 1514–1526 | An empty-cart read without a `cost` block is never understood, and the run gives up with `cart_identity_acquisition_exhausted` after 6 steps. | P `s1_tf6` (C) |
| S0-K7 | P1 | `quote` 4093, roles 550–553 | If the model labels TF6 `inspect_stock` as role `quote`, the run thrashes for 22 steps with no order. Roles are never checked against what the tool returns. | P `s7_stock_as_quote` |
| S0-K8 | P1 | `payable_total` 1750–1761, `convert` 1399 | `money_unit` "₱" against listings in "PHP" makes every payable total None, and the run stops at 4 steps. | P `s5_currency` |
| S0-K9 | P2 | `run` 4523, `reserve` 864–879 | At `max_steps=7` it views three products and cannot finish, though 6 steps would do. 8 or more works. | P `s4_small_steps` |
| S0-K10 | P2 | 240, 1110; prompts | Env calls inherit the last inference timeout (down to 0.1 s). An env call started near the deadline can take two 40 s attempts. `single.request`/`single.reply` are each a base plus 8 appended paragraphs with overlapping schemas. | C |

## 4. S1 findings (`agent_v1.py`)

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| S1-K1 | P0 | `plan`: `cart_work` 3478 before `optimum` 3485; `add_line` 2941 | **Cart oscillation.** With two or more options, each later option undoes the earlier cart line, and remove/add of h2-b repeats until step 30. On the team's own declared-complete TF6 fixture, normal buys at max_steps 8 and 14+ but **fails at 9–13**. Stockout fails for every max_steps ≤ 18. This also mutates the cart just to preview alternatives, which AGENTS.md forbids. | P `exp1b_oscillation_trace`, `exp9b` sweep |
| S1-K2 | P0 | §2.2 | TF6 stockout/different-model, "cheapest" and decline do not finish on the real search shape. | P `exp1`, `exp2`, `exp13` |
| S1-K3 | P0 | `execute` 3565; `can_probe`, `optional_question` | **Any declined work node ends the episode.** If there is no message tool, or the question exceeds the message schema's `maxLength`, an optional question is proposed, `ask()` returns False and the loop breaks. The run stops at step 4 with a buyable item. | P `exp15_no_message_tool` |
| S1-K4 | P1 | `one_unit` 2885–2889, 2925; `commit` 3270 | **Ordinary tool wordings block purchase.** These add-tool descriptions all stick after 5 steps: "Adds a variant…", "Add an item…", "Put a variant into…", "…multiple calls add more units". "Basket" wording, or a direct-buy tool without "one/single", never purchases. | P `exp11`, `exp11b` |
| S1-K5 | P1 | `extract` 384; `commit` 3249, `prove_no_fit` 3290 | `"conversions": null` for an unrelated product, on both the first answer and the repair, leaves `evidence:*` pending for good. The run reaches its goal, commit is refused, and 20 steps go unused. | P `exp6` |
| S1-K6 | P1 | L605–626; inference | Two transient env failures set `delivery_unknown` permanently. Four 429s within about 0 s abandon the episode before any env call. The first 429 also disables Sonnet for the episode. | P `exp3`, `exp4` |
| S1-K7 | P1 | `configure`; `arguments()`, `omitted_conditions` | Tool paths are not checked against the schema. A missing `sku` path raises `ValueError` at step 5. `criteria:["price"]` raises `AttributeError` at step 4. A list `changes[].target` raises `TypeError`. | P `exp5`, `exp14` |
| S1-K8 | P1 | compile gates | Distinct from R10-03. Compile rejects: a kind that differs only in case, `generic:true`, `complete:false` (which the prompt invites), null optional lists, a trailing "?", an objective without a quote. The repair message is often just the exception name. The TF5 restatement question accepts a narrow grammar ("No more than 12599 PHP, thanks!" is rejected). | P `exp7`, `exp8`, `exp12` |
| S1-K9 | P2 | `reply_text` 1342–1346 | A message dict containing `status` or `metadata` returns None, so `{"status":"ok","reply":"Yes"}` blocks commit. | C |
| S1-K10 | P2 | L163, L251–273 | `obtain` overwrites the shared client timeout. Seven prompt appendices; the reply prompt defines three role vocabularies but validates only `kind` (feeds S1-K5). | C |

## 5. Status

| ID | S0 | S1 | Evidence |
|---|---|---|---|
| Plain TF6 purchase, real shape | buys (9 steps) | buys at 8 and 14+ steps, **fails 9–13** | P `s1_tf6`, `exp9b` |
| Objective / fallback / decline, real shape | no finish | no finish | §2.2 |
| Product facts on variants | **never visible** | not observed | P `s3` |
| "around N" / "between X and Y" | 0 steps or `break` | rejected at compile; narrow restatement | P `s2`, `s8`, `exp7`, `exp8` |
| One failed side extraction | blocks finish | blocks finish | P `s1_tf6` D, `exp6` |
| Two transient env failures | episode ends | episode ends | P `s6`, `exp4` |
| Fenced JSON | doubles calls / 0 steps | same | C S0, P `exp10` |
| Wrong purchases found | none | none | — |

## 6. Recommendation

1. **Both, and the project rules:** decide §2.2, then add the recorded search shape to the regression worlds whatever the decision.
2. **S0:**
   - expose product-level `facts` to variants when `view` returns them alongside the variant list;
   - make a failed money clarification non-terminal;
   - scope `evidence:*` blocks to the listing they concern.
3. **S1:**
   - certify before mutating the cart;
   - when a work node declines, fall through to the next action instead of breaking.
4. **Both:**
   - retry environment calls with backoff on the same step;
   - parse fenced JSON;
   - normalise nulls in model output;
   - reserve the finishing steps.

**Keep S0 as the family's candidate.** S1-K1 fails even on the favourable fixture.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r11-7a65782/S0/`](../../notes/review-evidence/kevin-probes/r11-7a65782/S0/) and [`…/S1/`](../../notes/review-evidence/kevin-probes/r11-7a65782/S1/). How to run them is in the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copies:** S0 `s3_facts_objective`, S1 `exp1_tf6_real_search_shape`.
- **Concurrent review:** [REVIEW_Wesley_six_candidates_r11.md](REVIEW_Wesley_six_candidates_r11.md) reviewed the same delivery independently and arrived while this file was being written. It agrees that money recovery completes only on the literal `Replace` answer, which matches S0-K2's natural-reply `break`. It does not examine the public search shape (§2.2) or variant facts (S0-K1).
