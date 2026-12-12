# fork_2 update plan: agent v12 (confirmed, December 12, 2026)

Kevin's session. **Confirmed by the user** (translated): "Confirm the plan and start the build."

**The drafting instruction** (translated): "Write it as recommended." It accepts the recommendations given in the
session after the race-51 failure-mechanism analysis. Those recommendations are recorded here as this plan's
decisions:

| Decision | As recommended |
|---|---|
| The 09:38 UTC submission window | Skipped. v11 is not recommended, and v12 cannot be built, smoked and reviewed by then |
| The base of v12 | **v8's bytes** (`agent_v8.py`, `1dab23ef…`), not v11's |
| The `ruled_out` veto and `late_ruled_decline` | Kept unchanged (section 5) |
| A run of the `sasu_v8` control copy | Not run (section 5) |
| The budget | Unchanged. The remaining $1.1238 covers one smoke (section 4) |

**The starting point.**
- **v8** raced in race 51 as `train` version 2 and was eliminated: 39 of 180 runs passed.
  - The shared Crucible validator: 22 of 90 against `sasu_v8`'s 27, sign-test p = 0.23.
  - The other run, on tao.bot, was hit by the credit outage.
- **v11** (`731d6dfa…`) is frozen and not a candidate
  ([assessment](../../notes/review-fork2-v11-2026-12-12/assessment-kevin.md)).
- **The race-51 analysis** traced every failed run to its first divergence from runs that passed the same task:
  [failure-mechanisms-race51-2026-12-12.md](analysis/failure-mechanisms-race51-2026-12-12.md). This plan rests on it.

**What v12 is.** v8 with its question-width and lead rules returned to the source's code. Nothing else changes.

**Its file name.** `agent_v12.py`, the next number the freeze tool gives. The plan, the build log
(`build-log-agent-v12.md`) and the file carry one number.

**The principle.**
- A change removes a defect seen in two or more races (worlds), or returns a departure from the source that has a
  measured cost and no measured benefit.
- No new rule is added.
- A layer without race evidence is not repaired; it is left out.

## 0. Why v8 and not v11

- **Only v8's race behaviour is traced.** In race 51, `train` v2's excess over `sasu_v8` on passable tasks repeats in
  one place: held-back properties never asked in several-item tasks (analysis sections 3 and 5). Its choice and
  ending stages do not exceed the source's on the shared validator (choice 4 against 6, ending 7 against 7).
- **v9-v11 have no race evidence.** Each was judged on the qualifying-world replica, which cannot rank builds (21 runs,
  chi² p = 0.98).
- **v11 carries new defects** that Codex reproduced (for example, a malformed approval reply gets no question and the
  order still goes out; a per-unit cap with quantity 2 leaves no candidate).

  > **Correction (December 12, after the v12 and v13-draft reviews; [assessment](../../notes/review-fork2-v12-2026-12-12/assessment-kevin.md)).** These two faults are
  > not new in v11. They reproduce identically on v8 and v12, as do the over-cap final buys: Codex's
  > `inherited_checks.py` gives the same result for both on all 26 observations. This reason for the v8 base is
  > withdrawn. The other three reasons stand.
- **One change makes the next race readable.** With a single, source-ward change, the next race result can be
  attributed.

**What returns with v8.** The v9, v10 and v11 changes are not carried:
- v9: I1-I5, P1-P5, H1-H2;
- v10: F1-F12, including R-A, R-B and R-C, which the user adopted on December 11;
- v11: G1-G6.

The v8 defects those changes fixed come back. Each was found by a review or a qualifying-world probe, not in race
traces. In race 51, approval duties were rare: `train` and `sasu_v8` each sent one or two approval messages in 180
runs. The reviewers' v8-v11 findings stay on record as input to a later plan. Each would need race-shaped evidence
before it is rebuilt.

## 1. The changes

### C1. Remove P-D (one property per question in several-item tasks)

**The code** (`agent_v8.py`):
- `list_now` (line 7881): delete the branch `if len(self.items) > 1 and self.coverage_short(): return 1`.
- `ask_next` (line 7975): the follow-up branch becomes `if self.follow_up:`. Delete
  `and (not (len(self.items) > 1 and self.coverage_short(self.follow_up[0][0])))`.
- `coverage_short` and `uncovered` (lines 7888-7893) have no other caller and are deleted.

**The evidence** (analysis sections 3 and 5):
- **Single questions.** In several-item tasks `train` asked single-property questions 89% of the time in races 50 and
  51. Most other agents did so 7-29% of the time.
- **Distinct properties asked per run, several-item tasks:**

  | | `train` | `sasu_v8` |
  |---|---|---|
  | Race 50 | 3.46 | 5.60 |
  | Race 51 | 2.70 | 4.98 |

  One-item tasks are equal.
- **Never asked.** Held-back properties that the passing runs heard and `train` never asked: +6 against `sasu_v8` in
  race 50, +7 in race 51 (+6 on the shared validator).
- **Within several-item tasks,** single-question runs against stacked runs on the same task:

  | Race | Held-back properties heard | Passed |
  |---|---|---|
  | 50 | -20% | -6 points |
  | 51 | -8% | -2 points |
  | 49 | +1% | +4 points |

  > **Correction (December 12; [assessment](../../notes/review-fork2-v12-2026-12-12/assessment-kevin.md)).**
  > - **The classification was post-treatment.** These rows class runs by their whole history. A source-rule run that
  >   switched to single questions after a pacing reply counted as "single".
  > - **Classed by the first question, before any reply** (Codex and Kevin's Claude session, independently), stacked
  >   minus single in held-back properties heard:
  >   - race 50: +11.5 points;
  >   - race 51: +8.6 points;
  >   - race 49: a null, −0.7 with a CI of −13.0 to +11.5.
  > - **By world type.** In worlds whose shopper never paces, the gain is +12.6 to +15.0. In pacing worlds no effect is
  >   detectable.
  > - **Passes.** No pass-rate effect is established in any race.
  > - **The never-asked excess.** +6 and +7 are not significant per race; pooled over races 50-51 by task it is (15
  >   against 4, p = 0.019).
  > - **The principle's clause for C1** therefore reads "a measured hearing cost", not "no measured benefit" on the
  >   race-49 row.

**The expected effect.** Small: one to four more passes per 180 runs. Stacked questions lose some held-back
properties to an earlier subject in the same question, so the net dialogue excess was +3 (race 50) and +4 (race 51),
not +6 and +7.

### C2. Return the lead rule to the source's (revert A')

**Why C2 goes with C1.**
- `lead_first` (A', since v2) only acts when a question names two or more properties.
- P-D set the width to 1 in several-item tasks, so A' never acted there: 0 of 98 several-item runs in race 50.
- Removing P-D alone would switch A' on in several-item tasks, a combination never measured.

**A''s own record** ([root-cause review](../../notes/review-fork2-v11-2026-12-12/root-cause-train-v2-and-v11_KevinClaude.md)):
- **Race effect about 0.** Race-50 single-item rebuild: net 0 reveals. Race-49 plans: -2.
- **A measured qualifying cost.** v8 lost 3 qualifying tasks to it.
- **Reverted in v9-v11,** to I5's blocks and not to the source.

**The code** (`agent_v8.py`):
- `next_ask` (line 7943): return `(number, live[number][:self.list_now() if self.listing else 1])`. This is the
  source's `left[:self.list_now() if self.listing else 1]`.
- `lead_first` (lines 7946-7953) has no other caller and is deleted.
- `lane_asked` is still written by `settle` and is left as it is.

**After C1 and C2.** `list_now`, `next_ask` and `ask_next`'s follow-up branch make the source's decisions
(`control/agent_v8.py:7364-7368, 7412-7418, 7439-7441`). This is read from the code, not by running the control copy.
`next_ask` filters the lanes before sorting; the source sorts and skips empty lanes, and both return the same lane.

> **Correction (December 12; [assessment](../../notes/review-fork2-v12-2026-12-12/assessment-kevin.md)).** v12 runs the source's *schedule* on fork_2's own *lanes*: the PLAN ranking
> rule, the category key, the Haiku plan route, the v1 reserve, the shelf-order lead and `reorder_lane` all still
> differ from the source. "The source's race record stands in" (section 5) holds for the schedule only. The lane
> departure is measured in race 51 with no cost in held-back points found, and it is on v13's register of non-source
> inputs.

## 2. Offline checks (no cost)

1. **The build gate:** team originality, the size limit, the per-episode cost ceiling, no docstrings or comments in
   the agent, and the identity strings.
2. **Every check v8 passed at its freeze still passes**, except `interview.py` (item 3): `authority_r1_r2`,
   `review_v5_cases`, `review_v4_cases`, `d123_replay`, `finish`, `items`, `decline_tasks` and the rest of v8's list.
   Checks written for v9-v11 test layers v12 does not carry; their results are recorded, not gated.
3. **`checks/interview.py` changes role.**
   - Its pass mark, "every item asked about within the message limit", was P-D's premise. The race analysis replaces
     that premise: several-item tasks reward drawing out the held-back (item, property) pairs, not touching every
     item.
   - v12's result is recorded. The expected result is 1/4, as v8 scored before P-D.
4. **New: `checks/source_width.py`.** It runs the agent's interviewer on `interview.py`'s four-item store, with
   message limits of 2, 3 and 4. It passes when:
   - a question names two or more properties whenever its lane holds two or more unasked labels, except right after
     a pacing reply;
   - after a pacing reply, the next question about that item names one property;
   - no run sends more messages than the limit.

   v8 must fail the first condition (P-D) and v12 must pass all three. This is the source's rule, stated from its
   code.
5. **Recorded for comparison, not gated:**
   - `checks/race_shopper.py`, v8 against v12, under the race-49 and race-50 calibrations;
   - `checks/lead_allocation.py`, v8 against v12.

   Their known-point tasks are mostly one-item tasks, where C1 does not act, so these are no-regression readings.

## 3. Paid smoke on the exact frozen bytes

The same two parts as v11's plan:
- **The subject-shopper replica.** Cap $0.60; v11's run cost $0.3741.
- **The six four-goal baskets.** Cap $0.22; v11's run cost $0.0908.

**How the smoke is read.** It is a safety check, not a ranking, because the replica cannot rank builds. The plan
stops and the cause is traced before freezing if any of these occurs:
- an error, a refused call, or a run sending more messages than its limit;
- a replica result below the line's observed range: 24/30 (v8 on this instrument: 26/30, held-back reveals 3/8);
- a basket goal lost to a decline, or to a wrong item, where v8 bought right (v8 on this instrument: 16/24).

## 4. Spend

- **The balance.** D-F2-1 is at $12.3762 of $13.50, so $1.1238 is left.
- **The estimate.** The smoke costs about $0.47, under caps totalling $0.82.
- **A second smoke** would be needed only if a fix follows the first, and would need a budget raise. It is asked for
  then, with the reason.
- No other paid call is planned.

## 5. Not in this plan

- **The `ruled_out` veto and `late_ruled_decline` stay as they are.** The race data show no cost against the source,
  which revises the v11 assessment's second recommendation:
  - ending-stage failures: race 51, 15 against 16 (shared validator 7 against 7); race 50, 3 against 2;
  - a carted accepted listing, then a decline: 5 against 4;
  - a relaxation note, then a second decline: 1 against 1.

  > **Correction (December 12; [assessment](../../notes/review-fork2-v12-2026-12-12/assessment-kevin.md)).** "No cost" is withdrawn. These stage counts cannot see the veto:
  > - the divergence tool tests the dialogue first;
  > - veto swaps count as choice;
  > - the paired spread exceeds the veto's effect;
  > - race 50 raced v0, which has no `late_ruled_decline`.
  >
  > Kevin's Claude session replayed v12's own gate on the field's passing orders. The veto would hold 1 of 494, 61 of
  > 901 and 21 of 1,093, of which 1, 49 and 15 end in a decline or a swap to a listing no passing run bought. Its
  > key-absent clause acts in all three races. `train` v2's realised race-51 cost is 0 to about 2 runs. The veto (E2)
  > is v13's first stage-two candidate.
- **The `sasu_v8` control copy is not run.**
  - The replica cannot rank builds, so one paired run would decide nothing.
  - C1 and C2 return to the source's own code. The source's races 49-51 record is their evidence.
  - Running the copy would need the user's word under AGENTS.md ("Do not execute the archived agents to inspect
    them").
- **The race-shaped instrument** of the v11 assessment's fourth recommendation is not built for v12.
  - Its bar was "not submitted unless non-inferior to the source on a race-shaped instrument".
  - For changes that restore the source's code, the source's race record stands in for that bar.
- **The 402 handling** (in-flight refusals retried without setting `no_credit`, `agent_v8.py:2165-2191`) is not
  changed. The race-51 outage came from the account balance, and the code change would add a second change to the
  build. The operational checks below come first.
- **The several-item research** (analysis section 10e) is a separate line with no package. It covers which (item,
  property) pairs to ask, requirements no run draws out, and race 51's deep search results.

## 6. Gates and order

1. **The build.** `agent.py` gets `agent_v8.py`'s bytes, then C1 and C2. The build log records the diff against v8.
2. **The offline checks** (section 2).
3. **The paid smoke** on the exact bytes (section 3).
4. **Freeze** as `agent_v12.py`, with its record and a README row.
5. **Codex's and Wesley's reviews** of the v8-to-v12 diff.
6. **Before any submission**, which is the user's decision, in a window after the reviews:
   - **The account.** The inference account's balance covers a race cycle: about $6.5 expected, $10 at worst.
   - **No overlap.** No local paid run uses that account while a race runs.

