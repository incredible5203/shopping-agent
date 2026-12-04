# Review of the repaired six candidates, round 3, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Wesley)

| | X0 primary | X1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) = `implementations/mixed_adaptive/agent.py` | [`agent_v1.py`](agent_v1.py) = `implementations/mixed_adaptive/alternate.py` |
| Identity | `mixed_adaptive.orchestrator.v5`, 401,810 bytes, SHA-256 `31e9d9679566…` | `mixed_adaptive.transaction_workflow.v3`, 125,807 bytes, `551767a66656…` |
| Delivery | [six-candidate-r2-remediation.md](../../notes/six-candidate-r2-remediation.md) and [its mixed record](../../notes/six-candidate-r2-remediation/mixed.md); sources `d017022`, build `e139b4b` | |
| Previous review | [REVIEW_Wesley_six_candidates_r2.md](REVIEW_Wesley_six_candidates_r2.md), assessed in [wesley-six-candidate-r2-assessment/mixed.md](../../notes/wesley-six-candidate-r2-assessment/mixed.md) | |
| Date | 2026-12-04 | |

**Method.**

- All 15 round-7 mixed probes were rerun on the current files.
- New probes:
  - `r8_x3`: the fresh corpus on the repository's own CartWorld fixtures;
  - `r8_x4`: the same corpus through each agent's own reply reader;
  - `r8_x5`: the same corpus end to end in the suite world, with a planner that proposes the purchase.
- **P** = probe, **C** = code reading.

---

## 1. Summary

- **Every round-7 finding in this family is fixed or reduced to a minor item.**
  - **X0:**
    - five of the eight hidden-need answers now buy with 2 messages; the other three are discussed in §3;
    - "Yes, 80." and "Yes, blue." apply;
    - every "No, keep it…" form except "Nope, keep it at 100." resolves;
    - the price rise after approval recovers;
    - "Yeah, that's the one." completes TF6;
    - the planner no longer spins.
  - **X1:**
    - **both white-lamp wrong purchases are gone**, and all 19 negated or contrastive revisions are refused;
    - split replies no longer latch;
    - the approval text fits 60 and 100 characters;
    - the named-kind recoveries finish within 3 messages;
    - optional null envelopes are accepted;
    - fuzzing finds 0 escapes and 0 wrong purchases.
- **The mixed pair is not affected by the "at or below" defect (§2.3 A).** Both files buy the BL22B at 459 on the recorded TF6 request.
- **The remaining weakness is the same as multi's (§2.3 B).** The deterministic reply readers accept the 21 wordings my round-7 probes used and none of 8 fresh harmless approvals or 4 fresh rejections. End to end, neither file buys after "Perfect, please buy it." or "Sure thing, go for it!".
- **Recommendation:** keep **X0**. The reply readers are the one item to fix before submission. X1 is now a sound alternative.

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
## 3. X0 (`agent.py`): status and findings

| Round-7 ID | Status | Evidence |
|---|---|---|
| X0-N1 condition ledger | **Mostly fixed for the round-7 corpus** | P `p7_x0_hidden_need`: 5 of 8 hidden-need answers ("It must be LED.", "I need an LED bulb.", "LED, not halogen.", "LED only, I do not want halogen.", "LED, please.") buy `L02` in 8 steps with 2 messages. The other three still ask a withdrawal question and stop if it is declined: see X0-A2. P `p7_supersede`: "Sounds good, go ahead." and "Yes, that's fine." buy. P `p7_e2e_suite`: "It must be LED." plus a budget cut buys `L04`. |
| X0-N2 value-bearing confirmations | **Fixed** | P `p7_x0_revision_replies`: "Yes, 80." gives budget 80 and "Yes, blue." gives blue. "No, keep it.", "No, keep it as it is.", "No, keep the current budget.", "No, keep it red.", "No, leave it at 100." and "No, stay at 100." all resolve. See X0-A2 for the one left. |
| X0-N3 price rise after approval | **Fixed** | P `p7_e2e_recovery`: buys `L02` in 10 steps with 3 messages. |
| X0-N4 "Yeah, that's the one." on TF6 | **Fixed** | P `p7_e2e_tf6`: buys beige in 12 steps. |
| X0-N5 planner calls | Fixed in these traces | 1.11–1.12 calls per step, against 2.2–2.7 before. |
| Reply grammar | 21/21 round-7 wordings | P `p7_reply_forms`, against 15/21 in round 7. Fresh wording: see X0-A1. |

**New findings in X0:**

1. **X0-A1. The reply reader is a phrase list fitted to the round-7 wordings.**
   **High · P `r8_x4`, `r8_x5`, `r8_x3` · C `agent.py:24-53`**
   - `_reply_polarity` full-matches a list of endings ("that works for me", "that's fine", "i confirm", "that's within my budget", …).
   - It returns "unresolved" for all 8 fresh approvals, for example "Perfect, please buy it.", "Sure thing, go for it!" and "Yep, that works. Thanks for checking!".
   - It also returns "unresolved" for all 4 fresh rejections ("Hmm, no thanks.", "I'd rather not, sorry.", …).
   - In the suite world, with a planner that proposes the purchase, X0 **buys in none of the 8 cases**.
   - In the CartWorld fixture it asks "Do you withdraw this unresolved condition: Perfect, please buy it?".
   - Real conditions are still caught: 8 of 8 fresh requirements block.
   - **Fix:**
     - decide approval and refusal from the planner's interpretation of the reply, checked against the exact source span;
     - keep the deterministic reader only as a veto for negation, conditions and money;
     - never present an ordinary approval as a "condition".
2. **X0-A2. A budget reminder in a hidden-need answer still needs a withdrawal.**
   **Medium-Low · P `p7_x0_hidden_need`**
   - "Any bulb is fine, as long as it stays within my budget." restates the active budget. X0 still asks to withdraw it and doesn't buy if the shopper says "No, I still want that.".
   - "LED, but nothing too bright." and "No preference, I just need it to work." behave the same way. I accept your reading that those two may carry substantive content.
3. **X0-A3. "Nope, keep it at 100." still latches the revision and adds a condition.**
   **Low · P `p7_x0_revision_replies`**

## 4. X1 (`agent_v1.py`): status and findings

| Round-7 ID | Status | Evidence |
|---|---|---|
| X1-N1 residual ledger | **Fixed** | P `p7_x1_residual`: split "LED. I'd also prefer a USB power source.", "LED, please. And keep it within my budget." and "Sure! I need LED, thanks." buy `L02` in 8 steps with 2 messages. |
| X1-N2 negated revisions | **Fixed** | P `p7_x1_polarity`: all 19 method-level cases are refused, including "Don't drop…", "Black rather than white." and "Don't raise my budget…". P `p7_x1_polarity_e2e2`: the "don't drop the black requirement" path no longer buys. "Black rather than white." no longer buys white. |
| X1-N3 approval length | **Fixed** | P `p7_x1_msglen`: a 78-character compact form; buys at `maxLength` 60 and 100. |
| X1-N4 named-kind messages | **Fixed** | P `p7_e2e_suite`, `p7_e2e_recovery`: a named revision buys `L04`, a stockout buys `L04` and a price rise buys `L02`, all within 3 messages. |
| X1-N5 nulls | **As designed** | P `p7_x1_nulls`: null `profile`, `members` and `dispositions` buy. Null `updates` stops at step 7. Null `goals.*` still gives 0 steps, which is the stated typed-repair boundary. |
| X1-N5 TF6 affirmation | **Fixed** | P `p7_e2e_tf6` |
| Fuzz | Clean | P `p7_x1_fuzz_newkeys`: 0 escapes and 0 wrong purchases in 300 runs. |

**New findings in X1:**

1. **X1-A1. `sentence_vote` is fitted to the round-7 wordings.**
   **High · P `r8_x4`, `r8_x5`**
   - It accepts 21 of 21 round-7 forms, but 0 of 8 fresh approvals and 0 of 4 fresh rejections.
   - End to end in the suite world it buys in none of the 8 approval cases, for both the generic and the named kind.
   - **Fix:** as for X0-A1, in X1's own reducer terms.
2. **X1-A2. An entailed negative counts as unrepresented.**
   **Low · P `p7_x1_residual`**
   - "LED only, I do not want halogen.", quoted whole as the LED rule, now stops; round 7 bought.
   - "Not halogen" follows from "LED only". This is the same class as multi's "I need it in steel, not plastic.".

## 5. X0 vs X1 on the same scenarios (round-7 result in brackets)

| Scenario | X0 | X1 |
|---|---|---|
| Recorded TF6 request, "at or below 459 PHP" | buys BL22B | buys BL22B |
| Round-7 approval wordings (21) | 21/21 (15/21) | 21/21 (14/21) |
| 8 fresh harmless approvals | **0/8** | **0/8** |
| 8 fresh unprovable requirements | 8/8 block | 8/8 block |
| Hidden need "It must be LED." | `L02`, 2 messages (blocked) | `L02` |
| Hidden need with a budget reminder | **withdrawal question** (same) | — |
| "Yes, 80." / "Yes, blue." | applied (latched) | — |
| Misread "don't drop the black requirement" | — | refused (bought white) |
| Misread "Black rather than white." | — | refused (bought white) |
| Price rise after approval, named kind | `L02` (none) | `L02` (none) |
| Approval text at `maxLength` 100 | fits | fits (too long) |
| "Yeah, that's the one." on TF6 | beige (stall) | beige (stall) |

## 6. Recommendation and fix order

1. **Both: the reply readers (X0-A1, X1-A1).** Fix them together with the multi family's word list, using one shared held-out corpus for acceptance but separate code.
2. **Both: remove the shared regular expressions** (§2.2).
3. X0's budget-reminder withdrawal and "Nope, keep it at 100."; X1's entailed negative.

**Keep X0 as the family's candidate.** It has no known wrong-purchase path in this review. X1 has caught up and is a sound alternative.

---

## Appendix: method and evidence

- **Targets.** The files in the header, checked byte-identical to their sources and to `miners/six-candidates.json`. The reviewed versions in the round-7 probes are still read from git at `f85f1bc`, and the current files are labelled "v4"/"v2" in those probes' output.
- **Probes.** They are in `notes/review-evidence/wesley-probes/round8-e139b4b/mixed/`:
  - the round-7 harness copies;
  - new: `r8_x3_natural_corpus` (CartWorld fixtures), `r8_x4_reply_forms` (method level) and `r8_x5_corpus_e2e` (suite world; the world's acceptance prefixes are widened so that its planner proposes the purchase after each corpus sentence);
  - `rerun-round7/` holds the round-7 probes run against these files.
- **Limits.**
  - The scripted planners decide when to re-ask, so the end-to-end counts depend on the harness. The method-level result (`r8_x4`) doesn't.
  - Nothing here measures live accuracy, score or server acceptance.
