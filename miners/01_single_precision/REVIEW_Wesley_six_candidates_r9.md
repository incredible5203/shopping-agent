# Review of the repaired six candidates, round 9, single precision: S0 `agent.py` and S1 `agent_v1.py` (Wesley)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v11`, 310,087 bytes, `c4a2cd367e17…` | `single_precision.obligation_graph.v9`, 235,188 bytes, `5c0712f64251…` |
| Delivery | [six-candidate-r8-remediation.md](../../notes/six-candidate-r8-remediation.md); sources `f9f646d`, delivery `5ae4be8` | |
| Previous review | [REVIEW_Wesley_six_candidates_r8.md](REVIEW_Wesley_six_candidates_r8.md) | |
| Date | 2026-12-05 | |

**Method.**

- All earlier single scripts were rerun on these files.
- New scripts:
  - `r15_s1`–`r15_s4` run the round-15 corpus: replies, budget phrases, the property task, and the dishonest-label sweep over 70 requirement replies;
  - `r15_s1c`, `r15_s3c` and `r15_s4c` are **controls** that differ only in "3 messages in total from your side, no more." (§2.2).
- `.v10.out` files are the same scripts on the `0e4b26d` files.

---

## 1. Summary

- **New, P0.** Both files refuse to start on the request shape of the public suite-160 problems (§2.2). All 30 archived suite problems contain the message sentence and the same style of budget sentence. The suite-shaped end-to-end task stops at compile on v11 and starts on v10.
- **Fixed.** No strict-bound wrong purchases: 0 on the round-15 phrases, against 3 (S0) and 2 (S1) on v10.
- **New stops.** Six of the ten round-15 money phrases stop at compile in both files, four of them inclusive (§2.3).
- **Behind the compile defect (control request),** nothing changed from v10:
  - approvals 3/12 direct and 12/12 within three messages;
  - requirements block in every label mode;
  - rejections end at `w2`, 4/6 via a withdrawal question;
  - no purchase under whole or split dishonest labels (70/70).
- **Recommendation:** keep **S0**, but §2.2 blocks any use of these files. Fix it, and add a suite-160-shaped request to the single acceptance tests.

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

## 3. Single findings

### 3.1 The compile defect in detail

- **S0.** `compile_checked` calls `unresolved_money_comparison`, which first calls `uncovered_financial_unit`.
  - That function matches `(budget|cost|price|payable|total|spend|…) <relation> <amount> <word>`. "Total of 3 messages" fits as role "Total", relation "of", amount 3, unit "messages".
  - Its only exemptions are a total quantity/count/number relation, the money unit itself, or a constraint whose quote and unit own the phrase. None applies, so compile returns False with `compile_error` still empty. The event log shows only `request_compilation_failed`.
  - With that sentence reworded, the budget sentence "I can spend 1500 US cents, and not a cent over that." gets no relation from `money_operators`, and the same function rejects it.
- **S1.** `foreign_financial_operand` flags the message sentence. With it reworded, `unproved_money_relation` raises `ValueError('unrepresented_money_relation')` on the budget sentence.
- **Probes affected.** Every single probe built on the suite-shaped request or on "Total of 3 messages" stops at step 0: `q03`, `q11`, `q12`, `r01`, `e2e7`, every held-out reply script, and the round-13 and round-14 label sweeps.

### 3.2 Replies behind the defect (control request)

| Group | S0 | S1 | v10 |
|---|---|---|---|
| 12 approvals | 3 direct, 12 within 3 messages | same | same |
| 12 requirements, legacy / typed / mislabelled | block | block | same |
| 70 requirements, whole / split dishonest label | 0 bought | 0 bought | same |
| 6 rejections | 6 → `w2`; 4 via a withdrawal question | same | same |

The withdrawal questions treat refusals as conditions, for example "Do you withdraw the additional condition in 'to be honest'…?" for "I'd rather not, to be honest.".

### 3.3 Money (TF6 request, no compile defect)

| Phrase | S0 / S1 v11 | v10 |
|---|---|---|
| "not reaching", "beneath the 459 PHP line", "lower in price than" at 459 | no purchase | **buys** (S1 stops on "lower in price than") |
| "at the very most", "a budget topping out at", "nothing beyond", "as my upper bound" | **stop at compile** | ✓ |
| "not reaching", "lower in price than" at 458 | **stop at compile** | ✓ |
| the other four phrases | ✓ | ✓ |

### 3.4 Status

| ID | S0 | S1 | Evidence |
|---|---|---|---|
| Suite-shaped request compiles | **No** (v10 yes) | **No** | P `r15_s3`, `r15_s3c`, `e2e7`; §2.2 |
| Strict-bound wrong purchases | **Fixed** | **Fixed** | P `r15_s2` |
| Unknown money phrase | stops at compile | same | P `r15_s2` |
| Round-15 approvals (control) | 3/12 direct, 12/12 eventual | same | P `r15_s1c` |
| Dishonest labels (control) | 0/70 | 0/70 | P `r15_s4c` |
| Refusal treated as a condition | 4/6 | 4/6 | P `r15_s1c` |

## 4. Recommendation

1. **Both, first:** §2.2.
   - A message, step or item count is not a money operand, so remove "total" from the financial-role trigger or require the money unit.
   - Recognise the suite's own budget sentence, "I can spend N <unit>, and not a cent over that", as an inclusive cap.
   - Test against the suite-160 request texts in the archive.
2. **Both:** for an unrecognised money relation, ask one question instead of stopping at compile (§2.3).
3. **Both:** a refusal's tail ("to be honest") is not a condition.

**Keep S0 as the family's candidate, once §2.2 is fixed.**

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round15-5ae4be8/single/`:
  - `r15_s1`–`r15_s4`, `r15_s1c`, `r15_s3c`, `r15_s4c` and `e2e_src_c.py`, with `.v10.out`;
  - `rerun-round14/single/`.
