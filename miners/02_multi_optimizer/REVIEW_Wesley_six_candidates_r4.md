# Review of the repaired six candidates, round 4, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Wesley)

| | M0 primary | M1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) = `implementations/multi_optimizer/agent.py` | [`agent_v1.py`](agent_v1.py) = `implementations/multi_optimizer/alternate.py` |
| Identity | `multi_optimizer.constraint_table.v6`, 247,945 bytes, SHA-256 `4399cbb8638b…` | `multi_optimizer.basket_frontier.v4`, 163,675 bytes, `468fe996ce97…` |
| Delivery | [six-candidate-r3-remediation.md](../../notes/six-candidate-r3-remediation.md) and [its multi record](../../notes/six-candidate-r3-remediation/multi.md); sources `f745163`, delivery `06c1461` | |
| Previous review | [REVIEW_Wesley_six_candidates_r3.md](REVIEW_Wesley_six_candidates_r3.md), with the [round-9 reply](../../notes/wesley-six-candidate-r3-feedback-reply.md) | |
| Date | 2026-12-04 | |

**Method.**

- All 20 round-8 multi probe scripts were rerun on the current files.
- New:
  - `r10_m1`: the held-out approvals, conditions and rejections;
  - `r10_m2`: held-out explained fact answers in the Q03 world;
  - `r10_m3`: held-out refusal-plus-need phrasings;
  - `r10_m4`: the held-out budget phrases on the recorded TF6 request.
- The scripted interpreter reads approvals as "yes" and omits any condition, so the outcomes isolate the agents' own accounting. **P** = probe, **C** = code reading.

---

## 1. Summary

- **Every round-8 probe now passes in both files:**
  - "at or below" buys the red BL22B;
  - 8/8 round-8 approvals buy and 8/8 requirements block;
  - all 12 Q03 fact-answer styles buy `b`, including short names;
  - all four `r8_m2` refusal-plus-need phrasings buy `b`;
  - the pin-cap reason is now explicit in the stop reason.
- **Also fixed, from your own findings:** M1 now picks a safe alternative when its first pick could be dominated, and the TF6 fallback buys the top tier when it is available.
- **The held-out corpus shows the reply grammar doesn't generalise (§2.3):**
  - **0/10** fresh approvals buy. "Lovely, yes please." becomes "Your requirement "Lovely, yes please" is still unresolved…";
  - **0/4** explained fact answers finish, for example "No, steel isn't a plastic at all.";
  - 2/4 new refusal-plus-need phrasings fail.
- **Cause.** The round-8 sentences pass because `discourse_only` (M0) and `conversational` (M1) now contain patterns written for each of them.
- **"cheaper than 459 PHP" buys the 459 item (§2.4).**
- **Recommendation:** keep **M0**. Before submission, replace the sentence patterns with answer-based approval plus a veto-only deterministic layer, as described in §2.3.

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
## 3. M0 (`agent.py`): status and findings

| Round-8 ID | Status | Evidence |
|---|---|---|
| M0-A1 "at or below" | **Fixed** | P `r8_m1`, `q12`: buys `h1-r`, and recovers to `h2-b` after a stockout. |
| M0-A2 word list | **Replaced by sentence patterns; still open** | P `r8_m3`: 8/8 round-8 approvals buy. P `r10_m1`: 0/10 held-out approvals buy. See M0-B1. |
| M0-A3 fact explanations | **Fixed for Q03 wordings only** | P `q03`: 12/12. P `r10_m2`: 0/4. See M0-B2. |
| M0-A4 refusal plus need | **Partly fixed** | P `r8_m2`: 4/4. P `r10_m3`: "No — I want a steel one instead." and "No, make it a steel one." buy; "Not this one; I'd like steel." and "Nope, it should be steel." stop. |
| M0-A5 pin-cap reason | **Fixed** | P `q10` b: the stop reason now includes `explicit_sonnet_pin_attempt_cap`. |
| Cart-only final total, Pareto, strict "under", oracle | Still fixed | P `q04`, `q07`, `q06`, `q08` (103 optimal, 17 correctly infeasible) |

**New findings in M0:**

1. **M0-B1. Approval and refusal are recognised only for listed sentences.**
   **High · P `r10_m1` · C `agent.py:200-237`**
   - `discourse_only` accepts a clause only if it matches one of its patterns. These include the round-8 sentences ("trust your pick", "thanks for …", "it is a … present for my …", "I've been looking for one of these for …", "`<N> <unit>` is fine") and a fixed lead-word list.
   - Results on the held-out corpus:
     - "Lovely, yes please.", "Okay, let's do it.", "Brilliant, please order it.", "Sounds great, please place the order." and six others all stop;
     - the scripted interpreter had already answered "yes" for each.
     - "No, I'll pass on that one." and four other pure rejections stay safe but don't move on to `b`.
   - **Fix:** as in §2.3. Take approval and refusal from the typed answer, bound to the proposal and payable. Keep the deterministic layer as a veto only.
2. **M0-B2. Explained fact answers outside the Q03 wordings block.**
   **High · P `r10_m2` · C `agent.py:185` (`fact_reply`) and `:200-237`**
   - These truthful answers become unresolved requirements, in both shapes:
     - "Yes, Tritan copolyester is a type of plastic." and "Yep, that's a plastic.";
     - "No, steel isn't a plastic at all." and "No, that's metal.";
     - "Yes — steel's a metal, not a plastic." and "Yes, it's metal.".
   - **Fix:** a clause in a reply to a fact question that states a fact about the asked listing, with the same polarity as the answer, is evidence for that atom. Contradictory polarity stays unresolved, as you specified.
3. **M0-B3. Two refusal-plus-need phrasings stop.**
   **Medium · P `r10_m3`**
   - "Not this one; I'd like steel." and "Nope, it should be steel." stop, both with and without a message limit.
4. **M0-B4. "cheaper than N" is inclusive.**
   **Medium-High, wrong purchase · P `r10_m4` · C `agent.py:127-139`**
   - Buys `h1-r` at 459 instead of `h3-r` (§2.4).

## 4. M1 (`agent_v1.py`): status and findings

| Round-8 ID | Status | Evidence |
|---|---|---|
| M1-A1 "at or below" | **Fixed** | P `r8_m1`: buys `h1-r`. |
| M1-A2 word list | **Replaced by sentence patterns; still open** | P `r8_m3` 8/8; P `r10_m1` 0/10 |
| M1-A3 fact explanations and short names | **Fixed for Q03 wordings only** | P `q03` 12/12; P `r10_m2` 0/4 |
| M1-A4 refusal plus need | Partly fixed | Same as M0 |
| Pareto alternative | **Fixed** | P `q07` c: buys the safe `m1`, where it previously stopped. |

**New findings in M1:**

1. **M1-B1. Approval and refusal are recognised only for listed sentences.**
   **High · P `r10_m1` · C `agent_v1.py:178-200`**
   - `conversational` has the same sentence patterns as M0 (§2.3).
2. **M1-B2. Explained fact answers outside the Q03 wordings block.**
   **High · P `r10_m2` · C `agent_v1.py:165`**
   - Example: "I still cannot establish unrepresented shopper clause from "No, it's a kind of plastic"…".
3. **M1-B3. Two refusal-plus-need phrasings stop.**
   **Medium · P `r10_m3`**
4. **M1-B4. "cheaper than N" is inclusive.**
   **Medium-High · P `r10_m4` · C `agent_v1.py:95-105`**

## 5. M0 vs M1 (round-8 result in brackets)

| Scenario | M0 | M1 |
|---|---|---|
| Recorded TF6 request, "at or below" | `h1-r` (`h3-r`) | `h1-r` (`h3-r`) |
| Round-8 approvals | 8/8 (0/8) | 8/8 (0/8) |
| **Held-out approvals** | **0/10** | **0/10** |
| Held-out unprovable requirements | 10/10 block | 10/10 block |
| Held-out pure rejections | safe, no move on | safe, no move on |
| Q03 fact answers | 12/12 (fails) | 12/12 (fails) |
| **Held-out fact answers (4 runs)** | **0/4** | **0/4** |
| "cheaper than 459 PHP" | **`h1-r` at 459** | **`h1-r` at 459** |
| Optimum oracle, 120 seeds | 103 optimal, 17 correctly infeasible | same |

## 6. Recommendation and fix order

1. **Both: approval, refusal and fact-answer reading (B1, B2).** The live shopper's wording won't match the listed sentences. In a 3-message task, every unrecognised approval costs the purchase.
2. **Both:** "cheaper than" (B4) and the two refusal phrasings (B3).

**Keep M0 as the family's candidate.** Its optimisation, cart cost, Pareto and budget handling are solid. Its weakness is entirely in reading ordinary replies.

---

## Appendix: method and evidence

- **Probes.** They are in `notes/review-evidence/wesley-probes/round10-06c1461/multi/`:
  - the round-8 copies;
  - `r10_m1_heldout_replies`, `r10_m2_heldout_facts`, `r10_m3_heldout_refusal_need` and `r10_m4_heldout_budget`.
  - The corpus is `../heldout10.py`.
- **Limits.** Replies are scripted. The probes don't measure live accuracy or score.
