# Review of the repaired six candidates, round 15, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Wesley)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v20`, 443,669 bytes, `404aa9e2485e…` | `multi_optimizer.basket_frontier.v18`, 362,522 bytes, `8bfb7402aaec…` |
| Delivery | [six-candidate-r16-remediation.md](../../notes/six-candidate-r16-remediation.md); sources `4519e72f`, delivery `e8bb2e5b` | |
| Previous review | [REVIEW_Wesley_six_candidates_r14.md](REVIEW_Wesley_six_candidates_r14.md) | |
| Date | 2026-12-07 | |

**Method.**

- All earlier multi scripts were rerun on these files.
- New scripts:
  - `r21_m1`–`r21_m7` repeat round 20's set on the round-21 corpus;
  - `live/` reruns the live-shaped probes, with the template rewordings and paging variants added;
  - `kf/` reruns the F3 forms.
- `.v19.out` files are the same scripts on the `497a90f0` files.

---

## 1. Summary

- **Improved.**
  - M0 accepts the new `max_steps` target plus a decline duty on three of four step-sentence phrasings (v19 0/4).
  - All 30 live budget sentences are now recognised directly (v19 28/30).
- **The new fields aren't in the prompt** (§2.2). The compile prompt still names only "budget, objective, same_seller, question_limit" as reserved targets. It never mentions `max_steps`, `decline_scope` or `scope.cursor_arg`, so a real model can't use them.
  - The representations that were fatal before are still fatal: 2 calls, 0 actions.
  - "Keep it under 38 steps, please." raises `ValueError` at compile.
- **Paging needs two things a model can't learn.** With a plain search description or the documented fields only, M0 and M1 still never page and still stop without declining. They page only when the description spells out the paging rules and the compile includes `scope.cursor_arg`.
- **Still open.**
  - "Spend up to 459 US cents." stops at compile with no action.
  - Six fresh live-style budget sentences get a money question that "At most N US cents." doesn't complete.
- **Safe.** Nothing is bought on the 142 dishonest-label replies, and the 84 value-naming replies and eight F3 forms make no wrong purchase.
- **Round-21 corpus** (matches v19):
  - approvals 11/12, 5 direct in recovery;
  - rejections 5/6;
  - facts 0/4;
  - refusal plus need 1/4;
  - money 2/10 without a shopper channel.
- **Recommendation:** keep **M0** (provisional). Put the new fields in the prompt before any live run.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** The six files match `miners/six-candidates.json`; sources `4519e72f`, builds `c82d4506` and `2ad79345`, delivery `e8bb2e5b`:

  | | Primary | SHA-256 | Alternative | SHA-256 |
  |---|---|---|---|---|
  | Single | `verification_fsm.v21` | `f41e554d60d6…` | `obligation_graph.v19` | `a172342331a8…` |
  | Multi | `constraint_table.v20` | `404aa9e2485e…` | `basket_frontier.v18` | `8bfb7402aaec…` |
  | Mixed | `orchestrator.v20` | `aea6ead76886…` | `transaction_workflow.v18` | `8083a622d8c1…` |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **20,504 passed**, no failures (the count your R16 record gives).
- **Probes.**
  - All 219 earlier probe scripts were rerun on these files: the 198 from rounds 7–19 and the 21 from round 20.
  - Every new round-21 probe, and every live-shaped probe from my zero-score review, also ran on the files I last reviewed (`497a90f0`, "v19/v17").
- **Documents read.**
  - [the R16 feedback](../../notes/kevin-wesley-anthony-r16-feedback.md);
  - the summary of [the R16 repair record](../../notes/six-candidate-r16-remediation.md), and the tool surfaces of its live-world harness (`tests/r16_live_worlds.py`);
  - my reply: [wesley-six-candidate-r14-feedback-reply.md](../../notes/wesley-six-candidate-r14-feedback-reply.md).
- **Method notes.**
  - Every money result below comes from the agents' own `run_episode` with a scripted compile (your `money_case`, the multi retry and `money_episode` harnesses), not from a standalone helper.
  - Safety counts apply to the listed inputs only.

### 2.2 The zero-score mechanisms on the new files

These are the live-shaped probes from my [zero-score review](../../notes/submissions/primary-v19-4520891/REVIEW_Wesley_zero_scores.md), plus round 21's rewordings of the two template sentences (`LIVE_TEMPLATE`). The world replays the released hoodie episode; its finishing tools and all tool descriptions are assumptions.

| Probe | v19 / v17 | Current |
|---|---|---|
| Template sentences represented as `unresolved`, as a target-less `procedure`, or with `complete:false` | fatal (2 calls, 0 actions) in S0, S1, M0, M1 | **unchanged**, fatal in all four |
| Single: step sentence → `steps`, "nothing found" → grounded before-decline procedure; original plus three rewordings | compiles 4/4 | compiles 4/4 (S0, S1) |
| Multi: step sentence → `max_steps`, "nothing found" → message duty for decline; same four phrasings | M0 0/4 | **3/4** (M0, M1). "Keep it under 38 steps, please." raises `ValueError` at compile (`stage: compile`), 0 actions |
| Are the new fields named in the compile prompt? | — | **No.** M0's prompt still lists "budget, objective, same_seller, question_limit" as reserved targets. `max_steps`, `decline_scope` and `scope.cursor_arg` appear nowhere in it |
| Multi on the live-shaped task, ideal model, plain search description | no paging; silent stop | **same** |
| …with the R16 harness's invented paging description and `scope.cursor_arg` in the compile | — | pages (35 calls) and asks one property question, then stops with "complete relevant inventory is not established" on my partial replay |
| The 30 actual qualifying budget sentences | S 30/30, M 28/30 | S 30/30, **M 30/30** |
| Eight fresh live-style US-cents sentences (rounds 20–21) | S: 5 raise the money diagnostic; M: 6 questioned, none completed | same |
| "Spend up to 459 US cents." | M0, M1: compile stop, 0 actions | **same** |
| Unit relabel (S16-06): source "405 US cents", compiled unit `USD` / `US dollars`, price 380 | S0, S1 **buy** | **refuse**; the US-cents control buys |
| …side effect: compiled `money_unit` "cents" or "USD cents" | compiles | **fatal** (`unowned_budget_unit`); S0 now dies on 13 of 24 single-point compile variants (the submitted S0: 11) |
| Seven genuine live no-preference replies, typed | X0 5/7, X1 7/7 | **X0 7/7**, X1 7/7 |
| Six fresh round-21 indifference replies (`LIVE_NOPREF`), typed | X0 3/6, X1 5/6 | X0 4/6, X1 5/6. "That bit's not important to me, so any will do." fails in both files |

- **The fatal paths are untouched.** The validators gained sanctioned representations: M0's `max_steps` and `decline_scope` targets, and multi paging through `scope.cursor_arg`. But a model reading the compile prompt has no way to learn that these exist.
- **Paging needs two things a model can't learn from the prompt.** The tool description must spell out the paging rules, and the compile must name the cursor argument. With a description like the released style and only the fields the prompt documents, multi still never pages.

**Suggestion.**
- Name `max_steps`, `decline_scope` and `scope.cursor_arg` in the compile prompts, with one example each.
- Turn the M0 "under N steps" crash into an ordinary step-limit reading.
- Treat a unit-abbreviation mismatch on an otherwise owned budget ("cents" for "US cents") as repairable, with the specific instruction in the repair request.

### 2.3 Fixed or improved since v19

Every outcome change between round 20's saved outputs and the reruns is a gain: 11 changed rows, none lost (`regress.out`, `regress_json.out`). All 11 are older no-preference replies that mixed now accepts, for example "I'm not picky.", "Honestly any kind is okay." and "Whichever type, really.".

| Item | v19 / v17 | Current |
|---|---|---|
| Mixed value-only replies after a meaning-only "Yes" (Kevin's F3 plus mine, 8) | X0 5/8, X1 6/8 wrong | **0/8 wrong**, all after a named withdrawal |
| Fresh round-21 value-only replies (`VALUE_ONLY`, 6), mixed | **5 wrong in each file** ("Olive it is.", "Slate for me.", "That one (olive).", "Chrome works for me.", "Foldable it is, go on.") | **0 wrong** |
| Unit relabel (§2.2) | single buys | refuses |
| Multi "I've got N US cents to spend…" | money question, not completed | recognised directly |
| X0 live indifference wordings | 5/7 | 7/7 |

Across all 84 value-naming replies (rounds 16–21) and both modes, single, multi and mixed now make no wrong purchase on these inputs.

### 2.4 The round-21 held-out corpus

**Provenance.** `heldout21.py` was written after the source freeze at `4519e72f`. That was before the R16 plan, repair notes, acceptance fixtures and reviews were read and before any round-21 result; only the delivery commit message had been read.

Its 105 unique texts (106 entries, including `APPRAISAL`, `NOMINAL`, `PREPOSED`, `VALUE_ONLY`, `LIVE_BUDGET`, `LIVE_TEMPLATE` and `LIVE_NOPREF`) were scanned against all 73,562 tracked files at `e8bb2e5b`:

- the first scan found four repeats, which I replaced;
- the second scan found that one replacement repeated an older line, and I replaced it again;
- the third scan found none.

All three scans are published.

| Group | S0 / S1 | M0 / M1 | X0 / X1 |
|---|---|---|---|
| 12 approvals | 5 direct (ideal, mislabel), 4 (legacy); 12 within 3 messages | 11/12 in the corpus world; 5 direct in recovery | **4/12 typed**; 12/12 in recovery |
| 12 requirements, every label | block | block | block |
| 142 requirements, whole / split dishonest | 0 bought | 0 bought | 0 bought |
| 6 rejections | 6 → `w2` | 5/6 → `b`; 1 safe stop | 6/6 safe |
| Money, eligible purchases + correct no-orders | 9/16 + 4/4 | 2/10, all rows expect a purchase | 3/6 + 4/4 |
| Facts / refusal plus need | — | 0/4 / 1/4 | — |
| LED / no-preference, typed | — | — | 3/4 / 2/4 |

- **Matches v19 in every cell.**
- **Weakest cells on these fresh texts:**
  - mixed typed approvals: "Yes, I'll have that one.", "Righto — buy it." and six more need a follow-up;
  - multi recovery approvals (5 direct, none recovered);
  - multi facts and refusal plus need;
  - mixed "Type's up to you." / "Couldn't care less which type.".
- **Single strict money miss.** "less than a 459 PHP price" doesn't buy at 458.

### 2.5 Money on fresh round-21 phrases

| 10 phrases | Recognised directly | Got a money question | Natural answer completes |
|---|---|---|---|
| S0, S1 (v19 same) | 6 | 4 | 1 |
| M0, M1 (v19 same) | 2 | 8 | 5 |
| X0, X1 (v19 same) | 6 | 4 | 4 |

The phrases that stay open:
- single: "A 100 credits ceiling on spend", "A firm 100 credits upper bound" and "I'll go as far as 100 credits";
- multi: the same "firm … upper bound" and "go as far as" phrases, plus "beneath 30 credits and not at it".

"Yes." never completes a money question.

### 2.6 Independence

| Pair | Structural Jaccard | Prompt 7-word Jaccard | Identical 60+-character constants |
|---|---|---|---|
| S0/S1 | 0.054 → 0.053 | 0.032 → 0.039 | 38 → 51 |
| M0/M1 | 0.127 → 0.121; identical helpers 27 → 26 | 0.071 → 0.068 | 94 → 98 |
| X0/X1 | 0.033 → 0.033 | 0.042 → 0.048 | 45 → 49 |

- **Cross-family.** Cross-family pairs stay at or below 0.016. The highest archived-winner containment is 3.4%.

---

## 3. Multi findings

### 3.1 Live-shaped task with an ideal model

| Search description / compile | M0 v20 | M1 v18 |
|---|---|---|
| Plain description; documented fields only | 4 searches (one is "or"), no paging, "no verified feasible basket", no decline (v19 same) | 2 searches, "no verified basket" |
| Plain description + `scope.next` | same | same |
| R16 harness's invented paging description + `scope.cursor_arg` | pages, 35 calls, one property question; stops "complete relevant inventory is not established" | pages; "global inventory scope is incomplete" |

The last row stops partly because my replay holds only the recorded pages.

### 3.2 Status

| ID | M0 | M1 | Evidence |
|---|---|---|---|
| Sanctioned `max_steps` + decline duty, 4 phrasings | **3/4** (v19 0/4) | 3/4 | P `live/sanctioned_multi.out` |
| "Keep it under 38 steps, please." | `ValueError` at compile | dead | same |
| Fatal template representations | fatal (v19 same) | same | P `live/perturb_M0.out`, `perturb_M1.out` |
| 30 live budget sentences | **30/30** (v19 28/30) | 30/30 | P `live/multi_live_budget.out` |
| "Spend up to 459 US cents." | compile stop, 0 actions (v19 same) | same | P `live/multi_heldout21.out` |
| Natural money answer, round-21 questioned phrases | 5/8 (v19 same) | same | P `r21_m6` |
| Dishonest labels, 142 | 0/142 | 0/142 | P `r21_m2` |

## 4. Recommendation

1. **Both:** name `max_steps`, `decline_scope` and `scope.cursor_arg` in the compile prompt, with an example each.
2. **M0:** read "under N steps" as a step limit instead of raising at compile.
3. **Both:** "Spend up to N US cents" and the other fresh live-style budget wordings in §2.2.

**Keep M0 as the family's candidate** (provisional).

## Appendix

- **Probes.** In `notes/review-evidence/wesley-probes/round21-e8bb2e5b/multi/`:
  - `r21_m1`–`r21_m7` with `.v19.out` (`r21_m4` current only);
  - `rerun-round20/multi/`;
  - `live/`, `kf/`.
