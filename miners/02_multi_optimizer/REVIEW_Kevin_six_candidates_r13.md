# Review of the R12-remediated six candidates, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Kevin, round 13)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v16`, 358,657 bytes, `60e484931dc7…` | `multi_optimizer.basket_frontier.v14`, 274,181 bytes, `32bfd4687b6d…` |
| Delivery | [six-candidate-r12-remediation.md](../../notes/six-candidate-r12-remediation.md); sources `0d380e1` + `4ce084f`, final build `11fa34d` | |
| Previous reviews | [REVIEW_Kevin_six_candidates_r12.md](REVIEW_Kevin_six_candidates_r12.md), [REVIEW_Wesley_six_candidates_r12.md](REVIEW_Wesley_six_candidates_r12.md) | |
| Date | 2026-12-06 | |

**Method.**

1. Every earlier Kevin probe was rerun unchanged on `11fa34d` and ruled on its dialogue.
2. The `4ff492d..11fa34d` diff was read, including the late commit `4ce084f`.
3. Each repair was tried on fresh variants not in `tests/test_multi_r12_*.py`.
4. The recorded TF6 stockout was rerun with the new `fallbacks[].trigger`, encoded honestly from the real request.

- P = run, C = code reading.
- No network, paid inference or practice run.

---

## 1. Summary

- **Fixed:**
  - Wesley's two open preposed forms;
  - "No, I need X" answers to the withdrawal question (8 of 8 single-sentence forms);
  - the withdrawal step cost;
  - the pinned path repair;
  - M0's fence-before-validate order.
  - The withdrawal question no longer dumps JSON: it is 262–284 characters, and the `maxLength`-300 approval buys again.
- **Still a wrong-purchase class:** the 8 published lower-bound negations no longer buy, but **10 of 19 fresh forms still buy the 300 PHP item** under a budget label, because the repair is a phrase list. Examples: "Not a peso under 500 PHP", "I won't accept anything below 500 PHP", "Nothing priced under 500 PHP".
- **Three new regressions in both files:**
  - a comparison-coverage gate gives 0 env calls on 7 of 10 ordinary dimension comparisons ("with at least 10000 mAh capacity");
  - the justification builder blocks purchase when the request mentions a reason and the schema differs from the native shape;
  - an honest TF6 trigger, quoted from the real request, rejects the whole plan: **0 steps even when red is available**.
- **Recommendation:** M1, marginally, on liveness. Neither file should race before MULTI-N2 and the three regressions are fixed.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` passes:

  | | Primary | SHA-256 | Bytes (Δ round 12) | Alternative | SHA-256 | Bytes (Δ round 12) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v16` | `ea53280f127b…` | 365,728 (+16,472) | `obligation_graph.v14` | `6557737b531c…` | 295,956 (+14,858) |
  | Multi | `constraint_table.v16` | `60e484931dc7…` | 358,657 (+28,609) | `basket_frontier.v14` | `32bfd4687b6d…` | 274,181 (+29,384) |
  | Mixed | `orchestrator.v16` | `711fca10c26c…` | 521,132 (+13,055) | `transaction_workflow.v14` | `a63e63151f77…` | 270,548 (+20,949) |

- **Frozen matrix:** unchanged again (M0 86, M1 87).
- **Size since the six-candidate delivery:** M0 is now 1.80× and M1 2.48× their 12-04 size.
- **Shared helpers:** the team discloses parallel mandatory helpers (money slots, interval evaluation, selected-loss declarations), which raise structural overlap and correlated-parser risk.

### 2.2 The rerun

All 199 earlier scripts ran on `11fa34d`. Each ruling below comes from the dialogue, because several round-11 shoppers answer "Yes." to everything.

### 2.3 TF6 stockout with the selected-offer trigger

The team accepted the narrow case: losing the actual selected offer can license the next tier, and global-optimum rules are unchanged.

| Slot | Honest trigger from the real request | Without it |
|---|---|---|
| S0 | buys beige `-3` in 20 steps | stops at 19 |
| S1 | buys beige `-3` in 21 steps | stops at 16 |
| **M0, M1** | **rejected at compile: 0 steps in 12/12 runs**, covering toy and recorded catalogues and the stockout, red-sold-out and **normal** cases | stockout unfinished (M0 21 steps, M1 24); normal buys red |
| X0 | buys beige in 11 steps; two wrong-order twins | unfinished |
| X1 | buys beige in 10 steps; twins safe | unfinished |

**What the multi files accept.** Only the synthetic "If the selected offer becomes unavailable, use the next tier instead." With it, on the recorded shape:

- real loss → buys beige `-3`;
- no loss → buys red;
- unrelated stockout event → buys red;
- red sold out before any selection → unfinished;
- red lost and every BL22B gone → unfinished;
- skip a tier (0→2) → compile rejected;
- no trigger → unfinished.

**Two problems:**

1. **The trigger hurts if the model emits it.** A model that follows the prompt and emits the trigger with the shopper's own words now turns even a plain purchase into a 0.
2. **Beige `-3` was graded not in gold** in the recorded verdict (gold keys `-6` and `-1`). The team is right that the record does not establish a disclosable colour preference, and I withdraw that suggestion. What separates gold from beige is unknown.

### 2.4 Wrong purchases found this round

- **M0 and M1:** MULTI-N2 on fresh forms (§3).
- **X0:** two conditional wrong orders through the new trigger (mixed review).
- **S0, S1, X1:** none on recorded shapes.

### 2.5 Regressions this round, all families

| Slot | Regression |
|---|---|
| S0, S1 | Approximate money sources fell from 8/13 to 0/13 natural answers. |
| **M0, M1** | Comparison-coverage gate; justification builder; honest TF6 trigger gives 0 steps (§3.2). |
| X0, X1 | Duplicate money question for "around N". |
| X0 | Four previously accepted add-tool descriptions now block. |

### 2.6 Fitting

The repairs pass the round's published probes and fail fresh ones:

- lower-bound negations: 10 of 19 fresh still buy wrong;
- M0 message descriptions: 5 of 16 fresh, below its own v14 at 8 of 16;
- envelope keys: `message_id`, `delivered`, `turn` and `error:""` still block;
- money forms: "Max…", "Don't let it exceed…", curly "can’t", "couldn't", "mustn't" and "Not a peso over…" still stick;
- the trigger grammar.

I suggest structural repairs:

- resolve the scope of a negation before reading the comparison;
- validate a tool's effect from its schema and first observation;
- locate the shopper text in any envelope;
- treat an unrecognised trigger wording as "no trigger".

---

## 3. Multi findings

### 3.1 Round-12 findings, now

| Finding | M0 | M1 | Evidence |
|---|---|---|---|
| M0-N1 message descriptions | **Partially fixed.** The 4 published forms buy. Fresh forms: 5 of 16 buy (v14: 8 of 16). Still 0 env calls on "This tool sends…", "Allows the agent to message…", "You can use this to send…" and "Use this to ask the shopper something." (agent.py:1688–1708). | 11/16 | reruns `own/e1`, `e2`; `e3_message_desc_fresh.out`, `e3b_v14.out` |
| MULTI-N2 lower-bound negation | **Partially fixed; still a P0 class** | same | rerun `fork_a/c4`; `m1_money_fresh.out` (reproduced) |
| MULTI-N3 "No, I need X" | **Mostly fixed.** 8/8 single-sentence "No…" variants buy the green item after fresh approval, across 6 reply forms. After "Okay, the green model, buy it.", every answer still stops (0/9; pre-existing). | same | `n3_no_i_need.out`; reruns `a2`, `a7` |
| MULTI-N4 withdrawal question | **Partially fixed.** No JSON state dump: 262–284 characters for short replies (was 476–1,091), and the `maxLength`-300 approval now buys. But it is 237 characters of fixed text plus the verbatim reply plus a JSON array, so it passes 300 once the reply and fragment exceed about 63 characters. Still jargon ("unresolved additional selection arguments … not a meaning question or purchase permission"). It is now also asked for "Cool, grab it." (`["Cool"]`), costing an extra message. | same (269–282) | `w4_withdrawal_len.out`; reruns `w1`, `w3`, `b_harmless` |
| MULTI-N5 withdrawal cost | **Fixed.** No re-search or re-view, only +2 messages, and it no longer spends the last allowed message. | same | reruns `w2`, `w3` |
| MULTI-N6 pinned path repair | **Fixed** (fail-soft); the 2 extra inferences remain | same | rerun `p14c` |
| M0-N7 unguarded interpretation | **Unchanged** (agent.py:3947). In `a7`, M0 ends "unresolved" where M1 buys. | n/a | reruns `a7`, `a8` |
| M0-N8 fence order | **Fixed** (agent.py:94–110); the pinned thinking quarantine holds | n/a | `f1_fence_order.out` |
| Wesley's 2 preposed forms | **Fixed.** Of 30 fresh forms, 4 still get the meaning-only question and buy after a bare "Yes": "Navy: that one.", "Teal… that one.", "Glass, carry on with that one.", "Glass, run with that one." (v15: 14/30). | same | `n1_preposed_fresh.out` |
| Envelopes | **Partially fixed:** only `error:null` added. M0 still echoes raw JSON; `{"sent":true}` alone is unchanged. | same | `d2_envelopes_fresh.out` |
| M0-K5 duplicate view | **Partially fixed:** single-item approval drops from 6 to 5 steps; two items unchanged (10 vs 8). | n/a | reruns `p00`, `p02`, `p02b` |
| M1-K4 wrong record path | n/a | **Partially fixed:** wasted steps 28 → 10, still no finish | rerun `exp8` |
| Money fitting (r12 §2.7) | **Partially fixed:** "a 500 PHP budget", "My max is", "upper limit" and "top price" now buy after the question. | same | `m2_money_s27.out` |
| Purchase-tool error | **Team policy.** The new nonexecution contract needs a quoted "does not run" line in the tool description, which the public schema lacks, so it never activates. | same | rerun `p10` |

### 3.2 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| MULTI-N2′ | **P0 class, open** | agent.py:234, 389; agent_v1.py:195, 347 | **Lower-bound negations on fresh forms.** Under a compiler budget label, 10 of 19 fresh forms still buy the 300 PHP item instead of the 600 PHP one (v15: 11/19): "Not a peso under", "I won't accept anything below", "Nothing priced under", "Nothing that costs less than", "Never anything under", "Don't buy anything that's under", "It can't be cheaper than", and others. The repair is a phrase list. An honest `money_bounds` compile is rejected on 15 of 19 forms (0 calls); only 4 buy the 600 PHP item. | P `m1_money_fresh.out` (reproduced from the repo copy) |
| MULTI-N9 | **P1, regression** | agent.py:298–366 (raise at 366); agent_v1.py:259–327 | **A new comparison-coverage gate blocks ordinary dimension requirements.** 7 of 10 natural forms fail compile with 0 env calls: "with at least 10000 mAh capacity", "a capacity of at least 10000 mAh", "weighs under 2 kg", "at least 16GB of RAM". v15/v13 buy all 10. The accepted bare form "Require at least 10000 mAh" now needs a 264-character (M0) / 233-character (M1) "source ownership" shopper message, so there is no purchase with no message tool, 0 questions allowed, or 1 question shared with approval. This contradicts the team's claim that "genuine source-owned nonmoney-only tasks remain live". | P `d1_dimension_compile.out` (reproduced), `d3_dimension_noq.out` |
| MULTI-N10 | **P1, regression** | agent.py:1765–1784; agent_v1.py:1292–1306 | **The justification builder blocks purchase.** Trigger: an optional `justification` that isn't the native claims shape (a string, `{summary}`, or claims with an extra required key), plus "reason" or "explain" anywhere in the request, even "For some reason my last widget broke.". The builder returns None, then reports "purchase schema cannot represent exact basket". No purchase in 12/12 such runs; v15/v13 buy. On the public schema it works, but claims only predicate fields (`options:"red"`), not the fields the tool description lists (price, in_stock, brand). | P `j1_justification.out`, `j2_tf6_reason.out` |
| MULTI-N11 | **P1** | agent.py:1247–1252; agent_v1.py:1049–1054 | **An honest TF6 trigger in the shopper's words rejects the whole plan,** even in the normal case (§2.3). The team concedes the public wording "remains unknown". | P `tf6_trigger.out` (reproduced) |
| M1-N12 | P2 | — | M1's synthetic-phrasing recovery on the recorded catalogue takes 29/30 steps, re-viewing every product after the event (M0: 21). The unrelated-event twin takes 25 vs 15. | P `tf6_trigger.out` |

## 4. Status

| ID | M0 | M1 |
|---|---|---|
| Lower-bound negation, fresh forms | **10/19 wrong purchases** | **10/19 wrong purchases** |
| Ordinary dimension comparisons | **0 env calls on 7/10 (regression)** | same |
| Justification with "reason" in the request | **no purchase (regression)** | same |
| Honest TF6 trigger | **0 steps, even normal** | same |
| Message-tool descriptions, fresh | 5/16 | 11/16 |
| Preposed forms, fresh | 4/30 still bypass | same |
| Withdrawal question | 262–284 characters, still jargon | same |

## 5. Recommendation

1. **Both, first:** MULTI-N2′. Determine the comparison's direction from the negation's scope, not from a list of phrases. Do not let a budget label authorise an inversion.
2. **Both:**
   - remove or relax the comparison-coverage gate for observed-field dimensions (MULTI-N9);
   - fall back to the native claims shape, or omit an optional justification, rather than blocking (MULTI-N10);
   - ignore an unrecognised trigger rather than rejecting the plan (MULTI-N11).
3. **M0:** general message-effect recognition; guard the withdrawal interpretation (M0-N7).

**M1, marginally,** on liveness: message-tool recognition 11/16 against 5/16, and wasted reads capped at 10 steps against 28. On the wrong-purchase class and the three regressions the two files are identical.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r13-11fa34d/review-multi/`](../../notes/review-evidence/kevin-probes/r13-11fa34d/review-multi/); reruns in `rerun/r11/M0|M1` and `rerun/r12/review-multi/`. Run `restore_old_agents.sh` first for the v15/v13/v14 comparisons. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copies:** `m1_money_fresh`, `d1_dimension_compile`, `tf6_trigger`.
