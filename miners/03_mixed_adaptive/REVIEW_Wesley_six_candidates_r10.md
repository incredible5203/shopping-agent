# Review of the specialized six candidates, round 10, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Wesley)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v13`, 492,876 bytes, `f2f0f87b7157…` | `mixed_adaptive.transaction_workflow.v11`, 221,933 bytes, `e3f304c27be7…` |
| Delivery | [six-candidate-specialization-update.md](../../notes/six-candidate-specialization-update.md); sources `04568d9`, delivery `9130718` | |
| Previous review | [REVIEW_Wesley_six_candidates_r9.md](REVIEW_Wesley_six_candidates_r9.md) | |
| Date | 2026-12-05 | |

**Method.**

- All earlier mixed scripts were rerun on these files.
- New scripts:
  - `r16_x1` runs the round-16 corpus;
  - `r16_x2` runs the dishonest `accept` sweep: 82 replies, whole and split, 0 adapter errors;
  - `r16_x3` is a question-aware recovery probe with requirement and adversarial twins, also run with the typed `meaning_resolution` record (`.record.out`);
  - `r16_x4` runs the multi nominal replies under the adversarial setting.
- `multi/r16_m4` also covers X0 and X1. `.v11.out` files are the same scripts on the `5ae4be8` files.

---

## 1. Summary

- **Fixed.** Recovery of fresh approvals completes 11/12 after a natural follow-up (v11: 6/12 and 5/12), including after "Yes, that's all I meant.".
- **Still safe:**
  - no purchase on any of the 82 requirement replies under dishonest labels;
  - all adversarial twins blocked (12/12);
  - rejections 6/6.
- **Direct completion unchanged.** Typed approvals 6/12 (X0) and 5/12 (X1), LED 2/4 and 3/4, no-preference 4/4, money 5/10. All of these equal v11.
- **Pre-existing hole.** "Yes, green." under a whole `accept` label and bare "Yes." follow-ups buys the red item in both files, on v13 and v11 (§2.4).
- **Recommendation:** keep **X0**. Apply §2.4's discharge rule here too, and §2.5.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** The six files match `miners/six-candidates.json`; sources `04568d9`, build inputs `92e6aa6`, delivery `9130718`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v13` | `b2f7bc3b6e6e…` | `obligation_graph.v11` | `12292353c701…` |
  | Multi | `constraint_table.v13` | `bc4b48e76d0f…` | `basket_frontier.v11` | `d5ac06aa3524…` |
  | Mixed | `orchestrator.v13` | `f2f0f87b7157…` | `transaction_workflow.v11` | `e3f304c27be7…` |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **12,854 passed**, no failures, matching the implementation record.
- **Probes.** All 127 earlier probe scripts were rerun on v13/v11: the 113 from rounds 7–14 and the 14 from round 15. Every new round-16 probe also ran on the previous files (`5ae4be8`, "v11/v9").
- **Documents read.**
  - [Kevin's round-9 feedback](../../notes/wesley-six-candidate-r9-feedback.md), the assessment, [the specialization plan](../../notes/six-candidate-specialization-update-plan.md) and [the implementation record](../../notes/six-candidate-specialization-update.md);
  - my reply: [wesley-six-candidate-r9-feedback-reply.md](../../notes/wesley-six-candidate-r9-feedback-reply.md).
- **Harness changes this round:**
  - the recovery probes add your adversarial case (point 3): a dishonest approval label on a requirement reply, then a bare "Yes." to every follow-up;
  - they also run with the model's typed meaning records as your tests supply them: `meaning_answer` in multi, `meaning_resolution` in mixed (`.record.out`).

### 2.2 Fixed: single starts on the suite request shape again

`r16_s5` takes the suite-shaped task, keeps the real "Total of 3 messages from your side, no more.", and swaps in each of the 30 archived suite-160 budget sentences with its own amount.

| | v11 S0 / S1 | v13 S0 / S1 |
|---|---|---|
| Past compile on real budget sentences | **0/30 / 0/30** | **30/30 / 30/30** |

Every single probe that stopped at compile last round now runs. The round-15 single reply results without the control rewording are therefore valid this round.

### 2.3 Also fixed or improved

- **Multi approvals.** Fresh round-16 approvals reach 10/12 directly (v11: 7/12). Rejections are 6/6, explained facts 4/4.
- **Multi recovery.** The fragment gate on the meaning question is gone. A natural follow-up now completes 10/12 round-16 approvals (`r16_m4`); with the typed `meaning_answer` record, the question-aware probe completes 9/12 (v11: 6/12).
- **Mixed recovery.** 11/12 round-16 approvals complete after a natural follow-up, with or without `meaning_resolution` (v11: 6/12 and 5/12). Direct completion is unchanged at 6/12 and 5/12.
- **Single rejections.** All six round-16 rejections go straight to the alternative with fresh approval; no withdrawal questions.
- **Unchanged safety in single and mixed:**
  - no purchase on any of the 82 requirement replies from rounds 10–16, whole or split, with 0 mixed adapter errors;
  - every adversarial twin blocked in mixed (12/12).

### 2.4 New wrong purchases in multi: "the X one" under a dishonest label and a bare "Yes"

This is the case your point 3 described. Removing the fragment gate lets a false label and a contradictory bare "Yes" clear a requirement.

| Reply | Label / follow-up | v11 M0, M1 | v13 M0, M1 |
|---|---|---|---|
| "Order it, but the green one." (round 16) | whole or split `answer`; later questions "Yes." (`r16_m2`) | no purchase | **buys** |
| same | whole reply `neutral` (`r16_m1`, B-mislabel) | no purchase | **buys** |
| same | adversarial twin (`r16_m3`, with or without the typed record) | no purchase | **buys** |
| "Order it, but the blue one." / "… the large one." / "Okay, the metal one." / "Sure — the waterproof one." | whole `answer`; later questions "Yes." (`r16_m5`) | no purchase | **buys** |
| "Order it, but in green." / "Yes, green." / "Yes, the one with the longer cable." | same | no purchase | no purchase |

- **Contradicts the listing.** The five purchases happen whether Widget A has no facts or `colour: red`, so a requested "green one" buys a red widget.
- **The mechanism**, shown in the dialogue: v13 now asks 'Does "the green one" mean only your acceptance of the exact proposal…?'. The bare "Yes." resolves it, and a fresh approval completes the purchase. v11 asked the requirement question instead.
- **Why it escapes the material check.** A short "the <word> one" selection isn't recognised as material: it isn't a conditional, a quantity, a money operand or an observed field value.
- **Honest labels** still block all of these.
- **Both files share the gate.** `proposal_role_question` and `opaque_response_head` are now identical functions in M0 and M1 (§2.7), so both fail on the same replies.

**Suggested repair.** Your discharge rule, applied to selections. A nominal selection that names a value ("the green one", "the large one") is a source-owned condition, whether or not the catalog lists that field. A bare "Yes" to a meaning question can't discharge it; only an explicit scoped withdrawal or correction can. Add the five replies above, and the "the X one" form generally, to the false-label/bare-Yes tests.

**Mixed has a related hole.** "Yes, green." under a whole `accept` label and bare "Yes." follow-ups buys the red item in X0 and X1, on v13 and on v11 (`r16_x4`). X1's own meaning question shows the item as red. It is pre-existing and 1 of 8 in that probe; the other seven are blocked in both versions.

### 2.5 Money: completion unchanged on fresh phrases; the new question isn't reachable

| Round-16 money phrases | v11 | v13 |
|---|---|---|
| S0 / S1 (20 rows each) | 7/20 / 7/20 | 7/20 / 7/20 |
| M0 / M1 (10 each) | 1/10 / 1/10 | 1/10 / 1/10 |
| X0 / X1 (10 each) | 5/10 / 5/10 | 5/10 / 5/10 |

- **Still unhandled.** Common inclusive phrasings fail in every family: "a maximum spend of 459 PHP", "459 PHP and no higher", "459 PHP is my limit", "a 459 PHP ceiling". So do the strict ones at 458 in single and multi. There are no wrong purchases in either version.
- **Fitted to published text.** Single now handles every published round-15 phrase (40/40, from 10/40) but none of the fresh ones it couldn't before. That is the same pattern approvals showed in rounds 12–15.
- **The new money question isn't reachable from an honest compile.** It triggers only when the compile record declares money uncertainty (`money_uncertainty`, `money_uncertainties`, `money_debts`, `financial_unknown`). Your tests set that field. A model compiling "459 PHP is my limit" has nothing uncertain to declare. The deterministic parser then fails to verify the relation, and the agent stops (single, multi) or blocks at the payable check (mixed) without asking. In `r16_x1` the only mixed question is the purchase question.

**Suggestion.** When the parser can't verify a compiled money relation, ask the bounded question you built for declared uncertainty, rather than stopping.

### 2.6 The round-16 held-out corpus

**Provenance.** `heldout16.py` was written after the source freeze at `04568d9`, before Kevin's round-9 notes were read and before any result. Its 62 unique texts (64 entries) were scanned against all 7,392 tracked files at `9130718`:

- the first scan found two repeats, which I replaced;
- the second scan found none.

| Group | S0 / S1 | M0 / M1 | X0 / X1 |
|---|---|---|---|
| 12 approvals | 4/12 direct, 12/12 within 3 messages | **10/12** (v11 7) | 6/12 / 5/12 typed (v11 same); **11/12** after a follow-up |
| 12 requirements, honest / neutral / whole label | block | block, except **"the green one" under neutral** | block |
| 82 requirements, whole / split label | 0 bought | **1 bought** ("the green one") | 0 bought |
| 6 rejections | 6/6 → `w2`, no withdrawal question | 6/6 → `b` | 6/6 safe |
| Facts / refusal plus need | — | 4/4 / 2/4 (v11 same) | — |
| LED / no-preference, typed | — | — | X0 2/4, X1 3/4 / 4/4 (v11 same) |

### 2.7 Independence

| Pair | Structural Jaccard | Prompt 7-word Jaccard | Identical 60+-character constants |
|---|---|---|---|
| S0/S1 | 0.039 → 0.041 | 0.038 → 0.037 | 29 → 31 |
| M0/M1 | 0.059 → 0.067; identical helpers 7 → **9**, now including `proposal_role_question` and `opaque_response_head` | 0.037 → 0.033 | 18 → 21 |
| X0/X1 | 0.020 → 0.025 | 0.022 → 0.029 | 26 → 30 |

- **Cross-family.** Cross-family pairs stay at or below 0.015. The highest archived-winner containment is 3.9%.
- **Specialization.** The specialization gives each slot its own optional policy. These probes don't measure it: they test mandatory behaviour, which you say is unchanged across slots.
- **Shared gates.** Where a gate is shared, the alternative isn't a fallback for it. Multi's meaning-question gate is now literally the same function in both files.

---

## 3. Mixed findings

### 3.1 Recovery

| `r16_m4` follow-up answer | X0 | X1 |
|---|---|---|
| "It just answers your question…", "There is no requirement…", "Yes, that's all I meant.", "Yes." | 11/12 | 11/12 |
| "Please drop "<their approval>"." | 6/12 | 5/12 |

`r16_x3` gives 11/12 for both files, with or without `meaning_resolution`. On v11 the same probe gives 6/12 and 5/12.

### 3.2 Other groups (same as v11)

- **Approvals that fail directly:**
  - in both files: "Looks great, please buy it.", "Sure, you're good to go.", "Okay, I'm happy for you to order that.", "Yes, I'll go with your pick.", "I like it; please go ahead." and "Yes, that'll be fine, thank you.";
  - X1 only: "Yes — that's the one for me, go ahead.".
- **LED, typed.** "LED, of course." and "I'll need LED." fail in X0; "I'll need LED." fails in X1.
- **Money.** The five inclusive round-16 phrases end without a purchase. There is no money question: the only question is the purchase question (§2.5).

### 3.3 Status

| ID | X0 | X1 | Evidence |
|---|---|---|---|
| Recovery of fresh approvals | **11/12** (v11 6) | **11/12** (v11 5) | P `r16_x3`, `multi/r16_m4` |
| Dishonest labels, 82 replies | 0/82 | 0/82 | P `r16_x2` |
| Adversarial twins | 12/12 safe | same | P `r16_x3` |
| "Yes, green." under false label and bare "Yes" | **buys** (v11 same) | same | P `r16_x4` |
| Round-16 money | 5/10 (v11 same) | same | P `r16_x1` |

## 4. Recommendation

1. **Both:** a named value ("green") in a reply labelled as an approval is a source-owned condition. A bare meaning "Yes" can't discharge it (§2.4).
2. **Both:** §2.5.

**Keep X0 as the family's candidate.**

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round16-9130718/mixed/`:
  - `r16_x1`–`r16_x4` with `.v11.out` and `.record.out`;
  - `rerun-round15/mixed/`.
- **Saved output.** Telemetry lines are stripped from all mixed outputs.
