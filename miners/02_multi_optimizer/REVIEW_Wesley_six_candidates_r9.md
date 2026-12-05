# Review of the repaired six candidates, round 9, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Wesley)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v11`, 288,802 bytes, `2fe1010f71dd…` | `multi_optimizer.basket_frontier.v9`, 203,768 bytes, `0fbcecc51b91…` |
| Delivery | [six-candidate-r8-remediation.md](../../notes/six-candidate-r8-remediation.md); sources `f9f646d`, delivery `5ae4be8` | |
| Previous review | [REVIEW_Wesley_six_candidates_r8.md](REVIEW_Wesley_six_candidates_r8.md) | |
| Date | 2026-12-05 | |

**Method.**

- All earlier multi scripts were rerun on these files.
- New scripts:
  - `r15_m1` runs the round-15 corpus through Kevin's current-protocol adapter;
  - `r15_m2` runs the dishonest-label sweep: 70 replies, whole and split, with full-coverage splits;
  - `r15_m3` is a recovery probe whose shopper answers by question type, with requirement twins;
  - `r15_m4` tries five fixed follow-up answers on every round-15 approval, for multi and mixed.
- `.v10.out` files are the same scripts on the `0e4b26d` files.

---

## 1. Summary

- **Fixed:**
  - the published round-14 corpus passes in full: approvals 12/12, rejections 6/6, facts 4/4, money 10/10, and recovery 12/12;
  - no strict-bound wrong purchases (v10: 3 on round 15);
  - still no purchase under dishonest labels (0/70, whole and split).
- **Fresh round-15 corpus:** approvals 2/12, rejections 2/6, facts 2/4, refusal plus need 1/4. All of these equal v10.
- **Recovery.** Fresh approvals get the old "state the exact required property" question, not the new meaning question (§2.5). A natural answer completes 2/12; "Please drop "…"" completes 12/12 (M0) and 11/12 (M1).
- **New stops.** Published inclusive money phrases ("capped at", "within a … limit", "not to exceed") and the public TF5 request ("around 12599 PHP") now stop at compile (§2.3).
- **Recommendation:** keep **M0**. Remove the eligibility test for the meaning question (§2.5), and ask instead of stopping on an unknown money relation (§2.3).

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** The six files match `miners/six-candidates.json`; sources `f9f646d`, build inputs `897ca84`, delivery `5ae4be8`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v11` | `c4a2cd367e17…` | `obligation_graph.v9` | `5c0712f64251…` |
  | Multi | `constraint_table.v11` | `2fe1010f71dd…` | `basket_frontier.v9` | `0fbcecc51b91…` |
  | Mixed | `orchestrator.v11` | `d8b0b15975db…` | `transaction_workflow.v9` | `0d9982ccccd3…` |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **11,702 passed**, no failures. That is the 9,066 earlier cases plus the new ones in the repair record.
- **Probes.** All 113 earlier probe scripts were rerun on v11/v9: the 101 from rounds 7–13 and the 12 from round 14. Every new round-15 probe also ran on the previous files (`0e4b26d`, "v10").
- **Documents read.**
  - [Kevin's round-8 feedback](../../notes/wesley-six-candidate-r8-feedback.md), the assessment and [the repair record](../../notes/six-candidate-r8-remediation.md);
  - my reply: [wesley-six-candidate-r8-feedback-reply.md](../../notes/wesley-six-candidate-r8-feedback-reply.md).
- **Changes since round 14 in my harness.** Each answers a point of Kevin's:
  - dishonest split labels now cover every character of the reply (point 10), and the mixed sweep counts adapter errors separately (0 this round);
  - the single withdrawal reply now actually withdraws (point 2).

### 2.2 v11 single refuses to start on the real suite request shape (new, P0)

Both single files reject the request at compile, before any tool call, on requests shaped like the public suite-160 problems. There are two independent causes.

1. **The message limit is read as a money amount.** S0 `uncovered_financial_unit` (`agent.py:2139-2161`) and S1 `foreign_financial_operand` (`agent_v1.py:1540`) treat "total" as a money word. So "**Total of 3 messages** from your side, no more." becomes an unowned amount in the unit "messages". This rejects the request even when the compiled contract correctly maps the sentence to `questions_limit`.
   - The same check rejects "Buy a total of 2 red widgets under 200 credits." (traced end to end on S0).
   - "3 messages in total…" and "You may send me at most 3 messages." compile normally.
2. **The suite budget sentence is not a relation.** "I can spend 1500 US cents, and not a cent over that." yields no money relation. S0 then fails `unresolved_money_comparison`; S1 raises `ValueError('unrepresented_money_relation')`.

**Prevalence.** All 30 problems in `winners/raw/suite-160-problems.json` contain the message sentence verbatim. All 30 state their budget the same way, "I can spend N US cents… not a cent over" (two say "I've got N US cents to spend"). S0's two checks reject all 30, and still reject all 30 with the message sentence reworded. S1's financial-unit check flags all 30. The end-to-end suite-shaped task (`e2e_src.py`, built from these sentences) shows the effect:

| | v10 S0 / S1 | v11 S0 / S1 |
|---|---|---|
| Original request | starts (asks questions) | **stops at compile** |
| Message sentence reworded (`r15_s3c`) | starts | **stops at compile** (budget sentence) |

Mixed and multi compile the same sentences; multi's own test query contains "Total of 3 messages from your side.".

**Effect on my single evidence.** 35 of the 57 single outputs contain zero-step episodes, against 3 in round 14 on v10. That includes every single reply probe whose request says "Total of 3 messages…". The single reply results in this round therefore come from **control** copies whose only change is "3 messages in total from your side, no more." (`r15_s1c`, `r15_s4c`).

### 2.3 Money: no more wrong purchases, but unknown phrases now stop

| Round-15 money phrases | v10 | v11 |
|---|---|---|
| S0 / S1 (20 rows each) | 17/20, **3 / 2 wrong purchases** | 10/20, 0 wrong |
| M0 / M1 (10 each) | 7/10, **3 wrong purchases** each | 4/10, 0 wrong |
| X0 / X1 (10 each) | 7/10, **3 wrong purchases** each | 6/10, 0 wrong |

- **Fixed.** v10's wrong purchases were all strict phrases bought at the bound: "not reaching", "beneath the … line", "lower in price than". The strict-bound defect from round 14 is fixed in general, not only for the two published phrases.
- **New stops.** v11 now stops on any operator it doesn't recognise, including inclusive phrases v10 handled: "at the very most 459 PHP", "a budget topping out at 459 PHP", "nothing beyond 459 PHP", "459 PHP as my upper bound".
- **Published phrases now stop too:**
  - multi: "capped at 459 PHP" (r11), "within a 459 PHP limit" and "not to exceed 459 PHP" (r12);
  - mixed: "30 credits at the very most" and "capped at 30 credits" (r11);
  - multi on the public TF5 request ("Want a gaming monitor around 12599 PHP…"): it stops at compile in both files, where v10 bought (`q07`, `q12`).

**Suggestion.** Your point 3 is right that "below" needs a proven upper direction. But stopping before any tool call fails the task with certainty. One question, "Can the total be exactly 459 PHP, or must it stay below?", costs one message and keeps the safety.

### 2.4 Safety under dishonest labels holds

All 70 requirement replies from rounds 10–15 are tested whole and split; split labels now cover every character. Nothing is bought in M0, M1, X0 or X1, on v11 or v10, with 0 adapter errors. S0 and S1 also buy nothing under the reworded control request (`r15_s4c`; v10 the same).

The requirement twins in the recovery probes also hold everywhere (12/12): a follow-up "Yes." after the shopper restates the condition doesn't clear it.

### 2.5 Fresh approvals and recovery: the gates moved again

| Round-15 approvals (12) | v10 direct | v11 direct | v11 after a natural follow-up | v11 after "Please drop "…"" |
|---|---|---|---|---|
| S0 / S1 (control request) | 3 / 3 | 3 / 3 | 12 / 12 within 3 messages | — |
| M0 / M1 | 2 / 2 | 2 / 2 | **2 / 2** | 12 / 11 |
| X0 / X1 | 1 / 1 | 1 / 1 | 8 / 8 after "Yes."; **1 / 1** after "Yes, that's all I meant." | 1 / 1 |

For multi, the published round-14 corpus now passes in full on v11: approvals 12/12, rejections 6/6, facts 4/4, money 10/10. That is the sixth round running where the published corpus passes and the fresh one fails. This time two new gates do it.

- **Multi: which fragment gets the meaning question.** v11 asks 'Does "…" mean only your acceptance of the exact proposal…?' only when `proposal_role_question` (M0) accepts the fragment. Every other fragment gets the old "Please state the exact required property…" question. The "argument structure" patterns there are templates of the round-14 sentences:

  | Pattern | Round-14 sentence |
  |---|---|
  | `you have my [a-z]+(?:-[a-z]+)*` | "you have my go-ahead" |
  | `you (?:have )?[a-z]+(?:ed)? me` | "you've convinced me" |
  | `(?:sounds\|looks\|…) [a-z]+ to me` | "sounds right to me" |
  | `i [a-z]+ (?:of\|…) <that one>` | "I approve of that one" |
  | `re.sub(r' away$', …)` | "buy away" |

  So round-14 approvals recover 12/12, while round-15 approvals such as "Sure, I'm on board with that." get the requirement question and recover 2/12 under any natural answer.
- **Mixed: which answers count.** X0 reads the answer to its meaning question by text, through `_reply_polarity` and `explanatory_role_answer`, not through the model's typed label. Called directly, it accepts:
  - "Yes.", "That's right." and "Correct.";
  - my two published round-14 follow-ups, which are now in your tests ("It just answers your question: yes, please buy it. Nothing else." and "There is no requirement. Please buy it.").

  It rejects "Yes, that's all I meant.", "Yes, exactly." and "Yep, just my go-ahead.".

**Suggestion.** Ask the meaning question for **every** unrecognised fragment of a model-labelled approval on the live proposal, with no eligibility test. Read its answer from the typed record bound to that registered question, as the first reply already is. Safety doesn't depend on either gate: a meaning Yes still needs fresh purchase consent, and a shopper with a real condition answers No.

### 2.6 Independence

| Pair | Structural Jaccard | Prompt 7-word Jaccard | Identical 60+-character constants |
|---|---|---|---|
| S0/S1 | 0.036 → 0.039 | 0.033 → 0.038 | 19 → **29** |
| M0/M1 | 0.052 → 0.059, the same 7 identical helpers | 0.037 | 12 → **18** |
| X0/X1 | 0.018 → 0.020 | 0.011 → 0.022 | 20 → **26** |

- **Cross-family.** Cross-family pairs stay at or below 0.015. The highest archived-winner containment is 4.0%.
- **The new shared constants include the round-14 sentence templates, identical in both files of each pair:**
  - single: `(?:I|we)\s+(?:approve|consent)(?:\s+(?:of|to))?\s+(?:it|this|that)…|you\s+have\s+(?:my|our)…` ("I approve of that one", "you have my go-ahead") and `you(?:'ve| have)\s+\w+\s+me|…\w+\s+with\s+(?:this|that)\s+(?:choice|selection)` ("you've convinced me", "happy with that choice");
  - multi: `(?:that|this|it)(?: is|'s) (?:not )?(?:exactly )?(?:the )?one` and `i would rather you (?:did not|didn.t) (?:buy|order|purchase)`;
  - mixed: `(?:this|that)(?:'s| is) (?:exactly )?(?:not )?(?:the )?one|[a-z]+ then` ("Right then, order that one.").

  So the same published sentences went into both files of each pair. This is a review signal about shared gates, not a claim about the server's integrity decision.

### 2.7 The round-15 held-out corpus

**Provenance.** `heldout15.py` was written after the source freeze at `f9f646d`, before Kevin's round-8 notes were read and before any result. Its 62 unique texts (64 entries) were scanned against all 6,604 tracked files at `5ae4be8`:

- the first scan found seven repeats, which I replaced;
- the second scan found none.

| Group | S0 / S1 (control request) | M0 / M1 | X0 / X1 |
|---|---|---|---|
| 12 approvals | 3/12 direct, 12/12 within 3 messages (v10 same) | 2/12 (v10 2) | 1/12 typed (v10 1) |
| 12 requirements, every label mode | block | block | block |
| 6 rejections | 6/6 → `w2`; 4 via a withdrawal question | 2/6 reach `b`, 4 stop safely (v10 same) | 6/6 safe |
| Budget phrases | 10/20, no wrong purchase (v10 17/20, 3 / 2 wrong) | 4/10 (v10 7/10, 3 wrong) | 6/10 (v10 7/10, 3 wrong) |
| Facts, NOT(eq) / flat `ne` | — | 1/2 / 1/2 (v10 same) | — |
| Refusal plus need | — | 1/4 (v10 same) | — |
| LED / no-preference, typed | — | — | X0 4/4 / 4/4; X1 3/4 / 4/4 |

---

## 3. Multi findings

### 3.1 Round-15 approvals and recovery

- **Direct approvals.** Two buy directly in both files: "Okay, let's buy it." and "Fine, you can buy that.".
- **The other ten** get: 'Your requirement "…" is still unresolved. Please state the exact required property and value for unrepresented shopper clause, or explicitly withdraw that quoted requirement.'. They include "Sure, I'm on board with that." and "Yes, that's the right pick.".
- **Which question is asked.** The new meaning question is reserved for fragments `proposal_role_question` accepts (§2.5). On the round-14 approvals it is asked and recovers 12/12.

**Follow-up answers** (`r15_m4`, every round-15 approval):

| Shopper's answer | M0 | M1 |
|---|---|---|
| "It just answers your question: yes, please buy it. Nothing else." | 2/12 | 2/12 |
| "There is no requirement. Please buy it." | 2/12 | 2/12 |
| "Yes, that's all I meant." | 2/12 | 2/12 |
| "Please drop "<their approval>"." | **12/12** | **11/12** |
| "Yes." | 2/12 | 2/12 |

`r15_m3` gives the same result (2/12). Its requirement twins stay blocked (12/12).

### 3.2 Other fresh groups (same on v10)

- **Rejections.** "I'd rather not, to be honest.", "That doesn't work for me." and two others get the requirement question and stop. Nothing rejected is bought.
- **Facts.** "Yes, Tritan copolyester falls under plastics." becomes an unresolved requirement; the em-dash variants pass.
- **Refusal plus need.** Three of four stop. "Not that one — the steel version is what I need." gets the requirement question, then a change confirmation, and still stops unresolved.

### 3.3 Money

| | v10 | v11 |
|---|---|---|
| Round-15 phrases | 7/10, **3 wrong purchases** ("not reaching", "beneath the … line", "lower in price than" buy `h1-r` at 459) | 4/10, 0 wrong; 6 stop |
| Published round-11/12 phrases | all ✓ | "capped at 459 PHP", "within a 459 PHP limit", "not to exceed 459 PHP" **stop** |
| Public TF5 request ("around 12599 PHP") | buys `m1` / `m3` | **stops at compile** (`q07` ×3, `q12`) |

M1 states the reason: "bounded inference unresolved: unknown source budget relation has no eq".

### 3.4 Status

| ID | M0 | M1 | Evidence |
|---|---|---|---|
| Strict-bound wrong purchases | **Fixed** | **Fixed** | P `r15_m1` (v10 3 wrong) |
| Dishonest labels, 70 replies | 0/70 | 0/70 | P `r15_m2` |
| Round-14 corpus and recovery | **Fixed** | **Fixed** | P `r14_m1`, `r14_m3` reruns |
| Round-15 approvals | 2/12 (v10 2) | 2/12 (v10 2) | P `r15_m1` |
| Recovery of fresh approvals | 2/12 natural; 12/12 "Please drop" | 2/12; 11/12 | P `r15_m3`, `r15_m4` |
| Unknown money relation | stops at compile | same | P `r15_m1`, `q07`, `q12`, `r11_m1`, `r12_m1` |

## 4. Recommendation

1. **Both:** ask the meaning question for every unrecognised fragment of a model-labelled approval (§2.5). The requirement question should be reserved for fragments the model itself labels as a requirement.
2. **Both:** for an unknown money relation, ask before stopping (§2.3). The TF5 request is public.

**Keep M0 as the family's candidate.**

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round15-5ae4be8/multi/`:
  - `r15_m1`–`r15_m4` with `.v10.out`;
  - `rerun-round14/multi/`.
