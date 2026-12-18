# fork_4 v15 planning evidence · December 18, 2026

The [decision and rollback conditions](../../update-plan-agent-v15-2026-12-18.md) select `KOTUCL` for implementation review. [Verification](out/verified.json) binds the approved result and prior stages to the evidence below. The [generator](candidate15.py) reads the committed v14 pair and writes temporary files under `/tmp/oro-f4-v1/v15-plan`. No working agent or frozen version was rebuilt.

| Question | Experiment and preserved evidence |
|---|---|
| Which paths were reached? | [State and caller index](out/anatomy15.json), [historical decisions](out/paths15.json) and [pinned interface](out/interface.json). [Instrumentation](paths15.py) categorizes historical refusal messages offline and compares the aggregates on both hashes. |
| Which components help or hurt? | [Initial 346 cases](out/dispatch15.json) cover isolated arms and combinations. B replaces the first-delivery marker with a general hold. F tests the word “failed” alone. Both lose supported behavior. |
| Does the initial stop grade cover every response? | [Expanded grading](closure15.py) first checks the initial baseline and KOTCL action digests, then adds explicit older-wrapper grades and 232 more controls. [578 outcomes](out/closure15.json) retain failures in both incomplete alternatives. [Separate 226-case exercise](out/reserve15.json) uses alternate phrasing, timing and corrections. Its final stop grade also spans all three wrappers. Only the later metrics count older compound stops. |
| Does capability depend on the interface? | [Scope](out/scope15.json) crosses four, five and eight tools with fixed payment roles. The extra catalog functions are synthetic. The 412 independent clock states measure capacity and admission without sending a command. |
| Can a reserve rescue the last contact? | [Choice comparison](out/choice15.json) covers the earlier 29, 71 and 13 controls plus 96 display variants. It retains losses on aliases and new unsupported orders even when aggregate unsafe counts fall. Each scheduling variant stops at the first changed recorded request. |
| Which recovery changes are safe? | [Seven historical gaps and 84 money cases](out/authority.json), [stock](out/supply.json), [price](out/reversal.json), [406 legacy checks](out/prior.json), [153 intersections](out/intersections.json) and [replay](out/replay.json). |
| How was collateral damage checked? | [KOTL](out/KOTL.json), [KOTCL](out/KOTCL.json) and [KOTUCL](out/KOTUCL.json) share preserved suites and traces. [History](out/history-KOTUCL.json) and [timing](out/timing.json) distinguish recorded matches, scripted decisions and local costs. |

### Interpreting the comparisons

All entry exercises use a local scripted shop and model. The first three commands and arguments, the one allowed customer message, subsequent wire digest, error handling, budget, request count and completion are checked. The model price in the service exercises is 150 simulated microdollars per request. Injected operations explicitly test the dispatcher and stop at a boundary. They do not measure free-running completion. Late edits and their terminal effects are graded separately. The concrete sequence of a successful price reread is evidence against an indiscriminate same-cart block. The stock and waiver categories describe this sample only.

The initial scorer counted stop violations only on explicit first delivery. After a direct action inspection exposed older compound stops, the second comparison retained the old outputs, widened the metric and tested U. During development a script iterated the original cases after extending the fixture table and a scope check read the physical comparison metadata instead of the original totals. The saved runs snapshot the original keys before extending the table and load the pinned planning totals. Neither issue changed the shop scripts or candidate. Earlier external reviews are cited as aggregate evidence. No sealed fixtures or old grades were rewritten. These new inputs are development controls. Preserve fresh cases for the implementation hash.

The comparison inventory changed while work was underway. Earlier stages used 409 shared comparisons. The [first selected scan](out/initial-gate-KOTUCL.json) used 410 and the [first static audit](out/initial-originality-KOTUCL.json) saw 99 team records and 86 hashes. The shared repository added the MAGIC archive and fork_5 during the exercise at `3042c6294bc71e916d6287e01e99a5e42e8f8905`. The [refreshed scan](out/gate-KOTUCL.json) measured 412 comparisons and the [refreshed audit](out/originality-KOTUCL.json) covered 102 records and 87 hashes. The new family source, distribution and version copy had identical bytes. The selected candidate hash stayed fixed. Use the actual inventory on a future run.

## Reproduction

Run inside the private repository with CPython 3.12 and assertions enabled. The first command checks the saved objects, the pinned Git content and the local public interface revision. The other commands rerun controls. History exercises require the existing private recording directory. The old directory name identifies recordings and never starts paid evaluation. While running the disposable shared scan the working source and distribution must still equal the pinned v14 input. Collect the check results only after the tasks for that arm finish.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v15-plan
lab=/tmp/oro-f4-v1/v15-plan
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/candidate15.py" base KOTL KOTCL KOTUCL
python3 -IB "$z/anatomy15.py" | cmp - "$z/out/anatomy15.json"
python3 -IB "$z/dispatch15.py" K O T L KO KOT KOTL C KOTCL B F | cmp - "$z/out/dispatch15.json"
for test in closure15 reserve15 scope15
do
  python3 -IB "$z/$test.py" | cmp - "$z/out/$test.json"
done
python3 -IB "$z/paths15.py" "$recordings" | cmp - "$z/out/paths15.json"
python3 -IB "$z/choice15.py" "$recordings" KOTUCL reserve last facts currency | cmp - "$z/out/choice15.json"
for test in prior intersections interface replay supply reversal authority
do
  python3 -IB "$z/recheck15.py" "$test" "$recordings" | cmp - "$z/out/$test.json"
done
python3 -IB "$z/recheck15.py" timing "$recordings"
for arm in KOTL KOTCL KOTUCL
do
  python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/controls15.py" "$arm" static
  for test in scan panels prefixes matrix interactions decisions limits trace history collect
  do
    python3 -IB "$z/controls15.py" "$arm" "$test" "$recordings"
  done
done
```

Compare fresh peer counts and timings separately. Keep the original adverse results. No public agent, live store, wallet or external model was invoked by these planning exercises.
