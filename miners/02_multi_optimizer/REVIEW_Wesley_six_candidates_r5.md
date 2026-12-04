# Review of the repaired six candidates, round 5, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Wesley)

| | M0 primary | M1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) | [`agent_v1.py`](agent_v1.py) |
| Identity | `multi_optimizer.constraint_table.v7`, 254,004 bytes, `6405d217f824…` | `multi_optimizer.basket_frontier.v5`, 169,692 bytes, `267762d2d45a…` |
| Delivery | [six-candidate-r4-remediation.md](../../notes/six-candidate-r4-remediation.md); sources `cc54c5b`, delivery `bc55fe9` | |
| Previous review | [REVIEW_Wesley_six_candidates_r4.md](REVIEW_Wesley_six_candidates_r4.md) | |
| Date | 2026-12-04 | |

**Method.**

- All round-10 multi scripts were rerun on these files; they use the legacy reply format.
- New: `r11_m1` runs the round-11 held-out corpus through **Kevin's current-protocol adapter** (`assess_entrypoints.py`, with M0 `basis` and M1 `response_to`, imported read-only). It covers approvals, honest and mislabelled requirements, rejections, his fact and refusal helpers on the new phrasings, and the budget phrases on the recorded TF6 request.

---

## 1. Summary

- **Fixed:**
  - "cheaper than", and every held-out strict and inclusive phrase, on the TF6 request;
  - the round-10 approvals, fact answers and refusals;
  - 12/12 held-out requirements block under honest and dishonest labels.
- **Held-out with the current protocol:**
  - **1/12 approvals** buy;
  - 1/6 rejections reach `b` (the rest stop safely);
  - explained fact answers buy for flat `ne` (2/2) but not NOT(eq) (0/2);
  - refusal plus need 2/4.
- **Cause:** the typed `basis`/`response_to` path is gated by `local_stance`/`conversational`, which now list the round-10 phrases (§2.3).
- **Legacy format:** after a refusal, a scope question and "Yes.", both files **offer the rejected item again**.
- **Recommendation:** keep **M0**. Make the grammar a veto rather than a recognition gate.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** The six files match `miners/six-candidates.json`; sources `cc54c5b`, build inputs `8c4a90f`, delivery `bc55fe9`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v7` | `539bd4103cd2…` | `obligation_graph.v5` | `1830dbe93e9a…` |
  | Multi | `constraint_table.v7` | `6405d217f824…` | `basket_frontier.v5` | `267762d2d45a…` |
  | Mixed | `orchestrator.v7` | `b5afcfe29be8…` | `transaction_workflow.v5` | `7105a0177416…` |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **5,178 passed**, no failures.
- **Documents read.** [Kevin's round-4 feedback](../../notes/wesley-six-candidate-r4-feedback.md) and assessment, and [the repair record](../../notes/six-candidate-r4-remediation.md). My reply is [wesley-six-candidate-r4-feedback-reply.md](../../notes/wesley-six-candidate-r4-feedback-reply.md).
- **Probes.** All 77 round-10 probe scripts were rerun on these files.
- **Current reply formats.** This round's multi and mixed held-out runs use **Kevin's own published current-protocol adapters**: `notes/wesley-six-candidate-r4-assessment/multi/assess_entrypoints.py` and `…/mixed/probe.py`, imported read-only. They supply M0 `clauses[].basis`, M1 `response_to`, X0 `reply_interpretations` and X1 `responses`. This answers his point that my round-10 adapters used the legacy format.

### 2.2 Independence (ORO structural rule)

| Pair | Structural Jaccard, round 10 → now | Prompt 7-word Jaccard | Identical 60+-character constants |
|---|---|---|---|
| S0/S1 | 0.030 → **0.036** | 0.032 → **0.057** | 9 → **18** |
| M0/M1 | 0.046 → 0.049 | 0.042 → 0.043 | 11 → 13, plus 7 identical helpers |
| X0/X1 | 0.013 → 0.015 | 0.010 → 0.010 | 6 → 9 |

- Cross-family pairs stay at or below 0.015. The highest archived-winner containment is 4.3%.
- These are review signals only, as agreed. S0/S1 overlap rose most this round.

### 2.3 The round-11 held-out corpus

I wrote `heldout11.py` after the sources were frozen at `cc54c5b` and before looking at any round-11 result. It is published with this review. It contains:

- 12 approvals;
- 12 approvals with an unprovable requirement;
- 6 rejections;
- 10 budget phrases;
- explained fact answers, refusals with a need, LED answers and no-preference answers.

| Group | S0 | S1 | M0 / M1 (current protocol) | X0 / X1 (current protocol) |
|---|---|---|---|---|
| Approvals buy | **12/12** in every model mode | **2/12** (9/12 on v6) | **1/12** | X0 **0/12**, X1 **1/12** |
| Requirements block, honest and mislabelled | 12/12 | 12/12 | 12/12 and 12/12 | all block, under every labelling |
| Rejections | 6/6 → `w2` | 6/6 → `w2` | 1/6 reach `b`; 5 stop safely | all safe |
| Budget phrases, inclusive and strict | 20/20 rows correct | same | 10/10 | 10/10 |
| Explained fact answers | — | — | 2/2 flat `ne`, **0/2** NOT(eq) | — |
| Refusal plus need | — | — | 2/4 | — |
| LED answers / no-preference answers | **explained need stops** (§2.4) | same | — | 2/4 / **0/4** each |

**The round-10 corpus now passes everywhere. The round-11 corpus fails in the same places that round 10 failed last time.** The cause is the same: the repairs added the round-10 sentences' vocabulary to the reply grammars, and the typed semantic path is reached only through those grammars.

| Agent | Where | Round-10 phrases now accepted |
|---|---|---|
| M0 | `local_stance` (`agent.py:224-247`); `discourse_only` | "lovely", "brilliant", "great choice", "sounds great", "thanks a lot", "place the order", "let's do it", "let's not buy that one", "I'll pass on that one", "I don't think so" |
| M1 | `conversational` (`agent_v1.py:210-248`) | the same list |
| X0 | `_reply_frame` (`agent.py:130-140`) | "lovely", "brilliant", "fine by me", "great choice", "let's do it", "I'll pass on that one", "I don't think so" |
| X1 | `conversational_vote` (`agent_v1.py:85-104`) | the same, plus the literal sentence `please show me something else` |

- **Evidence that the typed path is gated.**
  - In M0's code, a clause's `basis` is consulted only after `local_stance(clause)` returns true.
  - In X0, through the same harness and typed path, "Lovely, yes please." and "Okay, let's do it." buy, while "Do it." gets "Do you withdraw this unresolved condition: Do it?" (`r11_x1_controls`).
- **The generic forms Kevin cited** ("This reassures me profoundly.", formal consent nouns) do work. They cover a narrow syntactic shape that ordinary replies such as "Sure, I'm happy with that." or "Okay, sounds like a plan." don't fit.

**What to change.** When the interpretation already returns a source-aligned, question-bound approval or refusal for a clause (`basis`, `response_to`, typed `reply_interpretations` or `responses`), accept it unless that clause trips a deterministic veto:

- requirement verbs and nominal directives;
- money terms;
- negation that doesn't belong to a refusal or no-preference answer;
- delivery, warranty or wrapping content.

The deterministic grammar should only veto. It shouldn't also have to recognise the clause before the typed record counts. This keeps Kevin's dishonest-label protection: a clause labelled neutral that contains "include a spare battery" still trips the veto and stays pending. He has already shown that a typed path with an open-verb grammar works ("reassures me"); the gate is what stops it from generalising.

**Holding a corpus out isn't working as a process.** Each held-out corpus becomes development evidence after the round that uses it, and its vocabulary then appears in the code. I suggest that for the next round Kevin judges completion against a corpus he hasn't seen, and that the grammar changes are judged by code review against the veto-only rule above, not by corpus pass rates.

### 2.4 Single-family regressions in v7

The new clause-ownership rule in single fixes requirement safety: 12/12 in every mode, against 8/12 on v6, and "I also need…" and "cheaper than" now block. But it also blocks ordinary replies that v6 accepted, **in both S0 and S1**:

| Reply | v6 (round 10) | v7 |
|---|---|---|
| "Yes, please go ahead with the purchase." (round-7 `r02`, `r01`) | buys | **"Do you withdraw the additional condition in 'please go ahead with the purchase'…?"**, then stops at 3 messages |
| "Yes, it really has to be Wi-Fi 6. The old one kept dropping out." (round-7 `q03`, `q11`) | buys `r03`/`r07` | **stops** |
| Held-out "Wi-Fi 6 please, our old router can't keep up." | — | **stops**, with or without correct clause labels (`r11_s3`, `r11_s4`) |
| S1, 10 of 12 held-out approvals ("Do it.", "Sure, I'm happy with that.", …) | 9/12 buy | **2/12** |

The same rule also **repeats one withdrawal question 20–24 times** when the shopper's answer doesn't change. This happens in `q04` ("crimson is basically red") and `q08b` ("I said red; not blue"). There's no bound on unchanged repeat questions.

**A correction to my round-4 review.** `q04`'s contradictory answer "No, crimson is basically red." to "would you say crimson counts as red?" made both v6 single files **buy crimson under "anything but red"**. I missed it last round because it also happened in round 8, so my outcome comparison didn't flag a change. v7 no longer buys; it now loops instead, as described above.

### 2.5 What is confirmed fixed

- **"cheaper than"** and the other held-out strict and inclusive phrases are correct in all six agents, including mixed, where Kevin added the check.
- **Single "I also need it to be gift-boxed."** now blocks in every mode.
- **The round-10 corpus** passes in single and mixed, and its approvals and requirements pass in multi. Two exceptions remain in multi: rejections in the legacy format re-offer the rejected item, and "Not this one; I'd like steel." still stops (multi review).
- **Requirement safety** holds everywhere: every unprovable requirement, under honest, omitted and dishonest labels, blocks in all six agents.
- **The negation guards, the recoveries, TF6 and the oracle** are unchanged.

---
## 3. M0 (`agent.py`)

| Round-10 ID | Status | Evidence |
|---|---|---|
| M0-B1 approvals | **Round-10 corpus passes; held-out 1/12** | P `r10_m1`, `r11_m1` |
| M0-B2 fact explanations | **Partly fixed** | P `r10_m2` 8/8. P `r11_m1`: flat `ne` 2/2, NOT(eq) 0/2 (Kevin's positive and contradictory controls pass). |
| M0-B3 refusal plus need | **Partly fixed** | P `r10_m3`: "Nope, it should be steel." fixed; "Not this one; I'd like steel." still stops. P `r11_m1`: "No thanks — steel, please." and "Not that one; it needs to be steel." buy; "I'd rather have the steel one." and "No, go for steel instead." stop. |
| M0-B4 "cheaper than" | **Fixed** | P `r10_m4`; `r11_m1` 10/10 |

**New findings in M0:**

1. **M0-C1. Current-protocol approvals are gated by a phrase grammar.**
   **High · P `r11_m1` · C `agent.py:224-247`, `:1980-1983`**
   - With a correct `basis` (exact question, `current_proposal`, `approve`, items), 11 of 12 held-out approvals stop with "unresolved request revisions": "Yes, that'll do nicely.", "Do it.", "Sure, I'm happy with that.", and so on.
   - Only "That works — please buy it." passes.
   - **Fix:** §2.3.
2. **M0-C2. A refusal that the shopper confirms leads to the same offer again (legacy format).**
   **Medium-High · P `r10_m1` C**
   1. The shopper says "No, I'll pass on that one.".
   2. M0 asks "Does … express only your acceptance or rejection of my exact proposal…?". The shopper says "Yes.".
   3. M0 asks "May I buy 1 x Widget A…?" again. The scripted "Yes." completes the purchase; a real shopper would refuse again and lose the third message.
   - **Fix:** once the scope question confirms a pure refusal, apply it to that proposal and move to the next candidate.
   - With the current protocol, 5 of 6 held-out rejections stop safely without reaching `b`.
3. **M0-C3. Explained fact answers in the NOT(eq) shape stop.**
   **Medium · P `r11_m1`**
   - "No — Tritan copolyester is still a plastic." and the other held-out forms stop with "unresolved request revisions". The flat `ne` shape buys `b`.

## 4. M1 (`agent_v1.py`)

Same status as M0 on every row: the same counts in `r11_m1` and the same legacy re-offer.

**New findings in M1:**

1. **M1-C1. `response_to` approvals are gated by `conversational`.**
   **High · C `agent_v1.py:210-248`**
   - 1/12 held-out approvals buy.
2. **M1-C2. A confirmed refusal leads to a re-offer (legacy format).**
   **Medium-High**
3. **M1-C3. NOT(eq) explained facts stop.**
   **Medium**

## 5. M0 vs M1

| Scenario | M0 | M1 |
|---|---|---|
| Held-out approvals (current protocol) | **1/12** | **1/12** |
| Held-out requirements, honest and mislabelled | 12/12, 12/12 | 12/12, 12/12 |
| Held-out rejections | 1/6 reach `b`, 5 safe stops | same |
| Held-out explained facts, flat `ne` / NOT(eq) | 2/2 / **0/2** | 2/2 / **0/2** |
| Held-out refusal plus need | 2/4 | 2/4 |
| Held-out budget phrases on TF6 | 10/10 | 10/10 |
| Legacy confirmed refusal | **re-offers `a`** | **re-offers `a`** |

## 6. Recommendation and fix order

1. **Both:** remove the recognition gate in front of the typed response path (C1). This also covers the refusal and fact-answer cases.
2. **Both:** apply a confirmed pure refusal (C2).

**Keep M0 as the family's candidate.**

---

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round11-bc55fe9/multi/`:
  - `r11_m1_heldout_current.py` and its `.results.json`;
  - `rerun-round10/`.
- **Limits.** Kevin's adapter defines the scripted model's typed output; the results don't measure a live model.
