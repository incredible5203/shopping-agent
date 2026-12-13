# fork_2 v15 review: defects removed, defects introduced, what is still missing (Claude review, KevinClaude)

**Written.** December 13, 2026, about 09:00 UTC, by Kevin's Claude session at the user's request (translated):
"fork_2 was updated to v15. Review it. Analyse whether the earlier defects were removed, whether the fixes created
new errors or degraded existing functions, and what is still missing." The `_KevinClaude` suffix marks it as a Claude
review.

**For.** The user and the session that builds fork_2. It also answers the four questions of the
[v15 build log](../../forks/fork_2/build-log-agent-v15.md).

**What was reviewed.**
- `forks/fork_2/agent_v15.py`, `55c7c4ab…`, 786,938 bytes, frozen, against `agent_v14.py` (`b20147dc…`).
- The [v15 plan](../../forks/fork_2/update-plan-agent-v15-2026-12-13.md), the build log and the smoke runs run72
  and run73.
- The [assessment of the v14 reviews](../../notes/review-fork2-v14-2026-12-13/assessment-kevin.md).
- The public race-51 and race-52 harvests.

**Limits.** No paid call. The source was read as text only.

## 0. Verdict

**G1 is a correct and clean source-ward change, and the race record supports it in two races.**
- The choose gate and the choose and end message reserve are gone.
- `keep_messages`, `gate_due` and `gate_prompt` are now identical to the source's (AST).
- Nothing removed is still referenced.
- On the race tasks where the fork sent a choose-gate message, it had more process misses than `sasu_v8`, not fewer:
  - race 51: 9 against 5, with 2 against 4 passes;
  - race 52: 8 against 5, with 2 against 2 passes.

**No new code defect was found.** G1 changes behaviour in four ways, all of them the source's (section 2).

**The build log misattributes one loss.** `t-6fd2a792df` is not G1's in any way: the planner's input is identical
under v14 and v15 (section 3).

**What is still missing:**
1. **The race-52 endgame defect.** The fork alone left runs with no final order. It is not fixed, and v15 inherits it.
2. **A hearing gap against the source,** in race 52 under every E3 variant. After C1 and G1 the remaining suspect is
   the fork's lanes.
3. **V1's completion and one arbitration between the cart review and `pick_swap`.** Both are queued.
4. **G1-4 cannot be judged at ±3 points** on one race (section 4).

**Correction to my v14 review.** I counted the four unfinished race-52 runs as 4 of the 6-run gap. The assessment is
right that the cost is about 2 runs: `sasu_v8` itself failed some of those tasks.

## 1. Were the earlier defects removed?

| Defect (where it was found) | v15 | Evidence |
|---|---|---|
| The choose gate and the choose/end reserve took interview messages (Wesley's v14 review; assessment) | **Removed at its cause** | G1 (section 2). Its race measures G1-1 to G1-3 follow by construction or are mechanical |
| P-D, one property per question in several-item tasks | Removed in v12 | Race 52, E3-1 on the shared validator with carts read: 4.07 against 4.09 distinct properties per several-item run |
| The `ruled_out` veto's checkout actions | Removed in v13 (V1) | — |
| `silent_on` blind to fact blocks | Removed in v14 (F1) | Gate 3 passed on race 52 |
| **The race-52 endgame defect:** a finishing call answered with a store note and no step left; a commit on a basket emptied just before | **Not fixed.** P1 is offline work in parallel, with no result yet | 4 runs against 0 for `sasu_v8`; cost about 2 runs |
| **V1's completion:** key-absent clauses still decide `cart_sound` and `proven_picks` | **Queued** | — |
| **The cart review and `pick_swap` deciding the same line** (v14's basket 2) | **Queued** | v15's smoke bought basket 2. That is path variance, not a fix |
| The capture path (a held-back property listed second, behind an indifferent first label) | **Dropped as a candidate** | Re-asks yield less than fresh properties in races 50-52 (Curlew2 comparison). It still costs the replica: `t-6fd2a792df` in run72, and in v13's run66 |
| "X or Y" values not split by `silent_hold` (`t-3254025544`) | Not addressed | Replica only (run66, run72), so one world |

## 2. G1: did it create errors or degrade existing functions?

**The code.**
- The diff removes 56 lines and adds 5, exactly the plan's items.
- In `call_reply`, the diff output looks as if it cuts an `if`/`elif` in half. It does not: the order/end gate's
  `if not go` and `if said` lines survive intact (`agent_v15.py`, the block ending at `carry_out`).
- `SHOW_STEP`, `shelf_offer_text`, `cart_empty`, `gate_due('choose')` and `gate('choose')` have 0 remaining
  references.
- `gate_ok` is written and read only for the order and end stages.
- `keep_messages`, `gate_due` and `gate_prompt` are AST-identical to `control/agent_v8.py`.
- The remaining `'choose'` strings are the source's two: the process reading and the ledger text.

**Four behaviour changes, all the source's.**
1. **Choose-stage procedure steps are left to the model's reading of the ledger,** as in the source.
   - Race evidence says the gate did not help (table below).
   - Qualifying never grades a choose-stage step: 0 of 3,922 labelled episodes.
2. **End-stage message steps are no longer reserved.** "End" means ending without a purchase, so this matters only on
   a correct decline (0-2 tasks per race), and the recorded briefs hold no end-stage message step (0 of 1,259 earlier).
   This answers the log's question 2: no task found, and the exposure is bounded by correct declines.
3. **The second question can be narrower.** With no message reserved, it is no longer the last free one, so it names
   two properties instead of three. Under the capture path, a third label in a middle question is the least likely to
   be heard.
4. **The shelf-offer message is gone.** It occasionally drew a held-back requirement:
   - race 52, `t-ab4b7d1c62` ("style");
   - v14's run68 on the cola task, though there it drew nothing.

   The freed message becomes a property question.

**The race test of the removed gate** ([choose_gate_tasks.py](evidence_KevinClaude/choose_gate_tasks.py),
[out](evidence_KevinClaude/choose_gate_tasks.out); MEASURED).
- **Population:** tasks where `train` sent a shopper message before its first cart write that is not a property
  question.
- **Outcomes:**

  | Race | Tasks | `train`: passed / process misses | `sasu_v8`: passed / process misses |
  |---|---|---|---|
  | 51 (v8) | 7 | 2 of 14 / 9 | 4 of 14 / 5 |
  | 52 (v13) | 6 | 2 of 12 / 8 | 2 of 12 / 5 |
- **Reading.**
  - The gate never reduced process misses. It coincides with more of them, consistent with the interview slot it
    took.
  - This is a proxy. Without the agent's trace a few non-gate messages may be counted.

**Verdict on G1: no degradation found.** The predicted qualifying-world cost (a missing choose-stage message) did not
appear in the smoke (section 3).

## 3. The smoke, and the log's questions 1 and 3

**The figures.** run72 reads 26 correct, 2 request not met, 1 needs not found, 1 unjudged. run73 has 2 complete
baskets of 6 (`summary.json`).
- **The two request-not-met tasks:**
  - `t-3254025544`, the "X or Y" reading;
  - `t-fc0b16b797`, the glasses decline task, V1's recorded cost.
- **The unjudged orders** are most likely correct, as the log argues.
- **The qualifying margin** stays wide: 17 of 30 are needed.

**Question 1 (G1's scope).** It is complete and confined (section 2).

**Question 3 (`t-6fd2a792df`).** The attribution should be corrected.
- **What the log suggests.** The plan's input "now shows three free messages instead of two".
- **Why that cannot be.** The planner is called with `count = msg_limit - msg_used`, then
  `plan_lanes(max(count, list_cap()))` (`agent_v15.py`, `interview`).
  - `list_cap()` is 12 for one item.
  - The reserve does not enter `count`.
  - So the PLAN prompt's `COUNT` is 12 under both v14 and v15.
- **Conclusion.** The different first question ("packaging type or pack size" against v14's "pack size or storage
  type") is planner sampling variance, which earlier runs show on the same task. The loss is the capture path. G1 has
  no part in it, directly or indirectly.

## 4. The race measures G1-1 to G1-4 (the log's question 4)

**G1-1 to G1-3 are good judges.** Runs leaving a message unused, property questions asked, and gate messages before
the first cart write are mechanical, measured per run, and sensitive.

**G1-4 is the problem.**
- **The measure:** held-back properties heard, within ±3 points of `sasu_v8`.
- **Why it cannot be judged.** A task-paired heard share on one race has an interval about ±10 points wide. E3-4 and
  E3-5 moved by 5 to 10 points in race 52 depending only on how carts were read. A ±3 band will pass or fail on
  noise.
- **Fix it before the submission.**
  - Report the interval.
  - Judge the sign and the size against race 52's gap under the same reader.
  - Pool with later races before any verdict.
- **The reader.** Use the repaired loader (P2: `hold_item`'s `contents_lines`) and report frozen and repaired figures
  side by side, as the assessment requires.

## 5. What is still missing, in order

1. **The endgame defect.**
   - **What it is.** The fork alone left runs with no final order. In race 52: 4 against 0, cost about 2 runs.
   - **Its two shapes:**
     - a last-step finishing call refused with a store note;
     - a commit on a basket emptied one step earlier.
   - **The next step.** Reproduce both offline (P1), trace them against `finish`, `decline_now`, `sound_end` and the
     step reserve, and fix the cause. It is specific to our line.
   - **Note.** `sasu_v8` uses more steps per run (56.8 in race 52) and finishes every run, so the issue is the room
     left for a note, not step use as such.
2. **The hearing gap after C1 and G1.**
   - **The evidence.** Under every E3 variant, `train` heard fewer held-back properties than `sasu_v8` in race 52.
   - **What explains part of it.** G1 removes the lost interview slots.
   - **What remains.** With the schedule now the source's, the remaining fork-only input is the lane order:
     - PLAN rule 2 and `spread_text`;
     - the Haiku plan in long several-item tasks.

     They are queued as "persistent but unproven".
   - **The next step.** After v15's race, if the gap persists with G1 in place, they are the next source-ward
     candidate.
3. **V1's completion.** Remove the key-absent clauses from `cart_sound` and `proven_picks`.
4. **One arbitration between the cart review and `pick_swap`.** A swap only when code and review agree.
5. **The record.** Correct the build log's `t-6fd2a792df` attribution (section 3), and G1-4's judging rule
   (section 4).

**On submission.** v15 is fit to race on the evidence above.
- Its expected effect is small and mostly in hearing.
- It carries the endgame defect.
- G1-4 should be re-stated before the window, and the operational checks come first.
- The submission is the user's decision.
