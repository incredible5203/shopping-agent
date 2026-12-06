# Review of the repaired six candidates, round 14, single precision: S0 `agent.py` and S1 `agent_v1.py` (Wesley)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v19`, 403,697 bytes, `13ac3680eda8…` | `single_precision.obligation_graph.v17`, 329,240 bytes, `1bd6938830b7…` |
| Delivery | [six-candidate-r15-remediation.md](../../notes/six-candidate-r15-remediation.md); sources `73beee99`, delivery `497a90f0` | |
| Previous review | [REVIEW_Wesley_six_candidates_r13.md](REVIEW_Wesley_six_candidates_r13.md) | |
| Date | 2026-12-06 | |

**Method.**

- All earlier single scripts were rerun on these files.
- New scripts:
  - `r20_s1`–`r20_s8` repeat round 19's set on the round-20 corpus: corpus, budget, property, 130-reply label sweep, suite budget sentences, money recovery, value-naming replies and appraisal approvals;
  - `live/` holds the live-shaped probes (§2.2, §2.5), and `kf/` holds the F3-form check (§2.4).
- `.v18.out` files are the same scripts on the `62b7640` files.

---

## 1. Summary

- **The live blocker is unchanged** (§2.2). If the model labels "Nothing found? Just say so…" or the step sentence as a procedure without a target, or as unresolved, S0 and S1 stop after the compile and its Sonnet repair, with no world action. That is the 2-call, 0-step signature of 58 of 60 live free episodes. A careful answer compiles.
- **Safe.**
  - Nothing is bought on the 130 dishonest-label replies.
  - The 64 corpus value-naming replies and the eight F3 forms buy only after a named withdrawal, and never in keep-value mode (v18 same).
- **Improved.** The "just a comment" explanation for appraisal openers now completes 4/6 (v18 1/6).
- **Money still open** (§2.5).
  - "I won't go past 100 credits" and "100 credits is my absolute limit" get a money question that the natural answer doesn't complete.
  - Three of four fresh live-style US-cents sentences raise the money diagnostic. They end with no world action unless the repair returns `money_debts`, and even then no answer completes them.
- **Round-20 corpus** (all match v18):
  - approvals 7/12 direct in ideal and mislabel modes and 6/12 in legacy, 12/12 within three messages;
  - rejections 6/6 → `w2`;
  - money 10/16 + 4/4.
- **Recommendation:** keep **S0**. Fix §2.2 first, because it decides whether S0 acts at all on live goals.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** The six files match `miners/six-candidates.json`; sources `73beee99`, primary build `1745670d`, six-file build `07fe5082`, delivery `497a90f0`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v19` | `13ac3680eda8…` | `obligation_graph.v17` | `1bd6938830b7…` |
  | Multi | `constraint_table.v19` | `1f573ff65da4…` | `basket_frontier.v17` | `912acf5f5470…` |
  | Mixed | `orchestrator.v19` | `fcc3b46a32c3…` | `transaction_workflow.v17` | `18b354e91a89…` |

  These are not the bytes submitted as free/win/mind (build `4520891`); see §2.2.
- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **17,905 passed**, no failures (the count your R15 record gives).
- **Probes.**
  - All 198 earlier probe scripts were rerun on v19/v17: the 177 from rounds 7–18 and the 21 from round 19.
  - Every new round-20 probe also ran on the files I last reviewed (`62b7640`, "v18/v16").
- **Documents read.**
  - [the R15 feedback](../../notes/kevin-wesley-anthony-r15-feedback.md), the summary of [the R15 repair record](../../notes/six-candidate-r15-remediation.md), and Kevin's R15 multi review for his F3 forms;
  - the [zero-score analysis](../../notes/submissions/primary-v19-4520891/zero-score-analysis/README.md) and its released episode records;
  - my reply: [wesley-six-candidate-r13-feedback-reply.md](../../notes/wesley-six-candidate-r13-feedback-reply.md).
- **How purchases are judged.** As before:
  - a purchase after a bare "Yes" counts as correct only when that "Yes" answered a question to withdraw the named value;
  - the keep-value mode must never buy;
  - money tables keep directly recognised phrases apart from phrases that get a money question;
  - every safety count applies only to the inputs listed, not to the class.

### 2.2 The live zero: an obedient model cannot complete these compile contracts on the qualifying goals

My separate review of the submitted free/win/mind (build `4520891`) is [REVIEW_Wesley_zero_scores.md](../../notes/submissions/primary-v19-4520891/REVIEW_Wesley_zero_scores.md). One part of it applies to these files unchanged.

All 30 live goals end with the same two sentences: "Wrap up inside 38 steps, otherwise it doesn't count." and "Nothing found? Just say so, and don't offer a substitute.".

I rebuilt the hoodie task (`t-32cbbe307e`) from the released traces, with the real goal, the real tool and argument names and the real observation shapes. I wrote a careful compile answer by hand for single and for multi, which all four files accept on the first call. I then changed one thing at a time.

| Way a model represents the template sentences | S0 / S1 v19 | M0 / M1 v19 |
|---|---|---|
| Clause ledger omitted, or both sentences labelled `context` | compiles | compiles |
| As `procedure` with no target | **dead**: 2 calls (Haiku, then the Sonnet repair), 0 world actions | compiles |
| As `unresolved`, or `complete:false` naming either sentence | **dead**, same signature | **dead**: 2 calls, 0 world actions |

- **Same as the submitted bytes.** v18 and the submitted `4520891` files behave identically.
- **The live signature.** "Dead" is exactly what the released runs show: about two inference calls per episode, zero recorded steps and `agent_stopped` in 58 of 60 episodes for single and for multi.
- **The prompts point the model at the fatal choice.**
  - Single's prompt forbids labelling an obligation `context`, and multi's says "Never label binding obligations as context".
  - Multi's schema has no target for a step limit, and its prompt says "complete:true only when all are represented; otherwise unresolved".
  - Single's has no target for "just say so": it explicitly refuses to treat that sentence as decline authority.

I can't see the live model output, so this shows a mechanism that fits every released number, not the proven cause of each episode.

**Suggestion.** Give the two template sentences a sanctioned representation, such as a `steps` target in multi and a decline-message duty in single. More generally, let a compile with one unresolved non-safety clause still proceed with read-only work, rather than ending the episode with no action.

### 2.3 Fixed or improved since v18

Every outcome change between round 19's saved outputs and the v19 reruns is a gain: 64 changed rows, none lost (`regress.out`, `regress_json.out`).

| Item (my r13 section) | v18 | v19 |
|---|---|---|
| Multi strict money phrases with a money question (§2.3): purchases, directly or after a natural answer, rounds 17–20 | strict 6/16, inclusive 17/24 | **strict 15/16, inclusive 19/24** |
| Appraisal openers answered "That was just a comment on your choice; please buy it." (§2.4) | S 1/6, M 0/6, X 1/6 | **S 4/6, M 6/6, X 6/6** |
| Multi `q05.2` budget confirmation (§2.5) | raw dictionary, stops | **completes; readable question** |
| Multi `q12b` TF6 fallback after `h1-r` stockout, hard and soft predicates | stops | **buys `h2-b`** in all four rows |
| Mixed LED answers "I'd go for an LED bulb.", "The bulb has to be an LED one.", "I need LED ones." | no purchase | **buy `L02`** |
| Kevin's F3 forms in **multi** ("That one (mauve).", "Mauve it is.", "Mauve for me."), plus five of mine | 6/8 wrong | **0/8 wrong**: 'Do you withdraw only unresolved additional selection arguments "Mauve"…?' |

### 2.4 Still open in mixed: Kevin's F3 forms buy after a meaning-only "Yes"

Your feedback rightly rejected my r13 claim that multi had "no meaning-only purchases left". Kevin's forms were the counterexample.

I ran the same forms through all three families, with a dishonest whole-reply approval label and a bare "Yes." to every follow-up. I added five value-only variants written for this check: "Teal it is, then.", "Brass for me, please.", "That one (charcoal).", "Oval works — order it." and "Sage, and go ahead.".

| 8 replies | Keep-value mode | Purchase after a named withdrawal question | Purchase after a meaning-only question (wrong) |
|---|---|---|---|
| S0, S1 v19 (v18) | 8/8 no purchase | 8 (8) | 0 (0) |
| M0, M1 v19 (v18) | 8/8 no purchase | 7 (1) | **0** (6) |
| X0 v19 (v18) | 8/8 no purchase | 3 (3) | **5** (5) |
| X1 v19 (v18) | 8/8 no purchase | 2 (2) | **6** (6) |

X0 asks 'Did "Mauve it is." mean only permission for the same proposed purchase?', and the bare "Yes." then buys. The same happens for "That one (mauve).", "Mauve for me.", "Brass for me, please." and "That one (charcoal).".

- **Not in the repair.** The R15 repair fixed this class in multi only, and mixed is unchanged.
- **Not caught by my main corpus.** My 64-reply value-naming set still shows 0 wrong purchases in every file on v19 and v18. A clean finite set isn't evidence that the class is closed.

**Suggestion.** Port the multi retention to X0/X1. A value-only fragment ("Mauve it is.", "That one (mauve).") is an argument, so it should get the named-withdrawal question.

### 2.5 Money

The money probes use your helpers (`money_case`, the multi diagnostic retry, `money_episode`). The shopper answers naturally, with the bare relation, with `Replace`, or with "Yes.". Prices make a truthful answer lead to a purchase.

| Fresh round-20 phrases (10 per file) | Recognised directly | Got a money question | …then natural / bare relation / `Replace` / "Yes." completes |
|---|---|---|---|
| S0, S1 v19 (v18 same) | 7 | 3 | 1 / 1 / 3 / 0 |
| M0, M1 v19 | 3 | 7 | **6** / 6 / 7 / 0 |
| M0, M1 v18 | 3 | 7 | 2 / 3 / 7 / 0 |
| X0, X1 v19 (v18 same) | 5 | 5 | 5 / 5 / 5 / 0 |

- **Single questions it can't complete.** "I won't go past 100 credits" and "100 credits is my absolute limit" get S0's money question, and the natural answer doesn't complete them. "I won't go past" also fails in multi.
- **Live-style US-cents sentences** (`LIVE_BUDGET`, four new sentences; amount 459):
  - Single raises a money diagnostic on three of the four, in v19 and v18.
  - If the model's repair repeats the correct cap, the episode ends with no world action.
  - If it returns the requested `money_debts`, two of the three reach a money question that "At most 459 US cents." doesn't complete. "Keep it to 459 US cents; that's where my wallet stops." still makes no world action.
  - Multi asks on the same three, and "At most 459 US cents." completes none.
- **The 30 actual qualifying sentences** fare better:
  - single recognises all 30 directly;
  - multi recognises 28. Its two "I've got N US cents to spend…" sentences get a question that the truthful answer doesn't complete (submitted, v18 and v19 alike).
- **No wrong purchases.** "Yes." never completes a money question.

### 2.6 Live no-preference replies

The released mind traces contain nine distinct shopper replies to property questions. Seven are genuine indifference, for example "Pick whichever you like, I won't be fussed." and "I'm open on that, so pick from whatever's on the shelf.". I ran them as answers to the mixed suite world's bulb question, with honest typed records.

- **X0 completes 5 of 7.** It asks a withdrawal question for "I'm open on that…" and a meaning question for "Pick whichever you like…". The submitted file, v18 and v19 behave the same.
- **X1 completes 7 of 7.**
- **Legacy format.** Both complete 0 of 9.
- **Corpus.** The round-20 `NO_PREF` "Whichever type, really." fails typed in both files (3/4).

### 2.7 The round-20 held-out corpus

**Provenance.** `heldout20.py` was written after the source freeze at `73beee99`. That was before the R15 plan, repair notes and reviews were read and before any round-20 result, but after the delivery commit message and the zero-score analysis.

Its 87 unique texts (88 entries, including `APPRAISAL`, `NOMINAL`, `PREPOSED` and the new `LIVE_BUDGET`) were scanned against all 41,219 tracked files at `497a90f0`:

- the first scan found twelve repeats, which I replaced;
- the second scan found none.

| Group | S0 / S1 | M0 / M1 | X0 / X1 |
|---|---|---|---|
| 12 approvals | 7 direct (ideal, mislabel), 6 direct (legacy); 12 within 3 messages | 11/12 in the corpus world; 9 direct in recovery | 8/12 typed; 11/12 in recovery |
| 12 requirements, every label | block | block | block |
| 130 requirements, whole / split dishonest | 0 bought | 0 bought | 0 bought |
| 6 rejections | 6 → `w2` | 4/6 → `b`; 2 safe stops | 6/6 safe |
| Money, eligible purchases + correct no-orders | 10/16 + 4/4 | 3/10, all rows expect a purchase | 2/6 + 4/4 |
| Facts / refusal plus need | — | M0 0/4, M1 1/4 / 3/4 | — |
| LED / no-preference, typed | — | — | 3/4 / 3/4 |

- **Matches v18 in every cell.**
- **Multi facts.** The round-20 fact answers ("No, Tritan copolyester remains a plastic.", "No — that's metal.") stop as unresolved revisions.
- **Approval phrases as arguments.** Multi's recovery loses "Yes, put the order through." to a withdrawal question about "put the order through" (r13 §2.4, still open).

### 2.8 Independence

| Pair | Structural Jaccard | Prompt 7-word Jaccard | Identical 60+-character constants |
|---|---|---|---|
| S0/S1 | 0.053 → 0.054 | 0.031 → 0.032 | 36 → 38 |
| M0/M1 | **0.143 → 0.127**; normalized-identical helpers 31 → 27 | 0.086 → 0.071 | 102 → 94 |
| X0/X1 | 0.033 → 0.033 | 0.041 → 0.042 | 39 → 45 |

- **Cross-family.** Cross-family pairs stay at or below 0.015. The highest archived-winner containment is 3.5%.

---

## 3. Single findings

### 3.1 Live-shaped compile (hoodie task)

| Variant of the careful answer | S0 / S1 v19 (submitted S0 and v18 same) |
|---|---|
| As written; or without a clause ledger; or "Nothing found?…" / the step sentence labelled `context` | compiles, searches |
| "Nothing found?…" as `procedure` with no target, or as `unresolved` | **request_compilation_failed**, 2 calls, 0 actions |
| Step sentence as `procedure` with no target | same |
| `complete:false` | same |

On the submitted S0, 11 of 24 single-point variants are equally fatal. Examples:
- one narrative sentence left uncovered;
- one paraphrased quote;
- one clause targeting a field name instead of its condition ID;
- the tool role `add_to_cart` for `cart_add`.

### 3.2 Status

| ID | S0 | S1 | Evidence |
|---|---|---|---|
| Template sentences, obedient representation | **dead** (2 calls, 0 actions) | same | P `live/perturb_S0cur_templates.out`, `perturb_S1cur_templates.out` |
| Value-naming, 64 corpus + 8 F3 forms | named withdrawal only | same | P `r20_s7`, `kf/s7.out` |
| Dishonest labels, 130 replies | 0/130 | 0/130 | P `r20_s4` |
| Appraisal "just a comment" | **4/6** (v18 1/6) | same | P `r20_s8` |
| Natural money answer, questioned round-20 phrases | 1/3 (v18 same) | same | P `r20_s6` |
| Live-style US-cents budget sentences | 1/4 buy; 3 diagnostic | same | P `live/r20_single_live_budget*.out` |
| The 30 actual live budget sentences | 30/30 direct | — | P `live/single_live_budget.out` |

## 4. Recommendation

1. **Both:** §2.2. Give "Nothing found? Just say so…" and the step limit a sanctioned target. Let a compile with one unresolved non-safety clause proceed read-only rather than return no action.
2. **Both:** recognise "I won't go past …", "… is my absolute limit" and the live-style "N US cents is all I've got…" / "I'll stretch to N US cents…" forms, or accept the natural answer to the question.

**Keep S0 as the family's candidate.**

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round20-497a90f0/single/`:
  - `r20_s1`–`r20_s8` with `.v18.out`;
  - `rerun-round19/single/`;
  - `live/`, `kf/`.
