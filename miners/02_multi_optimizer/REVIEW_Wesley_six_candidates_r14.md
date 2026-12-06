# Review of the repaired six candidates, round 14, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Wesley)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v19`, 422,361 bytes, `1f573ff65da4…` | `multi_optimizer.basket_frontier.v17`, 342,341 bytes, `912acf5f5470…` |
| Delivery | [six-candidate-r15-remediation.md](../../notes/six-candidate-r15-remediation.md); sources `73beee99`, delivery `497a90f0` | |
| Previous review | [REVIEW_Wesley_six_candidates_r13.md](REVIEW_Wesley_six_candidates_r13.md) | |
| Date | 2026-12-06 | |

**Method.**

- All earlier multi scripts were rerun on these files.
- New scripts:
  - `r20_m1`–`r20_m7` repeat round 19's set on the round-20 corpus;
  - `live/` holds the live-shaped compile and end-to-end probes, and `kf/` holds the F3-form check.
- `.v18.out` files are the same scripts on the `62b7640` files.

---

## 1. Summary

- **Fixed.**
  - Kevin's F3 forms and five fresh value-only variants: 0/8 wrong (v18 6/8) (§2.4). Seven get 'Do you withdraw only unresolved additional selection arguments "Mauve"…?', and one stops.
  - Strict money phrases now complete after a natural answer: 15/16 over rounds 17–20 (v18 6/16).
  - The "just a comment" explanation completes 6/6 (v18 0/6).
  - The `q05.2` confirmation is readable and completes.
  - `q12b` buys `h2-b` after the stockout.
- **The live blocker is unchanged** (§2.2). `complete:false`, or listing either template sentence as unresolved, gives 2 compile calls and 0 world actions. That is the signature of 58 of 60 live win episodes. The schema has no target for the step limit.
- **Even a perfect model doesn't finish the live-shaped task** (§3.1). M0 and M1 never send the pagination token, and M0 even searches the word "or". They then stop with "no verified feasible basket" without calling decline, which scores as did-not-finish.
- **Still open.**
  - The `q12` stockout recovery (M0) is still lost.
  - "I won't go past 30 credits" can't be completed by a natural answer.
  - Two of the 30 actual live budget sentences and three of four live-style ones get a money question that "At most N US cents." doesn't complete.
- **Round-20 corpus** (match v18):
  - approvals 11/12, 9 direct in recovery;
  - rejections 4/6;
  - round-20 facts M0 0/4;
  - money 3/10 without a shopper channel.
- **Recommendation:** keep **M0**. Fix §2.2 and §3.1 before the next submission.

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

## 3. Multi findings

### 3.1 Live-shaped task with an ideal scripted model

The world replays the released hoodie episode: real tool and argument names, `listings_set`, integer US-cent prices and continuation tokens. The cart, checkout and decline tools are assumed, since they were never observed. The model answers are the careful compile, an ideal listing interpreter and an ideal reply interpreter. The shopper says "Yes." to purchase questions and "No preference." otherwise.

| | Submitted M0 | M0 v19 | M1 v17 |
|---|---|---|---|
| Searches | "sweatshirt or hoodie", "100% cotton", "sweatshirt", "or" | same | first two |
| Follows the continuation token `token_token` | no | no | no |
| End | "no verified feasible basket", no decline | same | "no verified basket" |

The 100% cotton sweatshirts under 8,300 US cents in the replayed store are on later pages: `p-b015bb8aa16a` at 4,818 and `p-63588f714e46` at 5,109.

### 3.2 Status

| ID | M0 | M1 | Evidence |
|---|---|---|---|
| F3 forms, meaning-only purchase | **0/8** (v18 6/8) | same | P `kf/m5.out` |
| Template sentences as unresolved / `complete:false` | **dead** (2 calls, 0 actions) | same | P `live/perturb_M0cur.out`, `perturb_M1cur.out` |
| Live-shaped task, ideal model | no purchase, no decline | same | P `live/ideal_multi_live.out` |
| Strict money, natural answer after a question (rounds 17–20) | **9/10** (v18 0/10) | same | P `r17_m6`–`r20_m6` |
| Dishonest labels, 130 replies | 0/130 | 0/130 | P `r20_m2` |
| `q12` stockout recovery | stops (v18 same) | stops | P `q12` rerun |
| Approval phrase as argument ("put the order through") | open | same | P `r20_m3` |

## 4. Recommendation

1. **Both:** §2.2. Give the step limit and "Nothing found? Just say so" a sanctioned representation.
2. **Both:** §3.1. Bind and use the result continuation, and end with the decline tool when the request says "Nothing found? Just say so", rather than stopping silently.
3. **M0:** `q12`, within the scope your feedback states.

**Keep M0 as the family's candidate.**

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round20-497a90f0/multi/`:
  - `r20_m1`–`r20_m7` with `.v18.out` (`r20_m4` current only);
  - `rerun-round19/multi/`;
  - `live/`, `kf/`.
