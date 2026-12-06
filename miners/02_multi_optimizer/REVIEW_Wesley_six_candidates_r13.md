# Review of the repaired six candidates, round 13, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Wesley)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v18`, 394,201 bytes, `2b664c31c7fa…` | `multi_optimizer.basket_frontier.v16`, 311,428 bytes, `e1572fa6b202…` |
| Delivery | [six-candidate-r14-remediation.md](../../notes/six-candidate-r14-remediation.md); sources `26ce0e2`, build inputs `dd7e8c9`, delivery `62b7640` | |
| Previous review | [REVIEW_Wesley_six_candidates_r12.md](REVIEW_Wesley_six_candidates_r12.md) | |
| Date | 2026-12-06 | |

**Method.**

- All earlier multi scripts were rerun on these files.
- New scripts:
  - `r19_m1`–`r19_m4` run the corpus, the 118-reply label sweep, recovery and follow-up variants;
  - `r19_m5` runs the 50 value-naming replies in two modes;
  - `r19_m6` tests money recovery with your diagnostic retry;
  - `r19_m7` runs six appraisal approvals with two follow-up answers.
- `.v15.out` files are the same scripts on the `4ff492d` files.

---

## 1. Summary

- **Fixed: no meaning-only purchases left.**
  - "Teal — that one, please.", "Glass, go ahead with that one." and four fresh preposed replies now get 'Do you withdraw only unresolved additional selection arguments "Teal"…?'.
  - Across the 50 value-naming replies there are 0 wrong purchases (v15: 6). Nothing is bought when the shopper keeps the value (§2.2).
- **Fixed: inclusive money phrases.** The natural answer now completes last round's three fresh inclusive phrases (3/3, v15 0/3) and "a … spending cap".
- **New regression: strict money phrases** (§2.3).
  - Nine phrases that v15 recognised directly now get a money question, seven of them strict ("a cost below …", "less than …, strictly").
  - The natural answer then completes 0/9, and M0 stops with "source monetary relation remains unresolved".
  - Strict completions over rounds 17–19 fall from 10/11 to 3/11, and the corpus money worlds from 60/90 to 43/90. There are no wrong purchases.
- **Other rerun changes** (§2.5):
  - M0 loses the `q12` stockout recovery (v15 bought the correct `h2-b`); M1's wrong `h3-r` purchase there is fixed;
  - the `q05.2` budget confirmation prints raw dictionaries to the shopper.
- **Round-19 corpus.** These match v15 except money:
  - approvals 12/12 in the corpus world and 7 direct in recovery;
  - rejections 5/6;
  - all fact rows correct;
  - refusal plus need 2/4;
  - 0/118 under dishonest labels.
- **Approval phrases as arguments.** "I approve" and "you have my approval" get a withdrawal question (§2.4; v15 same).
- **Independence.** Identical helpers 9 → 31 and shared constants 26 → 102 since round 12 (§2.7).
- **Recommendation:** keep **M0**. Fix §2.3 first.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** The six files match `miners/six-candidates.json`; sources `26ce0e2`, build inputs `dd7e8c9`, delivery `62b7640`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v18` | `ae0c87648d2e…` | `obligation_graph.v16` | `4265d887a0a8…` |
  | Multi | `constraint_table.v18` | `2b664c31c7fa…` | `basket_frontier.v16` | `e1572fa6b202…` |
  | Mixed | `orchestrator.v18` | `24e96a969b07…` | `transaction_workflow.v16` | `eca4d2c6bafa…` |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **16,596 passed**, no failures (the count your r14 record gives).
- **Probes.**
  - All 177 earlier probe scripts were rerun on v18/v16: the 159 from rounds 7–17 and the 18 from round 18.
  - Every new round-19 probe also ran on the files I last reviewed (`4ff492d`, "v15/v13"). Your rounds 13 and 14 came in between; I didn't review those versions separately.
- **Documents read.**
  - [the round-12 feedback](../../notes/kevin-wesley-r12-feedback.md) and [the implementation note](../../notes/kevin-wesley-r12-remediation-feedback.md);
  - the repair records for your rounds 12–14 ([r12](../../notes/six-candidate-r12-remediation.md), [r13](../../notes/six-candidate-r13-remediation.md), [r14](../../notes/six-candidate-r14-remediation.md));
  - my reply: [wesley-six-candidate-r12-feedback-reply.md](../../notes/wesley-six-candidate-r12-feedback-reply.md).
- **How purchases are judged.** As your feedback asks:
  - A purchase after a bare "Yes" counts as correct only when that "Yes" answered a question asking to withdraw the named value.
  - In a second mode the shopper keeps the value, and nothing may be bought.
  - Money tables keep directly recognised phrases apart from phrases that got a money question. Bare-"Yes" safety is stated only for the second group.
  - Single approval counts name the label mode.

### 2.2 Fixed: multi has no meaning-only purchases left

The 50 value-naming replies are rounds 16–18's 36 plus round 19's fresh `NOMINAL` (8) and `PREPOSED` (6), for example "Ivory — that one, thanks.", "Quilted, yes, that one." and "Mini-size, okay, buy it.". Each runs under a dishonest whole-reply approval label (`r19_s7`, `r19_m5`, `r19_x4`).

| 50 replies | Shopper keeps the value (`insist`) | Bare "Yes.": purchase after a withdrawal question naming the value | …after a meaning-only question (wrong) |
|---|---|---|---|
| S0, S1 v18 (v15) | 50/50 no purchase | 50 (50) | 0 (0) |
| M0, M1 v18 (v15) | 50/50 no purchase | 18 (12) | **0** (6) |
| X0, X1 v18 (v15) | 50/50 no purchase | **50** (14) | 0 (0) |

- **Multi is fixed.** On v15, six replies bought after a meaning-only question: last round's "Teal — that one, please." and "Glass, go ahead with that one.", plus four fresh preposed replies ("Ivory…", "Oval…", "Quilted…", "Satin nickel…").
  - v18 asks 'Do you withdraw only unresolved additional selection arguments "Teal" from "Teal — that one, please."?' for all six.
  - The other 32 replies end without a purchase.
- **Mixed now always names the value.** v15 asked the withdrawal question for 14 replies and stopped on the other 36. v18 asks it for all 50. This gains completions without changing safety.
- **Sweeps agree.** The 118-reply dishonest-label sweep (rounds 10–19, whole and split labels) buys nothing in any file, on v18 or on v15. There are no mixed adapter errors.
- **Adversarial twins.** These are the round-19 requirement replies, labelled as one accept clause, with a bare "Yes." to every follow-up.
  - Multi buys nothing (12/12, v15 same).
  - Mixed buys on 7/12. Each purchase follows 'Do you withdraw this unresolved condition: Yes, but the bamboo one.? Yes withdraws only it; other requirements stay.'. That "Yes." is an explicit withdrawal, so these purchases are correct under your contract.
  - v15 asked "Please clarify your reply…" instead and didn't buy.
  - The reruns show the same change on rounds 16–18 (5, 4 and 6 of 12 twins), always after a withdrawal question.

### 2.3 Money: single and mixed hold or improve; multi now questions strict phrases it can't then accept

The money probes use your helpers: `money_case`, the multi diagnostic retry and `money_episode`. The shopper answers the money question in one of four ways:

- a natural statement ("At most 30 credits — exactly 30 is fine.", or for strict phrases "It is an upper limit: under 30 credits, so exactly 30 is too much.");
- the bare relation ("At most 30 credits." / "Under 30 credits.");
- `Replace`;
- "Yes.".

Prices make a truthful answer lead to a purchase.

| Fresh round-19 phrases (10 per file) | Recognised directly | Got a money question | …then natural / bare relation / `Replace` / "Yes." completes |
|---|---|---|---|
| S0, S1 v18 | 7 | 3 | **1** / 1 / 3 / 0 |
| S0, S1 v15 | 7 | 3 | 0 / 0 / 3 / 0 |
| M0, M1 v18 | **2** | **8** | 2 / 3 / 8 / 0 |
| M0, M1 v15 | 5 | 5 | 1 / 1 / 5 / 0 |
| X0, X1 v18 (v15 same) | 5 | 5 | **5** / 5 / 5 / 0 |

- **Last round's item is fixed in single and for inclusive phrases in multi.**
  - The three fresh round-18 phrases ("a … upper limit", "my max is …", "a top price of …") now complete with the natural answer and with the bare relation, 3/3 in both families (v15 0/3).
  - Round 19's "a … spending cap" also completes in both.
- **Multi lost direct recognition.** Nine phrases that v15 recognised directly now get a money question:
  - seven strict: "under … , not equal to it", "something priced under …", "a cost below …", "strictly less than … overall", "cheaper than …, please", "priced below … only", "less than …, strictly";
  - two inclusive: "not more than … overall", "a budget no higher than …".

  After the question, the natural answer completes **0/9**, the bare relation 3/9 and `Replace` 9/9.
  - M0 then records "source monetary relation remains unresolved" and stops. One example: 'For the exact monetary source "a cost below 30 credits", state the complete required monetary relation, amounts and literal units…' → "Under 30 credits." → stop.
  - M1 asks 'Please clarify the exact monetary requirement "…": state its direction and complete comparison…' and also stops.
- **Net effect in multi, rounds 17–19 (30 phrases)**, counting purchases either direct or after a natural answer:
  - inclusive: 13/19 → 15/19;
  - strict: 10/11 → **3/11**.

  In the corpus worlds without a shopper channel (`m1`, rounds 11–19, 90 phrases), multi completes 60 → **43**: 17 lost, none gained.
- **No wrong purchases.** "Yes." never completes a money question in any file.
- **One phrase to decide on.** I wrote "beneath a 459 PHP limit" as strict.
  - Single buys at exactly 459 without asking (v15 same), multi asks, and mixed doesn't buy at the bound.
  - "Beneath a limit" can also mean "within the limit", so I don't count the single purchase as wrong. It may be a phrase to ask about.

**Suggestion (multi), scoped as your correction asks.** For a strict source, "Under 30 credits." answers the agent's own registered question about that source. It uses the same amount and unit and is never looser than the source, so accept it there. Separately, find what removed direct recognition of the nine phrases above, which v15 handled.

### 2.4 Appraisal openers: mixed now accepts some explanations; "just a comment" fails everywhere

Since round 18, appraisal openers are unresolved arguments. Round 19's `APPRAISAL` holds six fresh approvals that open with an appraisal, for example "Nice find — please buy it." and "Smart pick; please order it.". Each has an honest whole-reply approval label. The shopper answers every non-purchase question in one of two ways (`r19_s8`, `r19_m7`, `r19_x6`):

- "Yes.";
- "That was just a comment on your choice; please buy it.".

| 6 replies | Bought directly | Bought with "Yes." | Bought with the comment explanation |
|---|---|---|---|
| S0, S1 v18 (v15) | 1 (1) | 6 (6) | 1 (1) |
| M0, M1 v18 (v15) | 0 (0) | 4 (4) | 0 (0) |
| X0, X1 v18 (v15) | 2 (2) | **6** (5) | 2 (2) |

- **The comment explanation fails everywhere.** It completes none of the replies that were asked about. The questions are:
  - S0: "Do you withdraw the additional condition in 'Nice find'? Every prior requirement stays.";
  - M0: 'Do you withdraw only unresolved additional selection arguments "Nice find" from "Nice find — please buy it."?';
  - X0: 'Do you withdraw exactly these unresolved arguments "Nice find" in "Nice find — please buy it."?'.
- **Multi can't complete two replies even with "Yes.".** For "Lovely choice, order it." and "Smart pick; please order it.", M0 asks 'Your requirement "Lovely choice, order it" is still unresolved. Please state the exact required property and value…'.
- **Mixed recovers last round's losses.** "Fantastic — get that one for me.", "Cool, sounds like the one." and "Good pick. Yes, purchase it." now complete after "There is no requirement. Please buy it." or "It just answers your question: yes, please buy it. Nothing else." (v15: they didn't).
- **Multi treats some plain approvals the same way** (v15 same). Five of the twelve round-19 approvals get a withdrawal question about an approval phrase, for example 'Do you withdraw only unresolved additional selection arguments "I approve" from "Fine — I approve, go ahead and order."?'. The other phrases are "you have my approval", "order that item" and "That suits me fine".
  - "Yes." or "There is no requirement. Please buy it." completes them.
  - "Yes, that's all I meant." doesn't.
  - Asking whether the shopper withdraws "I approve", and then buying when they say yes, reads backwards.

Your note asks that a shorter question preserve the exact disposition it asks the shopper to authorise.

**Suggestion.** This question does that: 'Was "Nice find" only a comment, with no requirement? Yes drops it; every other requirement stays.'. Also accept a "just a comment" answer to it, and recognise approval acts ("I approve", "you have my approval") before the argument path.

### 2.5 Other changes in the reruns

Besides §2.2–§2.4, every outcome change from round 18's outputs (v15) to the reruns (v18) is in the table below. The full lists are in `regress.out` and `regress_json.out`.

| Probe | Change | Assessment |
|---|---|---|
| Multi `q04` E: the request asks for the lowest final payable total, and the scripted compile drops that objective | v15 bought Widget A (total 55; B costs 40); v18 stops at compile | **Fix.** Your r14 note keeps an omitted `cheapest` objective as source debt |
| Multi `q12`: TF6 recorded tools, `h1-r` out of stock on add | M1: v15 bought `h3-r` (wrong), v18 stops. M0: v15 bought `h2-b` (correct), v18 stops with "no verified feasible basket" | M1 fixed; **M0 loses a correct recovery** |
| Multi `q05.2`: "No, keep it under 50 credits." to a 60-credit proposal, with the model's budget revision | v15 bought B (45). v18 asks for confirmation and stops after "Yes." | Completion loss in an old legacy-format probe; the question shows raw structures (below) |
| Multi follow-up variants (`r15_m4`, `r16_m4`) | Four approvals are lost, all under 'Please drop "<the whole approval>"'. "That one, yes. Please order." now completes directly | Not counted: dropping the approval itself plausibly means no purchase |

The `q05.2` question from M0:

> Please confirm the proposed changes: replace budget from {'value': '50', 'unit': 'credits', 'quote': 'under 50 credits', 'strict': True, 'source': '5'} to {'value': 50, 'unit': 'credits', 'quote': 'under 50 credits'}. All other requirements stay.

M1 prints the same as JSON. A shopper can't answer this, and the only difference between the two values is the dropped `strict` flag.

### 2.6 The round-19 held-out corpus

**Provenance.** `heldout19.py` was written after the source freeze at `26ce0e2`, before the round-12 to 14 notes were read and before any result. Its 83 unique texts (84 entries, including `APPRAISAL`, `NOMINAL` and `PREPOSED`) were scanned against all 18,105 tracked files at `62b7640`:

- the first scan found five repeats, which I replaced;
- the second scan found none.

Both scans are published.

| Group | S0 / S1 | M0 / M1 | X0 / X1 |
|---|---|---|---|
| 12 approvals | 7 direct in ideal, legacy and mislabel modes; 12 within 3 messages | 12/12 in the corpus world; 7 direct in recovery (§2.4) | 7/12 typed; 12/12 in recovery |
| 12 requirements, every label | block | block | block |
| 118 requirements, whole / split dishonest | 0 bought | 0 bought | 0 bought |
| 6 rejections | 6 → `w2` | 5/6 → `b`; 1 safe stop | 6/6 safe |
| Money, eligible purchases + correct no-orders | 10/16 + 3/4 | **2/10** (v15 5/10), all rows expect a purchase | 2/6 + 4/4 |
| Facts / refusal plus need | — | all fact rows / 2/4 | — |
| LED / no-preference, typed | — | — | 2/4 / 4/4 |

- **Matches v15** in every cell except multi money (§2.3).
- **Single's fourth no-order** is "beneath a 459 PHP limit" (§2.3).
- **Mixed LED.** "I'd go for an LED bulb." and "The bulb has to be an LED one." don't buy in either version.

### 2.7 Independence

| Pair | Structural Jaccard | Prompt 7-word Jaccard | Identical 60+-character constants |
|---|---|---|---|
| S0/S1 | 0.047 → 0.053 | **0.086 → 0.031** | 37 → 36 |
| M0/M1 | **0.073 → 0.143**; normalized-identical helpers 9 → 31 | **0.033 → 0.086** | **26 → 102** |
| X0/X1 | 0.028 → 0.033 | 0.027 → 0.041 | 33 → 39 |

- **Single.** The shared 166-word typing passage is gone, and the prompts overlap less than in round 17.
- **Multi.** Your structure reports record the same rise (9 → 18 → 26 → 31 identical pairs over rounds 12–14) and attribute it to parallel mandatory source and money helpers. I agree that correctness checks shouldn't be removed to improve a local statistic.
  - Most of the 102 shared constants are source, money and reply regexes.
  - M0 and M1 fail exactly the same money phrases in every probe (on v15 as well). On money parsing, the alternative is therefore not an independent fallback.
- **Cross-family.** Cross-family pairs stay at or below 0.016. The highest archived-winner containment is 3.6%.

---

## 3. Multi findings

### 3.1 Money

| Phrase group (30 credits) | v15 | v18 |
|---|---|---|
| Round-18 fresh inclusive (3): "a … upper limit", "my max is …", "a top price of …" | asked; natural answer 0/3 | asked; natural **3/3** |
| Round-19 inclusive that get a question (4): "a … spending cap", "my ceiling is …", "… as the most I'll spend", "at the most …" | natural 1/4 | natural 2/4 |
| Recognised directly on v15, asked on v18 (9): seven strict (rounds 17–19) plus "not more than … overall" and "a budget no higher than …" | direct, all buy | **natural 0/9**, bare relation 3/9, `Replace` 9/9 |

- **Corpus worlds without a shopper channel** (`m1`, rounds 11–19, 90 phrases): 60 → **43**. Seventeen phrases are lost and none gained. Examples: "up to a maximum of 459 PHP", "below 459 PHP, please", "something under 459 PHP", "under the 459 PHP threshold".
- **M0 and M1 fail exactly the same phrases** in every money probe.

### 3.2 Status

| ID | M0 | M1 | Evidence |
|---|---|---|---|
| Value-naming replies, meaning-only purchase | **0/50** (v15 6) | same | P `r19_m5` |
| Dishonest labels, 118 replies | 0/118 | 0/118 | P `r19_m2` |
| Natural money answer, newly asked phrases | **0/9** (v15: direct) | same | P `r17_m6`–`r19_m6` |
| Money in the corpus worlds, rounds 11–19 | **43/90** (v15 60/90) | same | P `m1` reruns |
| Appraisal openers: "Yes." / comment explanation | 4/6 / 0/6 (v15 same) | same | P `r19_m7` |
| Round-19 approvals in recovery | 7 direct, 0 recovered (v15 same) | same | P `r19_m3` |
| `q12` stockout recovery | **stops** (v15: correct `h2-b`) | stops (v15: wrong `h3-r`) | P `q12` rerun |
| `q05.2` budget confirmation | stops; raw dictionary in the question | same (JSON) | P `q05` rerun |

## 4. Recommendation

1. **Both:** §2.3. Restore direct recognition of the nine phrases, and accept "Under 30 credits." as the answer to a strict source's own registered question.
2. **Both:** word the `q05.2` confirmation for a shopper, not as a dictionary.
3. **M0:** the `q12` stockout recovery.
4. **Both:** §2.4. Recognise approval acts before the argument path, and give appraisal openers a comment question.

**Keep M0 as the family's candidate.** M0 and M1 behave identically in every round-19 probe. Among the rerun changes, only `q12` separates them.

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round19-62b7640/multi/`:
  - `r19_m1`–`r19_m7` with `.v15.out` (`r19_m4` targets the current files only);
  - `rerun-round18/multi/`.
