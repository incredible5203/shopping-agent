# Assessment of the v15 reviews (Kevin's builder session)

December 13, 2026, about 09:30 UTC. Written on the user's instruction (translated): "The v15 reviews are done. Check
the review results."

**The reviews** (originals unchanged):

| Review | Commit | File | Recommendation |
|---|---|---|---|
| Wesley's Claude session | `18d05ca1d` | [review_KevinClaude.md](review_KevinClaude.md) | v15 is fit to race. Before a submission: commit the race-measure scripts and the instrument repairs, and restate the judge. v16: remove `pick_swap`'s executed checkout-time swap |
| Kevin's Claude session | `f68d70026` | [v15-review_KevinClaude.md](../review-fork2-v15-kevinclaude-2026-12-13/v15-review_KevinClaude.md) | v15 is fit to race. Restate G1-4 before the window. Next: the endgame defect, then the lane order (`PLAN` rule 2), V1's completion and one review/`pick_swap` arbitration |

There is no Codex review of v15.

**How it was assessed.**
- The claims that correct the record or decide the next step were checked with
  [scripts-kevin/checks_v15.py](scripts-kevin/checks_v15.py) ([out](scripts-kevin/checks_v15.out)).
- Claims backed by a review's own scripts and outputs, and not re-run here, are marked as such.
- No paid call was made. The source was read as text only.

## 1. Verified here

| Claim | Check | Result |
|---|---|---|
| G1 is complete and clean: the five touched functions equal the source; nothing unreachable remains (both) | AST against `control/agent_v8.py` (text) | **Confirmed.** `keep_messages`, `gate_due` and `gate_prompt` are AST-identical to the source. Together with the build gate's originality check (nothing never reached) and the 46 checks, nothing contradicts it |
| `t-6fd2a792df`: G1 has no part in the different first question, because the planner's input carries no free-message count (both) | `interview`, `agent_v15.py:7631-7632` | **Confirmed.** The planner gets `max(msg_limit − msg_used, list_cap())`; the reserve does not enter it. The build log's "indirect at most, through the plan's input" is wrong. The first question differs by sampling; the loss is the capture path |
| `t-3254025544`: the loss is a source-shared statement hold, not the unsplit "X or Y" (Wesley) | run72's trace; `unstated_need` against the source (AST) | **Confirmed.** v15 carted the Pepsi listing (`pack type: single`, labelled correct). The checkout hold said its record "doesn't state 'one can or one bottle'". The model then swapped to the Vexbelvo can (request not met). `unstated_need` is AST-identical to the source. The build log's attribution is wrong |
| The question gain is +3, not +1 (Wesley) | the smokes' `ask` events classed as property questions | **Partly confirmed.** v14 sent 106 property questions and 1 message naming no property; v15 sent 108 and 0. By this classifier the gain is +2, by the review's +3. The build log's "+1" (107 against 108) counted a gate message as a question |
| The endgame defect's first shape: `pick_swap` swaps at checkout keeping only `tail()` steps; when the model reverts, the first real checkout lands on the last step (Wesley) | `pick_swap`'s guard (`left() <= tail() + 1`) and `swap_line`'s step test; the review's fixture outputs | **The mechanism is confirmed** in the code. The review's fixture reproduces it in v8 to v15 and not in v0 or v3. **The race attribution is inferred,** as the review says: public data cannot show whether code or the model made each swap. `tail` and `finish_keep` are AST-identical to the source; `pick_swap` is fork-only |
| The suite writes bytecode into the repository (Wesley) | `git status --ignored` | **Confirmed, low impact.** `__pycache__` folders exist under `forks/fork_2`, but `.gitignore` covers them and none is committed. Adding `-B` to the runners is still right |

## 2. Findings, assessed

### Wesley's review

| Finding | Verdict |
|---|---|
| G1 removed its target at the cause; no code defect; every behaviour change is the source's, plus one inferred interaction with `refusal_stands` | **Confirmed** (section 1). The `refusal_stands` interaction is inference with no local case; it is recorded |
| 26/30 against 29/30 is within run-to-run variance (p = 0.25; paired tasks differ by 3.39 on average across v10-v15 runs) | **Accepted as reported** (not re-run). It agrees with this session's traces: no v14-to-v15 loss is G1's |
| The reverse replay (v14 on v15's recording) settles G1's share at zero for `t-3254025544` and baskets 2 and 6 | **Accepted as reported** |
| The end-stage reserve (build log question 2): no exposure; 0 end-stage steps in 1,408 briefs; no declined run graded `process_requirement_missed` in races 49-52 | **Accepted as reported.** It agrees with this session's message audit (no end-stage step in run64-71) |
| `t-fa91401549`'s last message was not a choose-gate message (the cart was set at step 19, the message sent at step 23); most likely a model-sent choose-stage step under v13's reserve, so within G1's reach | **Accepted.** The gate can fire only before the first cart line, so the plan's "a choose-gate message" is wrong. The likelier reading is the review's; public data cannot settle it |
| G1's expected race effect: about +2 passes in race-52 conditions with `t-fa91401549`, 0 to +1 without | **Accepted as an estimate**, inside one race's noise |
| The race judge is not yet fit: G1-1 counts unused messages G1 cannot touch (step-starved runs, order reserves the source keeps); G1-2 is borderline; G1-3 needs a complete cart-write map; G1-4's ±3 band is about one null SD | **Accepted.** The analysis is specific and backed by nulls; Kevin-Claude agrees on G1-4. The pairing in the plan is also inconsistent: the race-52 baselines quoted are all-run figures |
| The proposed lost-slot measure LS (field null −5 to +6; v0 0, v8 +10, v13 +13) as the primary G1 measure, with its kinds apart | **Accepted** as the restated judge (section 4) |
| The measure scripts and the P2 instrument repairs are not committed, though the plan requires them before a submission | **Confirmed.** Nothing of either is in the repository. This is the plan's own condition |
| Endgame shape 2 (a commit on a cart emptied just before, `E49`) traces to no fork code | **Accepted as reported.** The fixture shows every version letting the commit through |
| Endgame cost: about 1 shared-validator run (`t-427b025a79`); `t-2a1f5b1683` would most likely have failed anyway | **Partly supported.** The v14 assessment counted about 2. The review's argument for `t-2a1f…` is a counterfactual (train never displayed the correct listing; the source's near-identical run failed), so read it as 1-2 |
| The bundled-question settle and the literal statement hold are shared with the source; record, do not change | **Accepted** |
| v16: remove `pick_swap`'s executed checkout-time swap (source-ward), weighed against D1's replica rescues | **Accepted as the recommended v16 candidate** (section 4). It removes a traced mechanism and the basket-2 conflict without adding a layer. Its cost is the replica rescues this session counted (6, an upper bound) |

### Kevin's Claude session's review

| Finding | Verdict |
|---|---|
| G1 is correct and clean; `t-6fd2a792df` is not G1's in any way | **Confirmed** (section 1) |
| On race tasks where the fork sent a pre-cart non-property message, it had more process misses than `sasu_v8` (race 51: 9 against 5; race 52: 8 against 5) | **Accepted as reported** (a proxy, as the review says). Wesley cites the same script |
| G1-1 to G1-3 are good judges | **Not accepted.** Wesley's nulls and kinds show that G1-1 counts unused slots G1 cannot touch, and that G1-3 depends on the cart reader |
| G1-4 cannot be judged at ±3 on one race | **Confirmed** (both reviews) |
| "The predicted qualifying-world cost did not appear in the smoke" | **Not accepted as stated.** Wesley shows the subject-shopper replica answers property-free messages generically, so the smoke cannot show that cost in either direction |
| The hearing gap after C1 and G1 points to the lane order (`PLAN` rule 2, `spread_text`, the Haiku plan) as the next source-ward candidate | **Accepted as queued,** to be judged after v15 races, pooled over races |
| One arbitration between the cart review and `pick_swap` | **Superseded** by the removal of the executed swap (Wesley R2), which solves the same conflict without a new layer |

## 3. Record corrections (for the user's approval)

1. **The v15 build log, stop-condition table.**
   - **`t-6fd2a792df`:** G1 has no part in the first question. The planner's input carries no free-message count,
     and the first question differs by sampling. The loss is the capture path.
   - **`t-3254025544`:** the cause is the source-shared statement hold (`unstated_need`). It held the correct Pepsi
     line because "single" does not literally state "one can or one bottle", and the model then swapped to the
     wrong can. It is not the unsplit "X or Y".
2. **The v15 build log, the question count.** The smokes sent 106 against 108 property questions. The gain is +2 (+3
   by Wesley's classifier), not +1. The "108 against 107" counted a gate message as a question.
3. **The v15 build log, the jam order.** `p-cc114a0802db` does not "meet the task's validated rule": the validated
   rule abstains on it. It is a same-name, same-price sibling of a labelled-correct listing, on one label.
4. **The v15 plan.**
   - **`t-fa91401549`.** Its last message was not a choose-gate message (the cart was already set). It was most
     likely a model-sent choose-stage step under v13's reserve, which G1 removes.
   - **`review_v9_cases`.** It errors on both builds and measured nothing; only `process_steps` and `choose_told`
     exercised the choose role.
5. **The v15 plan, the race judge.** Replace G1-1 to G1-4 as the primary judge with the restated judge (section 4).
   The plan's race-52 baselines were all-run figures; on the shared validator they are 5 against 1 and 196 against
   207.

## 4. Decisions for the user

**Submitting v15 to race 53.**
- **Both reviews find v15 fit to race.** The decision is the user's.
- **The plan's own condition comes first.** The race-measure scripts must be committed before the submission. Both
  reviews say the judge must be restated before it is frozen.
- **The timing.** The hot2 window is open (since 08:04:30 UTC). Race 53's qualifying closes at 19:00 UTC (14:00
  EST). v13 was submitted at 14:04 UTC on December 12 and qualified for race 52, so a submission in the early
  afternoon UTC is about the latest safe point.

**What must be done before the submission** (offline, free; about 2-3 hours):
1. **The P2 repairs** to the frozen tools, recorded as departures:
   - the `hold_item` cart reader;
   - the reply classifier's pacing by pool spread, and cross-reference requirements read as requirements;
   - a loud failure when a world yields no purchase, no cart write or no message;
   - the orders read per world.
2. **The restated judge, committed with its scripts:**
   - LS (lost slots) per kind as the primary G1 measure, against the field maximum of the same race;
   - G1-2 per world, with zero-message tasks excluded;
   - G1-3 as a tripwire, with a world-complete cart-write map;
   - G1-4 as a report: frozen and repaired side by side, or at ±1.65 × the race's own null SD;
   - all runs as the primary pairing, the shared validator as secondary, and a fallback when there is no shared
     validator or no `sasu_v8`;
   - two added measures: the endgame (`no_final_order`, refused first end calls with 0 steps left, swap-then-revert
     before the first end call) and G1's predicted cost (`process_requirement_missed` on tasks where v13 sent a
     choose-gate message).
3. **The record corrections of section 3,** if approved.
4. **The operational checks:** the account balance, and no paid run during the race.

**v16 (after v15's race, or in parallel offline).**
- **Recommended:** remove `pick_swap`'s executed checkout-time swap (Wesley R2), source-ward.
- **The judge:**
  - the endgame measures;
  - the replica swap counterfactual re-run on the v16 smoke, on `t-b47de9595e`, `t-32cbbe307e` and `t-a9bf915ffc`
    in particular.
- **The fallback** if the replica cost is larger: keep the swap only when it leaves the steps a refused finish
  needs.

**Queued:** the lane order (`PLAN` rule 2 and `spread_text`), V1's completion, F1's fallback rule.
