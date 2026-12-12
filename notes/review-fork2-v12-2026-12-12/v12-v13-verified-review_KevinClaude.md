# fork_2 v12 and the v13 plan draft: verified review (Claude review, KevinClaude)

**Written.** December 12, 2026, 11:50 UTC, by Kevin's Claude session at the user's request ("Review v12 and the
update plan draft", translated). The `_KevinClaude` suffix marks it as a Claude review.

**For.** The user, and the session that builds fork_2. This is the third of the three reviews that the
[v13 draft](../../forks/fork_2/update-plan-agent-v13-2026-12-12.md) asks for.

**What was reviewed.**
- v12: `forks/fork_2/agent_v12.py`, `4569ca72…`, 798,660 bytes.
- Its [plan](../../forks/fork_2/update-plan-agent-v12-2026-12-12.md) and
  [build log](../../forks/fork_2/build-log-agent-v12.md).
- The v13 draft at `d0d70f64c`.
- The [race-51 analysis](../../forks/fork_2/analysis/failure-mechanisms-race51-2026-12-12.md) that both plans rest on.

**How it was done.**
- **Seven independent reviews** (57 agents in all):
  1. the v12 diff;
  2. the inputs to the restored rules;
  3. the `ruled_out` veto replayed on race 51;
  4. the C1 evidence;
  5. the v8 defects that v12 brought back;
  6. M1;
  7. A1-A3, with spend and sequencing.
- **Verification.** Each finding was re-measured by a separate agent trying to refute it. Then came a synthesis and
  a completeness critic.
- **My own checks.** I checked the critic's new measurements myself from its outputs.
- **What counts as measured.** Only numbers that reproduced. Inferences are marked INFERRED. Where independent
  recounts gave different values, the range is quoted.
- **Limits of method.**
  - Everything was read-only, with no paid call.
  - `sasu_v8` and the control copy were read as text and never executed.
  - The fork versions ran offline with every model call refused.

**The other two reviews** were committed while this one ran (section 7 reconciles them):
- [Codex's](v12-and-v13-plan-review_KevinClaude.md), `2fca4307d`;
- [Wesley's session's](../review-fork2-v12-v13plan-2026-12-12/review_KevinClaude.md), `27c111b32`.

**Evidence.** In [evidence_KevinClaude/](evidence_KevinClaude/) (section 9).

## 0. Verdict

**v12.**
- **A correct, source-ward step for the question schedule.**
  - Its diff is exactly the planned five places.
  - It adds no data.
  - Given the same lane state, it makes the source's width, lead and follow-up decisions.
- **It runs the source's schedule on fork_2's own lanes.** "The source's race record stands in for v12" therefore
  holds for the schedule, not for the lanes. The lanes' evidence is `train`'s own race record, which shows parity.
- **Expected race effect: small and not negative.**
  - C1 hears more held-back properties where the shopper does not pace, and shows no detectable effect where it
    does.
  - C2 likely recovers part of race 51's one-item hearing gap (INFERRED).
  - No pass-rate effect is established, and a race score cannot establish one.
- **v12 is fit to submit as frozen, with no byte change**, on three conditions:
  1. the user decouples its submission from v13's progress;
  2. the account gate is met;
  3. E3 is pre-registered as a mechanism and equivalence test.
- Codex recommends waiting. Section 3 explains why the race record already weighs the trade-off that Codex's fixture
  shows, and why waiting adds no test.

**The v13 draft.**
- **The direction is right:** instrument first, one change at a time against v12 and the control copy, source-ward
  preferred, and no layer back without race evidence.
- **As drafted, stage one would spend its $0.6586 on an instrument whose validation it passes by construction.**
  The instrument's shopper dialects are also attributed to the wrong races (section 5.1).
- **That instrument would judge four kinds of candidate, none useful:**
  - candidates that are already v12's behaviour (R1, and R3 in its item-and-property form);
  - one that has no field contrast (R2);
  - one that would be a fixed table of past tasks' held-back properties (R4);
  - an A2 rule that its hold-out cannot confirm.
- **E2 sits on the watch list, behind a measure that cannot see it.** E2 is the `ruled_out` veto, the one fork-only
  defect replayed at a single cause in all three races.

**Recommended re-scope:**
- E2 becomes the first stage-two candidate, judged offline;
- M1 is rebuilt on world types and validated out of sample, for free, before any paid recording;
- A1 is closed with a negative result and R4 dropped;
- A2 is demoted;
- A3 is closed ("none");
- E3 is pre-registered.

## 1. v12: what was verified (measured)

**The bytes and the diff.**
- `agent_v12.py`, `dist/agent.py` and `agent.py` are byte-identical: SHA-256 `4569ca72…`, 798,660 bytes. They match
  `agent_v12.json` and `dist/gate-v12.json`.
- The diff against v8 has three hunks, 20 lines out and 2 in, in exactly the five planned places.
- No reference to `coverage_short`, `uncovered` or `lead_first` remains.
- No constant, string or data is added, so binding check 4 is not engaged.

**Schedule equivalence, given the lanes.**
- An oracle that predicts each question from the state before it, written from the source's text, agrees with v12 on
  2,342 of 2,342 questions. v8 differs on 1,917 of 2,375.
- In races 49-51, after a pacing reply, `sasu_v8` asked the paced pair's first property alone in every observed case.
  No agent in the field stacked again after a pacing reply: 441/441, 246/246 and 520/520 next questions were single.
  v12 now does the same.

**The checks.**
- Every fork_2 check gives v8's output line for line, except two:
  - `interview`: 4/4 → 1/4, because its pass mark was P-D's premise;
  - `source_width`: 0/10 → 10/10.
- **`source_width` is a necessary-condition check, not the source's rule.**
  - Six rule-breaking variants pass it 10/10.
  - v8's 0/10 splits into 8 failures from P-D and 2 from an A' artifact of the toy store's three-property lane.

**The smoke** (run64, run65).
- Replica: 30/30, with held-back reveals 7/8. Baskets: 20/24.
- **Baskets 1-5 are identical in v8, v11 and v12, outcome by outcome.** The whole +4 against v8 is basket 6, which
  has no known held-back requirement and which v8 declined.
- So the smoke shows no regression. It cannot show C1's gain, which is what the plan says it does not claim.

**The originality check** (`f86cdef44`).
- Structural Jaccard 0.801 against `sasu_v8` (reachable-only 0.827); binding checks 1-4 pass.
- Binding check 3 asks for an execution trace of each reachable change. v12's changed lines run in every smoke
  episode: the short-list branch ran on 88 of 90 replica messages and 17 of 18 basket messages. That trace should be
  cited in the gate record, which now relies on name-based reachability.

## 2. v12: behaviour beyond the two functions (the draft's question 1)

The bytes change nothing else. The behaviour changes in five ways, of which the plan names two.

1. **Dead writes.**
   - `lane_asked` (`agent_v12.py:7571`, `7981`) is written and never read. Deleting both lines changed none of 720
     offline cases.
   - The same holds for `lane_misses` (`:7569`, `:8019`), which has been unread since v3's `lane_rank` sort.

   Both belong with the `CartFit.unheld_kinds` housekeeping in `d0d70f64c`.
2. **Single questions after a pacing reply now apply in several-item tasks.** This is the source's behaviour. The cost
   is that the paced item is asked again before items not yet asked.
3. **Capture is more exposed.** This is the path Codex's fixture shows.
   - `settle` marks every property of a question of up to three properties as used when the question was not paced
     (`agent_v12.py:7994-8004`; the source has the same text).
   - A held-back property listed behind a first property the shopper is indifferent to is therefore never asked
     again.
   - With wider questions in several-item tasks, v12 meets this path more often than v8 did.
   - Rerun here, Codex's fixtures show v12 losing where v8 is right in some settings and gaining in others:

     | Fixture setting | v8 | v12 | Right |
     |---|---|---|---|
     | Shopper answers the first listed property; 2 items, 3 messages | brown | blue | brown |
     | Same shopper; 1 item, 3 messages | brown | blue | brown |
     | Shopper answers the held-back property anywhere in the question | zip | pullover | pullover |
     | Pacing shopper; 2 items, 2 messages | red | black | red |
   - **The race prices this path.** In race 51, a held-back property listed after one other property was answered 58%
     of the time. Section 3 weighs it.
4. **The late question's inputs change.**
   - When the free interview messages equal the item count and the first stacked question is paced, the held message
     is spent on a single late question about the unasked item.
   - This happened in 98 of 1,575 probe runs. It leaves the approval stage one message instead of two.
   - No limit or reserve is broken, and it is the source's code.
5. **Wide mode and `reorder_lane` become reachable in several-item tasks.**
   - `reorder_lane` still re-sorts by v3's `lane_rank` (`:8012-8023`), unlike the source (`control/agent_v8.py:7494-7507`).
   - Its race exposure is zero: 0 of 1,471 `sasu_v8` property questions named four or more properties, and 0 of 73
     pacing replies stated a requirement.

**Older departures that v12 keeps** (inputs to the schedule; not changed by v12):

| Departure | Code | Race record |
|---|---|---|
| The lanes: PLAN rule 2, `spread_text`, the category key | `agent_v12.py:96` against `control/agent_v8.py:73` | In race 51 the first property asked per item matched `sasu_v8`'s in 58.5% of several-item items, against 77.9% between `sasu_v8`'s own two runs (difference +21.6, CI +10.4 to +33.0). No measured cost: that first property was a held-back point in 13.4% against 11.5% (race 51) and 15.7% against 17.7% (race 50). |
| The question plan routed to Haiku in long several-item tasks (`heavy_plan_fits`) | `:2124-2130`, `:8110` | Basket plans: 24/24 on Haiku (v0-v12), against the control's 18/18 on Sonnet. Race effect not measured; races 50-51 show parity on the measures above (INFERRED for race exposure). |
| The v1 choose+end message reserve | `:2442-2448`, against the source's order-only reserve | Race 51: a choose-gate message on 7 of 90 tasks, and one question fewer than `sasu_v8` on 6 of them. Those 7 tasks: `train` passed 2 of 14, `sasu_v8` 4 of 14 (Crucible 1/7 against 3/7). One race. |
| The shelf-order lead | `:8164-8166` | Inert: no race run read 30 listings of one item before its first question (peaks 19 and 8). |

## 3. C1 under the principle, with corrected numbers

**The mechanism is certain.** Distinct properties asked per several-item run:

| | `train` | `sasu_v8` | p |
|---|---|---|---|
| Race 50 | 3.46 | 5.60 | 1.2e-13 |
| Race 51 | 2.70 | 4.98 | 2.5e-18 |

One-item tasks are equal.

**The effect on hearing held-back properties.**
- **Method.** Runs are classed by their first question, before any reply. The difference is held-back properties
  heard, stacked-first minus single-first, in percentage points. Intervals are t95, with the task-and-agent bootstrap
  where it differs.

  | Race | All several-item tasks | Non-pacing worlds | Pacing worlds |
  |---|---|---|---|
  | 49 | −0.7 [−13.0, +11.5] | +13.6 [−1.1, +28.3], p = 0.068 | −12.8 [−31.0, +5.3] |
  | 50 | **+11.5** [+3.6, +19.4]; bootstrap [+1.6, +23.8] | **+15.0** [+6.0, +24.1]; bootstrap [+4.2, +29.0] | −0.6 [−17.8, +16.6] |
  | 51 | +8.6 [+2.0, +15.3]; bootstrap [−2.8, +17.9] | +12.6 [+4.6, +20.6]; bootstrap [−2.5, +23.5] | −1.0 [−12.5, +10.6] |
- **Reading.**
  - Where the shopper never paces, stacking first hears more in all three races. The sign is consistent, and race 50
    is significant under every method.
  - In pacing worlds no effect is detectable.
  - The synthesis first called C1 a trade-off (P-D better in pacing worlds). That does not hold:
    - in race 50's pacing world `train` heard less than `sasu_v8` (56% against 69%);
    - in race 51's it heard more (54% against 33%);
    - neither difference is significant.
- **Passes.** No pass-rate effect is established in any race. Every pass interval includes zero.

**What this corrects in the record.**
- **The v12 plan's race-49 row** (+1% heard, +4 points passed for single questions) is a null, CI −6.1 to +14.6.
  It is also not a P-D measurement: 85 of its 192 "single" runs were source-rule runs that switched to single
  questions after a pacing reply.
- **The never-asked excess** (+6, +7) is not significant in either race (p = 0.36, 0.34). Pooled by task over
  races 50-51 it is: 15 against 4, p = 0.019.
- **The December 11 verdict** "stacking is world-dependent (+4.8 race 50, −3.1 race 49)" split runs on a
  post-treatment variable, the pacing reply. Neither figure excluded zero, and no agent ever stacked again after
  pacing. It is superseded.

**Against the principle.**
- C1 returns a fork-only departure to the source, and its race effect is positive or undetectable in every race and
  every world type. It is never shown negative.
- That meets the v12 plan's clause once its wording is corrected: "a measured cost in hearing, no measured benefit",
  not "no measured benefit" on a race-49 row that is noise.

**Expected size (INFERRED).**
- About 0 to +4 passes per 180 runs in races mixed like 50 and 51 (95% interval about −2 to +10).
- About 0 in a race mixed like 49, where two of three worlds paced.
- On fork_2's lanes, probably the low end.

**The answer to Codex's "wait".**
- Codex's fixture isolates the capture loss. The field's stacked-first runs, which are the source's rule capture
  included, measure capture and breadth together. Where they can be told apart, they favour the source's rule.
- M1 would be a model fitted to these same races. It could not test v12 out of sample; only v12's own race can.

**C2 is likely an upside (INFERRED).**
- In race 51, on the Crucible validator, `train` v2 (v8, with A') heard 20.5 points fewer held-back properties than
  `sasu_v8` in one-item tasks: CI −39.4 to −1.5, p = 0.036, 22 tasks.
- On both validators the figure is −5.7 (not significant). In race 50, `train` v1 (v0, without A') was +10.9 (not
  significant).
- Other v1-v8 changes confound this.
- It also means one-item tasks are not a clean control for C1.

## 4. E2: the `ruled_out` veto (unchanged by v12; its "no cost" is withdrawn)

**The cited evidence cannot see the veto.** The v12 plan and v13's E2 cite ending-stage counts of 15 against 16, and
3 against 2. That count has four blind spots:
- the divergence tool tests dialogue first, so a vetoed run that also missed a requirement counts as dialogue;
- veto swaps count as choice;
- its paired spread (about 4.4) exceeds the veto's replayed effect (0-3 runs);
- race 50 raced v0, which has no `late_ruled_decline`.

**The replay** runs v12's own gate code offline on the field's accepted orders. v12 and v8 agree on all 4,372
race-51 evaluations.

| | Race 49 | Race 50 | Race 51 |
|---|---|---|---|
| Accepted listings held, under needs the shopper revealed | 1/124 | 10/169 | 5/194 |
| Passing orders held, using each run's own heard needs | 1/494 | 61/901 | 21/1,093 |
| Of those, ending in a decline or a swap to a listing no passing run bought | 1 | 49 | 15 |

- **Clause.** The key-absent clause acts in all three races (1, 28 and 15 of those losses). The own-value clause acts
  only in race 50: 18 losses, plus 3 shared with the key-absent clause.
- **The source's own passes.** On `sasu_v8`'s race-50 passes, the veto would hold 7 of 68 (4 tasks); in races 49 and
  51, none.
- **`train` v2's own race-51 runs show no demonstrated veto action on an accepted line.** The realised cost is 0 to
  about 2 runs.
- **`t-908d998fcc` is not a veto case.** The carted listing was never opened, and `ruled_lines` skips unread lines.
  The race-51 analysis's attribution (`:255-261`) should be withdrawn.
- **The replay's limits.**
  - It sees only requirements the shopper revealed.
  - It gets 11 of 18 Crucible declines with a non-empty cart wrong.
  - It has no positive match on Crucible.
  - It needs pre-registered validity targets and a race-52 hold-out before it judges a candidate.

**Recommendation.** E2 becomes v13's first stage-two candidate, judged offline on the replay against v12 and the
source. It needs no M1. There are two arms, judged on each run's own heard needs:
- **V1, source-ward.** Remove the veto's holds and declines, so the checkout returns to the source's model-judged
  path.
- **The narrow fix.** The key-absent clause stops vetoing a listing whose record states the wanted value elsewhere,
  in its title or under a differently named key.

Prefer V1 unless the narrow fix is shown better:
- on each run's own heard needs, the veto rescues only 1 failed order at the inferred steps, or 5 with 20 steps left;
- the source-ward preference applies;
- the own-value clause's loss is one race's, so it is no separate package and falls with V1.

**No pre-submission patch to v12.** Its realised race-51 cost is undemonstrated, and a byte change would void the
frozen gates and mix two changes into v12's race reading.

## 5. The v13 draft

### 5.1 M1 (question 3): partly faithful; the bracket is wrong

**Faithful to the races:**
- the subject is an (item, property) pair;
- one subject per message;
- a held-back property asked alone is answered (92-100%);
- a held-back property asked of another item gets a confused reply.

**Not faithful, in four measured ways:**
1. **The dialect labels are inverted by the plan's own outputs.** Questions naming two or more held-back properties
   were paced 23%, 45% and 1% of the time in races 49, 50 and 51 (`analysis/race4x-51_two_points.out:3`).
2. **Pacing is a trait of a world, not of a race.**
   - Of each race's three worlds, two, one and one have a pacing pool.
   - Every task of a pacing world paces: 59/60, 30/30, 30/30.
   - No task of another world ever does: 0 of 1,881, 3,960 and 7,721 stacked questions.
   - Inside a pacing world the rate rises with the number of properties asked: about 40% at two, 60% at three or
     four, 75% at five or more.
3. **The reply pool belongs to the task.** A task uses either the confused pool or the no-preference pool, never both
   (0 of 146 confused-pool task instances gave a no-preference reply). "A decoy gets a no-preference reply" fails in
   confused-pool tasks.
4. **Hidden subjects.**
   - In race 51, a held-back property listed after 0, 1, 2 and 3 or more other properties was answered 99%, 58%, 32%
     and 21% of the time.
   - The outcome is fixed by which property came first: 94% of cross-agent groups have one outcome, against 72% by
     chance.
   - A fitted hidden-subject density of about 0.40 reproduces this.

**The validation as drafted passes by construction.**
- The confused share is the shopper's own rule.
- "v8 leaves more unasked than v12" follows from P-D's code under any shopper.
- "The control and v12 ask alike" fails for lane reasons that have nothing to do with the shopper.

**Rebuild M1 before any paid recording:**
1. **Shopper.** World types, per-task reply pools and hidden subjects. Classify race replies by exact pool membership,
   not phrase lists: `shopper_replies.py` misses pacing texts.
2. **Calibration.** Fit on races 49 and 50, check on race 51 (retrospective), and predict race 52 (prospective).
3. **Targets.** The first-question world split above, with its intervals. The raced fork versions against the control:
   properties per run and held-back never asked. Star as a single-question reference.
4. **Primary measure.** The share of runs that draw out every known point, of the task and of each item. Missing any
   known point meant no pass in 564, 723 and 1,269 several-item runs. Hearing all of them passed only 23%, 31% and 45%.
   M1 deltas are never translated into passes.
5. **Recordings.** Plans are recorded at the real step limit, with the model logged. The existing recorders hard-code
   38 steps, at which v12 plans on Sonnet; at the basket limit it plans on Haiku.
6. **Material.**
   - Add five-item requests.
   - Model race 49's four-message world as three questions plus one order-total message.
   - Word reveals as "property of the item's store category", with an item matcher.
   - State which paths M1 cannot reach: order-stage readings, the veto and endings.

### 5.2 A1 and A2 (question 4): no candidate to judge; the hold-outs are spent

**A1's candidates:**
- **R1 is already v12's rule.** After a pacing reply the field asked the first property alone in 320/332, 235/235
  and 347/356 cases.
- **R3, read as "never re-ask the same (item, property)", is v12's `settle`.**
- **R2 has no field contrast at the real decision point:** 0, 2 and 6 tasks.
- **R4 must be dropped.**
  - No store category recurs across races: 40, 21 and 24 categories, none shared; 0 of 90 race-51 main categories
    were seen before.
  - Embedded in the agent, R4 would be a fixed table of past tasks' held-back properties. That conflicts with
    AGENTS.md:158-161 ("never install a fixed lookup mapping product kinds to properties"), plausibly with binding
    check 4, and with the user's principle.

**Race 51 is not a hold-out.** It produced R1-R3's figures and M1's calibration. Judge any later field contrast on race
52's harvest instead:
- the analysis code frozen by commit hash;
- the estimator fixed in advance, with agent and task fixed effects and standard errors clustered by task and agent;
- a precision requirement.

**A2.**
- The six practice requests have guided design since v2.
- The room a hint rule can gain is about 2 points in one task, so the best one-sided p is 0.25.
- A meaningless swap of the 2nd and 3rd properties passes.
- It can veto regressions (189 of 200 random reorderings lose points) but cannot accept a rule.
- **Demote A2 to a regression guard and drop its paid probe.**

### 5.3 A3 (question 5): the right test, and its answer is "none" now

v12's A3 code is v8's, so `train` v2's race-51 runs measured it. Ranges are given where recounts differ:
- **Fees:** none in 10,511-10,868 cart views.
- **Partial adds:** none in 17,557-22,487 checkable lines.
- **Stock fields:** all are yes/no.
- **Budget notes:** 0 of 436 orders placed after one exceed the new limit (highest ratio 0.998).
- **Quantity and line mismatches:** 0 of 78 for `train` v2, 0 of 78 for `sasu_v8`.
- **Approval:** 95-96 approval-like messages, and no consent, refusal or deferral among 25,125 replies.

**Close A3, with these provisos:**
1. Most of its table is inherited from `sasu_v8` with identical code (about 18 of 31 by an independent count). A
   comparison of `train` with `sasu_v8` is therefore blind to most of it, so the field arm carries the evidence.
2. **The fork-only layers that can make v12 worse than the source:**
   - v7-R1's `HOLD_REPLY` refusal record (one "Hold on…" confused template per race; latent);
   - D2;
   - `rebuild_cart`;
   - the v1 reserve;
   - the grounding in `hear`;
   - E2.
3. **The inherited end-path re-buy after a refused checkout.**
   - In race 51 it ran 8 times, 7 of them on the outage run, and none passed.
   - It also fires at the spend ceiling, the call caps and the step limit. It was seen with funded inference on
     `t-b5df315308` (Crucible) and `t-ee463ce789` (race 50).
   - The account gate covers only the outage.
4. **Reopening trigger:** consent or approval wording in a race's replies, or a measured loss.

**Record correction.** The v12 plan (`:44-45`) calls the malformed-approval and quantity-two unit-cap faults new v11
defects. Both reproduce identically on v8 and v12, and so do over-cap final buys: 101 and 1,000 against a cap of 100
are held yet bought, and 1,001 is not flagged.

### 5.4 What is missing (question 6)

1. **E2's real status:** a stage-two candidate now (section 4), not a watch item.
2. **A register of v12's non-source inputs,** with their race evidence (section 2's table). The Haiku plan route
   becomes a watch item and an M1 recording rule.
3. **Watch items:**
   - `HOLD_REPLY`;
   - the end-path re-buy;
   - last-step swaps of the `t-52f68bb8ca` kind, cause unresolved: E2's `swap_ruled`, `pick_swap` or the model's own
     pick, worth 0-2 runs;
   - the choose-gate cost, one race so far.
4. **Deferred interviewer candidates**, to be judged on the rebuilt M1 only:
   - Wesley's R5: re-ask the paced properties first;
   - Codex's: re-ask an unresolved held-back property with its own item, which drew it 12 of 12 times in race 51,
     on 3 tasks, in one race.
5. **An exact-rule gate for interviewer changes:** a before-state oracle that encodes the intended rule.
   `source_width` stays as a necessary-condition check.
6. **E3, pre-registered before v12 races** (section 6).
7. **Hold-out hygiene** (race 52), and the record corrections of sections 3-5.
8. **Spend.**
   - Reuse the plan outputs already in the call logs: v12 run65, v11 run63 and v8 run56 for the baskets; the control
     in run07, run08 and run11 for the baskets and run03 and run10 for the qualifying requests. "Baskets have none"
     (`v13:81`) is wrong.
   - Buy only missing plans, at real step limits.
   - Drop A2's probe.
   - Ask for the stage-two smoke raise together with the E2 candidate.

## 6. Sequencing, and E3

**Holding v12 protects no score.**
- Every new version starts with two −2 pp seeds.
- The 18-hour cooldown would not block a later v13.
- Only v12's own race tests v12, and M1's predictions for it, out of sample.
- The v12 plan had no such coupling (`:191-193`). The draft adds it (`:9-11`, `:243`) with no v12-specific reason.

**E3, to be pre-registered before submission.**
- **Nature of the test.** An equivalence and mechanism test against `sasu_v8`, paired by task. It is not a test of
  passes: two agents differ on a median of 13 of 90 tasks, and C1's band is about 0-4 per 180.
- **Measures:**
  - distinct properties per several-item run, within ±0.5 of `sasu_v8`'s (paired SE about 0.2, against a gap of
    2.1-2.3 under P-D);
  - questions naming a held-back property;
  - held-back properties never asked;
  - the share of runs hearing every known point;
  - one-item held-back heard against `sasu_v8`, as C2's own measure;
  - the Haiku-plan watch: long against short tasks.
- **Split** by world type (pacing and non-pacing).
- **Same harvest:** run the E2 replay on it.
- **Descriptive only:** the pass band and the world split, because each pacing world holds only about 12
  several-item tasks.

**Order.**
1. **Now, no spend:**
   - the record corrections as dated notes;
   - the v13 revision per this review;
   - A1 closed with R4 dropped;
   - A3 closed;
   - A2 demoted;
   - E3 pre-registered.
2. **The account gate,** then v12's submission if the user decouples it. By the pattern of races 49-51, qualifying for
   the next race closes about 19:00 UTC.
3. **In parallel, offline:**
   - the E2 arms on the replay;
   - the housekeeping (`lane_asked`, `lane_misses`, `CartFit.unheld_kinds`);
   - M1's rebuild and its free out-of-sample check.
4. **After race 52's harvest:**
   - E3 and the E2 replay;
   - M1's prospective check;
   - field contrasts with frozen code;
   - the watch items.
5. **Only then,** interviewer candidates, one at a time, judged with the exact-rule gate.

## 7. The other two reviews

**Where the three agree:**
- the diff is exact;
- v12 is the best-founded candidate;
- R4 must go;
- M1 must not be calibrated on race 51;
- the smoke's basket gain is basket 6 alone;
- malformed approval and the unit cap are inherited, not new in v11;
- E3 cannot test passes.

**Codex: "wait for stage-one evidence before recommending submission".**
- **Not adopted, for three reasons:**
  - The race record already weighs the capture loss against breadth, and favours the source's rule where the two can
    be told apart (section 3).
  - Stage one would model those same races.
  - Holding protects no score.
- **Adopted:**
  - exact-rule checks;
  - recording reuse;
  - an A3 split by mechanism;
  - keeping the invalid final transaction on record with a trigger. Its race incidence is 0 of 436, so it is not a
    pre-submission repair.

**Wesley's session.**

| Point | Response |
|---|---|
| **R6, the lanes** (PLAN rule, shelf lead, `reorder_lane`) | The lane departure is measured in races (first property 58.5% against 77.9%) with no cost in held-back points. Under the principle it is no package now: it stays in the register. The shelf lead and `reorder_lane` are inert in races. |
| **R5, re-ask the paced properties** | A deferred M1 candidate. |
| **D2 and D3, M1** | Adopted, with section 5.1's additions. |
| **D4, M1 judges the dialogue only** | Adopted. |
| **D6, the power statement** | Adopted. |
| **"The two dialects match races 49-51"** | Contradicted (section 5.1). |
| **"Endings and choices are not worse" (stage counts)** | Superseded by the E2 replay. |
| **"Count the purchase-boundary group first"** | Counted: zero incidence. |

## 8. Decisions for the user

1. **v12's submission rule.** Decouple it from v13 (recommended). Submit v12 unchanged once E3 is pre-registered and
   the account gate is met. The two required reviews are in.
2. **E2.** Promote it to v13's first stage-two candidate: V1 against the narrow fix, judged offline on each run's own
   heard needs, with replay validity targets and a race-52 hold-out. Raise the budget for its smoke when it is ready
   (about $0.47 under $0.82 caps, against $0.6586 left). No patch to v12.
3. **Stage one's scope:**
   - close A1 with a negative result and drop R4;
   - demote A2 and drop its probe;
   - close A3 ("none"), so R-A to R-C stay out;
   - rebuild M1 on world types and validate it for free first.
4. **The world-type reading for interviewer changes.** Either (a) non-inferior in each world type, or (b) non-inferior
   at each race's observed mix, reported by type. With the corrected numbers, C1 passes either.
5. **The record.** Approve dated corrections to:
   - the v12 plan, the build log, the README row and the race-51 analysis: "the source's schedule on fork_2's lanes";
     C1's cost and band; the race-49 row; `t-908d998fcc`;
   - the December 11 "stacking is world-dependent" verdict, which is superseded.
6. **Watch items:** the Haiku plan route, `HOLD_REPLY`, the end-path re-buy, last-step swaps and the choose gate.

## 9. Evidence

[evidence_KevinClaude/](evidence_KevinClaude/) holds the scripts and text outputs of the seven reviews, their
verifications and the critic.
- **How they were run.** From a scratch layout in which the fork versions run offline, every model call refused by a
  stub (`e2-per-task/run/src/agent/proxy_client.py`). They read the public race harvests under
  `/work/_tensor/oro/harvest/`.
- **Left out:** copies of agent files, the source's text, large intermediate JSON and caches.

| Folder | Review |
|---|---|
| `diff-review/`, `verify-F2-source-width/`, `f4-a2-residue/`, `f5-verify/`, `f6-verify/`, `verify-F3/` | v12's diff, the oracles, `source_width`, dead writes, late questions, the reserve |
| `lane-inputs/`, `li5/`, `li7-verify/`, `verify-LI-*` | The lanes, the Haiku route, the shelf lead |
| `e2-veto/`, `E2-2-verify/`, `e2-3-adv/`, `e2-4-verify/`, `e2-7/`, `e2-per-task/`, `verify-E2-*` | The veto replay on races 49-51 |
| `c1-evidence/`, `verify-c1-*`, `verify-stacking/` | C1's race evidence, the first-question classification |
| `v8defects/`, `a3-inherited/`, `verify-A3-presub-none/`, `verify-G1-approval/`, `verify-G3-store-shapes/`, `holdon-verify/`, `verify-outage-endpath/` | A3 and the inherited and fork-only purchase layers |
| `m1-review/`, `verify-m1-*`, `verify-M1-*` | M1's shopper, world types, validation, material |
| `v13plan-review/`, `verify-F1/`, `verify-F2-R4/`, `verify-F5/`, `verify-F6/`, `f7-verify/`, `f3-verify/` | A1-A3, R4, hold-outs, spend, sequencing |
| `critic/` | The completeness critic: world-type split, E2 clause split, one-item hearing, choose-gate outcomes, Codex's fixtures rerun |
