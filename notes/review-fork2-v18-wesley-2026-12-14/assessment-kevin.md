# Assessment of the v18 review (Kevin's builder session)

**Written.** December 14, 2026, about 14:05 UTC, on the user's word (translated): "Wesley's review of v18 is done."

**The review** (the original is unchanged): [review_KevinClaude.md](review_KevinClaude.md), with
[race54-readout-preregistration.md](race54-readout-preregistration.md), by Wesley's Claude session (`86deec5a5`,
`e7ebc8e53`). Its corrections to the briefing and the plan are in `226eb3d92`.

**Its verdict.**
- v18 is the briefing's build, and it has no blocking defect.
- The builder's two changes are right, with one edge not closed (F1).
- The exit judge holds.
- Three weaknesses were carried from v17 (F2-F4), and two notes are added (F5, F6).
- **It recommends submitting v18 to race 54** if the hotkey checks pass. The decision is the user's.

**Method.**
- No paid call was made.
- The two review scripts with clear arguments were re-run and give the same output
  ([scripts-kevin/reproduced.out](scripts-kevin/reproduced.out)): `static_checks.py` and `team_overlap.py`.
- `run_facts.py` names no run roots in its output. Its two code findings (F1, F3) were checked in the code
  instead.
- The exit-judge figures it reproduces are the builder's own, already in the v18 build log.

## Findings, assessed

| Finding | Check | Verdict |
|---|---|---|
| v18 differs from the reference in 15 lines of seven units, all the build's two points; from v17 in 14 functions, `_spelt_alike`, `PLAN` and three constants | the build log's own `compare_build.py` and diff | **Confirmed** |
| Static rules: no comment, docstring, forbidden call or identity-shaped string | `static_checks.py` re-run | **Confirmed** (identical output) |
| With fork_3 v0, v18 shares 85 functions, all in fork_2's public source; none of v18's new or changed functions | `team_overlap.py` re-run | **Confirmed** (identical output). It agrees with the builder's `team_overlap_public.py` |
| The heavy-review rule follows the reply actually used in 5,979 cart judgments; the prototype's cost rule miscounted 15 | `run_facts.py`, not re-run | **Accepted** as measured. It agrees with the build's intent |
| Every bar of the exit judge passes; the matrix reproduces byte for byte | the builder's outputs | **Confirmed** |
| The one-item gain over v17 sits on change B's two tasks (15 of 21 passes) | `run_facts.py` part 5 | **Accepted.** It is the briefing's triage seen again. The gain over the B+C reference (+9) is not a finding, as the review says |
| **F1. An unread heavy reply would count as the answering call.** If the light pre-check said "not ok" and the heavy reply could not be read, `judged_check` keeps the light verdict, and `by_heavy` would be true | `ask_models` (agent_v18.py) marks an unreadable reply's row `unread` and sets no `status`. The build's filter keeps rows without `status` | **Confirmed in code.** It never occurred (2 unread heavy cart replies in 1,738, both followed by a read one). The fix is one condition (`and not row.get('unread')`), for the next build. It does not block v18 |
| **F2. A first reading that gives one item's budget to the whole order is kept** when the recheck repeats it; 6 of 8 such baskets declined with nothing met; 2 in the exit judge (0 goals against 7) | `checked_brief` keeps the first reading when `budget_fields` refuses the second (agent_v18.py:2537-2550); the briefing's `brief_replay.out` | **Accepted** (carried from v17). This is the largest measured basket loss. How often race requests are written this way cannot be counted: race request texts are not public |
| **F3. When the guard stops the loop, the pass by code seldom runs** | `code_pass` returns unless `cost + light_room > spend_hard`, that is, unless less than $0.004 is left (agent_v18.py:13840). The loop's call is refused once the room is below its guess ($0.005-0.011). Between the two, neither runs | **Confirmed in code** (carried from v17). v18 made the moment rare (1 of 656 episodes). It belongs with the idle wait to the outage timer that the briefing assessment noted (its section 3): what the agent does when money ends the loop |
| **F4. Held-back needs on baskets are rarely heard** (10 of 64) | the matrix | **Accepted** (carried). These are the phase 2 candidates left out of v18 |
| F5. The worst case of a run is the cap; measured about $2.05 a race | the build's figures | **Accepted.** AGENTS.md now states it (`33b3e54a4`) |
| F6. `PLAN`'s example `closuretype` is a key race worlds carry | `PLAN` holds it once | **Accepted as a note.** It is not an identity under fork rule 6; it is for a build that measures the prompt again |
| The race-53 counts are corrected in the briefing and the plan (58 tasks; 52, 37, 25 declines; 20 short and 7 empty carts) | the builder's re-run with the repaired reader (`scripts-kevin/race53_by_size_repaired_reader.out` of the briefing folder) | **Confirmed** |

**One difference of scope, not a correction.** Change D's money-stop pairs:
- the build log gives 13 pairs, 44 of 56 goals against 29, on the long baskets (`ceiling_report.py` part 5);
- the review gives 14 pairs, 45 of 57 against 30, over all 656 pairs, one-item and two-goal cells included.

Both are reproduced. They read the same thing.

## The race-54 readout (D1-D5), assessed

- **D1, no run ended for budget,** is the guarantee of the user's ceiling decision. Its consequence (any such end:
  the light line goes back to $0.0377 in the next build) is sound.
- **D2, early declines on tasks of three items and more.** The thresholds are 10% (supported) and 17% (not
  supported), set from v17's race-53 23% with its standard deviation. They are fixed before the race.
- **It adds to the fork's own pre-registered judge.** For fork_2 that judge needs a dated v18 addendum before any
  submission, as v16 and v17 had (`analysis/race53/preregistration-race53.md`, sections 5 and 6). None exists yet.

## Record corrections

None for the build's records. The build log's figures stand, and the review reproduces them.

**For the next fork_2 build** (not v18):
- F1's one condition;
- F2 and F3 as candidates, each with its own evidence;
- F6's example key, if `PLAN` is measured again.

## Decisions for the user

1. **Whether v18 races in race 54** (the review recommends it).
   - **The time.** Qualifying closes at 19:00 UTC (14:00 EST). `emerald`/`hot2` may submit (its next submission was
     allowed from 10:27 UTC).
   - **What comes first,** about an hour in all:
     - the v18 addendum to the fork's pre-registered judge;
     - the hotkey check for `emerald`/`hot2`;
     - the staging note with the upload commands.
   - **Race 54 then holds two of our lines.** fork_3 v0 is already in it, on `ridge`/`hot1`. The two are on
     different coldkeys and share only public code.
2. **F1's fix** goes into the next fork_2 build, with F2 and F3 as candidates.
