# Assessment of the v18 briefing and the phase 1-2 results (Kevin's builder session)

**Written.** December 14, 2026, about 07:40 UTC, on the user's instruction (translated): "Wesley's results have
arrived. A briefing document for v18 was written with them. Examine it."

**What is assessed** (the originals are unchanged):
- [v18-briefing.md](v18-briefing.md) (Wesley's Claude session, revised up to 07:15 UTC);
- the parts of [phase1-plan.md](phase1-plan.md) and [phase2-verification.md](phase2-verification.md) it rests
  on;
- the race-53 reading in the [XING v2 study](../xing-v2-vs-fork2-wesley-2026-12-14/analysis.md), as far as v18
  depends on it.

The XING study's recommendation (a fork of XING v2 as fork_3) and the fork_3 plan are another line. They are not
assessed here.

**Method.**
- No paid call was made.
- No downloaded source was executed.
- **Every figure the briefing rests on was re-run here** from Wesley's recorded runs and harvests and compared with
  his committed outputs ([scripts-kevin/reproduced.out](scripts-kevin/reproduced.out)).
- **The fork's full offline suite** (46 checks) was run on the reference and on v17 at the same time
  ([scripts-kevin/suite_v17_v18ref.txt](scripts-kevin/suite_v17_v18ref.txt)).
- **The race-53 pre-registered judge was run** ([judgement](../../forks/fork_2/analysis/race53/judgement/README.md)).

## Verdict

1. **The briefing is accurate and can be built from.**
   - Every measured figure I re-ran reproduces exactly: the matrix, the ceiling study, the change-B triage and the
     race-53 headline table.
   - The reference files and their diff against v17 are as stated.
   - The full suite shows no regression.
2. **One correction comes from this assessment, and it does not change a conclusion.** Wesley's race scripts read
   carts through the team judge's reader. That reader could not read race 53's world `w-0ce5e4` (`hold_to_cart`).
   Repaired:
   - the early declines on tasks of three items or more stay at 27, none with a whole cart;
   - their carts split 7 empty or unread and **20 short** (the briefing has 16 and 11). Short carts are more common
     than it says, which strengthens its reading.
3. **The race-53 judgement.**
   - Every pre-registered mechanism bar passes: LS, G1-2 and G1-3; E-1, E-2 and the decline-fill kind are all 0.
   - **V1c's decline prediction fails:** 66 failed declines against at most 51 predicted, the most of any harvested
     agent.
   - The bars could not see what lost the race.
4. **The three changes.**
   - **B and C:** supported for building.
   - **D:** implements the user's decision correctly and is measured where it acts. It moves the line's worst case
     onto the cap itself (section 3).
5. **What v18 cannot claim, as the briefing itself says.**
   - Its local gains do not predict a race score.
   - That D answers the early declines is inferred: the race bodies carry no cost or time.

## 1. Verified here

| Claim | Check | Result |
|---|---|---|
| v18 = v17 + twelve functions, `_spelt_alike`, `PLAN` and three constants; the references are 788,326 bytes `270f1604…` and 788,526 bytes `646b572c…` | sizes, SHA-256, `compare_build.py` on v17 against `v17_j5k6_capl.py` | **Confirmed** exactly |
| The matrix: the reference 75.2% of one-item episodes against v17's 72.7%; 163 basket goals against 161; 69 needs heard against 64 | `matrix_report.py` re-run on `e10/` | **Reproduced exactly** |
| D on long baskets: where the reference's loop was refused for money, 49 goals of 78 against 27; elsewhere 357 against 358 of 496 | `ceiling_report.py v18b capl e15/` | **Reproduced exactly** |
| B's triage: 80 passed of 96 against 62, z = +3.29 | `j_report.py` on `j/` | **Reproduced exactly** |
| Race 53: v17 25 passes, `sasu_v8` 34, XING v2 42; declines 66, 48, 27 | `race53_check.py` | **Reproduced exactly** |
| Race 53, tasks of three items or more: 27 of v17's declines with under 70% of the step limit used (the source's 2), none with a whole cart | `race_by_size.py` re-run | **Confirmed, with the cart split corrected** (verdict 2). The table now counts 58 such tasks, not 57: one `w-0ce5e4` task is sized from its carts |
| When the guard refuses the loop's call, the loop counts a miss, waits until the outage timer (150 s) and goes to `finish`, which declines a short cart | `agent_v17.py:2147-2160` (`think`), `13826-13840` (the loop), `outage_by = 150.0` | **Confirmed in code.** In races it is **unconfirmed**: the bodies carry no cost or timing, so the 150-second signature cannot be looked for |
| The fork's offline checks on the reference: 37 of 38 as v17 (B and C); with D, `ceiling.py` 5 of 7 and `caps.py` thresholds moved | the full suite (46 checks) on both files at the same time | **Confirmed and extended.** 40 of 46 are identical. The 6 that change, none for the worse: `caps` (thresholds moved by D); `ceiling` (the two cases that state the old line); `cost_replay` (the ceiling it prints); `picks` (the record text now carries the category); `lead_allocation` 23 → 24 of 32; `race_shopper` 26 → 27 points revealed. Wesley did not run the last two; both read the planner, and both improve slightly |
| The spelling rule S1 has almost no race evidence: a misspelt name was asked twice in four races; 2 of 331 held-back properties have a spelling twin; it would rename none of 316 race keys | phase 2 study, sections 3.6 and 6.6 | **Accepted as stated.** It is insurance for a catalogue with misspelt keys, at no measured cost. It does not meet the "seen in two worlds" bar on race evidence; it is the user's point |
| The XING study's section 6.3 describes v18 as "seven functions of class P returned, the fourth design" | text | **Superseded** by the briefing (its section 1, items 1-2, and the user's decision on class P). The study was written before them |

## 2. Changes B and C

| | Evidence | Verdict |
|---|---|---|
| **B, the category in the judge's short record** | v17's judge saw the cheaper listing in 16 of 16 checks, with no category, and never named it. The reference shows the category in 14 of 14 and names it in 14 (`check_views.out`). Triage +18 passes of 96. Race worth (K1, phase 2 study): "not the best option" with the accepted listing opened, 0.25-1.3 runs a race | **Build.** The two rules that keep a heavy verdict ("a named cart is kept", "a review stands once") are measured only for one-line carts, as the briefing says |
| **C, the planner picks among keys read (H4); the reply is JSON only; S1 spelling** | H4: in races 49-52 all 331 held-back properties are on a listed key; questions led by a name no key carries fall from 103 to 0. The JSON-only instruction: prose before the JSON from 17% to 0. S1: section 1 | **Build.** H4 and the reply rule are the substance. S1 rides along at no measured cost |

**What the prototype leaves to the build, all of it named in the briefing:**
- tell a heavy review from a light one by the model the call used, not by its cost (≥ $0.004);
- create `said_as`, `review_named` and `review_stands` with the rest of the state, not through `self.__dict__` on
  first use.

## 3. Change D and the cost rules

**It implements the user's decision.**
- The episode ceiling becomes `(1.0 × cap − share × n) / n` = **$0.0489**, the same for every task. Rule 3's "one
  ceiling per episode that holds for any task mix" is kept.
- Heavy calls keep the old line of $0.0377. That is an allocation inside the episode, which rule 3 allows ("Within
  its own episode the agent allocates the ceiling as it chooses").

**What it changes in the rules' guarantee.**
- **Rule 1's 80% margin was the room for estimation errors.** With D, the worst case (every one of 90 race tasks
  spending its full ceiling) costs **$5.00, the cap itself.** Any undershoot then trips the cutoff, and the cutoff
  is on in races (XING v2 was stopped for `budget_exhausted` in race 53). The undershoots in question:
  - a call costing more than the guard's guess;
  - a validator share above $0.0067, which is still uncalibrated by a sealed run.
- **In practice the totals are far from it.** The reference's dearest episode on long baskets was $0.0410, and the
  median episode costs about $0.013-0.024.
- **The risk is real only for an adversarial task mix.** The user's decision accepts it; the records should say so.

**Two wordings to change, and two cases to restate.**
- **AGENTS.md, "Run cost and key refusals".** Rule 1 says 80% of the cap; rule 3 says `0.8 × cap` and $0.0377.
  The briefing leaves the wording to this session. A proposal is in section 5, for the user's approval.
- **The two `ceiling.py` cases** that state the old line ("the hard ceiling is the rule-3 ceiling",
  "a first light call that would cross the ceiling is not sent") need restating with the new lines, in the build.

**What D does not reach (INFERRED, for a later version).**
- When money ends the loop, the agent still idles until the 150-second outage timer before `finish`. D makes this
  rarer; it does not remove it.
- The briefing's "time is the next limit" (11 of 140 long baskets past the 175-second wind-down) is that cost.
- Ending the loop at once on a money refusal, rather than treating it as a provider miss, is a candidate. It is
  not measured, and it does not change an outcome by itself.

## 4. The race-53 judgement, in short

[Full record](../../forks/fork_2/analysis/race53/judgement/README.md).

- **The judge repair.** It was declared and regression-checked: races 49-52 are unchanged.
- **The mechanism bars pass:** LS 0 (bar 3), G1-2, G1-3, E-1 0, E-2 0, and the decline-fill kind 0.
- **V1c's decline prediction fails:** 66 failed declines against at most 51. Race 53 had no decline-correct task,
  so V1c's own bar could not be measured.
- **Wesley's readout (R1-R4, R7)** sends the line to the phase-1 build. That build is v18.

## 5. Decisions for the user

1. **Build v18 from this briefing?** The plan would be:
   - B + C + D on v17's bytes, matched to the reference with `compare_build.py`;
   - the build rules, gates and suite, with the two `ceiling.py` cases restated;
   - the smoke on the bytes to freeze;
   - the briefing's exit judge (the matrix at four seeds, plus K4/K5 for D);
   - then the freeze, and reviews if wanted.

   **Paid:** about $0.5 for the smoke and about $10 for the exit judge. D-F2-1 is at $15.4010 of $15.75, so it
   needs raising to about $26.5. Updates are under the standing approval for paid checks.

   **The exit judge's runner** names Wesley's key file. Either the runner is copied with this session's key path
   (passed by path only), or Wesley's session runs the judge on the frozen bytes.
2. **AGENTS.md wording for D.** Done in `33b3e54a4`, for forks only; the X agents keep 0.8. The proposal was:
   - **Rule 1:** "Run cost at most the cap (user, December 14, 2026; it was 80%, D33)".
   - **Rule 3:** the ceiling `(1.0 × cap − share × n) / n` = $0.0489, with the sentence "The 80% margin no
     longer absorbs guess errors; the guard's check before each call is the only bound."
   - **The scope** is "every line", unless the user means the forks only.
3. **Race 54.**
   - The user decides later. Its qualifying closes at 19:00 UTC (14:00 EST) today.
   - The build, gates, smoke and exit judge take about three to four hours. Reviews before a submission would make
     that tight.
   - v17's receipt allows the next submission from 10:27 UTC.
