# Review of the repaired six candidates, round 7, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Wesley)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v9`, 268,398 bytes, `33d7f389c713…` | `multi_optimizer.basket_frontier.v7`, 183,751 bytes, `f649243a44b4…` |
| Delivery | [six-candidate-r6-remediation.md](../../notes/six-candidate-r6-remediation.md); sources `02b008e`, delivery `ec62c34` | |
| Previous review | [REVIEW_Wesley_six_candidates_r6.md](REVIEW_Wesley_six_candidates_r6.md) | |
| Date | 2026-12-05 | |

**Method.**

- All round-12 multi scripts were rerun on these files.
- New scripts:
  - `r13_m1` runs the round-13 corpus through Kevin's current-protocol adapter;
  - `r13_m2` labels each whole requirement reply as one `answer` clause with a valid `basis`/`response_to`, through `tests/test_multi_r4_remediation.interpreted(label='answer')`. Its `.v8.out` is the same script on the `6a2e845` files;
  - `r13_m3` runs one-word minimal pairs under the same label.

---

## 1. Summary

- **Fixed:**
  - the round-12 corpus passes in full: approvals 12/12, rejections 6/6, NOT(eq) 2/2, refusal plus need 4/4;
  - round-13 explained facts pass 4/4.
- **New wrong purchases.** Under a whole-reply `answer` label, both files buy on **4/13** requirement replies; v8 bought on 0/13. One unlisted synonym is enough: "as long as" for "provided", "has to" for "must", "send" for "ship", "please make it" for "I need" (§2.4).
- **Round-13 held-out corpus**, both files:
  - approvals **5/12**;
  - rejections 4/6 reach `b`;
  - refusal plus need 2/4;
  - "not going over 459 PHP" fails.
- **One deny list, both problems.** The list that lets the four requirements through also rejects harmless approval fragments (§3.1).
- **Recommendation:** keep **M0**, but the §2.4 repair comes first. These are wrong purchases.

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

## 3. Multi findings

### 3.1 Approvals rejected by the audit

Six of the seven failing approvals have an answer fragment that `bound_proposal_event` (M0) and `scoped_selection_record` (M1) reject. I called each function directly on the fragment, and both files give the same verdicts:

| Approval | Rejected fragment | Rule that rejects it |
|---|---|---|
| "Sure, go for that one, thanks!" | "go for that one" | `for that` with no personal pronoun (M0 `agent.py:324`) |
| "Absolutely, please proceed with that." | "please proceed with that" | `with that` with no personal pronoun |
| "Go ahead and order it, that's the one I want." | "that's the one I want" | "want" is on the requirement list |
| "Sounds lovely, I'll take that one." | "Sounds lovely" | no anchor word, not a particle |
| "That's fine by me. You can place the order." | "That's fine by me" | `that is …` treated as a property assertion |
| "Yeah, that's grand, get it." | "that's grand" | `that is …` treated as a property assertion |

In the seventh, "Yes, that one looks perfect for what I need — please go ahead.", both answer clauses pass. But the neutral clause "that one looks perfect for what I need" stays uncovered, and the run ends unresolved.

All of these are clauses the model bound to the live question. The audit is meant to catch requirement content, and none of them has any.

### 3.2 Rejections and refusal plus need

- **Rejections.** "Not quite what I'm looking for, so no." and "That's a no from me." stop with "unresolved request revisions" (M0) or "unresolved shopper update" (M1). The other four reach `b`.
- **Refusal plus need.** "No — I'd want the steel version." and "I'd prefer steel, so not this one." stop. "Not that one, it should be steel." and "No thanks; make it steel." buy `b`. The result is the same with and without the 3-message limit.

### 3.3 Status

| ID | M0 | M1 | Evidence |
|---|---|---|---|
| Round-12 corpus | **Fixed** (all groups) | **Fixed** | P `r12_m1` rerun |
| NOT(eq) facts | **Fixed**: round-12 2/2, round-13 2/2 | same | P `r12_m1`, `r13_m1` |
| Round-13 approvals | 5/12 | 5/12 | P `r13_m1` |
| Whole-reply label clears a requirement | **New: 4/13 bought** (v8 0/13) | same | P `r13_m2`, `r13_m3` |
| Refusal plus need, round 13 | 2/4 | 2/4 | P `r13_m1` |
| "Not going over X" | stops | stops ("lower limit") | P `r13_m1` |

## 4. Recommendation

1. **Both, first:** §2.4. A model-labelled span covers only fragments that are positively classified. Run every published requirement under the whole-reply label.
2. **Both:** the same change should recover most of §3.1, because a recognised act fragment no longer needs to avoid a word list.
3. **Both:** consume a neutral clause bound to the proposal, such as "that one looks perfect for what I need", unless it carries a value or a requirement.
4. **Both:** "not (going) over X" is an upper bound.

**Keep M0 as the family's candidate.** M1's audit is a close copy of M0's and fails on the same replies, so M1 is no fallback for §2.4.

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round13-ec62c34/multi/`:
  - `r13_m1` and its results;
  - `r13_m2` (with `.v8.out`);
  - `r13_m3`;
  - `rerun-round12/multi/`.
- **v8 copies.** The v8 comparison reads the `6a2e845` files from Git; see the README.
