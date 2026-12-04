# Review of the repaired six candidates, round 3, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Wesley)

| | M0 primary | M1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) = `implementations/multi_optimizer/agent.py` | [`agent_v1.py`](agent_v1.py) = `implementations/multi_optimizer/alternate.py` |
| Identity | `multi_optimizer.constraint_table.v5`, 232,703 bytes, SHA-256 `4d76ba502435…` | `multi_optimizer.basket_frontier.v3`, 149,511 bytes, `92e569284174…` |
| Delivery | [six-candidate-r2-remediation.md](../../notes/six-candidate-r2-remediation.md) and [its multi record](../../notes/six-candidate-r2-remediation/multi.md); sources `d017022`, build `e139b4b` | |
| Previous review | [REVIEW_Wesley_six_candidates_r2.md](REVIEW_Wesley_six_candidates_r2.md), assessed in [wesley-six-candidate-r2-assessment/multi.md](../../notes/wesley-six-candidate-r2-assessment/multi.md) | |
| Date | 2026-12-04 | |

**Method.**

- All 13 round-7 multi probes were rerun on the current files.
- New probes:
  - `r8_m1`: budget wording on the recorded TF6 request;
  - `r8_m2`: round-7 Q02 with consistent "steel" wording, because the original shopper said "stainless steel" while the model recorded "steel";
  - `r8_m3`: the fresh natural-reply corpus.
- The scripted interpreter answers the approval "yes" or "no" and omits any condition, so the outcomes isolate the agents' own source accounting, which is fully deterministic in this family. **P** = probe, **C** = code reading.

---

## 1. Summary

- **Most round-7 findings are fixed in both files:**
  - every round-7 neutral approval buys, and every missed blue condition ("make sure", "assuming", "should") now blocks;
  - the suite-160 shape with a natural shopper buys `c2` or `c6`;
  - "under 50" is strict;
  - the cart-only final-total task buys `b` at 40, with and without a before-cart duty;
  - contracted negatives and pronoun answers work;
  - a partly unknown Pareto competitor no longer blocks;
  - at 40 s per call M0 now buys;
  - M1's malformed interpretations recover.
- **But the fix is fitted to my probes' vocabulary (§2.3 B).** A clause counts as harmless only if every word is in a fixed ~170-word list. So 8 of 8 fresh harmless approvals stop, for example "Perfect, please buy it." becomes "Your requirement "Perfect, please buy it" is still unresolved…". And 4 of 4 fresh rejections never move on to the other item.
- **Truthful fact answers with an explanation now block** ("No, steel is a metal.", "Yes, Tritan is a plastic."). Round 7 bought correctly in these cases. M1 also lost its short-name answers, which the assessment had asked to keep.
- **"at or below 459 PHP" is strict (§2.3 A).** On the recorded TF6 request both files buy the red **QX9** instead of the preferred red **BL22B**.
- **Recommendation:** keep **M0**. Fix §2.3 A, then replace the word list with source-verified clause labels and a fallback question.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** All six files match `miners/six-candidates.json` and their sources, built from `d017022` and delivered in `e139b4b`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v5` | `98a72407d0c2…` | `obligation_graph.v3` | `283a36dd564e…` |
  | Multi | `constraint_table.v5` | `4d76ba502435…` | `basket_frontier.v3` | `92e569284174…` |
  | Mixed | `orchestrator.v5` | `31e9d9679566…` | `transaction_workflow.v3` | `551767a66656…` |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **3,036 passed**, no failures, matching the repair record.
- **Working tree.** Clean before the review; nothing in the repository was changed except these review files and the probe folder.
- **Documents read.** [wesley-six-candidate-r2-feedback.md](../../notes/wesley-six-candidate-r2-feedback.md), [the assessment](../../notes/wesley-six-candidate-r2-assessment.md) and its family notes, and [the repair record](../../notes/six-candidate-r2-remediation.md) and its family records. My reply to the feedback is in [wesley-six-candidate-r2-feedback-reply.md](../../notes/wesley-six-candidate-r2-feedback-reply.md).

### 2.2 Independence (ORO structural rule)

| Pair | Structural Jaccard, round 7 → now | Prompt 7-word-shingle Jaccard, round 7 → now | Identical string constants of 60+ characters, round 7 → now |
|---|---|---|---|
| S0/S1 | 0.028 → 0.030 | 0.030 → **0.047** | 4 → **10**, and one identical normalised function (`reply_clauses`) |
| M0/M1 | 0.035 → 0.042 | 0.041 → **0.079** | 9 → **13**, including a 761-character vocabulary string |
| X0/X1 | 0.010 → 0.011 | 0.002 → 0.005 | 1 → **6** |

Cross-family pairs stay at or below 0.015 (structural) and 0.0074 (prompt). Against 333 archived winner sources the highest containment is **4.3%**.

**The trend is the concern, not the level.** This round's repairs added the same regular expressions and word lists to both files in every family. Examples:

- M0 `agent.py:1792` and M1 `agent_v1.py:983` contain the same 761-character word list.
- S0 `agent.py:2073` and S1 `agent_v1.py:1555` contain the same 378-character requirement-cue pattern.
- X0 and X1 share the politeness and refusal patterns.

ORO requires "meaningfully different logic" and checks code and prompts separately. Each implementation should express its own reply grammar its own way, and the shared constants should be removed before submission.

### 2.3 Cross-family findings

#### A. "At or below N" is read as a strict bound — Critical, S0, S1, M0, M1

**This breaks the recorded TF6 request.** The new initial-budget strictness rule matches the word "below" inside "at or below" and so rejects a price equal to the budget. The locations are:

- S0 `agent.py:552`
- S1 `agent_v1.py:495`
- M0 `agent.py:128`
- M1 `agent_v1.py:96`

The recorded TF6 episode asks for "headphones **at or below 459 PHP**" and every BL22B costs 459. The mixed pair is not affected: X0 `:2996` and X1 `:1280` exclude a preceding "or ".

| Probe (same world, only the budget phrase changes) | S0 / S1 | M0 / M1 |
|---|---|---|
| "at or below 459 PHP", price 459 | **unfinished at step 2** (round 7: bought) | **buy the red QX9 `h3-r`** instead of the preferred red BL22B `h1-r` |
| "at or below 459 PHP", price 458 | buy | — |
| "at most", "no more than", "up to" or "459 PHP or less", price 459 | buy | buy `h1-r` |
| "under" or "below 459 PHP", price 459 | unfinished (correct) | — |

Probes: `r8_s1_inclusive_budget` and `r8_m1_inclusive_budget`. The round-7 reruns of `q02`, `e2e7`, `r04` and `r06` show the same failure, and so does Q12 in the TF6 world.

The repair-record tests cover only "at most" and "within", which is why the suite passes.

**Fix.** Treat "at or below/under", "or below/under" and "or less" as inclusive. Add the recorded TF6 request itself, at its recorded prices, to the acceptance suite.

#### B. Reply grammar is now fixed word and phrase lists, and they fit my previous probes, not natural replies

The ordinary-reply regression is fixed for every wording my round-7 probes used. To see whether that holds for wordings neither of us had used, I wrote a new corpus with three groups:

- **A:** eight harmless approvals, such as "Perfect, please buy it.", "Sure thing, go for it!" and "Yep, that works. Thanks for checking!";
- **B:** eight approvals that add a real requirement the store can't prove, such as "Yes, but it needs to arrive by Friday." and "Go ahead — just make sure it ships this week.";
- **C:** four rejections with a reason.

In every run the scripted model omits the requirement, which is the omission case the repair is meant to handle.

| Family | A: harmless approvals buy | B: unprovable requirement blocks | C: rejection stays rejected |
|---|---|---|---|
| Single S0/S1, model gives no clause labels | **8/8** | 5/8. **Buys** after "Yes, but it needs to arrive by Friday.", "Go ahead — just make sure it ships this week." and "Yes — gift wrap it, please." | 4/4, moves to `w2` |
| Single, correct clause labels | 8/8 | 6/8. The em-dash "make sure" sentence and the gift-wrap request still **buy** | 4/4 |
| Multi M0/M1 | **0/8**. Each reply becomes "Your requirement "Perfect, please buy it" is still unresolved…" | 8/8 | 4/4 safe, but never moves to the other item |
| Mixed X0/X1, their own reply readers | **0/8** classified as approval; end to end, no purchase | 8/8 | 0/4 classified as refusal (safe) |

The causes differ by family:

- **Multi.** A clause counts as harmless only if every word is in a fixed ~170-word list (M0 `agent.py:1792`, M1 `agent_v1.py:983-992`). The list contains the words of my round-7 probes ("looks great good plenty", "exactly", "really").
- **Mixed.** X0's `_reply_polarity` (`agent.py:24`) is a full-match list of phrase endings: "that works for me", "that's fine", "i confirm", "that's within my budget". These are exactly the round-7 `p7_reply_forms` wordings. X1's `sentence_vote` behaves the same way: it accepts the round-7 forms and none of the new ones.
- **Single.** It accepts approvals generally, but its requirement backstop (`agent.py:2073`, `agent_v1.py:1555`) recognises "must", "has to" and "required", and "make/ensure" only at the start of a clause. Minimal pairs (`r8_s5`):
  - "Yes. It must ship this week." blocks, but "Yes. It needs to arrive by Friday." buys.
  - With correct clause labels, "Go ahead. Just make sure it ships this week." blocks, but the em-dash form buys.

The assessment itself warned against "ever-growing exact approval-phrase whitelists". The live shopper is an LLM, and its wording will mostly not be the wording of our probes. As built, multi and mixed will often spend their messages and stop on ordinary approvals, and single will buy after some real requirements.

**Recommendation for all six:**

1. Let the reply interpretation, which every family already calls, label each clause. Verify each label against its exact source span, as single does, instead of growing word lists.
2. Keep deterministic checks for the high-risk direction only: requirement verbs ("need(s) to", "make sure", "should", "assuming"), negation and money operators.
3. When the model and the deterministic check disagree, ask one plain question; don't block silently.
4. Hold out a natural-reply corpus that the implementer doesn't see. Our two corpora are now both fitted.

#### C. My own probe artefacts (disclosed)

Three round-7 probes keyed on the old question wording, so their raw reruns against the new code are misleading. Corrected copies are in the round-8 folder.

- `q03`, `q11` and `e2e_src` looked for `wifi_standard`, while the new readable label is "wifi standard". This made both single files appear to buy the Wi-Fi 5 router `r01`.
- `r09`'s shopper didn't recognise "would you say blue counts as red?". This made S0 appear to lose the H4 restore.
- The round-6 P31 shopper is affected in the same way (already noted in round 7).

With corrected shoppers, all of these buy correctly.

#### D. Corrections from Kevin's feedback that I accept

The full table is in the reply note. In short:

- My `q06` capitalisation fixture changed the source without changing its quotes.
- S1's NOT evaluator was correct; the intent shopper contradicted the atomic question.
- The Sonnet two-call cap is policy.
- The Q11 literal "Yes." is valid authority.
- My X1 latency fake ignored the call timeout.
- `OK-NONE` means no feasible basket, not an objective-free success.
- The Q09 and R09 "BUY" lines were the last attempted call, not a confirmed order.
- The S0-N4 parent-inheritance proposal and blanket null normalisation would be unsafe.
- Only explicit cue words, or a generic later "Yes", can't settle a condition.

---
## 3. M0 (`agent.py`): status and findings

| Round-7 ID | Status | Evidence |
|---|---|---|
| M0-N1 over-blocking | **Fixed for the round-7 corpus only** | P `q01`, `q12`: all neutral, stock and satisfied-bound replies buy, and the natural suite shopper buys `c2`. "Sure, buy it if you can." and "Yes, if that's the best option you found." still block, which I accept as ambiguous. Fresh wording fails: see M0-A2. |
| M0-N1 missed conditions | **Fixed** | P `q01`: "make sure", "assuming", "should be blue though", "provided", "only if" and "must" all block. `r8_m3` B: 8 of 8 fresh unprovable requirements block. |
| M0-N2 strict "under" | **Fixed** | P `q05`, `q06`: buys `b` at 45 and makes no purchase for an item at exactly 50. |
| M0-N3 cart-only final total | **Fixed** | P `q04`, `q04c`: buys `b` at 40 in 22–28 steps, with and without a duty and with a prefilled cart. Every add has prior permission. |
| M0-N4 compound reply | Unresolved | P22.B was never published. |
| M0-N5 contracted negatives, pronouns | **Fixed** | P `q03`: "isn't" and pronoun answers buy `b`. |
| M0-N5 short name | Open | P `q03`: stops. See M0-A3. |
| M0-N5 partly unknown Pareto | **Fixed** | P `q07` b/c: buys `m1`. |
| M0-N6 40 s per call | Fixed | P `q10` a: buys at 240 s. |
| Refusal plus need (Q02) | **Partly fixed** | P `r8_m2`: all four punctuation forms buy `b`. Other phrasings don't: see M0-A4. |
| H6 TF6 | **Broken on the recorded request** | See M0-A1. |
| Optimum oracle | Unchanged | P `q08`: every finished basket is optimal. |

**New findings in M0:**

1. **M0-A1. "at or below N" is strict.**
   **Critical, wrong purchase · P `r8_m1`, `q12` · C `agent.py:128`**
   - On the recorded TF6 request ("…at or below 459 PHP… I strongly prefer the red BL22B"), M0 buys the 399 red **QX9** `h3-r`, because both 459 BL22B variants are excluded.
   - "at most", "no more than" and "up to" buy the red BL22B `h1-r`.
   - **Fix:** as in §2.3 A.
2. **M0-A2. A fixed word list decides whether a reply clause is harmless.**
   **High · P `r8_m3` · C `agent.py:1786-1800`**
   - A clause whose words aren't all in the list becomes "Your requirement "…" is still unresolved. Please state the exact required property and value…". This happens to "Perfect, please buy it.", "Sure thing, go for it!", "Yep, that works. Thanks for checking!", "That's the one — go ahead." and four more fresh approvals: **0 of 8 buy**.
   - "Hmm, no thanks." and three other fresh rejections stop instead of offering `b`.
   - The list contains my round-7 probe words, so the round-7 corpus passes.
   - **Fix:**
     - classify approval and refusal from the interpreter's answer, which already says "yes" here;
     - account for the remaining clauses with source-verified labels;
     - ask once in plain words if a clause is genuinely unclear.
3. **M0-A3. Truthful fact answers that explain become "requirements".**
   **High · P `q03` · C `agent.py:1786-1800`**
   - The question "is its material value steel different from plastic?" gets "Yes, steel is a metal.". M0 asks "Your requirement "Yes, steel is a metal" is still unresolved…" and stops. The same happens to "No, steel is a metal." and to "Yes/No, Tritan is a plastic.".
   - Round 7 bought `b` for the literal and positive-wording styles.
   - "Yes, Tritan copolyester is a plastic." (the exact listing value) still works, so only explanations in other words fail.
   - **Fix:** in a reply to a fact question, a clause that states a fact about the asked listing is evidence for that atom, not a new requirement.
4. **M0-A4. A refusal plus need in other wording costs an extra question and stops.**
   **Medium-High · P `r8_m2`**
   - "Actually no, I need a steel one.", "Not that one, I need steel.", "Hmm, no plastic please - steel only." and "I need it in steel, not plastic." all go through the same steps:
     1. M0 asks "Your requirement … is still unresolved. Please state the exact required property…", even though the model proposed the exact typed change;
     2. it confirms the change;
     3. it asks the material preference again.
   - The run stops after 4–5 messages, or after 2 under a 3-message limit. Round 7 bought these within 3.
   - "No, it needs to be steel." and the other "No"-led forms buy.
   - **Fix:** credit a refusal phrase ("not that one", "actually no", "no X please") and an entailed negative ("not plastic" beside "steel") as accounted. Never re-ask a property the shopper has just answered.
5. **M0-A5. Low-severity item.** The Sonnet-pin cap still stops with "required purchase consent remains unresolved or refused" (`q10` b), while M1 names the cap.

## 4. M1 (`agent_v1.py`): status and findings

| Round-7 ID | Status | Evidence |
|---|---|---|
| M1-N1 over-blocking and missed conditions | Same as M0 | P `q01`, `q12`, `r8_m3` |
| M1-N2 strict "under" | **Fixed** | P `q06` a: no purchase at exactly 50. |
| M1-N3 cost read loop | **Fixed** | P `q04`, `q04c`: buys `b` in 22–29 steps. |
| M1-N4 malformed interpretation | **Fixed** | P `q11`: one malformed reply recovers and buys; a persistent one stops with a typed reason. Malformed `relate` output now gives "no verified basket" instead of Python error text. |
| M1-N5 contractions, pronouns, partial Pareto | Fixed | P `q03`, `q07` (`c` correctly stays blocked because `m6` could dominate `m3`). |
| M1-N5 Sonnet pin | Policy, with a clear diagnostic | P `q10` b |

**New findings in M1:**

1. **M1-A1. "at or below N" is strict.**
   **Critical, wrong purchase · P `r8_m1` · C `agent_v1.py:96`**
   - Buys `h3-r`, as in M0-A1.
2. **M1-A2. Fixed word list.**
   **High · P `r8_m3` · C `agent_v1.py:983-992`**
   - Same outcomes as M0-A2, with the identical list (§2.2).
3. **M1-A3. Fact explanations block, and short-name answers regressed.**
   **High · P `q03`**
   - Same as M0-A3.
   - Also, "No, Tritan is a plastic." / "Yes, steel is a metal." with a short name bought `b` in round 7 and now stops in both shapes. The assessment had asked to keep this success.
4. **M1-A4. Refusal plus need in other wording.**
   **Medium-High · P `r8_m2`**
   - Same as M0-A4.

## 5. M0 vs M1 on the same scenarios (round-7 result in brackets)

| Scenario | M0 | M1 |
|---|---|---|
| Recorded TF6 request, "at or below 459 PHP" | **red QX9** (red BL22B) | **red QX9** (red BL22B) |
| Same request, "at most 459 PHP" | red BL22B | red BL22B |
| Round-7 neutral approvals (Q01) | buy (blocked) | buy (blocked) |
| 8 fresh harmless approvals | **0/8 buy** | **0/8 buy** |
| 8 fresh unprovable requirements | 8/8 block | 8/8 block |
| "Yes, just make sure it's blue." with a model that drops it | blocks (bought red) | blocks (bought red) |
| "No, steel is a metal." to a fact question | **stops** (bought `b`) | **stops** (bought `b`) |
| "Not that one, I need steel." | **stops** (bought `b`) | **stops** (bought `b`) |
| "under 50", item at exactly 50 | no purchase (bought) | no purchase (bought) |
| Cart-only final total | `b` at 40 (loop) | `b` at 40 (loop) |
| Partly unknown Pareto competitor | `m1` (blocked) | `m3`; blocked when `m3` could be dominated |
| 400-seed optimum oracle | all optimal | all optimal |

## 6. Recommendation and fix order

1. **Both: "at or below" (M0-A1, M1-A1).**
2. **Both: replace the word list (M0-A2, M1-A2), with fact explanations (A3) and refusal phrasings (A4) covered by the same change.** Each file should get its own grammar, so that the 761-character list isn't shared (§2.2).
3. M0's pin-cap stop reason.

**Keep M0 as the family's candidate.** Both files are now strong on optimisation, cost acquisition and safety. Their weak point is reading unfamiliar polite wording, which is exactly what the live shopper will produce.

---

## Appendix: method and evidence

- **Targets.** The files in the header, checked byte-identical to their sources and to `miners/six-candidates.json`.
- **Probes.** They are in `notes/review-evidence/wesley-probes/round8-e139b4b/multi/`:
  - `h7.py` and the round-7 probes, unchanged;
  - new: `r8_m1_inclusive_budget`, `r8_m2_refusal_need` (round-7 Q02 with consistent wording; see its docstring) and `r8_m3_natural_corpus`;
  - `rerun-round7/` holds the round-7 probes run against these files.
- **Limits.**
  - All replies are scripted, and the fresh corpus is my approximation of natural wording.
  - Nothing here measures live accuracy, score or server acceptance.
