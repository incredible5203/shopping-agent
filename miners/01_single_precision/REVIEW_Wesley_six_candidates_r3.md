# Review of the repaired six candidates, round 3, single precision: S0 `agent.py` and S1 `agent_v1.py` (Wesley)

| | S0 primary | S1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) = `implementations/single_precision/agent.py` | [`agent_v1.py`](agent_v1.py) = `implementations/single_precision/alternate.py` |
| Identity | `single_precision.verification_fsm.v5`, 244,514 bytes, SHA-256 `98a72407d0c2…` | `single_precision.obligation_graph.v3`, 163,154 bytes, `283a36dd564e…` |
| Delivery | [six-candidate-r2-remediation.md](../../notes/six-candidate-r2-remediation.md) and [its single record](../../notes/six-candidate-r2-remediation/single.md); sources `d017022`, build `e139b4b` | |
| Previous review | [REVIEW_Wesley_six_candidates_r2.md](REVIEW_Wesley_six_candidates_r2.md), assessed in [wesley-six-candidate-r2-assessment/single.md](../../notes/wesley-six-candidate-r2-assessment/single.md) | |
| Date | 2026-12-04 | |

**Method.**

- All 24 round-7 single probes were rerun on the current files. Three of them had shoppers keyed to the old question wording (§2.3 C); they were corrected and rerun.
- New probes `r8_s1`–`r8_s6` test the budget wording, the H4 restore, a fresh natural-reply corpus, minimal condition pairs and the TF6 shared-field declarations.
- The scripted reply model runs in three modes:
  - **legacy:** no `source_clauses`;
  - **ideal:** correct clause labels;
  - **mislabel:** the requirement clause is labelled neutral.
- Each key result was rerun. **P** = probe, **C** = code reading.

---

## 1. Summary

- **The round-7 headline is fixed in both files.**
  - All the earlier ordinary approvals ("Yes, please.", "Yes, I approve.", …) now buy with one message, and so do 8 of 8 fresh ones.
  - "No, thanks." and three other fresh rejections move to the other item.
  - The suite-160-shaped task now buys the correct router with both chatty and terse shoppers, for the plain and the cheapest request.
  - "Sure/Absolutely, go ahead. It must arrive by Friday." is now caught.
- **Also fixed:**
  - NOT wrong purchases: plain "would you say crimson counts as red?" questions now buy navy, or stop safely on a contradictory answer;
  - "WiFi 6" spelling;
  - S1's fee-cart churn and `{sent:true}` loop;
  - A2 question ranking;
  - the case-insensitive shared-field declaration;
  - S1's routing classification.
- **Two new problems:**
  1. **"at or below 459 PHP" is now a strict bound (§2.3 A).** On the recorded TF6 request both files stop at step 2; round 7 bought. This is the most important defect in the family, and it's a one-line fix.
  2. **The requirement backstop misses common wording (§2.3 B).** "Yes, but it needs to arrive by Friday." and "Go ahead — just make sure it ships this week." **buy** when the model leaves the requirement out. The em-dash form buys even when the model labels the clause a condition.
- **Still open:** the timing trade-off M6 (wrong router at 20 s per call), and the "wifi six" number-word path, which needs a witness by design.
- **Recommendation:** keep **S0**. Fix §2.3 A, then the requirement backstop. S1 now matches S0 on every probe here and is a credible alternative.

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
## 3. S0 (`agent.py`): status and findings

| Round-7 ID | Status | Evidence |
|---|---|---|
| S0-N1 ordinary replies | **Fixed** | P `r01`, `r02`, `e2e7`, `r8_s4`: every round-7 approval buys with one message, as do 8 of 8 fresh approvals. The suite task with a chatty shopper buys the correct router for both the plain and the cheapest request. Rejections move to `w2`. |
| S0-N1 missed conditions | **Partly fixed** | "Sure/Absolutely/Great …, it must arrive by Friday" is caught (`r02` D). Still missed: see S0-A2. |
| S0-N2 NOT question | **Fixed** | P `r03`: the question is now "would you say crimson counts as red?". A literal shopper buys navy `w2`; a contradictory "No, crimson is a shade of red…" stops safely. No wrong purchase in any shape. |
| S0-N3 normalised value | **Fixed for spelling** | P `r05`: "WiFi 6" buys `r03` with 2 messages. "wifi six" still stops; it needs a `value_evidence` witness, which matches your stated design. |
| S0-N4 parent facts | **As decided** | P `r8_s6`: declared brand and model buy, including "Brand is the same for all variants.". Undeclared ones stay unavailable. |
| S0-N5 wording | Improved | The questions now read "would you say … counts as …?" and "wifi standard". The capitalisation item is withdrawn (my fixture). The foreign opening cart still stops safely at step 5. |
| H2 TF6 cart | **Broken on the recorded request** | See S0-A1. With "at most" the same world buys in 7 steps (`r8_s1`). |
| H4 restore | Fixed | P `r8_s3` (corrected shopper): buys `w2`. |
| H5 ranking (A2) | **Fixed** | P `r08`, `q11` (corrected): buys `r03` under both key orders. |
| M6 time | Open | P `r08`: at 20 s per call it skips the hidden-need question and buys the wrong `r01`; at 30 s it stops. This is the trade-off you describe, but it's still a wrong-purchase path. |
| H1 order errors | Improved | P `q09`: a declared no-order refusal now moves to `w2`, and a generic error stays uncertain. |
| C1/C2 | Unchanged within policy | Compile-time nulls stop safely, and clause diagnostics now name the row. |

**New findings in S0:**

1. **S0-A1. "at or below N" is strict.**
   **Critical · P `r8_s1`, round-7 `q02`/`e2e7`/`r04`/`r06` reruns · C `agent.py:552`**
   - See §2.3 A. The recorded TF6 request stops at step 2.
   - **Fix:** anchor the strict pattern so that "or " can't precede "below/under", or parse the whole operator phrase.
2. **S0-A2. The requirement backstop misses "needs to" and "make sure", and an em dash defeats correct labels.**
   **High, wrong purchase · P `r8_s4`, `r8_s5` · C `agent.py:2073`**
   - The minimal pairs, each run with the model dropping the requirement:
     - "Yes. It must ship this week." blocks, but "Yes. It needs to arrive by Friday.", "Yes, it needs to…" and "Yes, but it needs to…" **buy `w1`**;
     - "Go ahead. Just make sure it ships this week." **buys**;
     - "Yes — gift wrap it, please." **buys**.
   - With **correct** clause labels, the full-stop and comma forms block, but "Go ahead **—** just make sure it ships this week." still **buys**. The clause split ignores the em dash, so the labelled quote doesn't line up with a source clause.
   - **Fix:**
     - add "need(s) to", "make sure", "should", "assuming" and a non-initial "ensure/make sure" to the deterministic direction;
     - split clauses on dashes;
     - when a labelled condition quote matches no source clause, treat that as unresolved, not as covered.
3. **S0-A3. Low-severity item.** Persistent compile nulls and `money_unit: null` still give 0 steps (by design).

## 4. S1 (`agent_v1.py`): status and findings

| Round-7 ID | Status | Evidence |
|---|---|---|
| S1-N1 ordinary replies | **Fixed** | Same probes and outcomes as S0 |
| S1-N2 NOT question | **Fixed** | P `r03`: there's no wrong purchase; a truthful literal shopper buys navy. |
| S1-N3 cheapest hidden need | **Fixed** | P `e2e7`: the cheapest task buys `r07` with a terse or chatty shopper, in the plain and variant-facts worlds. |
| S1-N4 fee churn | **Fixed** | P `r06`: a price rise, or a fee with or without a total, buys `p2` in 13 steps with no shopper questions. Previously it took 30 steps or never finished. |
| S1-N5 `{sent:true}` loop | **Fixed** | P `r06`: buys `p2` in 13 steps. Previously it sent 21 messages. |
| S1-N5 normalised literal at limit 3 | Fixed for spelling | P `r05` |
| S1-7 routing | **Fixed** | P `q07`: 400, 429, 503, fenced output and the Haiku pin all buy. |
| H4 restore | Buys, with an extra question | P `r8_s3`: S1 still asks "Do you withdraw the additional condition in 'I do need it red after all'…", which costs 7 messages in total. |

**New findings in S1:**

1. **S1-A1. "at or below N" is strict.**
   **Critical · P `r8_s1` · C `agent_v1.py:495`**
   - Same as S0-A1.
2. **S1-A2. The requirement backstop misses "needs to", "make sure" and em-dash clauses.**
   **High, wrong purchase · P `r8_s4`, `r8_s5` · C `agent_v1.py:1555`**
   - Same outcomes as S0-A2, because the cue pattern is identical (§2.2).
3. **S1-A3. Restore wording triggers a withdrawal question.**
   **Low · P `r8_s3`**

## 5. S0 vs S1 on the same scenarios (round-7 result in brackets)

| Scenario | S0 | S1 |
|---|---|---|
| Recorded TF6 request, "at or below 459 PHP" | **unfinished** (bought) | **unfinished** (bought) |
| Same world, "at most 459 PHP" | buys | buys |
| Suite-160 plain or cheapest task, chatty shopper | correct (unfinished) | correct (unfinished) |
| 8 fresh harmless approvals, 3 messages | 8/8 buy | 8/8 buy |
| 4 fresh rejections | move to `w2` | move to `w2` |
| "Yes, but it needs to arrive by Friday.", model drops it | **buys** | **buys** |
| "Go ahead — just make sure it ships this week.", correct labels | **buys** | **buys** |
| "anything but red", crimson listing | correct or safe stop (wrong) | correct or safe stop (unfinished) |
| Fee on the cart, 459 budget | `p2` | `p2` (30-step churn) |
| A2 hidden-need ranking | `r03` (wrong `r01`) | `r03` (wrong `r01`) |
| 20 s per model call | **wrong `r01`** | **wrong `r01`** |

## 6. Recommendation and fix order

1. **Both: "at or below" (S0-A1, S1-A1).** One line each, plus the recorded TF6 request as an acceptance test.
2. **Both: the requirement backstop (S0-A2, S1-A2).** This is the remaining wrong-purchase path.
3. **Both: replace the shared cue constant** with each engine's own grammar before submission (§2.2).
4. M6 timing; S1's restore question.

**Keep S0 as the family's candidate.** Both files are now close to each other on behaviour. That's good for having a fallback, but the shared constants work against the independence requirement.

---

## Appendix: method and evidence

- **Targets.** The files in the header, checked byte-identical to their sources and to `miners/six-candidates.json`. The historical comparisons in the round-7 probes still load S0 v3 and S1 v1 from `f85f1bc`.
- **Probes.** They are in `notes/review-evidence/wesley-probes/round8-e139b4b/single/`.
  - The round-7 scripts are copied with updated hash pins in `base7.py`.
  - The shopper fixes are in `e2e_src.py` (readable field label), `q03_new_condition.py` and `q11_hidden_order.py`.
  - New: `r8_s1_inclusive_budget`, `r8_s3_h4_restore`, `r8_s4_natural_corpus`, `r8_s5_condition_pairs` and `r8_s6_parent_facts_atmost`.
  - Outputs: `*.out`; `*.r8.out` are the reruns after the shopper fixes. `rerun-round7/` holds the unmodified round-7 scripts run against these files.
- **Limits.**
  - All model and shopper replies are scripted, and the fresh corpus is my approximation of natural wording, not a recording.
  - Nothing here measures live extraction accuracy, latency, cost, score or server acceptance.
