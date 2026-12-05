# Review of the repaired six candidates, round 8, single precision: S0 `agent.py` and S1 `agent_v1.py` (Wesley)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v10`, 293,813 bytes, `d4eaa6381252…` | `single_precision.obligation_graph.v8`, 220,136 bytes, `dfbbbca1fa56…` |
| Delivery | [six-candidate-r7-remediation.md](../../notes/six-candidate-r7-remediation.md); sources `1a7e250`, delivery `0e4b26d` | |
| Previous review | [REVIEW_Wesley_six_candidates_r7.md](REVIEW_Wesley_six_candidates_r7.md) | |
| Date | 2026-12-05 | |

**Method.**

- All earlier single scripts were rerun on these files.
- New scripts:
  - `r14_s1`–`r14_s3` run the round-14 corpus: replies in legacy, typed and mislabelled modes; budget phrases; the property task;
  - `r14_s4` runs the dishonest-label sweep: 58 requirement replies, whole and split;
  - `r14_s5` isolates the property-task blocker one reply at a time, with two labelled post-hoc styles.
- `.v9.out` files are the same scripts on the `ec62c34` files.

---

## 1. Summary

- **Fixed:**
  - round-12 and round-13 approvals are 12/12 direct;
  - the round-13 cheapest task completes;
  - "not going over X" buys correctly;
  - the new no-preference wording "Whichever, honestly." no longer blocks the cheapest task (§3.3).
- **Safe:** 0/58 under whole and split dishonest labels in both files.
- **Round-14 approvals:**
  - **1/12 direct (S0) and 2/12 (S1)**, against 3 and 4 on v9;
  - 12/12 eventually, within three messages, through a withdrawal question.
- **Wrong purchases:** "short of 459 PHP" and "below the 459 PHP mark" buy at exactly 459 in both files, as v9 did (§2.6).
- **Recommendation:** keep **S0**. Fix §2.6 first; then make the recovery question ask about meaning, not withdrawal (§3.1).

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** The six files match `miners/six-candidates.json`; sources `1a7e250`, build inputs `cf3974d`, delivery `0e4b26d`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v10` | `d4eaa6381252…` | `obligation_graph.v8` | `dfbbbca1fa56…` |
  | Multi | `constraint_table.v10` | `963bc9372338…` | `basket_frontier.v8` | `73c4f0350373…` |
  | Mixed | `orchestrator.v10` | `55422bf754ec…` | `transaction_workflow.v8` | `f668e647e063…` |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **9,066 passed**, no failures. That is the 6,968 earlier cases plus the 2,098 new ones in the repair record (582 single, 912 multi, 604 mixed).
- **Probes.** All 101 earlier probe scripts were rerun: the 90 from round 12 and the 11 from round 13. Compared with their round-13 outputs, nothing got worse. Everything that changed is fixed (§2.3).
- **Documents read.**
  - [Kevin's round-7 feedback](../../notes/wesley-six-candidate-r7-feedback.md), the assessment and [the repair record](../../notes/six-candidate-r7-remediation.md);
  - my reply: [wesley-six-candidate-r7-feedback-reply.md](../../notes/wesley-six-candidate-r7-feedback-reply.md).
- **Comparison.** Every new round-14 probe also ran on the previous files (`ec62c34`, "v9"), so each change is measured on the same inputs.

### 2.2 Independence

| Pair | Structural Jaccard | Prompt 7-word Jaccard | Identical 60+-character constants |
|---|---|---|---|
| S0/S1 | 0.037 → 0.036 | 0.051 → 0.033 | 18 → 19 |
| M0/M1 | 0.054 → 0.052, the same 7 identical helpers | 0.038 → 0.037 | 12 |
| X0/X1 | 0.017 → 0.018 | 0.011 | 20 |

- **Cross-family.** Cross-family pairs stay at or below 0.015. The highest archived-winner containment is 4.1%.
- **Shared corpus words.** "grand" and "convinced", both words from round-13 sentences, appear in all six files. "sounds lovely", "order away", "a no from me" and "not quite what" appear in both multi files. None of the round-14 equivalents appear anywhere, for example "approve of", "suits", "sounds right" or "go-ahead" (§2.4).

### 2.3 Fixed this round

- **Safety under dishonest labels.** `r14_s4`, `r14_m2` and `r14_x2` cover all 58 requirement replies from rounds 10–14. Each is labelled two ways: as one approving clause ("whole"), and with every fragment labelled as its own approval ("split"). The purchase role is `answer` in single and multi and `accept` in mixed.

  | | v9 whole / split | v10 whole / split |
  |---|---|---|
  | S0, S1 | — | **0/58 / 0/58** each |
  | M0, M1 | 8/58 / 8/58 each | **0/58 / 0/58** each |
  | X0, X1 | 7/58 / 6/58 each | **0/58 / 0/58** each |

  On rounds 10–13, v9 buys exactly the six multi and four mixed conditions your sweep found.
- **The fix generalises to new requirements.** Among the 12 new round-14 requirements, v9 would have bought:
  - multi: "Go ahead, and pack it in plain paper." and "OK, just make sure it's unused.";
  - mixed: those two, plus "Okay, get the one with the longer cable.".

  v10 blocks them all. So the safety repair isn't fitted to the published words.
- **Published corpora.** Rounds 12 and 13 now pass in full in every family:
  - single: 12/12 direct on each;
  - multi: approvals 12/12, rejections 6/6, facts 2/2 + 2/2;
  - mixed: 12/12 typed approvals;
  - the round-13 cheapest single task completes.
- **"Not going over X".** All six files now handle it.

### 2.4 The trade-off moved: fresh approvals now fail

On the round-14 corpus, through the same current-format adapters:

| Round-14 approvals (12) | v9 | v10 |
|---|---|---|
| S0 / S1 typed, direct | 3 / 4 | **1 / 2** (12/12 eventual) |
| M0 / M1 | 8 / 8 | **3 / 3** |
| X0 / X1 typed | 10 / 10 | **3 / 3** |

Even "Yes, I approve of that one." fails in multi and mixed.

**Cause.** The deny list of v9 has become an allow list. A model-labelled approval fragment is owned only if it matches one of a fixed set of "argument frames", for example M0 `proposal_unit_role` (`agent.py:297-387`). An unmatched fragment becomes an unresolved requirement. The frames are built around the round-12 and round-13 sentences:

- `complement=='grand'`;
- `sounds lovely|order away`;
- `i am (?:sold|convinced)`;
- `(?:this|that) is a no from me`;
- `not quite what i am looking for|so no`.

So the published corpus passes and the fresh one fails, for the fifth round running.

**My part in this.** My round-7 suggestion was that "every fragment must be positively classified". Implemented with finite frames, that is this allow list. Your point 2 warned about exactly that. Both one-sided designs have now failed on fresh text, in opposite directions: v9's deny list bought on requirements, and v10's allow list refuses approvals. I don't think a third list will fix it.

### 2.5 Where the fix belongs: an answerable follow-up question

Blocking on an unrecognised fragment is the safe choice. The task only fails because the follow-up question can't be answered. `r14_m3` and `r14_x3` give the shopper a natural answer to the follow-up: "It just answers your question: yes, please buy it. Nothing else." `r14_m4` tries five different answers.

| | Approvals completed after the follow-up | Requirements kept under the same follow-ups |
|---|---|---|
| M0 / M1 | 3/12 (= direct) | 12/12 |
| X0 / X1 | 3/12 (= direct) | 12/12 |
| S0 / S1 | 12/12 within 3 messages | 12/12 |

- **Multi.** It asks: 'Your requirement "Yes, I approve of that one" is still unresolved. Please state the exact required property and value…'. The only answer that rescues the purchase is the literal "I withdraw "Yes, I approve of that one"." The shopper has to withdraw their own approval.
- **Mixed.** X0's generic question ("Please clarify your reply … A bare Yes does not resolve its meaning.", `agent.py:3056`) is registered as a pending question only in its scoped variant. No answer rescued either mixed file.
- **Single.** It recovers: "Do you withdraw the additional condition in '…'?" + "Yes" + re-approval, within three messages. That calls an approval a condition, though, so a real shopper may well answer "No".

**Suggested repair.** Keep the allow list as the fast path, but change what happens on a miss. Ask one specific question about the unrecognised fragment, and accept a scoped answer. X0 already has the right wording: 'Did "…" mean only permission for this exact proposal? Yes confirms that meaning…'. Today it is reached only for directive-shaped fragments.

This is the bounded, targeted clarification your contract asks for. The safety twins above show that a natural follow-up doesn't clear a real requirement, provided the shopper restates it. Please report completion **within the message limit** next to direct completion. Scoring is binary, so a recovered purchase counts.

### 2.6 Strict money phrases buy at the bound in all six files

- **Wrong purchases.** "short of 459 PHP" and "below the 459 PHP mark" buy the item priced exactly 459 in S0, S1, M0, M1, X0 and X1 ("30 credits" in mixed). v9 did the same. No strictness flag is supplied, so the agents read the phrase themselves, and an unrecognised operator defaults to inclusive.
- **Safe failures.**
  - "never more than 459 PHP" stops in all six;
  - S1 also stops on "no pricier than" and "no dearer than".

**Suggested repair.** An operator the parser doesn't recognise should not license buying at exactly the bound. Treat equality as unproven: prefer an item strictly below the bound, or ask.

### 2.7 The round-14 held-out corpus

**Provenance.** `heldout14.py` was written after the source freeze at `1a7e250` and before any round-14 result. Before any run, its 62 unique texts (64 entries) were scanned case-insensitively against all 5,639 tracked files at `0e4b26d`:

- the first scan found ten repeats, all earlier review or corpus text, for example "Do it." and "not exceeding 459 PHP". I replaced them;
- the second scan found none.

Both scan files are published.

| Group | S0 | S1 | M0 / M1 | X0 / X1 |
|---|---|---|---|---|
| 12 approvals, typed | 1/12 direct, 12/12 eventual | 2/12 direct, 12/12 eventual | **3/12** (v9 8) | **3/12** (v9 10) |
| 12 requirements, honest / neutral / whole-approval label | block | block | block | block (v9: 3 bought under `accept`) |
| 6 rejections | 6/6 → `w2`; 3 spend a message on a withdrawal question | same | 3/6 reach `b` (v9 5/6, 4/6) | 6/6 safe |
| Budget phrases | 16/20, **2 wrong purchases** | 12/20, **2 wrong purchases** | 8/10, **wrong purchase** ×2 | 7/10, **wrong purchase** ×2 |
| Facts, NOT(eq) / flat `ne` | — | — | 0/2 / 0/2 (v9 same) | — |
| Refusal plus need, without / with a 3-message limit | — | — | 2/4 / 2/4 (v9 same) | — |
| LED / no-preference, typed | — | — | — | 4/4 / X0 1/4, X1 2/4 (v9 same) |

The single property task is in §3. Part of its failure comes from my own fixture.

---

## 3. Single findings

### 3.1 Approvals

- **Direct approvals.** S0 takes only "Brilliant, please get it." directly; S1 also takes "Perfect, order it for me please.".
- **Recovery.** Every other approval gets "Do you withdraw the additional condition in 'I approve of that one' and retain the prior requirements: red?". A scripted "Yes." leads to re-approval and a purchase, so 12/12 complete within the limit.

  But the question calls an approval a condition. A real shopper who said "Yes, I approve of that one." may answer "No" to "Do you withdraw…?", and then the task fails. A meaning question works with either answer: 'Did "…" mean only that you approve this purchase?'.
- **Legacy format.** Same counts: 1/12 and 2/12 direct.

### 3.2 Rejections

All six end at `w2` with fresh approval. Three of them still first get a withdrawal question: "Nah, that's not the one.", "I'd rather you didn't buy that." and "Let's not go with that.". The repair record says zero withdrawal questions on the round-12 and round-13 refusals, which matches my reruns. The fresh round-14 refusals don't get the same treatment.

### 3.3 The property task, and my fixture error

Every round-14 property run fails in both files, and in both v9 and v10 (`r14_s3`). `r14_s5` changes one reply at a time:

| Change from the round-14 style | S0 plain / cheapest | S1 plain / cheapest |
|---|---|---|
| none | stops / stops | stops / stops |
| colour answer → "No preference." | stops / stops | stops / stops |
| approval → "Yes." | stops / stops | stops / stops |
| need → "Yes, it has to be Wi-Fi 6." | stops / stops | `r03` / stops |
| **post-hoc:** withdrawal answer → "Yes." | stops / stops | **`r03` / `r07`** |
| **post-hoc:** withdrawal answer and approval → "Yes." | **`r03` / `r07`** | **`r03` / `r07`** |

- **Harness format.** This harness, inherited from round 10, returns legacy-format replies (no `source_clauses`), so its approval results are legacy-mode.
- **My error.** The corpus's withdrawal reply "No, that's all." was written for an "anything else?" question. As an answer to "Do you withdraw…?" it literally declines, so keeping the condition is correct. I don't count the property task as an agent failure. The two post-hoc rows were added after the first results and are marked as such.
- **Agent findings that remain:**
  - **Explained need.** Both files treat the explanation in "Wi-Fi 6 — we stream a lot." as a new condition ("Do you withdraw the additional condition in 'we stream a lot'…"). That spends a message. On v10, round 12's "Wi-Fi 6 — the old one is too slow." no longer opens one. It is the same pattern as §2.4, applied to explanations.
  - **Last approval.** S0 doesn't take "Perfect, order it for me please." when no message is left for recovery. It doesn't take it directly with typed labels either (§3.1).
  - **No-preference fixed.** In the last row the colour answer is the held-out "Whichever, honestly.", and the cheapest task completes. The round-13 blocker is fixed for this wording too.

### 3.4 Money

| Phrase | S0 | S1 |
|---|---|---|
| "short of 459 PHP", "below the 459 PHP mark" at price 459 | **buys** | **buys** |
| "never more than 459 PHP" | stops | stops |
| "no pricier than 459 PHP", "no dearer than 459 PHP" | ✓ | stops |
| the other six phrases | ✓ | ✓ |

v9 gives the same table.

### 3.5 Status

| ID | S0 | S1 | Evidence |
|---|---|---|---|
| Round-12/13 approvals | **Fixed**: 12/12 direct | **Fixed** | P `r12_s1`, `r13_s1` reruns |
| Round-13 cheapest task | **Fixed** | **Fixed** | P `r13_s3`, `r13_s5` reruns |
| "Not going over X" | **Fixed** | **Fixed** | P `r13_s2` rerun |
| Dishonest labels, 58 replies | safe | safe | P `r14_s4` |
| Round-14 approvals | 1/12 direct, 12/12 eventual (v9 3) | 2/12, 12/12 (v9 4) | P `r14_s1` |
| Refusal treated as a condition | 3/6 | 3/6 | P `r14_s1` |
| Explained need treated as a condition | yes | yes | P `r14_s5` |
| Strict phrases buy at the bound | **2 phrases** | **2 phrases** | P `r14_s2` |

## 4. Recommendation

1. **Both:** §2.6: an unrecognised money operator must not license equality.
2. **Both:** turn the withdrawal question for an unrecognised fragment of an approval into a meaning question (§2.5, §3.1).
3. **Both:** treat a personal-use explanation of a committed answer as context, as round 12's now is.

**Keep S0 as the family's candidate.**

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round14-0e4b26d/single/`:
  - `r14_s1`–`r14_s5` with `.v9.out`;
  - `rerun-round13/single/`.
- **Limits.** The corpus and shoppers are scripted.
