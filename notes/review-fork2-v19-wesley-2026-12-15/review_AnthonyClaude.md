# fork_2 v19 review

**Written.** December 15, 2026, 02:40 to 02:51 UTC, by Wesley's Claude session (marked `_AnthonyClaude`: the
build is Anthony's builder session's), on the user's instruction ("v19 has been built. Proceed with the review.").

**For.** The user; Anthony's builder session; Kevin, who decides fork_2's submissions.

**What was reviewed.** [`forks/fork_2/agent_v19.py`](../../forks/fork_2/agent_v19.py) (`23d81f9c…`, 789,004 bytes),
its [build log](../../forks/fork_2/build-log-agent-v19.md), record and gate report,
[the builder's assessment](../fork2-v19-wesley-2026-12-14/assessment-anthony.md) and self-review, and the paid runs
with their run records (`forks/fork_2/eval/run80-…`, `run81-…` and
`/work/_tensor/oro/local-runs/anthony-2026-12-15/`). Measured against
[the v19 build brief](../fork2-v19-wesley-2026-12-14/v19-build-brief.md) (revision `52aaabb70`) and AGENTS.md.

**What this review can and cannot be.** I wrote the brief, the make script, the two offline checks and the bars of
the paid step, and the builder used them unchanged. So this review answers four questions: is the build the
brief's; do the builder's records hold when someone else reads the files and the runs; what did the builder find;
and is anything wrong in what I supplied. It is not a second opinion on the design. Those are the builder's
assessment and the cold read of the brief. No paid call was made for this review, nothing under `forks/` was
changed, and no downloaded source was executed.

Statements are marked **MEASURED** (read from code, records or run data by a script in [`scripts/`](scripts/) with
its output in [`out/`](out/), or by a script named beside it) or **INFERRED**.

## Verdict in brief

1. **v19 is the brief's build, byte for byte, and I found no defect in it.** The frozen file equals the brief's
   reference. The make script and the two checks in the fork are the brief's files, unchanged. The builder's six
   commits touch only the files the brief names, and two scripts of the builder's own.
2. **Every offline value of the build log holds.** The gate, binding check 2, the originality counts and the suite
   give what the brief expected. The suite is 46 of 46 identical to v18, including the four checks I had not run.
   Binding check 2 also holds against the build fork_3 made after v19's.
3. **The paid step holds.** My own reading of the six run folders gives the builder's `run_lines.out` byte for
   byte: all eight bars pass, $0.9000.
4. **Repair F did on the frozen bytes what the brief says.** The guard refused the loop's call in 4 of 52 paid
   episodes. Each time: one refusal, one `starved` entry, no model call after it, and the finish at once.
5. **What those runs do not show, as the brief said**: the seconds F gives back. All four starved 150 seconds in
   or later, where v18 does not wait either.
6. **The smoke stands one goal under v18's in each half** (27 of 30, 18 of 24). That is the spread between two runs
   of the same bytes: all 36 episodes part from v18's at their first model replies, and no trace of the smoke
   holds a mark of either repair.
7. **One finding is against my own instrument, and the builder found it** (R1): bar 8 could fail a correct v19.
   It is corrected. The paid result is the same under the corrected rule.
8. **One reading of the paid runs is worth the user's attention** (R2): the basket that starves stops with a fifth
   of its line unspent, because the loop's estimate is seven to nine times the call's cost. F does not touch that.
9. **For the submission decision**: v19 is fit to stand wherever v18 stands. It claims no gain, and I expect none
   from it in a race. The decision is the author's and the user's (section 5).

## 1. What I checked

| Claim of the build log | Check | Result |
|---|---|---|
| The frozen file is 789,004 bytes, `23d81f9c…`; `agent.py`, `dist/agent.py` and `agent_v19.py` are the same bytes | sizes, SHA-256, and `cmp` with the brief's reference | **Confirmed**: equal to `reference/agent_v19_reference.py` |
| `make_v19.py`, `checks/starved_loop.py` and `checks/review_unread.py` are the brief's, unchanged | SHA-256 against the brief's folder | **Confirmed** (`5d1ebf7d…`, `0e93c54a…`, `31bb7676…`) |
| Only the files the brief names were changed | the file lists of the six commits (`a5256dd9d` to `1d0d962f9`) | **Confirmed.** Beyond the list: `analysis/v19-build/selfcheck_v19.py` and `smoke_parting.py`, the builder's own |
| The assignment is recorded in AGENTS.md | the diff of `2a4e252ff` | **Confirmed**: one row under "Roles"; the submission decision is left where it was |
| The make script's output and the two checks' outputs are the brief's | the builder's `out/` files against the brief's expected blocks | **Confirmed**, line for line |
| Gate: `ok: true`, 369 compared, 0.810706 / 0.892027 / 985 against the source | `dist/gate-v19.json` and the version record | **Confirmed.** The freeze rewrote the report; worst unpublished is now 0.07731 and 0.360532 |
| Binding check 2: PASS | the builder's output; my own route against fork_3's files of 02:45 UTC; the builder's tool run again on them | **Confirmed**, also against fork_3's later build ([`out/team_overlap_fork3.out`](out/team_overlap_fork3.out), [`out/team_overlap_public_now.out`](out/team_overlap_public_now.out)) |
| 157 substantive reachable changes, none unreached | the builder's output against the brief's block | **Confirmed**, equal |
| The suite: 46 identical, 0 different, 0 missing | `suite_compare.sh` on the builder's raw outputs; the four checks I had not run, compared by hand | **Confirmed.** `lead_allocation`, `race_shopper`, `review_v9_cases` and `review_v10_cases` give the same output on v18 and v19 |
| `starved_loop` 6 of 6 and `review_unread` 8 of 8 on v19; 2 of 6 and 5 of 8 on v18 | the fork's copies, run on copies of the two frozen files outside the repository | **Reproduced** |
| The builder's 11 cases: v19 11 of 11, v18 7 of 11 | `selfcheck_v19.py`, run the same way ([`out/selfcheck_rerun.out`](out/selfcheck_rerun.out)) | **Reproduced**, equal to the recorded output |
| No comment, docstring, forbidden call or identity-shaped string | [`out/static_checks.out`](out/static_checks.out), on the frozen file | **Confirmed** |
| Paid: 52 episodes, 835 calls, all answered, $0.9000; all eight bars pass | `run_lines.py` of the brief on the six run folders ([`out/run_lines.out`](out/run_lines.out)) | **Reproduced byte for byte** |
| The loop's call was refused in 4 episodes, each once, one `starved` entry, ended at once | the four traces, read entry by entry | **Confirmed** (section 3.2) |
| The three lost smoke goals are variance | [`scripts/smoke_paths.py`](scripts/smoke_paths.py) on all 36 episodes ([out](out/smoke_paths_v18_v19.out)), another route than the builder's `smoke_parting.py` | **Confirmed** (section 3.3) |
| The ledger: $25.5053 + $0.9000 = $26.4053 of $27 | the six `summary.json` | **Confirmed**: $0.4016 + $0.1069 + $0.3915 |
| Frozen as version 19 with the label of the brief | `agent_v19.json`, `freeze.out` | **Confirmed.** The record's build commit is `999d005d7`, a commit of another line that was HEAD at the freeze; the log says so and names `fd1b8e044` as the commit the paid runs measured |

**Not checked here**: the figures the builder read from the provider (the key's use and the account's credit), the
hotkey's state, and how v18 did in race 54.

## 2. The build

**MEASURED.**

- **Order of work** (UTC, December 15): assessment and AGENTS.md row 00:02; build and offline gates 00:17; build
  log with the self-review 00:18; paid runs 02:08 to 02:23; their records 02:25; freeze 02:32. The paid step
  waited for the user's word, as the brief asks, and the freeze followed the bars.
- **The four functions and nothing else**: `CartCheck.check_cart`, `Runtime.start_counts`, `Runtime.think`,
  `Loom.turns`; five hunks, 3 lines removed, 10 added. `Loom.code_pass` is v18's.
- **Rules the artifact must meet.**
  - **Size and form**: 789,004 bytes, strict UTF-8, `agent_main` present, no forbidden import or call.
  - **"Submitted source explains nothing"**: no comment, no docstring, no bare string statement. The one new name
    is `starved`, as attribute and as trace kind; it names no source, version or fix.
  - **No identity**: no string shaped like a task, listing or world id, a key or a run id.
  - **Between forks** (rule 10): none of the four functions is in fork_3's `agent_v0.py` or in its build of 00:37
    UTC (`58bf45d2…`); what the two lines share is in a public agent.
  - **Every change runs** (rule 4). F ran in 4 paid episodes on the frozen bytes. E's path is one that has never
    occurred in a recorded run (R3); its trace is the offline check, which runs the agent's own functions.
  - **Run cost**: no constant and no estimate changed; AGENTS.md's statement for forks stands.
- **The builder's assessment** agrees with both repairs after reading them against v18's code, and adds a reading
  I had not made: which clock limits the finish itself reads (`last_facts_room`, `call_floor`, `last_turn`), none
  of them near the moments F changes.

## 3. The paid step

### 3.1 The bars (MEASURED)

[`out/run_lines.out`](out/run_lines.out) is my reading with the brief's script; it equals the builder's file.
[`out/run_lines_corrected.out`](out/run_lines_corrected.out) is the same six folders under the corrected bar 8
(R1). Both end "every bar judged passes".

| Bar | Reading |
|---|---|
| 1 Whole runs | 6 of 6; no call refused by a run's limit |
| 2 No 402 or 403 | none; no other status than 200 either, in 835 calls |
| 3 No error, hang, costless episode or crash | none in 52 episodes |
| 4 The artifact | `23d81f9c…` at build `fd1b8e044` in every run |
| 5 No episode above $0.0489 | dearest $0.0396 |
| 6 No heavy call paid with more than $0.0377 spent | most $0.0241 |
| 7 No episode of 300 seconds or more | the longest of the 52 took 174 seconds |
| 8 The refused loop call | 4 episodes: the state recorded once, directly after the refusal; nothing sent again |

### 3.2 The four starved episodes (MEASURED)

All four are the same six-goal basket, once in each seed. It is the basket that starved in three of the four seeds
of the v18 prototype's runs.

| Seed | On the clock | Spent | The loop's estimate; its last paid call | Left under the line of $0.04886 | Steps left at the refusal; used at the end | After the `starved` entry | Ending |
|---|---|---|---|---|---|---|---|
| 0 | 174.0 s | $0.0396 | $0.0100; $0.0013 (7.5 times) | $0.0093 (19%) | 53; 138 | two lines filled by the finish, order | ordered, 4 goals of 6 |
| 1 | 169.0 s | $0.0393 | $0.0118; $0.0016 (7.4 times) | $0.0096 (20%) | 62; 128 | one line filled, short cart refused | declined |
| 2 | 150.0 s | $0.0375 | $0.0113; $0.0013 (8.7 times) | $0.0113 (23%) | 41; 148 | short cart refused | declined |
| 3 | 162.1 s | $0.0390 | $0.0106; $0.0016 (6.7 times) | $0.0098 (20%) | 65; 124 | order | ordered, 4 goals of 6 |

- **F as specified.** One refused pair (light, then spare), the `starved` entry directly after it, no model call
  after it, and the finish in the same tenth of a second. The pass by code did not run: more than $0.004 was left.
  The 150.0 seconds of seed 2 is where a turn happened to end; the episode's trace records no wait.
- **What v18 would have done here.** The same but for two more refused attempts: at 150 seconds or later v18's
  loop does not sleep. So these four episodes show the state and the single refusal, and nothing of the time F
  gives back. That was said before the runs (the brief, section 5). The paid test of December 14 holds that part:
  one refusal and no wait in 12 of 12 episodes that starved 107 to 172 seconds in, on the same three functions.
- **None of the four baskets is whole.** That is R2.

### 3.3 The smoke (MEASURED)

| | v18 (run78, run79) | v19 (run80, run81) |
|---|---|---|
| One-item tasks correct, of 30 | 28 | 27 |
| Basket goals correct, of 24 | 19 | 18 |
| Lost against v18 | | `t-3254025544` (unjudged order), `t-e622afe641` (request not met), `t-dea5de2a48` in basket 6 (unjudged) |
| Gained against v18 | | `t-6fd2a792df` |

- **Every episode parts from v18's at its first model replies**: of the 30 one-item episodes, 16 at the reply that
  lists forbidden steps and 14 at the request reading; the 6 baskets at the same early events. None of the 36
  replays v18's. The three lost goals part at those places, like the rest.
- **No mark of a repair in any smoke trace**: no `starved` entry, and no row marked unread of any call among 37
  cart-judge calls. So neither repair acted in the smoke.
- **The same tasks moved before.** Between v17's smoke and v18's, `t-6fd2a792df` was lost and `t-e622afe641`
  gained; now it is the other way round. `t-dea5de2a48` was unjudged in v17's smoke too.
- **INFERRED.** The smoke shows what it is for: the frozen bytes run whole against the provider. One goal less in
  each half is inside the spread of two runs of the same bytes (27 to 29 of 30 over v18's four seeds).

### 3.4 The six-goal runs beside the v18 prototype's (MEASURED)

[`out/k6_pairs_capl_v19.out`](out/k6_pairs_capl_v19.out): the same 16 baskets and seeds as the prototype's runs of
December 14 (`capl`, v18 before the builder's two points).

| | Prototype | v19 |
|---|---|---|
| Goals met, of 96 | 59 | 54 |
| Whole baskets | 1 | 1 |
| Baskets declined | 2 | 2 |
| Episodes with the loop's call refused | 4 | 4 |
| Refused attempts in such an episode (median) | 3 | 1 |
| Cost an episode; seconds | $0.0239; 122 | $0.0245; 120 |

No difference beyond what two runs of one arm show on sixteen baskets. A race counts whole baskets alone.

### 3.5 The key and the account

The builder's headroom check read an account with $1,163.00 of credit, the total of the account behind the team's
hotkeys. The brief rules out local paid runs there while a race runs, so the builder stopped and asked. The user
decided (as the log quotes, translated): "Race 54's evaluation has already finished. Proceed with this key." The
stop and the decision are recorded as they happened. I have nothing to add.

## 4. Findings

None is a defect of v19. R1 is against my own instrument; R2 and R3 are notes; R4 collects small points.

### R1. Bar 8 of the paid step could fail a correct build (mine; found by the builder; corrected)

- **MEASURED.** `run_lines.py` took any two refused pairs that stand next to each other in a trace as "the refused
  call sent again at once". The builder's case F9 gives a correct v19 such a trace: after the state, the store
  turns the finish back, a `note` call is refused, and the loop, entered once more, is refused once more. The two
  pairs are different calls. Bar 8 fails there ([`out/selfcheck_rerun.out`](out/selfcheck_rerun.out), last lines).
- **MEASURED, found while correcting it.** The same rule could also pass a fault: a call sent again once directly
  after the `starved` entry is not "next to" the first pair, because the entry stands between them.
- **The root cause.** The rule judged a neighbourhood of trace entries, when what F states is tied to one entry:
  the state is recorded by the refusal, and nothing is sent again after it. My brief had named the look-alike
  calls and had not thought the sequence through.
- **The correction** ([`scripts/run_lines.py`](scripts/run_lines.py); `--self-test` reads six made-up traces,
  [out](out/run_lines_self_test.out)):
  the loop's refusal is the pair that the `starved` entry directly follows; a refused pair directly after that
  entry is a fault; later refused pairs are listed and not judged; a refused pair with no `starved` entry is a
  fault unless the loop goes on after it.
- **The paid result stands.** The sequence did not occur. Under the corrected rule the six runs pass as before,
  the test arm's 16 runs pass, and the prototype's and v18's runs fail, as they must
  ([`out/run_lines_corrected.out`](out/run_lines_corrected.out)).
- **The brief's script is left as it was**, because the build's recorded output was made with it. The brief's
  section 5.4 now points here.

### R2. The basket that starves stops with a fifth of its line unspent (a note; not F's to repair)

- **MEASURED** (section 3.2). At the refusal the four episodes had spent $0.0375 to $0.0396 of $0.04886. The
  loop's call was estimated at $0.0100 to $0.0118; the call before it had cost $0.0013 to $0.0016. They stopped
  with $0.0093 to $0.0113 unspent, with 41 to 65 of their 188 steps left and more than 100 seconds of the task's
  time. None became a whole basket.
- **INFERRED.** The room left would have paid six to eight more calls of the loop at what the last one cost. What
  ends these episodes is the estimate, which is seven to nine times the call's cost because most of the loop's
  prompt is read from the cache.
- **This is the open subject of the F3 analysis** ([its section 7](../review-fork2-v18-wesley-2026-12-14/f3-root-cause.md)),
  now with v19's own numbers at v19's line. A tighter estimate of the loop's call touches the statement "an episode
  ends above its line by no more than its last call's estimate". That is the user's decision, listed in the brief.
- **One basket in four seeds** is all this rests on. How often a race task ends this way is what the readout
  registered for v18 reads (section 5).

### R3. Repair E has no trace in a paid run, and cannot be given one (a note)

- **MEASURED.** In the 52 paid episodes none of 835 model rows is marked unread, 54 cart-judge rows among them. In
  5,979 earlier cart reviews the path did not occur either.
- So E rests on the offline check, the builder's two cases E1 and E2, and the reading of the code by the builder
  and by the cold read. That is what fork rule 8 allows. The route E leaves (an empty object as a heavy reply) is
  as the brief states it.

### R4. Small points in the records

- **"The manifest of 80 files"** (the assessment and the build log): it lists 81. The count came from my first
  version of the brief. The check verifies whatever is listed, so nothing follows.
- **The record's build commit** (`999d005d7`) is a commit of fork_3: the freeze writes HEAD. The log says so. A
  reader of `agent_v19.json` alone would not know that the bytes date from `fd1b8e044`.
- **The two new checks are not in the suite's runner yet**, as the brief left open. The suite is 46 checks in
  `full_suite.sh` and 48 files that matter. The next build should run all of them from one script; the builder's
  11 cases are worth keeping beside them.

## 5. For the submission decision

**MEASURED.**

- Outside two rare paths v19 does what v18 does: the suite's 46 checks give the same output, and the 48 paid
  episodes without a refused loop call hold no mark of a repair.
- In the four episodes where F acted, the endings are of the kind v18's are (two orders, two declines, none whole).

**INFERRED.**

- **v19 is fit to stand wherever v18 stands**: as the base of the next build, and in a submission when one is due.
  I see no way in which it is below v18.
- **I expect no change in a race result from it.** F shortens a starved episode's wait and E closes a path that has
  not occurred; neither turns a failed task into a passed one. Submitting v19 for its own sake buys a new
  qualifying run and no points.
- **What would move points is elsewhere**, and none of it is built: what the unspent room at a starved moment can
  buy (R2, with the user's decision on the estimate), and the fork's loss after the hearing (race 53: 17 of 31 runs
  declined after hearing every known point).

**What I did not read.** How v18 did in race 54 is not in the repository's records, and I made no request for it.
The readout I registered for v18 before that race
([race54-readout-preregistration.md](../review-fork2-v18-wesley-2026-12-14/race54-readout-preregistration.md)) has
not been run: no harvest of race 54 is in the workspace. Its D2 says how often v18 still ends early on tasks of
three items and more, which is what decides whether R2's subject comes first.

**The decision** is Kevin's as the fork's author, and the user's. The AGENTS.md row for this build leaves it there.

## 6. Corrections to my own records

- **The bars script** (R1): corrected in [`scripts/run_lines.py`](scripts/run_lines.py) of this folder; the brief's
  section 5.4 carries a dated note.
- **The brief's section 9** said that v19's ending of a starved episode was in no record. It is now in four: the
  loop's exit followed at once by the finish, with no pass by code.

## 7. Limits

- **Four starved episodes, one basket, all at 150 seconds or later.** They show that F's code runs as written on
  the frozen bytes. They show nothing about the time F gives back, and nothing about a race.
- **The spread of a smoke is larger than any effect v19 could have**, so the smoke says "runs whole" and no more.
- **The account's figures are the builder's reading.** I did not read the provider.
- **I reviewed my own design's build.** What an outside reader would question in the design is in the builder's
  assessment and in the cold read of the brief, not here.

## Appendix: scripts and outputs

| Script | Output | What it gives |
|---|---|---|
| `run_lines.py` of the brief | [`out/run_lines.out`](out/run_lines.out) | the eight bars on the builder's six run folders, as the build read them |
| [`scripts/run_lines.py`](scripts/run_lines.py) | [`out/run_lines_corrected.out`](out/run_lines_corrected.out) | the same with bar 8 corrected; `--self-test` prints its six made-up traces |
| [`scripts/smoke_paths.py`](scripts/smoke_paths.py) | [`out/smoke_paths_v18_v19.out`](out/smoke_paths_v18_v19.out) | the two smokes episode by episode: verdicts, where traces first part, the marks of the repairs |
| `starved_test_report.py` of the v18 review | [`out/k6_pairs_capl_v19.out`](out/k6_pairs_capl_v19.out) | v19's six-goal runs paired with the prototype's |
| `selfcheck_v19.py` of the build, and the fork's two new checks | [`out/selfcheck_rerun.out`](out/selfcheck_rerun.out) | the builder's 11 cases on copies of v18 and v19 |
| `static_checks.py`, `team_overlap.py` of the v18 review | [`out/static_checks.out`](out/static_checks.out), [`out/team_overlap_fork3.out`](out/team_overlap_fork3.out) | the frozen file's form; nothing of the team shared with fork_3's files of 02:45 UTC |
| `team_overlap_public.py` of fork_3's build tools | [`out/team_overlap_public_now.out`](out/team_overlap_public_now.out) | binding check 2 on `dist/agent.py` against fork_3's files as they stand now |
