# Review of the R12-remediated six candidates, single precision: S0 `agent.py` and S1 `agent_v1.py` (Kevin, round 13)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v16`, 365,728 bytes, `ea53280f127b…` | `single_precision.obligation_graph.v14`, 295,956 bytes, `6557737b531c…` |
| Delivery | [six-candidate-r12-remediation.md](../../notes/six-candidate-r12-remediation.md); sources `0d380e1` + `4ce084f`, final build `11fa34d` | |
| Previous review | [REVIEW_Kevin_six_candidates_r12.md](REVIEW_Kevin_six_candidates_r12.md) | |
| Date | 2026-12-06 | |

**Method.**

1. Every round-11 and round-12 Kevin probe (199 scripts, all six slots) was rerun unchanged on `11fa34d`; all exited 0.
2. Changed outputs were ruled on their actual dialogues.
3. The `4ff492d..11fa34d` diff was read, and each repair was tried on fresh variants not in `tests/test_single_r12_remediation.py`.
4. The recorded TF6 stockout was rerun **with** the new optional compile field `fallbacks[].trigger = {kind: selected_offer_loss, …}`, encoded honestly from the real request text.

- P = run, C = code reading.
- No network, paid inference or practice run.

---

## 1. Summary

- **Fixed:**
  - S1 reading in product-id order (S1-N1): recorded TF6 now takes 9 steps and 12 inference calls (was 14 and 22);
  - budget-blind tier feasibility on a declared-complete catalog (S-N2);
  - `paths: []` (S-N4);
  - prompt cost (S-N6);
  - the quote-role thrash on its published and three fresh descriptions (S0-K7).
- **TF6 with the honest trigger finishes in both files:** S0 in 20 steps, S1 in 21. Every negative twin stays safe. Both buy beige `-3`, which the recorded verdict graded not in gold (§2.3).
- **New regression, both files:** five approximate money phrasings that took 8 of 13 natural answers in round 12 now take **0 of 13**: "I can spend about…", "Roughly…", "Keep it near…", "Approximately… total" and "Around… would be ideal". The TF5 source ("Want a gaming monitor around … PHP") now stops S0 at step 1. Two other sources improved to 12 of 13.
- **Still fitted:** checkout wordings pass 2 of 10 fresh forms; the trigger gate accepts 2 of 9 honest paraphrases.
- **No crashes, and no wrong purchase** on any recorded-shape probe.
- **Recommendation:** keep **S0**, narrowly. S1 is now a credible alternate.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` passes:

  | | Primary | SHA-256 | Bytes (Δ round 12) | Alternative | SHA-256 | Bytes (Δ round 12) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v16` | `ea53280f127b…` | 365,728 (+16,472) | `obligation_graph.v14` | `6557737b531c…` | 295,956 (+14,858) |
  | Multi | `constraint_table.v16` | `60e484931dc7…` | 358,657 (+28,609) | `basket_frontier.v14` | `32bfd4687b6d…` | 274,181 (+29,384) |
  | Mixed | `orchestrator.v16` | `711fca10c26c…` | 521,132 (+13,055) | `transaction_workflow.v14` | `a63e63151f77…` | 270,548 (+20,949) |

- **Frozen matrix:** unchanged again, at S0 88, S1 88, M0 86, M1 87, X0 88, X1 88 out of 96, with zero gained or lost completions.
- **Size since the six-candidate delivery (`36a046b`, 12-04):** the files are now 1.36× (X0) to 3.23× (X1) their size then.
- **Shared helpers:** the team discloses that new mandatory helpers were added in parallel to each family (money slots, interval evaluation, selected-loss declarations). It notes these raise structural overlap and correlated-parser risk.

### 2.2 The rerun

- **The rerun.** All 199 earlier scripts ran on `11fa34d`.
- **How outputs were compared.**
  - Round-12 probes were compared with their saved outputs.
  - Round-11 probes were compared with the round-12 rerun outputs.
- **Ruling.** Several round-11 shoppers still answer "Yes." to everything, so each ruling below comes from the dialogue.

### 2.3 TF6 stockout with the selected-offer trigger

The team accepted the narrow case from round 12: a lower tier is allowed when the loss of the actual selected offer is directly observed. It is now an optional compile field, and the global-optimum policy is unchanged. Results on the recorded shape, with the trigger encoded honestly from the real request ("If that exact color/model disappears, … try another color of the same model before changing models"):

| Slot | With the honest trigger | Without it | Notes |
|---|---|---|---|
| S0 | **buys beige `-3`** in 20 steps / 30 calls (needs a step limit ≥ 20) | stops at step 19 | Negative twins all safe (below). Only 2 of 9 honest paraphrases are accepted. |
| S1 | **buys beige `-3`** in 21 steps / 32 calls (needs ≥ 22) | stops at step 16 | Same twins safe. |
| M0, M1 | **rejected at compile: 0 steps in 12/12 runs, including the normal case where red is available** | stockout unfinished | Only the synthetic "If the selected offer becomes unavailable, use the next tier instead." is accepted. With it, every twin is correct. |
| X0 | **buys beige** in 11 steps (13 on the 10-row catalogue) | unfinished | **Two wrong-order twins** (mixed review): an unrelated event pinned on red, and an unopened second red visible in search. |
| X1 | **buys beige** in 10 steps (17 on the 10-row catalogue, only if every row is opened) | unfinished | All twins safe. |

**S0/S1 negative twins, all safe:**

- `next_tier` 2, 0 or `"1"`, or a wrong trigger `kind` → no order.
- Trigger but red not actually lost → buys red.
- Event naming a different SKU → buys red.
- Other BL22B colours out of stock or at 499 → no order; no jump to a different model.
- A second red BL22B visible → buys that red.
- Red, then beige, stock out in turn → buys pink.

If red is already out of stock at the first look, nothing finishes.

**Three caveats:**

1. **The trigger grammar is fitted to the practice wording.** In M0/M1/X0/X1, an honest trigger in other wording rejects the whole plan, even in an episode that buys red without it. A model that follows the prompt and emits the trigger is therefore worse off than one that omits it.
2. **Beige `-3` is what the recorded run ordered, and it was graded `final_in_gold: false`.** The gold keys are `-6` and `-1`. The team is right that the visible record does not establish a disclosable colour preference, and I withdraw that suggestion. Finishing this episode by picking beige would still probably score 0; what separates gold from beige is unknown.
3. **Whether a real model emits the trigger** cannot be checked offline.

### 2.4 Wrong purchases found this round

- **M0 and M1:**
  - The 8 published lower-bound forms are fixed, but **10 of 19 fresh forms still buy the 300 PHP item** under a budget label. Examples: "Not a peso under 500 PHP", "I won't accept anything below…", "Nothing priced under…", "Never anything under…".
  - The repair is a phrase list.
  - An honest `money_bounds` compile is rejected on 15 of 19 forms (0 calls).
  - See the multi review.
- **X0:** two conditional wrong orders introduced through the new trigger (mixed review).
- **S0, S1, X1:** none found on recorded shapes.
  - Synthetic multi-unit add descriptions ("Units added: 2.") pass the single-unit guard, and the order then carries 2–3 units (S-N4 below).
  - X1's freshness and trigger twins are all safe.

### 2.5 Regressions this round, all families

| Slot | Regression | Effect |
|---|---|---|
| S0, S1 | Approximate money sources (S-N1) | 5 sources went from 8/13 to 0/13 natural answers; the TF5 source stops S0 at step 1. |
| M0, M1 | New comparison-coverage gate | 7 of 10 ordinary dimension comparisons give 0 env calls, e.g. "with at least 10000 mAh capacity", "weighs under 2 kg", "at least 16GB of RAM". The bare form needs a 233–264-character "source ownership" question, so there is no purchase without a free question. |
| M0, M1 | Justification builder | When the optional `justification` isn't the native claims shape, and "reason/explain" appears anywhere in the request, there is no purchase (12/12); v15/v13 bought. |
| M0, M1 | Honest TF6 trigger | 0 steps even in the normal case (§2.3). |
| X0, X1 | Duplicate money question | For "around N" with a budget label, two money questions are asked before search, and "At most 459 PHP." then doesn't buy; the old files bought. |
| X0 | Add-tool description | Four descriptions v15 accepted now block every add. |

### 2.6 Fitting

The repairs still enumerate tested phrasings:

- checkout wordings: 2 of 10 fresh pass;
- M0's message descriptions: 5 of 16 fresh, below its own v14 at 8 of 16;
- envelope metadata keys: 4–7 fresh harmless keys still block;
- lower-bound negations: 10 of 19 fresh still buy wrong;
- the trigger grammar;
- X0's null-tolerant keys: 14 optional collections still reject.

Each round's repairs pass that round's published probes and fail the next round's fresh ones. This pattern now accounts for most remaining findings, and the files keep growing. I suggest the next round prefer structural repairs over adding phrases:

- locate the shopper text in any envelope;
- resolve a negation's scope before the comparison;
- validate a tool's effect from the schema and the first observation;
- treat an unknown trigger wording as "no trigger" rather than as a plan error.

---

## 3. Single findings

### 3.1 Round-12 findings, now

| ID | Ruling | Evidence | Reason |
|---|---|---|---|
| S1-N1 id-order reads | **Fixed** | rerun `p_public_tf6`, `p_s1_read_order`; `t_rank.out` | Reads follow search rank. Recorded TF6 takes 9 steps / 12 calls. Disclosed residual: S1 fails at 6 steps and buys from 7, because of a redundant `inspect_cart` after the add (agent_v1.py:3761). |
| S-N2 budget-blind tiers | **Fixed** for a declared-complete catalog | rerun `p_txn` | agent.py:947, agent_v1.py:1358. A top-k price rise still doesn't finish, by policy. |
| S0-N3 checkout wordings | **Partially fixed, fitted** | `t_wording_fresh.out` | Published: S0 5/6, S1 7/8 ("Place order." still fails). Fresh: 2/10 in both, failing on "Check out.", "Pay for everything in the cart." and "Submit the cart as an order.". A blacklist (`not\|never\|unless`) rejects harmless text such as "You will not be able to change the order afterwards" (agent.py:4745, agent_v1.py:3614). |
| S-N4 `paths: []` | **Fixed** | rerun `p_paths` | `args: null` and `paths: [[]]` still fail, as before. |
| S-N5 one-unit scoping | **Partially fixed** | `t_multiunit.out` | S-N4 below. |
| S-N6 cost | **Fixed** | `t_prompts.out` | Prompts shrank 1–10%. S1 now matches S0's 12 calls on recorded TF6. |
| S0-K1 variant facts | **Partially fixed, prompt only** (agent.py:430) | reruns `p_facts`, `p_facts2` | The recorded lowercase `bl22b` with `exact: true` still stops. |
| S0-K2 / S1-K8 money and ranges | **Partially fixed, plus S-N1** | `t_money_fresh.out`, `t_range_bounds.out` | Inside the accepted grammar, 7 of 10 fresh answers now pass (was 3/10). Ranges accept 6 answer forms with correct endpoints. |
| S0-K4 failed observation | **Partially fixed** | rerun `p_failed_observe`; `t_failed_observe_trace.out` | Only the bounded-record shape is repaired. S0-N2. |
| S0-K6 empty cart | **Partially fixed** | `t_wording_fresh.out` | "Show", "Return" and "Inspect" pass. "List", "Get", "Retrieve", "Fetch", "Look at" and "(may be empty)" fail (6 of 8 fresh). It still needs the model to emit `cart_identity`. |
| S0-K7 quote role | **Fixed** for 4 published and 3 fresh descriptions | rerun `p_quote_role` | A "cart total" description still thrashes for 19 steps in S0. |
| S1-K4 add wordings | **Unchanged** for the five failing forms | `t_wording_fresh.out` | "Insert a SKU…" and "Add item to bag." still fail; 6 fresh common forms pass. |
| S1-K9 envelopes | **Unchanged**, apart from `error:null` | rerun `p_envelope2` | TF6's `{sent:true}` still never orders. |
| S0-K3/K5/K8, S1-K2/K5/K6 | **Unchanged or intended** | round-11 reruns | TF6: §2.3. |

### 3.2 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| S-N1 | **P1, regression** | agent.py:2479–2481; agent_v1.py:1849–1851 | **Approximate money sources now accept only a literal `Replace "<sentence>" with …`.** "Approximate" is recognised only in the shape "my budget is around X". For every other approximate wording, every natural same-amount answer is now rejected, including the published "At most 100 credits.". Five sources went from 8/13 to 0/13; fresh sources from 3/10 to 0/10. The TF5 request stops S0 at step 1, and S1's TF5 restatement probe went from 3/8 to 0/8. "100 credits is my limit" and "My budget is around 100 credits" improved to 12/13. No wrong order; TF5 is in any case forfeited to its global objective. The team's disclosed limits do not include this. | P `t_money_cause.out` (reproduced from the repo copy), `t_money_fresh.out`; rerun `p_money`, round-11 `s2_tf5`, `exp8` |
| S0-N2 | P2, new | agent.py:4703–4710 | **Unbounded refresh loop.** When the failed observation of an unrelated product can't be cleared, S0 re-reads the selected product on every approve pass: 22 consecutive `view h1` calls, 29 steps and 37 inference calls, against 7 steps before, with the same no-order outcome. Paid cost roughly triples; S1 buys in 10 steps. | P `t_failed_observe_trace.out` |
| S-N3 | P2 | agent.py:3567; agent_v1.py:3069 | **The approval guard over-rejects.** "Yes please, at most 100 credits.", "Yep, …" and "Absolutely, …" bought in v15/v13 but are now asked again. A bare "At most 100 credits." is now correctly not taken as consent. | P `t_approval_money2.out` |
| S-N4 | P2 | one-unit guard | "Units added: 2." and "Up to 3 units can be added per call." pass the guard. In a cart without a quantity field (the recorded TF6 shape), both files then order with 2–3 units. False negative: "…Cart total updates for all items." blocks the add. | P `t_multiunit.out`, `t_wording_fresh.out` |
| S-N5 | P2 | trigger gate | The trigger matches set phrasings: 2 of 9 honest paraphrases pass ("that exact … disappears" and "becomes unavailable"). These fail: "sells out", "no longer available", "If the red one disappears", "Should that exact … disappear", and any quote containing "all" or "don't". | P `t_tf6_trigger_paraphrase.out` |
| S-N6 | P2 | money question | The withdrawal question is now much shorter, which is good. For sources outside the grammar, the money question (277–319 characters) asks the shopper to type `Replace "<whole sentence>" with the full comparison`. | P `t_money_cause.out` |

## 4. Status

| ID | S0 | S1 |
|---|---|---|
| Plain recorded-shape TF6 | buys from 6 steps | buys from 7 steps |
| TF6 stockout with honest trigger | buys beige, ≥ 20 steps | buys beige, ≥ 22 steps |
| Approximate money sources | **regressed** | **regressed** |
| Fresh checkout wordings | 2/10 | 2/10 |
| Failed unrelated observe | loops 22 views, no order | buys in 10 steps |
| Crashes / wrong purchases on recorded shapes | none | none |

## 5. Recommendation

1. **Both:** restore natural answers for every approximate source (S-N1), keeping the "around N" target separate from a hard cap.
2. **Both:** treat an unrecognised trigger wording as "no trigger", and broaden recognition to the trigger's meaning (loss of the selected offer) rather than its spelling.
3. **S0:** bound the refresh loop (S0-N2).
4. **Both:** structural rather than enumerated repairs for checkout, empty-cart and envelope handling (§2.6).

**Keep S0, narrowly.** It is more step-robust (6 against 7 steps; 20 against 22 for the triggered stockout). S1 now matches its cost, does better when red ranks low, and completes where S0 loops (S0-N2).

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r13-11fa34d/`](../../notes/review-evidence/kevin-probes/r13-11fa34d/). Single probes are in `review-single/` (scripts in `probes/`); reruns in `rerun/r11/S0|S1` and `rerun/r12/review-single/`. Run `restore_old_agents.sh` first for the v15/v13 comparisons. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copies:** `t_money_cause`, `t_tf6_trigger`.
