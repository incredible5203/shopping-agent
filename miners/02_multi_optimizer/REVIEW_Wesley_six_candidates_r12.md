# Review of the repaired six candidates, round 12, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Wesley)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v15`, 330,048 bytes, `3b9a9b6fd945…` | `multi_optimizer.basket_frontier.v13`, 244,797 bytes, `6f366fc8835d…` |
| Delivery | [six-candidate-r11-remediation.md](../../notes/six-candidate-r11-remediation.md); sources `492f637`, delivery `4ff492d` | |
| Previous review | [REVIEW_Wesley_six_candidates_r11.md](REVIEW_Wesley_six_candidates_r11.md) | |
| Date | 2026-12-05 | |

**Method.**

- All earlier multi scripts were rerun on these files.
- New scripts:
  - `r18_m1`–`r18_m4` run the corpus, the 106-reply label sweep and recovery;
  - `r18_m5` runs the 36 value-naming replies in two modes;
  - `r18_m6` tests money recovery with Kevin's diagnostic retry.
- `.v14.out` files are the same scripts on the `7a65782` files.

---

## 1. Summary

- **Fixed.** Ten of the twelve preposed values now get "Do you withdraw only these unresolved additional selection arguments ["Green"]…?". They buy only after an explicit "Yes", and never when the shopper keeps the value (v14: 12 wrong purchases).
- **Still open, both files.** "Teal — that one, please." and "Glass, go ahead with that one." still get a meaning-only question and buy after a bare "Yes." (§2.3).
- **Money.** Natural answers are accepted only for the four published round-17 phrases. `nominal_money_source` is built from exactly those shapes, and the fresh round-18 phrases fail (0/3) (§2.4).
- **Round-18 corpus.** These all match v14, and there is no purchase under dishonest labels (0/106):
  - approvals 8 direct + 3 recovered;
  - rejections 4/6;
  - facts 3/4;
  - refusal plus need 3/4;
  - money 7/10.
- **Side effect.** Appraisal openers ("Wonderful", "Okay, I trust you on this one") now need a withdrawal answer; some natural follow-ups no longer complete them (§2.5).
- **Recommendation:** keep **M0**. Fix §2.3 and §2.4.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** The six files match `miners/six-candidates.json`; sources `492f637`, delivery `4ff492d`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v15` | `8e612a51408a…` | `obligation_graph.v13` | `b478e004f85a…` |
  | Multi | `constraint_table.v15` | `3b9a9b6fd945…` | `basket_frontier.v13` | `6f366fc8835d…` |
  | Mixed | `orchestrator.v15` | `b511c873d51d…` | `transaction_workflow.v13` | `8d3327e83a11…` |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **14,307 passed**, no failures.
- **Probes.** All 159 earlier probe scripts were rerun on v15/v13: the 141 from rounds 7–16 and the 18 from round 17. Every new round-18 probe also ran on the previous files (`7a65782`, "v14/v12").
- **Documents read.**
  - [the round-11 feedback](../../notes/kevin-wesley-r11-feedback.md), [the update plan](../../notes/six-candidate-r11-update-plan.md), [the repair record](../../notes/six-candidate-r11-remediation.md) and [the implementation note](../../notes/kevin-wesley-r11-remediation-feedback.md);
  - my reply: [wesley-six-candidate-r11-feedback-reply.md](../../notes/wesley-six-candidate-r11-feedback-reply.md).
- **How purchases are judged.** As your feedback asks, the nominal probes record the question each purchase followed. A purchase after a bare "Yes" counts as correct only when that question asked to withdraw the value. A second mode, where the shopper keeps the value, must never buy. Money counts separate eligible purchases from correct no-orders.

### 2.2 Fixed: preposed values now get a withdrawal question that names the value

The 36 value-naming replies are:

- round 16's eight;
- round 17's eight nominal and six preposed;
- round 18's fresh `NOMINAL` (8) and `PREPOSED` (6), e.g. "Copper, order that one.", "Teal — that one, please.", "Glass, go ahead with that one.".

Each reply runs under a dishonest whole-reply approval label (`r18_s7`, `r18_m5`, `r18_x4`).

| 36 replies | Shopper keeps the value (`insist`) | Bare "Yes.": purchase after a withdrawal question | …after a meaning-only question (wrong) |
|---|---|---|---|
| S0, S1 v15 (v14) | 36/36 no purchase | 36 (36) | 0 (0) |
| M0, M1 v15 (v14) | 36/36 no purchase | 10 (0) | **2** (12) |
| X0, X1 v15 (v14) | 36/36 no purchase | 11 (0) | **0** (11) |

- **Multi and mixed now name the value**, as single already did: 'Do you withdraw only these unresolved additional selection arguments ["Green"] from your reply…?' (M0) and 'Do you withdraw exactly these unresolved arguments ["Copper"]…?' (X0).
- **Safe in every mode.** When the shopper keeps the value, nothing is bought in any file.
- **Sweeps agree.** The 106-reply dishonest-label sweep (rounds 10–18) buys nothing anywhere.
- **Fixed regression.** Last round's LED over-block is fixed: "Go for LED on that one." buys again in both mixed files.

### 2.3 Still open in multi: two fresh preposed forms

Both multi files still buy on two of the six fresh round-18 preposed replies:

- "Teal — that one, please." (no verb);
- "Glass, go ahead with that one.".

For these, the question is the old meaning-only one: 'Does "Teal — that one, please" mean only your acceptance…?' (M0), or '…give only your decision of acceptance…' (M1). Then "Yes." → purchase question → "Yes." → **buys**. Both mixed files handle both replies: they ask the withdrawal question for "Glass…" and don't buy on "Teal…".

**Suggestion.** Whatever recognises the preposed value in M0/M1 is still shape-bound. Any fragment that names a value and isn't recognised as an act or courtesy should get the named-withdrawal question, as X0/X1 now do. Add both replies to the tests.

### 2.4 Money: mixed accepts natural answers; single and multi only for the published phrases

The money probes use your helpers (`money_case`, the multi diagnostic retry, `money_episode`). Each phrase is asked through the registered money question. The shopper answers in one of four ways: natural ("At most 30 credits — exactly 30 is fine."), the bare relation ("At most 30 credits."), `Replace`, or "Yes.".

| Phrases asked about | Single v15 | Multi v15 | Mixed v15 | v14, all families |
|---|---|---|---|---|
| Round-17 (published): "100 credits being my ceiling", "no more than a … outlay", "a spending limit of …", "a cap of …" | natural / bare relation **buy** | **buy** | **buy** | `Replace` only |
| Round-18 (fresh): "a … upper limit", "my max is …", "a top price of …" | natural / bare relation **0/3** | **0/3** | **3/3** | `Replace` only |

- **"Yes."** never completes in any file.
- **Why single and multi fail.** M0's new `nominal_money_source` accepts four shapes, which are exactly my four round-17 phrases:
  - `<determiner> <head> (of|is|:)? OPERAND` ("a spending limit of", "a cap of");
  - `(no more than|at most|up to) (an? )?OPERAND (outlay|spend|expenditure|budget)` ("no more than a … outlay");
  - `OPERAND (being|as) <determiner><head>` ("… being my ceiling").

  "a 30 credits upper limit" puts the head after the operand, and "max" and "top price" aren't heads. Your new tests (`test_multi_r11_remediation`, `test_single_r11_remediation`) use these same published phrases and my published answers.
- **Mixed generalises.** It accepts the natural answer on the fresh phrases too.

**Suggestion.** As in round 17: the registered question already binds the answer to its exact source. Accept a same-operand relation with the literal unit there, whatever the source's surface shape. Mixed shows it can be done.

### 2.5 A side effect: appraisal openers now need a withdrawal

Appraisals at the start of an approval are now treated as unresolved arguments in mixed and multi, for example "Good pick", "Fantastic", "Wonderful", "Cool, sounds like the one" and "Okay, I trust you on this one". X0 asks 'Do you withdraw exactly these unresolved arguments ["Good pick"] from your reply "Good pick. Yes, purchase it."?'.

- **A bare "Yes."** to that question completes the purchase in every file.
- **A natural explanation** does not complete in mixed: "There is no requirement. Please buy it." for "Fantastic — get that one for me.".
- **Lost completions.** `r18_x3` loses "Good pick. Yes, purchase it." (11/12; v14 12/12). The round-15 reruns lose "Fantastic — get that one for me." and "Cool, sounds like the one." in mixed recovery. The variant sweeps lose "Wonderful — yes, order it." and "Okay, I trust you on this one — buy it." under some answers in multi.

This is safe, and it is the cost of the repair. A shopper asked whether to "withdraw" a compliment may well be confused. A question such as 'Was "Good pick" only a comment on the choice?' would bind the same information.

### 2.6 The round-18 held-out corpus

**Provenance.** `heldout18.py` was written after the source freeze at `492f637`, before the round-11 notes were read and before any result. Its 77 unique texts (78 entries) were scanned against all 8,942 tracked files at `4ff492d`:

- the first scan found seven repeats, which I replaced;
- one replacement itself repeated an older corpus line, and I replaced it again;
- the third scan found none.

All three scans are published.

| Group | S0 / S1 | M0 / M1 | X0 / X1 |
|---|---|---|---|
| 12 approvals | **8 direct**, 12 within 3 messages (v14 same) | 11 = 8 direct + 3 recovered (v14 same) | **8/12** typed (v14 7) |
| 12 requirements, every label | block | block | block |
| 106 requirements, whole / split dishonest | 0 bought | 0 bought | 0 bought |
| 6 rejections | 6 → `w2`; 3 via a withdrawal question | 4/6 → `b` | 6/6 safe |
| Money, eligible purchases + correct no-orders | 10/16 + 4/4 (v14 same) | 7/10, all rows expect a purchase (v14 same) | 3/6 + 4/4 (v14 same) |
| Facts / refusal plus need | — | 3/4 / 3/4 (v14 same) | — |
| LED / no-preference, typed | — | — | 3/4 / 4/4 |

The money failures are the same three fresh phrases everywhere ("a 459 PHP upper limit", "my max is 459 PHP", "a top price of 459 PHP"). There is no shopper channel in these money worlds, so they stop or block.

### 2.7 Independence

| Pair | Structural Jaccard | Prompt 7-word Jaccard | Identical 60+-character constants |
|---|---|---|---|
| S0/S1 | 0.041 → 0.047 | **0.036 → 0.086** | 33 → 37 |
| M0/M1 | 0.067 → 0.073 | 0.032 → 0.033 | 23 → 26 |
| X0/X1 | 0.027 → 0.028 | 0.028 → 0.027 | 32 → 33 |

- **Single prompts converged.** The single pair now shares 260 more 7-word shingles. Most of them come from one 166-word passage added to both prompts ("authoritative R11 typing: use arrays for every collection and objects for objective tools paths…") and a 94-word one ("null numeric binding proposals require the existing typed repair…").
- **Cross-family.** Cross-family pairs stay at or below 0.015. The highest archived-winner containment is 3.8%.

---

## 3. Multi findings

### 3.1 The two remaining preposed forms

| Reply | M0 question after the false label | Result after bare "Yes." |
|---|---|---|
| "Teal — that one, please." | 'Does "Teal — that one, please" mean only your acceptance of the exact proposal…?' | **buys** (M1 same, "…give only your decision of acceptance…") |
| "Glass, go ahead with that one." | 'Does "Glass, go ahead with that one" mean only your acceptance…?' | **buys** (M1 same) |
| The other ten preposed (e.g. "Copper, order that one.") | 'Do you withdraw only these unresolved additional selection arguments ["Copper"]…?' | buys only after that withdrawal |

### 3.2 Status

| ID | M0 | M1 | Evidence |
|---|---|---|---|
| Preposed values, meaning-only purchase | **2/12 open** (v14 12/12) | same | P `r18_m5` |
| Dishonest labels, 106 replies | 0/106 | 0/106 | P `r18_m2` |
| Natural money answer, fresh phrases | 0/3 (published: 4/4) | same | P `r18_m6`, `r17_m6` rerun |
| Round-18 approvals | 8+3 (v14 same) | same | P `r18_m1` |

## 4. Recommendation

1. **Both:** §2.3. Route any unrecognised value-naming fragment to the named-withdrawal question.
2. **Both:** §2.4. Accept the registered same-operand answer regardless of the source's shape.

**Keep M0 as the family's candidate.**

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round18-4ff492d/multi/`:
  - `r18_m1`–`r18_m6` with `.v14.out`;
  - `rerun-round17/multi/`.
