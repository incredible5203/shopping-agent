# Review of the repaired six candidates, round 4, single precision: S0 `agent.py` and S1 `agent_v1.py` (Wesley)

| | S0 primary | S1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) = `implementations/single_precision/agent.py` | [`agent_v1.py`](agent_v1.py) = `implementations/single_precision/alternate.py` |
| Identity | `single_precision.verification_fsm.v6`, 255,464 bytes, SHA-256 `4a2ac368be02…` | `single_precision.obligation_graph.v4`, 176,396 bytes, `ff804f77ae8e…` |
| Delivery | [six-candidate-r3-remediation.md](../../notes/six-candidate-r3-remediation.md) and [its single record](../../notes/six-candidate-r3-remediation/single.md); sources `f745163`, delivery `06c1461` | |
| Previous review | [REVIEW_Wesley_six_candidates_r3.md](REVIEW_Wesley_six_candidates_r3.md), with the [round-9 reply](../../notes/wesley-six-candidate-r3-feedback-reply.md) | |
| Date | 2026-12-04 | |

**Method.**

- All 29 round-8 single probe scripts were rerun on the current files.
- New:
  - `r10_s1`: the held-out approvals, conditions and rejections, in three model modes;
  - `r10_s2`: the held-out budget phrases on the recorded TF6 tools;
  - `r10_s3`: held-out property answers in the plain, TF6-parent and TF6-variant worlds.
- **P** = probe, **C** = code reading.

---

## 1. Summary

- **This family now generalises.** On the held-out corpus both files:
  - buy after 10 of 10 fresh approvals in every model mode;
  - move off the rejected item for 5 of 5 rejections;
  - handle an explained property answer ("Wi-Fi 6, since we stream a lot in the evenings.") and a fresh no-preference answer correctly in every world;
  - block 10 of 10 unprovable requirements when the model labels them.
- **Every round-8 finding is fixed:**
  - "at or below" buys at equality;
  - "needs to", "make sure" and em-dash clauses block in all modes;
  - the TF6 declarations work.
- **Two items remain:**
  1. **"Yes. I also need it to be gift-boxed." is bought** in both files when the model omits or mislabels the requirement. "also" slips through the cue pattern.
  2. **"cheaper than 459 PHP" buys at 459** (§2.4).
- **Recommendation:** keep **S0**. Both remaining fixes are small. This family's approach is the one to copy, each in its own code.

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
## 3. S0 (`agent.py`): status and findings

| Round-8 ID | Status | Evidence |
|---|---|---|
| S0-A1 "at or below" | **Fixed** | P `r8_s1`: buys at 459. "under" and "below" still exclude 459. |
| S0-A2 missed requirements | **Fixed for the round-8 forms** | P `r8_s4`, `r8_s5`: "needs to", "make sure" (with full stop, comma or em dash) and gift wrap now block in the legacy, ideal and mislabel modes. The held-out "I also need…" still gets through: see S0-B1. |
| H5 ranking, H4 restore, TF6 declarations | Still fixed | P `r08`, `r8_s3`, `r8_s6` |
| M6 timing (20 s per call) | Open, accepted trade-off | P `r08` |
| Definite refusal recovery (`q09`) | Unchanged for S0 | S0 already recovered; see S1. |

**New findings in S0:**

1. **S0-B1. "I also need…" slips past the requirement cue.**
   **High, wrong purchase · P `r10_s1` · C `agent.py:2144`**
   - The cue is `(I|we|recipient) (do|still)? (need|want)`, followed by a lookahead that rejects "it", "this" and "that". "I **also** need **it** to be gift-boxed" fails both parts.
   - When the model omits the condition (legacy mode) or labels it neutral, S0 buys `w1` with one message.
   - With a correct condition label it blocks.
   - **Fix:** allow any adverb between the subject and "need/want", and treat "need it to be…" as a requirement. Better still, treat any clause with a "need/want/require + to/it" structure that no committed row accounts for as pending, whatever the label says.
2. **S0-B2. "cheaper than N" is inclusive.**
   **Medium-High, wrong purchase · P `r10_s2` · C `agent.py:2104-2120`**
   - See §2.4.

## 4. S1 (`agent_v1.py`): status and findings

| Round-8 ID | Status | Evidence |
|---|---|---|
| S1-A1 "at or below" | **Fixed** | P `r8_s1` |
| S1-A2 missed requirements | **Fixed for the round-8 forms** | P `r8_s4`, `r8_s5` |
| S1-A3 restore question | **Fixed** | P `r8_s3`: buys `w2` with 5 messages, against 7 before (S0 uses 6). |
| Definite no-order refusal | **Fixed** | P `q09`: S1 now buys the alternative `w2`. |

**New findings in S1:**

1. **S1-B1. "I also need…" slips past the requirement cue.**
   **High, wrong purchase · P `r10_s1` · C `agent_v1.py:1577`**
   - Same behaviour as S0-B1.
2. **S1-B2. "cheaper than N" is inclusive.**
   **Medium-High · P `r10_s2` · C `agent_v1.py:1486-1510`**

## 5. S0 vs S1 (round-8 result in brackets)

| Scenario | S0 | S1 |
|---|---|---|
| Recorded TF6 request, "at or below 459 PHP" | buys (unfinished) | buys (unfinished) |
| 10 held-out approvals | 10/10 | 10/10 |
| 10 held-out requirements, model omits them | 9/10 block | 9/10 block |
| 5 held-out rejections | 5/5 → `w2` | 5/5 → `w2` |
| Held-out explained property answer, plain or TF6-variant world | correct | correct |
| "cheaper than 459 PHP", item at 459 | **buys** | **buys** |
| Definite no-order refusal | `w2` | `w2` (unfinished) |
| 20 s per model call | wrong `r01` (same) | wrong `r01` (same) |

## 6. Recommendation and fix order

1. **Both:** the "I also need it…" cue (B1).
2. **Both:** "cheaper than" (B2).
3. M6 timing, as before.

**Keep S0 as the family's candidate.** Both files are close to ready on the replies tested.

---

## Appendix: method and evidence

- **Probes.** They are in `notes/review-evidence/wesley-probes/round10-06c1461/single/`:
  - the round-8 copies with new hash pins;
  - `r10_s1_heldout_replies`, `r10_s2_heldout_budget` and `r10_s3_heldout_property`.
  - The corpus is `../heldout10.py`.
- **Limits.** Replies are scripted; the held-out corpus is mine, not a recording of the live shopper. The probes don't measure live accuracy or score.
