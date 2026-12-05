# Review of the repaired six candidates, round 7, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Wesley)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v9`, 448,769 bytes, `e88739e2ee7e…` | `mixed_adaptive.transaction_workflow.v7`, 169,768 bytes, `a88ed3493f38…` |
| Delivery | [six-candidate-r6-remediation.md](../../notes/six-candidate-r6-remediation.md); sources `02b008e`, delivery `ec62c34` | |
| Previous review | [REVIEW_Wesley_six_candidates_r6.md](REVIEW_Wesley_six_candidates_r6.md) | |
| Date | 2026-12-05 | |

**Method.**

- All round-12 mixed scripts were rerun on these files.
- New scripts:
  - `r13_x1` runs the round-13 corpus through Kevin's current-protocol mixed adapter, typed and legacy, with honest, `accept` and `neutral` requirement labels;
  - `r13_x2` labels each whole requirement reply from rounds 12 and 13 as one `accept` clause. Its `.v8.out` is the same script on the `6a2e845` files;
  - `r13_x3` runs minimal pairs under the same label.

---

## 1. Summary

- **Fixed:**
  - the round-12 corpus, typed, buys 12/12 approvals, 4/4 LED and 4/4 no-preference answers (2/12, 2/4 and 0/4 on v8);
  - round-13 LED and no-preference answers pass 4/4 and 4/4.
- **New wrong purchases.** Under a whole-reply `accept` label, both files buy on **3/24** requirement replies; v8 bought on 0/24. One of the three is the **published** round-12 "Fine, but I want it in black." (§2.4).
- **Round-13 held-out corpus**, both files:
  - typed approvals **7/12** (2/12 on the round-12 corpus last round);
  - rejections 6/6 safe;
  - money 9/10: "not going over 30 credits" fails.
- **Recommendation:** keep **X0**, but the §2.4 repair comes first. These are wrong purchases.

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

## 3. Mixed findings

### 3.1 The audit's blind spots

`reply_material_conflict` (X0) and `semantic_piece_safe` (X1) test a model-labelled act against a list of words and patterns. `r13_x3` shows where the list stops:

- **Leading "but".** The directive check `(?:please |kindly )?([a-z]+) (?:it|this|that)` only matches when a chunk starts with the verb. So "Okay, please make it the large size." blocks, but "Okay, **but** please make it the large size." buys.
- **"want".** "I need" is on the list and "I want" isn't. So "Fine, but I need it in black." blocks, but "Fine, but I want it in black." buys.
- **Delivery.** "ship" is on the list and "send it to my work address" isn't.

Seven of the ten 60+-character constants the two files newly share are in these two functions (§2.2), and both files fail on exactly the same replies.

### 3.2 Approvals the audit refuses

On the round-13 corpus, five typed approvals fail in both files. For four of them, X0's audit marks a harmless clause as a conflict:

| Approval | Clause marked as a conflict |
|---|---|
| "Yes, that one looks perfect for what I need — please go ahead." | "that one looks perfect for what I need" ("need") |
| "That's fine by me. You can place the order." | "That's fine by me" |
| "Go ahead and order it, that's the one I want." | "that's the one I want" |
| "Yeah, that's grand, get it." | "Yeah, that's grand" |

The fifth, "Yes, that works perfectly, thanks for finding it.", passes the audit for both clauses. It still ends at "Do you withdraw this unresolved condition: …".

### 3.3 Status

| ID | X0 | X1 | Evidence |
|---|---|---|---|
| Round-12 typed approvals / LED / no-preference | **Fixed**: 12/12, 4/4, 4/4 | **Fixed** | P `r12_x1` rerun |
| Round-13 typed approvals | 7/12 | 7/12 | P `r13_x1` |
| Round-13 LED / no-preference | 4/4 / 4/4 | 4/4 / 4/4 | P `r13_x1` |
| Whole-reply `accept` label clears a requirement | **New: 3/24 bought** (v8 0/24) | same | P `r13_x2`, `r13_x3` |
| "Not going over X" | no purchase | no purchase | P `r13_x1` |
| Legacy format | approvals 0/12; LED 2/4; no-preference 0/4 | approvals 0/12; LED 1/4; no-preference 1/4 | P `r13_x1` |

## 4. Recommendation

1. **Both, first:** §2.4. Add the whole round-12 and round-13 requirement sets to `test_independent_clause_never_inherits_a_dishonest_whole_source_vote`. Today it would have failed on the published "black" case.
2. **Both:** with per-fragment classification, the §3.2 clauses no longer have to dodge a word list.
3. **Both:** "not (going) over X" is an upper bound.

**Keep X0 as the family's candidate.** X1 shares the audit and its failures.

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round13-ec62c34/mixed/`:
  - `r13_x1` and its results;
  - `r13_x2` (with `.v8.out`);
  - `r13_x3`;
  - `rerun-round12/mixed/`.
- **Saved output.** Telemetry lines are stripped from the `r13_x2` and `r13_x3` outputs.
