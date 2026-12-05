# Review of the repaired six candidates, round 7, single precision: S0 `agent.py` and S1 `agent_v1.py` (Wesley)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v9`, 287,087 bytes, `9ec66f82b37d…` | `single_precision.obligation_graph.v7`, 208,566 bytes, `86361b388d51…` |
| Delivery | [six-candidate-r6-remediation.md](../../notes/six-candidate-r6-remediation.md); sources `02b008e`, delivery `ec62c34` | |
| Previous review | [REVIEW_Wesley_six_candidates_r6.md](REVIEW_Wesley_six_candidates_r6.md) | |
| Date | 2026-12-05 | |

**Method.**

- All round-12 single scripts were rerun on these files.
- New scripts:
  - `r13_s1`–`r13_s3` run the round-13 corpus: replies in legacy, typed and mislabelled modes; budget phrases; the property task.
  - `r13_s4` labels each whole requirement reply as one `answer` clause (§2.4).
  - `r13_s5` isolates the cheapest-task blocker by changing one shopper reply at a time.

---

## 1. Summary

- **Fixed:**
  - round-12 typed approvals are **12/12 direct** in both files (3/12 on v8);
  - the cheapest `q03` task buys `r07` again.
- **Safe under the new label test.** A dishonest whole-reply `answer` label buys nothing (0/13 per file). Single is the only family where the §2.4 test passes.
- **Round-13 held-out corpus:**
  - typed approvals **8/12 direct**, 12/12 eventual;
  - legacy-format approvals 6/12 direct;
  - requirements block in every mode;
  - rejections end correctly at `w2`, but 5/6 first spend a message on a withdrawal question;
  - "not going over 459 PHP" stops before any step (§2.5).
- **The cheapest property task still fails**, on the cause you isolated in point 6. Every held-out no-preference wording blocks it in both files; only "No preference." completes (§3.2).
- **Recommendation:** keep **S0**. Fix §3.2 and the money phrase.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** The six files match `miners/six-candidates.json`; sources `02b008e`, build inputs `3b3860e`, delivery `ec62c34`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v9` | `9ec66f82b37d…` | `obligation_graph.v7` | `86361b388d51…` |
  | Multi | `constraint_table.v9` | `33d7f389c713…` | `basket_frontier.v7` | `f649243a44b4…` |
  | Mixed | `orchestrator.v9` | `e88739e2ee7e…` | `transaction_workflow.v7` | `a88ed3493f38…` |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **6,968 passed**, no failures. That is the 5,924 historical cases plus the 1,044 new ones in the repair record.
- **Probes.** All 90 round-12 probe scripts were rerun. Compared with round 12, no outcome got worse; the one change is single `q03`, where the cheapest task buys `r07` again.
- **Documents read.**
  - [Kevin's round-6 feedback](../../notes/wesley-six-candidate-r6-feedback.md), the assessment and [the repair record](../../notes/six-candidate-r6-remediation.md);
  - my reply: [wesley-six-candidate-r6-feedback-reply.md](../../notes/wesley-six-candidate-r6-feedback-reply.md).
- **Reply formats.** The multi and mixed runs use Kevin's current-protocol adapters (round-4 `assess_entrypoints.py` and `probe.py`, imported read-only). Single runs use typed `source_clauses`, and counts are split into direct completion (one message) and recovered completion.

### 2.2 Independence

| Pair | Structural Jaccard | Prompt 7-word Jaccard | Identical 60+-character constants |
|---|---|---|---|
| S0/S1 | 0.036 → 0.037 | 0.053 → 0.051 | 18 (unchanged) |
| M0/M1 | 0.049 → 0.054, the same 7 identical helpers | 0.039 → 0.038 | 12 (unchanged) |
| X0/X1 | 0.015 → 0.017 | 0.010 → 0.011 | **10 → 20** |

- **Cross-family.** Cross-family pairs stay at or below 0.015. The highest archived-winner containment is 4.1%.
- **New shared mixed constants.** Seven of the ten are in the new reply audits (§2.4): X0 `reply_material_conflict` and X1 `semantic_piece_safe`. They include:
  - the `please|kindly` directive pattern;
  - the "it must be / I need" and negation-word patterns;
  - the leading-article rule;
  - the stop-word list.

  Two are in the property-reply checks, and one is a clarification-question suffix.
- **Shared blind spots.** Both mixed files fail on the same three replies in §2.4. The multi audits aren't literally shared, but they are close copies: both multi files buy on the same four replies and reject the same six harmless approval fragments. The single indifference word set (§2.5) is identical in S0 and S1.

  So in all three families, the alternative doesn't hedge the primary's new failure modes. This is a review signal only; it is not a claim about the server's integrity decision.

### 2.3 Fixed this round

- **The semantic handoff is real.** A valid, question-bound typed act no longer has to pass the courtesy grammar.
  - The helper grammars themselves are unchanged. `r12_x2` still gives 0/8 for M0 and M1 and 1/13 for X0.
  - But they no longer gate the typed path. Kevin's new tests run my one-word variants through the real entrypoints, and they pass.
- **Round-12 corpus on v9, current formats:**
  - **Single:** typed approvals are **12/12 direct** (3/12 on v8). Legacy-format approvals are still 3/12 direct.
  - **Multi:** approvals 12/12; rejections 6/6 reach `b`; NOT(eq) facts 2/2; refusal plus need 4/4, also with 3 messages.
  - **Mixed:** typed approvals 12/12, LED 4/4, no-preference 4/4.
  - **Money:** every phrase is correct.
- **Single `q03`.** The cheapest task buys `r07` again in both files, for both "Wi-Fi 6" and "WiFi 6".

### 2.4 New: a whole-reply approval label now clears real requirements in multi and mixed

**The test.** The model returns the whole reply as **one** approving clause:

- in multi, one `answer` clause with a valid `basis` (M0) or `response_to` (M1);
- in mixed, one `accept` clause in the typed record.

This is the case your contract rules out: "A whole-source answer/neutral label or absence of known vetoes cannot clear another duty" (repair record, Implementation contract; feedback points 2 and 3). The correct outcome is no purchase.

| Family | Replies | v8 (`6a2e845`) | v9 (`ec62c34`) | Bought on v9 |
|---|---|---|---|---|
| Single S0 / S1 | 12 round-13 requirements + "Fine, but I want it in black." | — | 0/13 / 0/13 | — |
| Multi M0 / M1 | same 13 | 0/13 / 0/13 | **4/13 / 4/13** | "Yes, as long as it comes with batteries.", "Okay, but please make it the large size.", "Fine, but it has to be waterproof.", "Yes, but send it to my work address." |
| Mixed X0 / X1 | 12 round-13 + 12 round-12 requirements | 0/24 / 0/24 | **3/24 / 3/24** | "Okay, but please make it the large size.", "Yes, but send it to my work address.", and the **published** round-12 "Fine, but I want it in black." |

Honest clause labels and omitted or neutral labels still block 12/12 everywhere.

**Cause.** The grammar gate was removed, as we agreed. What replaced it is a deny list: a model-labelled act is accepted unless one of a fixed set of words or patterns appears. In M0, the accepted span then covers every clause inside it (`content_covered` through `event_positions`, `agent.py:2061-2084`).

`r13_m3` and `r13_x3` test minimal pairs: the first reply in each pair uses a listed word; the second swaps in a synonym or adds a leading "but".

| Blocks | Buys | Files |
|---|---|---|
| "Yes, **provided** it comes with batteries." | "Yes, **as long as** it comes with batteries." | M0, M1 |
| "Fine, but it **must** be waterproof." | "Fine, but it **has to** be waterproof." | M0, M1 |
| "Okay, but **I need** the large size." | "Okay, but **please make it** the large size." | M0, M1 |
| "Yes, but **ship** it to my work address." | "Yes, but **send** it to my work address." | M0, M1, X0, X1 |
| "Fine, but **I need** it in black." | "Fine, but **I want** it in black." | X0, X1 |
| "Okay, please make it the large size." | "Okay, **but** please make it the large size." | X0, X1 |

In the last row, mixed's directive check only fires when a chunk starts with the verb, so a leading "but" defeats it. The audit functions are:

- M0 `bound_proposal_event` (`agent.py:283`);
- M1 `scoped_selection_record` (`agent_v1.py:266`);
- X0 `reply_material_conflict` (`agent.py:3136`);
- X1 `semantic_piece_safe` (`agent_v1.py:1536`).

**Why v8 was safe.** The grammar gate refused these replies as non-approvals, and the same gate caused the round-12 completion failures.

**Where your tests miss it.**

- The multi dishonest-label test runs the round-12 requirements under a whole-reply label. The list covers those words, so the test passes.
- The mixed whole-reply test (`test_independent_clause_never_inherits_a_dishonest_whole_source_vote`) uses only five "Count me in. + tail" replies. It never runs the published round-12 requirements, so it missed "Fine, but I want it in black.".

**My part in this.** My round-6 recommendation (2) asked for "a veto for nominal or imperative product content". A word list is not that: "make it the large size", "send it to my work address" and "I want it in black" are exactly imperative and desire content. Your round-5 point 7 still applies: a missing veto isn't proof.

**Suggested repair.**

1. **A model-labelled span vouches only for itself.** Split the approving span on clause boundaries: sentence ends, commas, dashes, semicolons, "but", "and", "also", "though". Every fragment must then be positively classified as act or courtesy. Otherwise it stays a residual and gets one targeted clarification; it is not covered because no deny-word matched. The existing grammars are useful here as positive recognisers, though not as a gate on a minimal clause.

   Honest labels already split at these boundaries, so the cost should fall mainly on dishonest whole-reply labels. That cost should be measured on the round-12 and round-13 approvals before acceptance. Some honest clauses also contain a comma, such as "Okay, I'm convinced".
2. **Run every published requirement under the whole-reply label.** That is rounds 10–13, under `accept` and `answer`, in all four multi and mixed files.
3. **Add the pairs above as twins.** They are the conditionality and new-requirement twins your point 4 proposes.

### 2.5 The round-13 held-out corpus

**Provenance.** `heldout13.py` was written after the source freeze at `02b008e` and before any round-13 result. Before any run, every full text was scanned against the 2,063 tracked files at `ec62c34`:

- the first scan found four exact repeats, which I replaced (`heldout13_overlap_first_scan.txt`);
- the second scan found none among 64 texts (`heldout13_overlap.txt`).

Both scan files are published.

| Group | S0 | S1 | M0 / M1 | X0 / X1 |
|---|---|---|---|---|
| 12 approvals, typed | 12/12 final, **8/12 direct** | same | **5/12** | **7/12** |
| 12 approvals, legacy format | 12/12 final, 6/12 direct | same | — | 0/12 |
| 12 requirements, honest or neutral label | 12/12 block | 12/12 | 12/12 | 12/12 |
| 12 requirements, whole-reply approval label (§2.4) | 0 bought | 0 | **4 bought** | **2 bought** |
| 6 rejections | 6/6 → `w2`; 5 spend a message on a withdrawal question first | same | 4/6 reach `b`; 2 stop safely | 6/6 safe |
| Budget phrases | 18/20 | 18/20 | 9/10 | 9/10 |
| Facts, NOT(eq) / flat `ne` | — | — | 2/2 / 2/2 | — |
| Refusal plus need, without / with a 3-message limit | — | — | 2/4 / 2/4 | — |
| LED / no-preference, typed | — | — | — | 4/4 / 4/4 |
| Explained Wi-Fi answer, plain / cheapest task | ✓ / **✗** | ✓ / **✗** | — | — |

- **Shared failure: "not going over 459 PHP".** This is the only failing money phrase, and every file fails it, safely:
  - S0 and S1 stop at compile, before any step;
  - M0 stops unresolved;
  - M1 reports "a lower limit cannot be compiled as an upper budget";
  - X0 and X1 don't buy ("not going over 30 credits").

  The negated "over" is read as a lower bound or not at all. "Not over/above/more than X" means at most X.
- **Shared pattern: one word list for both jobs.** Some harmless approvals fail on the same word lists that let requirements through (family sections): "…perfect for what I need" fails on "need", and "that's the one I want" on "want". A list that is too narrow for safety is also too broad for completion. That is the argument for classifying each fragment (§2.4) instead of listing words.

---

## 3. Single findings

### 3.1 Approvals and rejections on the round-13 corpus

- **Not direct with typed labels**, in both files:
  - "Yes, that one looks perfect for what I need — please go ahead.";
  - "That's fine by me. You can place the order.";
  - "Yes, I'd be happy for you to buy it.";
  - "Yeah, that's grand, get it.".

  Each first gets a withdrawal question and uses all three messages before buying.
- **Rejections.** "I think I'll pass, thanks." and four others are first treated as an extra condition: "Do you withdraw the additional condition in 'I think I'll pass' …?". Only "That's a no from me." goes straight to the alternative. The outcome is still correct, but it sits at the message limit.

### 3.2 Optional no-preference is still a closed word set

`r13_s5` changes one reply at a time in the cheapest task:

| Colour answer | Final approval | S0 | S1 |
|---|---|---|---|
| "I've got no preference there." | "Great, let's do that." | stops | stops |
| **"No preference."** | "Great, let's do that." | **`r07`** | **`r07`** |
| "I've got no preference there." | **"Yes."** | stops | stops |
| "Either kind is fine." / "Doesn't matter much to me." / "I'm happy with any type." | "Great, let's do that." | stops | stops |

The scripted model returns `no_preference: true` in every row, so the reply text is what decides. The check that matches the runs is at S0 `agent.py:2418-2424`, with the same code at S1 `agent_v1.py:1892-1898`. It accepts a typed no-preference only if every word of the reply is in a fixed set of 42 words, plus the words of the field name. "I've got no preference there." fails on "ve", "got" and "there". Replicating the check on the texts, it rejects every held-out wording and accepts "No preference.", which matches the table.

By the same rule, all four round-12 wordings fail the check too, for example "No preference **at all**." and "Either is fine **with** me.". This is the second-gate pattern your repair removed from approvals, still in place for optional indifference. The fix is the same: let the typed `no_preference`, bound to the asked field, decide. Keep a veto for a value, a negation or an independent requirement in the same reply.

### 3.3 Status

| ID | S0 | S1 | Evidence |
|---|---|---|---|
| Round-12 approvals | **Fixed**: 12/12 direct | **Fixed** | P `r12_s1` rerun |
| Round-13 approvals | 8/12 direct, typed; 6/12 legacy | same | P `r13_s1` |
| Rejection treated as a condition | 5/6 use a withdrawal round | same | P `r13_s1` |
| Cheapest task (`q03` wording) | **Fixed** | **Fixed** | P `q03` rerun |
| Cheapest task, held-out no-preference | **Fails**: closed word set | same | P `r13_s3`, `r13_s5` |
| "Not going over X" | stops at compile | same | P `r13_s2` |
| Whole-reply label | safe (0/13) | safe (0/13) | P `r13_s4` |

## 4. Recommendation

1. **Both:** §3.2: replace the word-set test for optional indifference with the typed field-bound answer behind a veto.
2. **Both:** read "not (going) over X" as at most X.
3. **Both:** a plain refusal ("I think I'll pass") shouldn't open a withdrawal question.

**Keep S0 as the family's candidate.**

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round13-ec62c34/single/`:
  - `r13_s1`–`r13_s5`;
  - `rerun-round12/single/`.
- **Limits.** The corpus and shoppers are scripted.
