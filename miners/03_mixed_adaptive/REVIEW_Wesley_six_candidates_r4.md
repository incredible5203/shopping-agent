# Review of the repaired six candidates, round 4, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Wesley)

| | X0 primary | X1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) = `implementations/mixed_adaptive/agent.py` | [`agent_v1.py`](agent_v1.py) = `implementations/mixed_adaptive/alternate.py` |
| Identity | `mixed_adaptive.orchestrator.v6`, 420,825 bytes, SHA-256 `170dc4a55bab…` | `mixed_adaptive.transaction_workflow.v4`, 140,179 bytes, `ef8634108f95…` |
| Delivery | [six-candidate-r3-remediation.md](../../notes/six-candidate-r3-remediation.md) and [its mixed record](../../notes/six-candidate-r3-remediation/mixed.md); sources `f745163`, delivery `06c1461` | |
| Previous review | [REVIEW_Wesley_six_candidates_r3.md](REVIEW_Wesley_six_candidates_r3.md), with the [round-9 reply](../../notes/wesley-six-candidate-r3-feedback-reply.md) | |
| Date | 2026-12-04 | |

**Method.**

- All 18 round-8 mixed probe scripts were rerun on the current files.
- New:
  - `r10_x1`: the held-out corpus in the repository's CartWorld fixtures;
  - `r10_x2`: the held-out corpus in the suite world, with a planner that proposes the purchase;
  - `r10_x3`: held-out hidden-need and no-preference answers, with an ideal planner that records the LED requirement from the whole answer.
- **P** = probe, **C** = code reading.

---

## 1. Summary

- **Every round-8 probe now passes in both files:**
  - the round-8 approvals buy, except the mismatched-price control, which correctly stays unresolved;
  - "Any bulb is fine…" and "Nope, keep it at 100." resolve;
  - X1's comma-joined LED/halogen rules are credited.
- **Still fixed:** all 19 negation guards, both price-rise and stockout recoveries, and the TF6 recovery with "Yeah, that's the one.".
- **The held-out corpus fails in both files (§2.3):**
  - **0/10** fresh approvals buy, in CartWorld and in the suite world;
  - **0/4** explained LED answers buy in X0 and in X1;
  - **0/4** fresh no-preference answers buy in X0.
  - Each X0 case turns into "Do you withdraw this unresolved condition: Lovely, yes please?" or "…: Doesn't matter to me?".
- **Cause.** X0 `_reply_frame` and X1's accounting contain patterns written for the round-8 sentences.
- **Still safe:** every unprovable requirement blocks, and no rejected item is bought.
- **"cheaper than"** wasn't tested here. The pair's strict check excludes "or below" and has no "cheaper than" entry either, so it is worth a check.
- **Recommendation:** keep **X0**. The reply readers are the item to fix before submission.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** The six files match `miners/six-candidates.json` and their sources, frozen at `f745163`, with build inputs at `8adfae7` and delivery at `06c1461`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v6` | `4a2ac368be02…` | `obligation_graph.v4` | `ff804f77ae8e…` |
  | Multi | `constraint_table.v6` | `4399cbb8638b…` | `basket_frontier.v4` | `468fe996ce97…` |
  | Mixed | `orchestrator.v6` | `170dc4a55bab…` | `transaction_workflow.v4` | `ef8634108f95…` |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **3,786 passed**, no failures.
- **Documents read.** [wesley-six-candidate-r3-reply-assessment.md](../../notes/wesley-six-candidate-r3-reply-assessment.md), [six-candidate-r3-remediation.md](../../notes/six-candidate-r3-remediation.md) and the family records.
- **Working tree.** Nothing in the repository changed except these review files and the probe folder.

### 2.2 Independence (ORO structural rule)

| Pair | Structural Jaccard, round 8 → now | Prompt 7-word Jaccard, round 8 → now | Identical 60+-character constants, round 8 → now |
|---|---|---|---|
| S0/S1 | 0.030 → 0.030 | 0.047 → 0.032 | 10 → 9 |
| M0/M1 | 0.042 → **0.046** | 0.079 → 0.042 | 13 → 11, plus 7 identical normalised helpers |
| X0/X1 | 0.011 → 0.013 | 0.005 → 0.010 | 6 → 6 |

- Cross-family pairs stay at or below 0.015.
- The highest containment in the 333 archived winner sources is **4.2%**.
- As agreed last round, these are review signals, not a measure of acceptance.

### 2.3 The held-out corpus

Last round I proposed a fresh natural-reply corpus, kept away from the implementation until the sources were frozen. You agreed. I wrote it after the sources were frozen; it is `heldout10.py` in the probe folder, published with this review. None of its sentences appears in rounds 7–9 or in the repository tests.

**Results:**

| Group | Single S0/S1 | Multi M0/M1 | Mixed X0/X1 |
|---|---|---|---|
| A. 10 fresh harmless approvals | **10/10 buy** in all three model modes | **0/10** | **0/10** (CartWorld and suite world) |
| B. 10 approvals with an unprovable requirement | 10/10 block with labels. **9/10** when the model omits or mislabels the requirement | 10/10 block | 10/10 block |
| C. 5 pure rejections | 5/5 move to the other item | 0/5 move on, but stay safe | safe, no purchase |
| Explained property answers ("Wi-Fi 6, since we stream a lot…" / "LED — I'm trying to save energy.") | correct in the plain and TF6-variant worlds | — | **X0 0/4 and X1 0/4**: each asks to "withdraw" the answer or stops |
| Fresh no-preference answers ("Doesn't matter to me.", "Any type works.", …) | correct | — | **X0 0/4** (X1 not testable in my world) |
| Explained fact answers ("No, steel isn't a plastic at all.", …) | — | **0/4** in both shapes | — |
| Refusal plus need, 4 new phrasings | — | 2/4 | — |

**The same probes from round 8 now all pass in every family.** In multi and mixed they pass because of patterns written for those exact sentences:

- M0 `discourse_only` (`agent.py:200-237`), M1 `conversational` (`agent_v1.py:178-200`), X0 `_reply_frame` (`agent.py:97-125`) and X1 (`agent_v1.py:1287-1289`, `1317-1318`) all contain patterns such as:
  - `trust your (pick|choice|judgment)`;
  - `thanks for (checking|asking …)`;
  - `it is a … (present|gift) for my …`;
  - `I've been looking for one of these for (ages|…)`;
  - `<N> <unit> is fine`;
  - `sure( thing)?`, `go (ahead|for it)`, and a lead-word list with `perfect|alright|yep`.
- Each matches one sentence from my round-8 `r8_m3` and `r8_x3` corpus ("I trust your pick", "Thanks for checking", "it's a birthday present for my niece", "I've been looking for one of these for ages", "Yes, 30 credits is fine.", "Sure thing, go for it!").
- M0's docstring says this grammar recognises "speech acts, not a bag of permitted product words". In practice it is a list of the sentences we published.

I'm not claiming intent; the effect is what matters. The single family generalises because its approval and refusal reading starts from the interpreter's answer. Multi and mixed don't, because a reply passes their deterministic checks only if every clause matches a known pattern, and otherwise it becomes an unresolved "requirement" or "condition".

**Fix, in each architecture's own terms:**

- Approval and refusal should come from the typed answer the reply interpretation already returns, bound to the exact proposal, payable and unit. You already accept a literal "Yes.".
- The deterministic layer should only veto: requirement verbs, negation, money operators, and delivery, warranty or wrapping content.
- A clause that matches no veto and is labelled neutral or answer by a source-aligned label is accounted for. One that matches a veto stays pending, whatever its label.

That keeps every safety control we've agreed on, including the dishonest-neutral case, without needing a phrase for each sentence.

### 2.4 "cheaper than N" is read as inclusive

**Wrong purchase · S0, S1, M0, M1 · P `r10_s2`, `r10_m4`**

- The new operator lists don't include "cheaper than". With "headphones cheaper than 459 PHP":
  - both single files buy the 459 item;
  - both multi files buy the 459 red BL22B `h1-r` instead of the 399 red QX9.
- The other 9 held-out inclusive phrases buy correctly at 459, and "less than", "strictly below" and "under" exclude it.
- "less than or equal to 459" is correct only because it fails to match "less than 459".
- Code locations:
  - S0 `money_operators` (`agent.py:2104-2120`);
  - S1 `monetary_comparisons` (`agent_v1.py:1486-1510`);
  - M0 `bound_strictness` (`agent.py:127-139`);
  - M1 `money_operator` (`agent_v1.py:95-105`).
- **Fix:** add "cheaper than", "lower than" and "beneath" to the strict operators. Give "less than or equal to", "not more than", "no higher than" and "maximum" an explicit inclusive entry, not an accidental non-match.

### 2.5 Confirmed fixed across the families

- **"at or below"** buys at equality in all four agents; the recorded TF6 world buys the red BL22B.
- **The round-8 natural corpus passes everywhere:**
  - single 8/8 approvals, and all requirements block in all three model modes;
  - multi 8/8 approvals and 8/8 requirements;
  - mixed buys 7 of 8 in the suite world, the eighth being the mismatched-price control, which correctly stays unresolved.
- **Q03 fact answers** pass in all 12 styles in both multi files, including short names and pronouns.
- **Refusal plus need** (`r8_m2`) passes all four phrasings in both multi files.
- **Your additional findings:**
  - S1 now moves to `w2` after a definite refusal (`q09`);
  - M1 picks the safe `m1` when `m6` could dominate `m3` (`q07` c);
  - the TF6 fallback buys the top tier when it is available (`q12b`);
  - the X1 negative-clause union, the X0 "Any bulb is fine" fix and the price-rise recovery all hold.
- **No outcome got worse** in the 67 rerun round-8 probe scripts (a mechanical comparison of their outcome lines).

---
## 3. X0 (`agent.py`): status and findings

| Round-8 ID | Status | Evidence |
|---|---|---|
| X0-A1 reply reader | **Replaced by sentence patterns; still open** | P `r8_x3`, `r8_x5`: the round-8 approvals buy. P `r10_x1`, `r10_x2`: 0/10 held-out approvals buy. See X0-B1. |
| X0-A2 "Any bulb is fine" | **Fixed for that wording** | P `p7_x0_hidden_need`: buys `L01`. Held-out no-preference wording fails: see X0-B2. |
| X0-A3 "Nope, keep it at 100." | **Fixed** | P `p7_x0_revision_replies`: no pending item and no condition left. |
| Recoveries, TF6, revision values | Still fixed | P `p7_e2e_recovery`, `p7_e2e_tf6`, `p7_x0_revision_replies` |

**New findings in X0:**

1. **X0-B1. Approvals are recognised only for listed sentences.**
   **High · P `r10_x1`, `r10_x2` · C `agent.py:97-125`**
   - `_reply_frame` returns "yes" only for a fixed assent and command grammar. It treats context as neutral only for the round-8 sentences ("thanks for checking", "I trust your pick", "looking for one of these for ages", "a … present for my …").
   - Every held-out approval becomes "Do you withdraw this unresolved condition: …?":
     - "Lovely, yes please.", "Okay, let's do it." and "Great choice, please purchase it." are examples;
     - "Nah, not that one, thanks." is turned into a "condition" in the same way.
   - No purchase follows in either world.
   - **Fix:** as in §2.3.
2. **X0-B2. Explained property answers and fresh no-preference answers become "conditions".**
   **High · P `r10_x3`**
   - The planner records LED, quoted from the whole answer, for each of:
     - "LED — I'm trying to save energy.";
     - "Definitely LED, halogen gets too hot.";
     - "I'd go with LED please.";
     - "An LED one, thanks.".
   - X0 still asks to withdraw each answer, and stops when the shopper keeps it.
   - "Doesn't matter to me.", "Any type works.", "I'm easy on that." and "No strong feelings either way." are recorded as no preference, and still get the withdrawal question.
   - Round 8's "It must be LED." and "Any bulb is fine." pass.
   - **Fix:** an answer to a property question is accounted for by its committed requirement or by a no-preference result. A remaining clause is pending only if it trips a requirement or negation veto. "I'm trying to save energy" doesn't.

## 4. X1 (`agent_v1.py`): status and findings

| Round-8 ID | Status | Evidence |
|---|---|---|
| X1-A1 reply reader | **Replaced by sentence patterns; still open** | Same as X0-A1 |
| X1-A2 committed negative clause | **Fixed** | P `p7_x1_residual`: "LED only, I do not want halogen." buys `L02` in every quoting mode. |
| Negation, length, named-kind recovery | Still fixed | P `p7_x1_polarity` (all 19 refused), `p7_x1_msglen`, `p7_e2e_recovery` |

**New findings in X1:**

1. **X1-B1. Approvals are recognised only for listed sentences.**
   **High · P `r10_x1`, `r10_x2` · C `agent_v1.py:1287-1289`, `1317-1318`**
   - 0/10 held-out approvals buy, in CartWorld and in the suite world, for both the generic and the named kind.
2. **X1-B2. Explained property answers block.**
   **High · P `r10_x3`**
   - The same four LED answers, quoted whole for the LED rule, don't buy. This is the form that bought for "It must be LED." in round 8.
   - The held-out no-preference answers couldn't be tested on X1: my X1 world doesn't emit a no-preference disposition.

## 5. X0 vs X1 (round-8 result in brackets)

| Scenario | X0 | X1 |
|---|---|---|
| Round-8 approvals | buy (0/8) | buy (0/8) |
| **Held-out approvals** | **0/10** | **0/10** |
| Held-out unprovable requirements | 10/10 block | 10/10 block |
| Held-out rejections | safe | safe |
| **Held-out explained LED answers** | **0/4** | **0/4** |
| **Held-out no-preference answers** | **0/4** | not testable |
| Negation guards | — | 19/19 refused |
| Recoveries and TF6 | correct | correct |

## 6. Recommendation and fix order

1. **Both: approval and property-answer reading (B1, B2),** with the multi family's same change. Each architecture keeps its own code.
2. **Both:** add "cheaper than" to the strict operators and test it.

**Keep X0 as the family's candidate.** No wrong purchase was found in either file. Their weakness is completing after ordinary replies.

---

## Appendix: method and evidence

- **Probes.** They are in `notes/review-evidence/wesley-probes/round10-06c1461/mixed/`:
  - the round-8 copies;
  - `r10_x1_heldout_cartworld`, `r10_x2_heldout_suite` and `r10_x3_heldout_hidden`.
  - The corpus is `../heldout10.py`.
- **Limits.**
  - The scripted planners decide when to re-ask, so the end-to-end counts depend on the harness. The X0 withdrawal questions and the round-8 contrast don't.
  - The probes don't measure live accuracy or score.
