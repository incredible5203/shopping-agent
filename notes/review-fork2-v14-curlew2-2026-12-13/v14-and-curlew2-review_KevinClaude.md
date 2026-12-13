# fork_2 v14, and what to take from Curlew2 v2 (Claude review, KevinClaude)

**Written.** December 13, 2026, about 05:30 UTC, by Kevin's Claude session at the user's request (translated): "fork_2
was updated to v14. Review v14, compare Curlew2 v2, which took first place in race 52, and say whether it has
strengths worth adopting. If we adopt them, how do we avoid conflicts between functions and raise real performance?"
The `_KevinClaude` suffix marks it as a Claude review.

**For.** The user and the session that builds fork_2.

**What was reviewed.**
- The v14 build: `forks/fork_2/agent.py` = `dist/agent.py`, `b20147dc…`, not yet frozen.
- Its [plan](../../forks/fork_2/update-plan-agent-v14-2026-12-12.md) and
  [build log](../../forks/fork_2/build-log-agent-v14.md).
- Curlew2 v2: `winners/agents/06b0998b-85f8-7f0a-8000-20bc63d2e41d/agent.py`, 660,001 bytes, public since
  2026-12-02. Another session had just fetched it. It was read as text and never executed.

**Method.**
- I checked v14 directly.
- Two separate agents did the Curlew2 work:
  - a static, stage-by-stage comparison of Curlew2, `sasu_v8` and fork_2;
  - a task-paired comparison of race behaviour in races 50, 51 and 52, from the public feedback.
- No paid call was made, and no agent was executed.

## 0. Verdict

**v14 is a correct, source-ward change.**
- F1 is one line of `silent_on`, which becomes three.
- It can only fire less than v13.
- Its smoke losses are not F1's.

**Race 52 shows two things v14 inherits.**
- **The question schedule now matches the source.** E3's main measure: distinct properties per several-item run were
  4.1 for `train` v3 against 4.0 for `sasu_v8`. In race 51 they were 2.70 against 4.98. C1 did what it was built
  to do.
- **A new endgame defect.**
  - `train` v3 (v13) had 4 runs that did not finish. `sasu_v8` and Curlew2 had none.
  - All four ended at the step limit just after a store note.
  - They account for 4 of the 6-run gap to `sasu_v8` in race 52 (54 against 60 passes).
  - Trace it before v14 is frozen or submitted (section 2).

**Curlew2's race-52 first place does not come from race 52.**
- Its race-52 score was 0.3223, below `sasu_v8`'s 0.3333. Its rank comes from the three-race window, which carries its
  race-50 score of 0.45.
- Paired by task, it passed more than `sasu_v8` only in race 50 (+7.2 points, from one-item tasks). It did not in
  races 51 and 52, and it never did in several-item tasks.

**No Curlew2 mechanism has a measured race gain over fork_2's base.**
- **Its one distinct behaviour repeated in two races:** wider questions that name more held-back properties.
  - It does not hear more of them.
  - It draws more pacing replies.
- **Its re-ask of the second-listed property** (the capture fix) yields about +0.02 heard held-back properties per run.
- **It searches less** (8-13 fewer searches, 8-17 fewer steps per run), with no measured outcome effect either way.
- **It is weaker than fork_2 on procedure duties.**
- **Its model budget is about twice fork_2's,** so it is not a clean comparison.

**What to take is a set of principles that our own evidence already supports, not code:**
1. Finish V1: no key-absent veto anywhere, including the decline-to-purchase conversion.
2. Step economy in search, to keep room for the endgame.
3. The lever neither agent uses: lead each question with the likeliest held-back property. A held-back property
   listed first is drawn out 87-88% of the time; listed later, 40-46%.

Section 5 sets out how to adopt any of them without two functions deciding the same thing.

## 1. v14

**The diff** (`diff agent_v13.py agent.py`):
- `silent_on`'s last line, `return not _near_holds(value, text)`, becomes two steps:
  - if the record's string text holds the value, the line is not silent;
  - otherwise the line is silent only when no single fact-block value holds it.
- Nothing else changes.
- `agent.py` and `dist/agent.py` are `b20147dc…`, as the log records.

**It can only fire less.**
- Every line v14 calls silent is also silent in v13.
- Every behaviour change is therefore a v13 `silent_hold` search or swap that no longer happens. `silent_hold` is
  fork-only (D3), so the change is source-ward.
- **A side effect:** a value found under an unrelated fact key now also counts as "not silent". This can only make
  v14 act like the source, which has no D3.

**Offline gates.**
- 45 of 46 checks give v13's output. Only `d123_replay`'s D3 rows differ: searches on correct lines fall from 19 to 6;
  searches on wrong lines are unchanged.
- The race replay reproduces prototype B. Moves off accepted listings at 20 steps of room go from 0/16/1 to 0/0/0,
  and the rescues are unchanged.
- The cross-replay diverges only at v13's `silent_hold` searches.

All of these check out.

**The smoke.**
- The lowered caps refused calls in five episodes. Rerunning those five alone and splicing them in is fair, because
  the refusals were an artifact of the runner, not of the agent.
- Result: replica 29/30, baskets 16/24.
- `t-e622afe641`'s first-run loss was the cap's: the Sonnet plan calls were refused.

**Basket 2 is not F1's. It is a case of two functions deciding the same line:**
1. the cart review called the jogger "not a sweatshirt or hoodie";
2. the model swapped in the pullover;
3. `pick_swap`, under the cheapest pick, swapped the jogger back;
4. the model, trusting the review, declined at the step limit.

The replica labels the jogger correct. This is the pattern section 5 is about.

**Gate 3,** the race-52 check of F1, is still to run (`field_silent.py`). Race 52's feedback is now harvested
(`race52-2026-12-13/raw2/`, complete at 04:46 UTC).

## 2. Race 52: what it says about v13, and so about v14

These figures are from the race-behaviour comparison (task-paired, both validators; MEASURED).

| | Curlew2 v2 | `sasu_v8` | `train` v3 (v13) |
|---|---|---|---|
| Passes, of 180 | 58 | 60 | 54 |
| Wrong item ordered | 2 | 11 | 9 |
| Wrong decline | 46 | 30 | 33 |
| Process miss | 65 | 65 | 67 |
| Not the best option | 9 | 13 | 11 |
| Did not finish | 0 | 0 | **4** |
| Distinct properties per several-item run | 5.7 | 4.0 | **4.1** |

**`train` v3's four unfinished runs,** from the transcripts:
- **`t-2a1f5b1683`, both validators.** The run re-carted at steps 48-49 and checked out at step 50. The store refused
  the checkout with a relaxation note ("I'll let go of style after all"), and no step was left to re-order.
- **`t-427b025a79`.**
  - Step 44 emptied the basket.
  - Step 45 sent the no-purchase call, which the store refused with "Leave color off the list of conditions now".
  - Step 46 sent the commit with an empty basket, and the store answered with an error (`E49`).
  - The run ended.
- **`t-88b1a1a9da`.** It ended at step 46 with a finishing call after two basket writes. Not traced in detail.

**What they share.**
- A store note arrived on the finishing call, with no room left to act on it: an order refused with a change, or a
  no-purchase call refused with a relaxation.
- In the second shape, the run committed a basket it had just emptied.

**Why it matters.**
- These runs ended at steps 46-50 with the finishing call as their last act. For scale, in race 52 Curlew2's runs
  average 40.1 steps and `sasu_v8`'s 56.8. `sasu_v8` uses more steps and still finished every run, so the cause is
  the reserve for acting on a note, not the step count itself.
- Race 51's analysis (`10d`) saw relaxation notes on no-purchase calls in one race. Race 52 makes it two.
- The cause sits in fork_2's endgame step reserve and in its handling of a refused finishing call. It is not traced
  yet: the agent's own trace is not public.
- **Recommendation:**
  - Reproduce both shapes offline before v14 is frozen. The fixtures are: a refusal note on the last-step checkout,
    and a relaxation note after a no-purchase call with an emptied cart.
  - Trace them against v13's `finish`, `decline_now` and the step reserve (`tail()`, `finish_keep()`).
  - It is a defect seen in two races and specific to our line, so it is the first candidate for v15.

## 3. Curlew2 v2: what it is

**Lineage** (static comparison, MEASURED).
- It is not a `sasu` derivative. Against `sasu_v8`: 2 identical functions, AST-shingle Jaccard 0.262.
- It belongs to the Big Ben family: Markkefir 0.628, REIGN 0.573, Marklatte 0.560, K3 0.556.
- Its design numbers match `sasu`'s, which suggests a common, heavily rewritten ancestor (INFERRED):
  - spend $0.055 soft and $0.078 hard;
  - 42 loop turns and 60 model calls;
  - deadlines of 165, 210 and 255 s;
  - the same settle and gate designs.

**Budget.** Its per-episode model budget is $0.055/$0.078, trimmed to $0.044/$0.063 for three or more items.
fork_2's ceiling is $0.0377. Any "Curlew wins" reading is confounded by about twice the model spend.

**By stage** (static comparison; the file:line citations are in the evidence notes):

| Stage | Curlew2 | fork_2 v14 |
|---|---|---|
| Interview width | 2 labels first (3 with several items), then 3, 8 or 3 by how the last reply read; full width only on the last message | the source's rule: 2, 3 on the last, single after a pacing reply (C1/C2) |
| Settle (capture) | no "short list, all used" rule: unanswered labels go back to the head of the queue | an unpaced list of up to 3 labels marks every label used (`settle`, the short-list branch); longer lists already requeue (`reorder_lane`) |
| Evidence | no key-absent veto; a key prefixed with the item's name wins; a value found anywhere on the page counts when no key names the property | `ruled_out` key-absent clauses still decide `cart_sound`, `proven_picks` and the candidate pools; no item-prefix rule |
| Checkout | one weak-line hold; weak lines fed to the check as "taken as unmet"; a swap only when code and review agree | D1 `pick_swap`, D3 `silent_hold` and the model review (`check_cart`, `check_overruled`) act separately |
| Ending | after 215 s, a decline becomes a "nearest basket" order on loose hit counts | P-A `sound_end`, D2 `order_proven`, and `finish` filling from `ranked_fits` and `unruled` |
| Procedure duties | gate on order and end only; no choose-stage gate; no code fallback message | choose gate, `code_gate`, refusal record, choose+end reserve (a superset) |
| Search | fewer, shallower searches | the source's deeper paging |

## 4. What races show, and the decision on each mechanism

Curlew2 against `sasu_v8`, task-paired (race-behaviour comparison; MEASURED):

| Measure | Race 50 | Race 51 | Race 52 |
|---|---|---|---|
| Passes, all tasks | **+7.2 points** [−0.6, +15.0] | +0.6 | −1.1 |
| Passes, several-item tasks | 0.0 | −0.8 | 0.0 |
| Properties per question | 3.55 against 2.14 | 3.77 against 2.22 | 2.94 against 2.09 |
| Held-back properties named | **+8.8** [+1.6, +16.6] | **+9.3** [+2.5, +16.5] | +2.9 (not significant) |
| Held-back properties heard | +2.0 (not significant) | +5.2 (not significant) | −1.2 |
| Pacing replies | +1.1 | **+2.2** | **+5.9** |
| Re-asking the second-listed property: held-back heard per run | +0.017 | +0.022 | 0 |
| Searches per run | 12.9 against 21.4 | 14.9 against 22.7 | 16.0 against 29.0 |

**The shopper's rule, measured across the field.**
- In worlds that never pace, a stacked question draws out an unheard held-back property 87-88% of the time when that
  property is listed first, and 40-46% when it is listed later.
- In pacing worlds, drawing it out falls with question width.
- On placed orders, a run that did not hear every held-back property got a process miss 92-100% of the time, whether
  or not it had asked about them. What scores is hearing, not asking.

| Curlew2 mechanism | Decision | Reason |
|---|---|---|
| Wider questions (width by last reply) | **Do not adopt** | More named, not more heard. More pacing replies (race 52 had pacing in 3 of 3 worlds). It collides with C1/C2, whose source rule raced to equivalence in race 52. |
| Requeue on settle (the capture fix) | **Do not adopt now** | Measured payoff about +0.02 heard per run in races. It is a departure from the source. It is cheap and contained (delete the short-list branch; `reorder_lane` already requeues), so it could be revisited once M1 is validated. |
| No key-absent veto; page-word fallback; item-prefixed key | **Adopt the principle, as fork_2's own change** | Our own evidence already says the key-absent clause misfires in three races (replay) and on 9-23% of the practice world's accepted listings. V1 removed its checkout actions; it still decides P-A's decline-to-purchase conversion (`cart_sound`) and `proven_picks`. Finish V1 there; consider the item-prefix rule only with evidence of misbinding. |
| Weak-line hold, weak lines fed to the check | **Do not add** | It overlaps D3 `silent_hold`. Only one of the two may decide whether a silent line is replaced; F1 has just narrowed D3. |
| "Nearest basket" after 215 s | **Do not adopt** | Loose hit counts bring back listings the evidence excludes. fork_2's P-A, D2 and finish fill already cover the case. In race 52 Curlew2 had more wrong declines than `sasu_v8` (46 against 30). |
| Leaner search | **Take as a step-budget lever** | No measured outcome cost in three races. The race-52 endgame failures ran out of steps. Measure fork_2's own search depth and steps against the endgame reserve before any change. |
| Notes beside a reply sent to the note reader; requirement scoping across items | **Record; no package** | No race evidence for either. Scoping is additive, if a case appears. |
| Budget profile | **Not applicable** | fork_2's ceiling follows AGENTS.md run-cost rule 3. |

**The lever neither agent uses.**
- Both lead with a held-back property in only 27-37% of questions.
- Moving the likeliest held-back property to first place is where the field's own data shows the largest gain: 87-88%
  drawn out first, against 40-46% later.
- That is a planner-ranking question: which property the request hints at, and which properties vary on the shelf.
  It must be judged under the principle: learned on earlier races and judged on a later one. A store-category table
  (R4) has already been ruled out.

## 5. How to adopt without conflicts between functions, so that real performance rises

The race-52 basket-2 loss and the record of v8-v13 show the failure mode: two mechanisms decide the same thing and
undo each other until the steps run out. These rules prevent it.

1. **One owner per decision.** List every decision and the single function that owns it:
   - question width; lane order; which labels are spent;
   - requirement evidence;
   - checkout hold; line replacement;
   - decline or purchase; the finish.

   An adopted mechanism replaces the owner and the old code is removed. Nothing is added beside the owner.
2. **A line replaced by code is not reopened by another function.** In basket 2, the review, `pick_swap` and the
   model each changed the same line.
   - Give the model review and `pick_swap` one arbitration: a swap only when code and review agree, as Curlew2 does.
     Otherwise one advisory note, and no code swap.
   - Measure it on the replica's recorded states and on the race replay.
3. **One evidence function for every path.** The same verdict must be used by the checkout, `cart_sound`,
   `proven_picks`, the pools and the finish. Today `ruled_out` still decides some of them after V1. Two evidence
   definitions are how a cart is "sound" on one path and "ruled out" on another.
4. **Cost every adopted mechanism under the $0.0377 ceiling.** Curlew2's designs assume about twice the budget.
   Under fork_2's ceiling, an extra heavy call is silently routed to Haiku or skipped, which changes behaviour.
5. **Keep the endgame reserve sacred.** Adopted mechanisms may not spend the steps that the finish, a refused
   checkout's re-order, or a relaxation note need. Race 52's four unfinished runs are the cost of breaking this.
6. **Judge each change with the instrument for its stage, one at a time, against v14 and the source:**
   - **evidence and checkout:** the race replay (races 49-52);
   - **dialogue:** M1 once validated, then the next race out of sample;
   - **endgame:** the two offline fixtures of section 2.

   Predictions are pre-registered. A change that wins only in one race's world is not kept.

## 6. Recommended order (v15 candidates)

1. **The endgame defect of section 2.** Reproduce it, trace it and fix it at its cause.
   - It is seen in two races, it is specific to our line, and it cost 4 runs in race 52.
   - It needs no budget for the offline work.
2. **Finish V1.** Remove the key-absent clauses from `cart_sound` and `proven_picks` (Codex 1.2, queued in the v14
   plan). Judge it on the race replay and the replica's recorded states; Curlew2's stance is the outside example.
3. **One arbitration between the cart review and `pick_swap`** (section 5, rule 2).
4. **Research, not a package:** a planner ranking that leads with the likeliest held-back property, judged out of
   sample.

v14 itself is fit to freeze after gate 3, with one condition: the endgame defect is inherited, so its fix should
follow quickly, or v14 should not be raced before the defect is at least understood.

## 7. Evidence

[evidence_KevinClaude/](evidence_KevinClaude/):
- **`curlew2-static/`:** the static comparison's notes (`notes.md`) and similarity scripts (`sim.py`, `sim2.py`). The
  file:line citations for every stage are in the notes.
- **`curlew2-races/`:** the race-behaviour comparison.
  - `tools/`: loader, definitions and statistics, per-race analysis, probes.
  - `out/`: per-race tables, the scoreboards against `sasu_v8` and against `train`, probe outputs and per-task lists.

  Rerun with `tools/run_all.sh`. The per-run caches stay outside the repository.
- **The race-52 unfinished runs:** read directly from `/work/_tensor/oro/harvest/race52-2026-12-13/raw2/`, `train` v3
  `06b1d546…`.
