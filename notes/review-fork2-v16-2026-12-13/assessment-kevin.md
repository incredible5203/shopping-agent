# Assessment of the v16 reviews (Kevin's builder session)

December 13, 2026, about 11:45 UTC. Written on the user's instruction (translated): "Examine the three reviews of
v16."

**The reviews** (originals unchanged):

| Review | Commit | File | Recommendation |
|---|---|---|---|
| Anthony | `92932d063` | [review_Anthony.md](review_Anthony.md) | v16, if the race-53 addendum is committed and the submission is made by about 14:00 UTC; otherwise v15 |
| Kevin's Claude session | `604925afe` | [v16-review_KevinClaude.md](../review-fork2-v16-kevinclaude-2026-12-13/v16-review_KevinClaude.md) | v16. New: the decline fill is the endgame's second cause, for the next version |
| Wesley's Claude session | `1ab73b5ca` | [review_KevinClaude.md](../review-fork2-v16-wesley-2026-12-13/review_KevinClaude.md) | v16 by a small margin. Before the submission: the addendum, plus pre-declared judge repairs (above all a role-free finishing rule). v17: return the decline fill to `stated_fit` |

**All three find D1-out clean and recommend v16.** The conditions are the same in substance: a dated race-53
addendum before the submission. Wesley adds that the judge must be repaired, or it will stop on race 53.

No paid call was made here. The source was read as text only.

## 1. Verified here

| Claim | Check | Result |
|---|---|---|
| The committed race-52 `field_silent` output differs from a re-run (Wesley J8) | The race-52 replay inputs rebuilt from `raw2` with the current engine (`run_pipeline.sh`, a new work directory), then `field_silent.py` (v13, v14) and `field_own.py` (v12) re-run | **Confirmed, and the cause is found.** The first race-52 inputs (needs, parsed replies) were built before the engine knew race 52's tool names. Re-built: 1645/458/625/719 (Wesley's figures). **Gate 3's conclusion stands:** v13 and v14 are still identical. **E2-2 changes:** v12's veto on race 52 nets **−22** at the steps the runs had (29 harms, 7 rescues) and **−19** with 20 steps left (28 harms, 9 rescues). The record said 0 and +1. The pre-registered prediction "net ≤ 0" holds clearly, and "the veto's race-52 cost was near zero" is wrong |
| The decline fill is fork-only: the fork's `cart_stated_fits` takes `ranked_fits`, the source's `stated_fit` (Kevin-Claude, Wesley) | `cart_stated_fits` in `agent_v16.py:11969-11975` and `control/agent_v8.py:11213-11217` (text) | **Confirmed in code.** `ranked_fits` is in v0 and absent from the source. The race-52 link (`t-427b025a79`, `t-88b1a1a9da`) is by signature, as both reviews say |
| The source has a disciplined late cheapest swap (`late_swap`, `swap_checkout`, `check_swaps`) (Wesley) | `def` counts in the source and v16 | **Confirmed.** All three are in both. The v16 plan's "the source has no such action" is inaccurate |
| D1-out is clean: only `pick_swap`, its decorator, its state and its call site go (all three) | The build log's diff and AST checks; the three reviews' AST scans agree | **Confirmed** (all three, independently) |

## 2. Findings, assessed

| Finding | Reviewer | Verdict |
|---|---|---|
| v16 is fit to race and the better candidate by a small margin; D1's race net is about 0 ± 1 pass | all three | **Accepted** |
| A step-guarded D1 (`tail()` + 6) would keep every judged replica rescue and block both recorded losses; it is about equal in races | Wesley | **Accepted as a recorded alternative.** D1-out stays the choice: no attributable race gain, source-ward, and no new threshold |
| The race-53 judge is not ready: finishing roles come from a name table that every new race has broken; empty-cart writes are unread; the no-`sasu_v8` fallback median is not computed; the shared-validator null is lenient by about 2 tasks | Wesley | **Accepted.** The role table is the same weakness the race-52 replay just showed (section 1). These repairs are needed whether v15 or v16 is submitted |
| Frozen E-3 misses the per-line swap-and-revert; a swap-then-return monitor is proposed | Wesley | **Accepted as an added report measure** |
| Endgame predictions for v16: Wesley falsify-only (E-1 ≥ 3 or E-2 ≥ 2 falsifies); Kevin-Claude about 2/1/1; Anthony at most `sasu_v8` + 2 / + 1 / + 1 | all three | **Accepted:** Wesley's falsify-only bars as the judge, the other two as reported expectations |
| The decline fill is the endgame's remaining cause; return it to `stated_fit` in v17 | Kevin-Claude, Wesley | **Accepted as the v17 candidate** (one change per version) |
| `t-b47de9595e`: v15 passed it without D1 in run72, so "predicted cost" holds only as a counterfactual | Kevin-Claude | **Accepted.** run73's basket 6 shows D1 making exactly this swap |
| Reverts: 25 of 41 swaps ended with the old line, 16 of them one basket artefact (the brief giving the sneakers item the router's cheapest rule); kind-blindness is not a failing premise | Wesley | **Accepted.** It corrects the plan's "15 of 27" framing |
| Three suite cases that "changed role" (C5, C6, B6) test `swap_line` machinery `silent_hold` still uses; retarget them | Wesley | **Accepted** for the next check update |
| Bytecode from three child launches | Wesley | **Accepted, hygiene** |

## 3. Record corrections (for the user's approval)

1. **The race-52 judgement, E2-2 and section 4.** Restate them from the rebuilt race-52 inputs:
   - E2-2 nets −22 and −19, so the prediction holds;
   - the `silent_hold` counts become 1645/458/625/719, and gate 3 is still identical;
   - the first inputs were built before the engine read race 52's tools.
2. **The v14 build log, gate 3.** Note the rebuilt inputs, and that the result is unchanged.
3. **The v16 plan.**
   - The source has a disciplined late swap (`late_swap` and `swap_checkout`).
   - The revert count is 25 of 41, 16 of them one basket artefact.
4. **The v16 build log.** `d123_replay` now also reads run74: v15 has 8 gains, v16 178 retired.

## 4. Decisions for the user

**The candidate.** All three reviews recommend v16. The plan's condition is a dated race-53 addendum before the
submission.

**What must be done before a submission of either version:**
1. **The judge repairs,** pre-declared and committed:
   - a role-free finishing rule: per world, the tool (and mode value) that ends placed runs is the buy, and the one
     that ends declined runs is the refusal;
   - empty-cart writes read;
   - the fallback median;
   - the shared-validator null restricted to one validator per agent;
   - the swap-then-return monitor added as a report.
2. **The v16 addendum,** with Wesley's falsify-only endgame bars.
3. **The record corrections of section 3,** if approved.
4. **The hot2 staging note** for the chosen version, and the operational checks.

**The timing.** Race 53's qualifying closes at 19:00 UTC (14:00 EST), and about 14:00 UTC is the safe point for the
submission. Items 1 to 3 take about an hour.
