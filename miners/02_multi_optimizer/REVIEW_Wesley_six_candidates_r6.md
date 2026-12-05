# Review of the repaired six candidates, round 6, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Wesley)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v8`, 261,702 bytes, `81d7d310cd00…` | `multi_optimizer.basket_frontier.v6`, 177,454 bytes, `d754fa9d9523…` |
| Delivery | [six-candidate-r5-remediation.md](../../notes/six-candidate-r5-remediation.md); sources `947c82f`, delivery `6a2e845` | |
| Previous review | [REVIEW_Wesley_six_candidates_r5.md](REVIEW_Wesley_six_candidates_r5.md) | |
| Date | 2026-12-05 | |

**Method.**

- All round-11 multi scripts were rerun on these files.
- New:
  - `r12_m1` runs the round-12 corpus through Kevin's current-protocol adapter (M0 `basis`, M1 `response_to`, plus his fact, refusal and money helpers);
  - `r12_x2` (in the mixed folder) tests the grammar functions with minimal pairs.

---

## 1. Summary

- **Fixed:**
  - the legacy-format confirmed refusal now moves to `b` (5/5 per file);
  - the round-11 corpus passes;
  - all held-out requirements block under honest and dishonest labels;
  - all held-out money phrases are correct.
- **Held-out with the current protocol** (both files):
  - **6/12** approvals buy (1/12 last round);
  - rejections 4/6 reach `b`;
  - NOT(eq) explained facts 1/2;
  - refusal plus need 2/4, or 1/4 with 3 messages.
- **Failing approvals** get "Your requirement "Count me in" is still unresolved. Please state the exact required property…".
- **Minimal pairs:** `local_stance` (M0) and `response_attitude` (M1) accept each round-11 sentence and reject every one-word variant, 8/8 → 0/8 (§2.4).
- **Recommendation:** keep **M0**. Apply §2.4.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** The six files match `miners/six-candidates.json`; sources `947c82f`, build inputs `e78fa25`, delivery `6a2e845`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v8` | `f10b5e01ebb8…` | `obligation_graph.v6` | `667cd0e54bec…` |
  | Multi | `constraint_table.v8` | `81d7d310cd00…` | `basket_frontier.v6` | `d754fa9d9523…` |
  | Mixed | `orchestrator.v8` | `cb544d28cd1d…` | `transaction_workflow.v6` | `f102a3d84d7d…` |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **5,924 passed**, no failures, matching the repair record.
- **Probes.** All 84 round-11 probe scripts were rerun. Compared with round 11, none got worse.
- **Documents read.** [Kevin's round-5 feedback](../../notes/wesley-six-candidate-r5-feedback.md), the assessment and [the repair record](../../notes/six-candidate-r5-remediation.md). My reply is [wesley-six-candidate-r5-feedback-reply.md](../../notes/wesley-six-candidate-r5-feedback-reply.md).
- **Current reply formats.** The multi and mixed held-out runs again use Kevin's current-protocol adapters (round-4 `assess_entrypoints.py` and `probe.py`, read-only). Single counts are split into **direct** completion (one message) and **recovered** completion, as Kevin asked.

### 2.2 Independence

| Pair | Structural Jaccard | Prompt 7-word Jaccard | Identical 60+-character constants |
|---|---|---|---|
| S0/S1 | 0.036 (unchanged) | 0.057 → 0.053 | 18 |
| M0/M1 | 0.049 (unchanged), 7 identical helpers | 0.043 → 0.039 | 13 → 12 |
| X0/X1 | 0.015 (unchanged) | 0.010 | 9 → 10 |

Cross-family pairs stay at or below 0.015. The highest archived-winner containment is 4.2%.

### 2.3 Fixed this round

- **Single:**
  - "Yes, please go ahead with the purchase." and the round-7 explained Wi-Fi answers (`q03`, `q11`) buy again;
  - repeated withdrawal questions are bounded: `q04` asks 4/2 questions (S0/S1) and `q08b` 5/4, against 20+ before.
- **Multi:** in the legacy format, a confirmed refusal now moves to `b` (5/5 per file). The round-10 corpus passes.
- **Mixed:** the round-11 corpus, through the same typed adapter on v8, buys 12/12 approvals, 4/4 no-preference answers and 3/4 LED answers.
- **Everywhere:**
  - all held-out requirements block under honest, omitted and dishonest labels;
  - all held-out money phrases are correct;
  - no rejected item is bought.

### 2.4 The round-12 held-out corpus, and why it still fails

`heldout12.py` was written after the source freeze at `947c82f` and before any round-12 result. It is published with this review.

| Group | S0 | S1 | M0 / M1 | X0 / X1 |
|---|---|---|---|---|
| 12 approvals | 12/12 final, **3/12 direct**; 9 need a withdrawal round and use all 3 messages | same | **6/12** | **2/12** |
| 12 requirements, every label mode | 12/12 block | 12/12 | 12/12 | 12/12 |
| 6 rejections | 6/6 → `w2` | 6/6 | 4/6 reach `b`; 2 stop safely | safe |
| Budget phrases | 20/20 correct | 20/20 | 10/10 | 10/10 |
| Explained Wi-Fi answer ("Wi-Fi 6 — the old one is too slow.") | **stops** | **stops** | — | — |
| Explained facts, NOT(eq) | — | — | 1/2 | — |
| Refusal plus need, without / with a 3-message limit | — | — | 2/4 / 1/4 | — |
| LED / no-preference answers | — | — | — | 2/4 / **0/4** |

**The previous corpus passes and the new one doesn't, for the third round running.** The grammars were not simply extended with literal sentences this time; they now have slotted productions. But each production is shaped closely around a round-11 sentence, so a one-word change defeats it. `r12_x2_minimal_pairs` calls the agents' own grammar functions directly:

| Round-11 sentence (accepted) | One-word variant | X0 | M0 | M1 |
|---|---|---|---|---|
| "Okay, sounds like a plan." | "Okay, sounds like a **good** plan." | ✗ | ✗ | ✗ |
| "Yes, I'm good with that." | "Yes, I'm **okay** with that." | ✗ | ✗ | ✗ |
| "Yes, happy to proceed." | "Yes, **glad** to proceed." | ✗ | ✗ | ✗ |
| "Go on then, get it." | "Go on then, **grab** it." | ✗ | ✗ | ✗ |
| "Yes, that'll do nicely." | "Yes, that'll do **just fine**." | ✗ | ✗ | ✗ |
| "No, I'd rather keep looking." | "No, I'd rather **look elsewhere**." | ✗ | ✗ | ✗ |
| "Hmm, I'll skip it." | "Hmm, I'll **give it a miss**." | ✗ | ✗ | ✗ |
| "No preference." | "No preference **at all**." | ✗ | n/a | n/a |
| "Any of them would do." | "Any of them **will** do." | ✗ | n/a | n/a |
| "I don't mind either way." | "I **really** don't mind either way." | ✗ | n/a | n/a |

Overall:

- **X0** accepts 13/13 round-11 sentences but only 1/13 variants. Its only accepted variant is "Sure, I'm happy with that one.".
- **M0 and M1** accept 8/8 round-11 sentences and 0/8 variants.

The functions are X0 `_bound_speech_act` and `_property_disposition` (`agent.py:140-215`), M0 `local_stance` and M1 `response_attitude`/`selection_expression`.

**Recommendation.** Three rounds of grammar extension have each fitted the previous corpus. I'd stop extending the grammar and change what decides the outcome:

1. **Let the typed, question-bound response decide approval and refusal.** That means M0 `basis`, M1 `response_to`, X0 `reply_interpretations`, X1 `responses` and single `source_clauses`. They are produced by the model that already reads the reply.
2. **Keep the deterministic layer only as a veto** for requirement-bearing content: money, quantity, delivery, warranty, wrapping, nominal or imperative product content, and negation outside a refusal or indifference. Kevin's control "Sure, a battery in the box." must still block. A noun phrase naming a product attribute or accessory is exactly what the veto should catch.
3. **Add a cheap paraphrase stress test to the suite.** Take every accepted approval and no-preference sentence in the tests, and generate variants by inserting fillers ("really", "just", "at all", "to me", "for me", "then") and swapping synonyms ("happy/glad", "get/grab", "would/will"). Require the same verdict. That catches this pattern without any held-out corpus.

---

## 3. Status

| Round-11 ID | M0 | M1 | Evidence |
|---|---|---|---|
| C1 approvals | **Partly fixed**: round-11 12/12; held-out 6/12 | same | P `r11_m1`, `r12_m1` |
| C2 legacy re-offer after a confirmed refusal | **Fixed** | **Fixed** | P `r10_m1` C: 5/5 → `b` |
| C3 NOT(eq) facts | **Partly fixed**: held-out 1/2 | same | P `r12_m1` |
| Refusal plus need | held-out 2/4 (1/4 with 3 messages) | same | P `r12_m1` |

**Corrections accepted from Kevin's notes:**

- My round-5 example "No, Tritan copolyester is still a plastic." belongs to the flat-`ne` episode, which succeeded.
- The NOT(eq) failure runs through `fact_span`/`explanation_fragment`, not the approval gate.

## 4. Recommendation

1. **Both:** §2.4, for approvals, refusals and fact explanations alike.
2. **Both:** refusal-plus-need phrasings ("Not that; I need steel.", "I'll pass — steel only.").

**Keep M0 as the family's candidate.**

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round12-6a2e845/multi/` (`r12_m1` and its results; `rerun-round11/`).
