# Review of the repaired six candidates, round 5, single precision: S0 `agent.py` and S1 `agent_v1.py` (Wesley)

| | S0 primary | S1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) | [`agent_v1.py`](agent_v1.py) |
| Identity | `single_precision.verification_fsm.v7`, 270,949 bytes, `539bd4103cd2…` | `single_precision.obligation_graph.v5`, 192,223 bytes, `1830dbe93e9a…` |
| Delivery | [six-candidate-r4-remediation.md](../../notes/six-candidate-r4-remediation.md); sources `cc54c5b`, delivery `bc55fe9` | |
| Previous review | [REVIEW_Wesley_six_candidates_r4.md](REVIEW_Wesley_six_candidates_r4.md) | |
| Date | 2026-12-04 | |

**Method.**

- All round-10 single scripts were rerun on these files.
- New:
  - `r11_s1`: held-out approvals, conditions and rejections in three model modes;
  - `r11_s2`: held-out budget phrases;
  - `r11_s3`: held-out property answers;
  - `r11_s4`: the same with correct clause labels;
  - `r11_s5`: a minimal-pair diagnostic.
- The round-11 corpus was also run on the round-10 files (`06c1461`) for a direct v6/v7 comparison.

---

## 1. Summary

- **Requirement safety is now complete on everything tested.**
  - 12/12 held-out requirements block in every model mode (8/12 on v6).
  - "I also need it to be gift-boxed." blocks.
  - "cheaper than" and all held-out budget phrases are correct.
- **S0 keeps its approvals:** 12 of 12 fresh ones buy, and rejections move to `w2`.
- **But the new clause-ownership rule blocks ordinary replies in both files (§2.4):**
  - "Yes, please go ahead with the purchase." now gets a withdrawal question;
  - an explained property answer ("…The old one kept dropping out.") stops, even with correct labels;
  - S1 accepts only 2 of 12 fresh approvals (9/12 on v6);
  - an unchanged answer can trigger the same withdrawal question 20+ times.
- **Recommendation:** keep **S0**. Bound the repeated question, and let a labelled neutral explanation clause count as accounted unless it trips a requirement veto.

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
## 3. S0 (`agent.py`)

| Round-10 ID | Status | Evidence |
|---|---|---|
| S0-B1 "I also need…" | **Fixed** | P `r10_s1`, `r11_s1`: all held-out requirements block in the legacy, ideal and mislabel modes. |
| S0-B2 "cheaper than" | **Fixed** | P `r10_s2`, `r11_s2` |
| M6 timing | Open (accepted trade-off; the need is latent, not received) | P `r08` |

**New findings in S0:**

1. **S0-C1. Ordinary approval and explanation clauses become "additional conditions".**
   **High · P `r02`, `r01`, `q03`, `q11`, `r11_s3`, `r11_s4`**
   - "Yes, please go ahead with the purchase." now gets "Do you withdraw the additional condition in 'please go ahead with the purchase'…?". With 3 messages it stops; v6 bought.
   - Property answers with an explanation ("…The old one kept dropping out.", "Wi-Fi 6 please, our old router can't keep up.") stop as well, even when the model labels the explanation neutral and the value as a change.
   - "Wi-Fi 6, since we stream a lot in the evenings." (round 10) still passes. The difference between these sentences isn't a requirement: this is the ownership grammar failing on unfamiliar wording again.
   - **Fix:** a source-aligned neutral label on a clause with no requirement or veto content accounts for that clause. Keep the dishonest-label protection by vetoing requirement content, not by requiring recognition.
2. **S0-C2. Unchanged withdrawal questions repeat without a bound.**
   **Medium · P `q04`, `q08b`**
   - 22–24 identical "Do you withdraw the additional condition in 'crimson is basically red'…" questions are asked when the shopper's answer doesn't change.
   - **Fix:** one re-ask per unchanged clause, then treat it as unresolved and stop or move on.

## 4. S1 (`agent_v1.py`)

| Round-10 ID | Status | Evidence |
|---|---|---|
| S1-B1, S1-B2 | **Fixed** | Same as S0 |

**New findings in S1:**

1. **S1-C1. Fresh approvals: 2/12, down from 9/12 on v6.**
   **High · P `r11_s1` (v7 and v6)**
   - "Do it.", "Sure, I'm happy with that.", "Okay, sounds like a plan." and seven more get "Do you withdraw the additional condition in '…'".
   - The same happens with the ideal clause labels.
2. **S1-C2. Same as S0-C1 and S0-C2.**
   **High / Medium**

## 5. S0 vs S1

| Scenario | S0 v7 (v6) | S1 v7 (v6) |
|---|---|---|
| 12 held-out approvals | 12/12 (12/12) | **2/12** (9/12) |
| 12 held-out requirements, model omits them | 12/12 block (8/12) | 12/12 block (8/12) |
| "Yes, please go ahead with the purchase.", 3 messages | **stops** (buys) | **stops** (buys) |
| Explained Wi-Fi answer | **stops** (buys) | **stops** (buys) |
| "cheaper than 459" | correct (buys at 459) | correct (buys at 459) |

## 6. Recommendation and fix order

1. **Both:** S0-C1 / S1-C1. Let source-aligned neutral and answer labels account for clauses that contain no requirement content. Don't add phrases.
2. **Both:** the repeat bound (C2).

**Keep S0 as the family's candidate.** S1 should be compared with S0 again only after C1 is fixed.

---

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round11-bc55fe9/single/`:
  - `r11_s1`–`r11_s5`;
  - `v6/`: the round-11 corpus on `06c1461`;
  - `rerun-round10/`.
- **Limits.** The corpus is mine and scripted, not a live recording.
