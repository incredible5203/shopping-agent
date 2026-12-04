# Review of the repaired six candidates, round 5, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Wesley)

| | X0 primary | X1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) | [`agent_v1.py`](agent_v1.py) |
| Identity | `mixed_adaptive.orchestrator.v7`, 428,667 bytes, `b5afcfe29be8…` | `mixed_adaptive.transaction_workflow.v5`, 147,691 bytes, `7105a0177416…` |
| Delivery | [six-candidate-r4-remediation.md](../../notes/six-candidate-r4-remediation.md); sources `cc54c5b`, delivery `bc55fe9` | |
| Previous review | [REVIEW_Wesley_six_candidates_r4.md](REVIEW_Wesley_six_candidates_r4.md) | |
| Date | 2026-12-04 | |

**Method.**

- All round-10 mixed scripts were rerun on these files.
- New: `r11_x1` runs the round-11 corpus through **Kevin's current-protocol mixed adapter** (`probe.py` `cart`/`hidden`, with typed `reply_interpretations` and `responses`), in both typed and legacy modes. It covers approvals, requirements under honest/accept/neutral labels, rejections, LED and no-preference answers, and the held-out budget phrases in CartWorld.
- `r11_x1_controls` runs the paired controls in the same harness.

---

## 1. Summary

- **Fixed:**
  - all 10 held-out budget phrases, inclusive and strict ("cheaper than", "lower than", …), in both files;
  - every round-10 approval, rejection, LED and no-preference case, apart from my X1 world's known no-preference artifact.
- **Held-out with the current protocol:**
  - approvals: X0 **0/12**, X1 **1/12**;
  - LED answers 2/4;
  - no-preference answers **0/4** in both files.
  - Requirements are blocked under every labelling, and rejections are safe.
- **Paired control in the same harness:** "Lovely, yes please." and "Okay, let's do it." (round 10) buy; "Do it." gets "Do you withdraw this unresolved condition: Do it?".
- **Recommendation:** keep **X0**. Make `_reply_frame` and `conversational_vote` vetoes rather than recognition gates (§2.3).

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
## 3. X0 (`agent.py`)

| Round-10 ID | Status | Evidence |
|---|---|---|
| X0-B1 approvals | **Round-10 corpus passes; held-out 0/12** | P `r10_x1`, `r10_x2`, `r11_x1` (typed and legacy) |
| X0-B2 explained LED and no-preference answers | **Round-10 corpus passes; held-out 2/4 and 0/4** | P `r10_x3`, `r11_x1` |
| "cheaper than" (strict) | **Fixed** | P `r11_x1` money: inclusive 6/6 buy, strict 0/4 buy |

**New findings in X0:**

1. **X0-C1. Typed approvals are gated by the phrase grammar.**
   **High · P `r11_x1`, `r11_x1_controls` · C `agent.py:97-140`**
   - With a correct typed `reply_interpretations` record (exact source, action, proposition and an "accept" span), none of the 12 held-out approvals buys. Each gets "Do you withdraw this unresolved condition: …?".
   - **Fix:** §2.3.
2. **X0-C2. Fresh LED and no-preference answers stall.**
   **High · P `r11_x1`**
   - "Make it LED, please." and "I'd want an LED bulb." buy.
   - "LED for sure." and "LED if you can — they last longer." get the withdrawal question.
   - "Whatever is fine.", "I don't mind either way.", "Not fussed about the bulb." and "Any of them would do." all stall, with or without a typed no-preference record.

## 4. X1 (`agent_v1.py`)

Same pattern as X0:

- **X1-C1:** 1/12 held-out approvals buy ("That works — please buy it."). `conversational_vote` (`agent_v1.py:85-104`) even contains the exact round-10 sentence "please show me something else".
- **X1-C2:** LED answers 2/4 and no-preference answers 0/4, now testable with Kevin's corrected optional-property world.

## 5. X0 vs X1

| Scenario | X0 | X1 |
|---|---|---|
| Held-out approvals, typed / legacy | **0/12 / 0/12** | **1/12 / 0/12** |
| Held-out requirements, honest / accept / neutral labels | all block | all block |
| Held-out rejections | safe | safe |
| Held-out LED / no-preference answers | 2/4 / **0/4** | 2/4 / **0/4** |
| Held-out budget phrases (CartWorld) | 10/10 | 10/10 |

## 6. Recommendation and fix order

1. **Both:** the gate in front of the typed response (C1).
2. **Both:** a scoped no-preference answer and an explained property answer, through the same veto-only rule (C2).

**Keep X0 as the family's candidate.**

---

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round11-bc55fe9/mixed/`:
  - `r11_x1_heldout_current.py` and its `.results.json`;
  - `r11_x1_controls.out`;
  - `rerun-round10/`.
- **Limits.** These are scripted planners and adapters; they don't measure a live model.
