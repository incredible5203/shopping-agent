# Review of the repaired six candidates, round 8, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Wesley)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v10`, 275,129 bytes, `963bc9372338…` | `multi_optimizer.basket_frontier.v8`, 190,352 bytes, `73c4f0350373…` |
| Delivery | [six-candidate-r7-remediation.md](../../notes/six-candidate-r7-remediation.md); sources `1a7e250`, delivery `0e4b26d` | |
| Previous review | [REVIEW_Wesley_six_candidates_r7.md](REVIEW_Wesley_six_candidates_r7.md) | |
| Date | 2026-12-05 | |

**Method.**

- All earlier multi scripts were rerun on these files.
- New scripts:
  - `r14_m1` runs the round-14 corpus through Kevin's current-protocol adapter;
  - `r14_m2` runs the dishonest-label sweep: 58 requirement replies, whole and split;
  - `r14_m3` gives a natural follow-up answer after a missed approval, with requirement twins;
  - `r14_m4` tries five follow-up answers on one missed approval.
- `.v9.out` files are the same scripts on the `ec62c34` files.

---

## 1. Summary

- **Fixed:**
  - no purchase on any of the 58 requirement replies under whole or split dishonest `answer` labels (v9: 8/58);
  - the round-12 and round-13 corpora pass in full;
  - "not going over X" is fixed.
- **Fresh approvals regressed:** **3/12** on round 14, against 8/12 on v9. "Yes, I approve of that one." is refused as an "unresolved requirement".
- **No working recovery.** After the follow-up question, only the literal "I withdraw "Yes, I approve of that one"." completes the purchase (§2.5).
- **Wrong purchases:** "short of 459 PHP" and "below the 459 PHP mark" buy `h1-r` at 459 instead of `h3-r` (§2.6).
- **Recommendation:** keep **M0**. Make the follow-up question answerable (§2.5), and fix §2.6.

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

## 3. Multi findings

### 3.1 Approvals

- **Direct approvals.** Three pass in both files: "Perfect, order it for me please.", "Right then, order that one." and "Brilliant, please get it.".
- **The other nine.** All get: 'Your requirement "…" is still unresolved. Please state the exact required property and value for unrepresented shopper clause, or explicitly withdraw that quoted requirement. A yes or no alone does not resolve it.' They include:
  - "Yes, I approve of that one.";
  - "Yes, you have my go-ahead.";
  - "Sure, that one suits me fine.";
  - "OK, sounds right to me. Purchase it.".

  M1 asks the equivalent "I still cannot establish unrepresented shopper clause…".
- **Cause.** None of these fragments matches an argument frame in `proposal_unit_role` (M0, `agent.py:297-387`). M1's frames are built around the same published phrases (§2.2, §2.4).

**Follow-up answers.** `r14_m4` tries five answers to that question after "Yes, I approve of that one.":

| Shopper's answer | M0 | M1 |
|---|---|---|
| "It just answers your question: yes, please buy it. Nothing else." | stops | stops |
| "There is no requirement. Please buy it." | stops | stops |
| "I withdraw "Yes, I approve of that one"." | **buys** | **buys** |
| "No." / "Yes." | stops | stops |

The requirement twins in `r14_m3` stay blocked (12/12) when the shopper restates the condition.

### 3.2 Rejections, facts and refusal plus need

- **Rejections.** "Nah, that's not the one.", "I'd rather you didn't buy that." and "Let's not go with that." stop on the same unresolved-requirement question; v9 reached `b` on more (5/6, 4/6). Nothing rejected is bought.
- **Facts.** All four round-14 explained answers fail in both files, as on v9. The explanations ("steel is not a plastic material", "that one is metal", "it is plastic, just a sturdier kind") become unresolved requirements.
- **Refusal plus need.** "No — steel is what I'm after." and "No, go with steel instead." stop, with and without the limit; v9 is the same. "Not this one; it has to be steel." and "I'll skip that — I need the steel one." buy `b`.

### 3.3 Status

| ID | M0 | M1 | Evidence |
|---|---|---|---|
| Whole-reply label clears a requirement | **Fixed**: 0/58 whole and split (v9 8/58) | **Fixed** | P `r14_m2`, `r13_m2`, `r13_m3` |
| Round-12/13 corpora | **Fixed**: all groups | **Fixed** | P `r12_m1`, `r13_m1` reruns |
| Round-14 approvals | **3/12** (v9 8/12) | **3/12** (v9 8/12) | P `r14_m1` |
| Recovery after a missed approval | only literal withdrawal | same | P `r14_m3`, `r14_m4` |
| Round-14 rejections reaching `b` | 3/6 (v9 5/6) | 3/6 (v9 4/6) | P `r14_m1` |
| Round-14 facts | 0/4 (v9 0/4) | same | P `r14_m1` |
| Strict phrases buy at the bound | **2 phrases** (v9 same) | same | P `r14_m1` |

## 4. Recommendation

1. **Both:** replace the unresolved-requirement question for a fragment of a model-labelled approval with a meaning question that accepts a scoped answer (§2.5). Keep requirement content blocked unless the shopper withdraws it explicitly.
2. **Both:** §2.6.
3. **Both:** the same recovery for fact explanations and refusals. An unrecognised explanation of a recognised Yes/No fact answer shouldn't become a requirement.

**Keep M0 as the family's candidate.** M1 shares the same frame vocabulary and the same failures.

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round14-0e4b26d/multi/`:
  - `r14_m1`–`r14_m4` with `.v9.out`;
  - `rerun-round13/multi/`.
