# fork_4 v16 physical build · December 18, 2026

The [approved PAVE plan](../../update-plan-agent-v16-2026-12-18.md) at `dafcc040be21eb0e569c89a393ac06aaca697bab` produced [source](../../agent.py) at `0b7be3a4db98bf8609da0135815064081fa13d5e`. The [distribution](../../dist/agent.py) has the same 863,741 bytes and SHA-256 `e5b6af880504eab1e17ec9c720c599212505a4e26533e50516ba18d87414038e`. This leaves 36,258 usable bytes. The fallback is v15 at `82ca497d24f924d12b184bc0794de9917a345540`, 857,674 bytes, `d03ee01162d5cf1e9d3868d9826006ed37b960d2b222c3a022460a44b9ab7fa6`.

## What runs

- [Product display](../../agent.py#L17274) checks a shaped proposal before a required selection send. P checks integer prices and currency. A checks explicit claims of absence. V confines both checks to an unambiguous single item and simple contract. The previous reservation, reply and approval logic stays in place. Roll back P or A independently for a valid display loss. Remove both if the common evidence test fails.
- [Checkout dispatch](../../agent.py#L2364) records explicit replacement terms and the affected basket. The extra stock veto E can survive identical detail calls. An edit, exception or changed record breaks continuity. E neither selects a missing line nor authorizes a decline. Remove E for any lost restoration, poll or corrective edit. Keep the shared tool check for V.
- The [dependency record](../v16-plan/out/anatomy16.json) identifies the two changed methods and five additions. The [new shop](out/fresh.json) and [transport comparison](out/transport.json) record runtime calls to all seven on each physical file. Trace counts include calls made through inherited implementations.

## Verification

The [common gate](out/build.json) passed 415 comparisons. [Source](out/originality-source.json) and [distribution](out/originality-distribution.json) agree on 105 peer records, 89 distinct hashes, zero unexplained matches and 1,370 of 1,370 reachable definitions. Since the plan, the other lines added version files for fork_2 v37 and fork_5 v1. The peer inventory and table digest changed. The candidate facts and all static changes agree with the approved report.

[Verification](out/verified.json) binds each result to the file tested. The [source](out/source.json) and [distribution](out/distribution.json) retain 523 observations, 504 of 511 graded correct, 211 supported purchases, zero prohibited orders on those nine suites and 2,367 scripted requests. Both match the 37 variants, four interactions, 27 executions and 16 post-attempt traces. All 74 historical boundaries are unchanged, with 65 exact results and 44 credits. There is no measured live purchase gain.

The [first source interaction run](out/first-interactions.json) kept the four pass counts but failed an exact comparison. The retained harness provided no differing row. The [controlled order experiment](out/ordering.json) forced opposite arrival orders for the brief and forbidden-action requests. Across 29 original cases and 71 supplemental cases the two orderings changed the phase digest, with identical transmitted arguments, shopper text, costs and outcomes on all four versions or files. That is a reproducible explanation for this class of mismatch. It cannot identify the original differing row. The unmodified source suite passed its rerun under the original assertion. The distribution passed on the first run.

The [physical harness](physical.py) rechecks the [approved controls](../v16-plan/README.md) with the actual files. It compares records to their original grading, including the 578, 226 and 153 payment panels, 432 tool cases, 412 capacity cases, 84 approval cases, 406 prior paths, 153 intersections, 96 schedules, 48 late cases and 90 later-call tests. The 162 display cases retained 48 permitted orders and reduced unsupported orders from 54 to 24. The 105 stock continuations retained 39 supported retries and blocked eight prohibited ones. Those eight continuations stayed open. Three of the 46 original entry cases took two more model requests each after the new veto. The separate display cases saved four calls in that same panel.

## New open controls

- The [52 lamp displays](fresh.py) used a new product, currency, fees, alternative listings and replies. The nine scoped contradictions that had led to orders were all stopped, with 12 supported orders retained and three fewer requests. The other cases include unverified accessory claims, incorrect colors, counterproposals and an unspecified currency. These are deliberately outside the scoped success count. All 52 finished.
- In the same [30 stock episodes](out/fresh.json), five supported orders stayed intact. Three prohibited orders remained on both files. The [ten paired paths](transport.py) varied only whether the environment could group product reads. With individual reads, the three repeats became declines at two extra model calls each. Seven other paths retained their exact actions. With grouping, all ten repeated on both versions.
- The [step trace](out/transport.json) shows that the first grouped pair consumes steps four and five in a single request. The checkout at step six is request five. The strict chronology test does not set `supply_hold`, even though the old one-action veto fires. Two more reads clear the old veto and checkout follows at step nine. This pre-existing gap is kept as adverse evidence for a separate change. The direct-read protection cannot establish correctness for all transports.

All new fixtures are open development tests. Scripted model costs are measured separately from real spending. Reaching an ending does not establish that it was justified. The release hold remains in force.

## Reproduction

Run from the private repository at the build revision with CPython 3.12. The first command checks the stored artifacts. The physical checks use only local inputs and the existing private recordings. [builder.py](builder.py) regenerates the distribution and report when explicitly invoked. [freeze.py](freeze.py) is a one-time writer that refuses an existing version. Recheck the live peer inventory separately from pinned reports.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v16-build
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
for test in fresh transport ordering
do
  python3 -IB "$z/$test.py" | cmp - "$z/out/$test.json"
done
for label in source distribution
do
  path=$f/agent.py
  if [ "$label" = distribution ]; then path=$f/dist/agent.py; fi
  python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/retained.py" "$label" static
  for test in panels prefixes matrix interactions decisions limits trace history collect
  do
    python3 -IB "$z/retained.py" "$label" "$test" "$recordings"
  done
  for test in prior intersections interface replay reversal authority paths16 scope16 choice16 stock16 answers16 entry16 displays16 payment challenge choices shortages
  do
    python3 -IB "$z/physical.py" "$label" "$test" "$recordings" | cmp - "$z/out/$test-$label.json"
  done
  python3 -IB "$z/physical.py" "$label" timing "$recordings"
done
```

No paid inference, submission or wallet operation was performed.
