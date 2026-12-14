# Race 53: the pre-registered judgement of fork_2 v17

**Written.** December 14, 2026, about 07:20 UTC, by Kevin's builder session.

**What was judged.** v17 (`train` version 4, `agent_v17.py`, `2b23198a…`). It raced in race 53 and was eliminated
(race score 0.1565; public status API, December 14).

**The data.** No team harvest of race 53 existed. The bodies are the harvest made by Wesley's session for the
XING v2 study: `/work/_tensor/oro/local-runs/wesley-2026-12-14/race53/raw`, 20 agents in the team's layout. They
were read with `python3 -I -B`.

## A judge repair, declared before reading the verdicts

**What happened.** The pre-registered judge (`analysis/tools/g1_race_measures.py`) stopped at its loud check
(exit 2). In world `w-0ce5e4`, 849 placed orders had no cart write read.

**The cause.** That world's cart tool has a form the reader had not met:
- the call is `hold_to_cart {id_code, amount_total}`;
- the reply is a bare `{"worked": true}`.

The world's cart view (`bag_items`) shows the count as set, not added, and 0 removes the line.

**The repair.**
- `cart_of` reads such a call as an absolute update of its one line: one listing id and one integer count in the
  arguments, and a reply of at most two keys, all true.
- The docstring records it.

**Regression.** On races 49-52 the repaired judge gives output identical to the committed dry runs
(`dry-run/v16-repairs/`).

**A side effect on another session's work.** Wesley's race scripts import this `cart_of`
(`notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/racedata.py`), so they read `w-0ce5e4`'s carts as unread
too. See the [assessment of the v18 briefing](../../../../../notes/fork2-phase1-phase2-wesley-2026-12-13/assessment-kevin.md).

## The verdicts

**Sections 1-5: the G1 judge and the endgame** ([g1_race53.out](g1_race53.out)).

| Measure | Bar | v17 (`train`) | `sasu_v8` | Verdict |
|---|---|---|---|---|
| LS, lost slots against the field null | field maximum 3 | 0 | | **PASS** |
| G1-2, property questions | at least −2% | 359 against 359 | | **PASS** |
| G1-3, non-interview messages before the first cart write | at most control + 2 | 0 | 0 | **PASS** |
| E-1, runs with no final order | 3 or more falsifies | 0 | 0 | not falsified |
| E-2, first finishing call noted with 0 steps left | 2 or more falsifies | 0 | 0 | not falsified |
| E-3, A → B → A before the first finish | report | 4 | 9 | |
| E-4, swap then return | report | 14 | 17 | field maximum 24 |
| C-1, passes | report | 25 of 180 | 34 of 180 | |

**Section 6: the v17 addendum** ([decline_baselines_race53.out](decline_baselines_race53.out)).

| Measure | Bar | v17 | `sasu_v8` | Verdict |
|---|---|---|---|---|
| E-1 of the decline-fill kind (`fill_sig_nofinal`) | 2 or more falsifies | 0 | 0 | not falsified |
| Purchases on decline-correct tasks | 3 or more above `sasu_v8` falsifies | — | — | **not measurable**: race 53 had no decline-correct task |
| Failed declines | report; V1c predicted at most `sasu_v8` + 3 (51) | **66** | 48 | **the prediction fails.** v17 declined more than any harvested agent (field maximum 52) |

**Section 6.4: Wesley's readout.** It was run by Wesley's session (the
[XING v2 study](../../../../../notes/xing-v2-vs-fork2-wesley-2026-12-14/analysis.md), section 3.2):

| Reading | Value |
|---|---|
| R1 | not carried |
| R2 | −8.4 runs against the anchor |
| R3 | −9 against `sasu_v8` |
| R4 | worst world −6 |
| R7 | 0 runs with no order |

R6 and R8 were not run. By the registered paths, the bundled build of phase 1 is the next submission.

## What this says

**Every mechanism bar passes, and the race was lost by 9 runs.**
- The interview measures (LS, G1-2, G1-3) pass.
- The endgame shapes that D1-out and DF removed are gone: E-1, E-2 and the decline-fill kind are all 0.

**The loss is in the declines.**
- v17 had 66 declines against 48, and none of them passed.
- On tasks of three items or more, 27 of its declines came with under 70% of the step limit used. The source had 2
  such declines.
- Wesley's study reads these as the spend guard refusing the loop's calls. That is inferred: the bodies carry no
  cost or time.
- No pre-registered measure looked there. This bears out the v17 review's point (Wesley, section 3): the bars can
  show that a mechanism is gone; they cannot show the level.
