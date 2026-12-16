# Offline checkout recovery candidate

[Build decision and results](../../build-log-agent-v8-recovery.md) · [Registered expectations](../v8-recovery-plan/README.md) · [Stage ledger](out/summary.json)

This directory contains a deterministic source builder, independent scripted
stores and recorded-output comparisons. The build remains on hold. The source
and distribution in the fork still contain the previous repair.

## Rebuild and verify

Run from the root of `private/oro` with the original Git history and local
recording directories available. These commands do not call a live model.
Use a fresh output directory for each comparison. The source file produced by
the first command block is the complete candidate.

```bash
set -eu
M=forks/fork_3/analysis/v8-recovery
E=forks/fork_3/analysis/v8-build
N=forks/fork_3/analysis/v8-repair
X=$(mktemp -d)
H=edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938
python3 -I -B "$M/build.py" "$X/agent.py" > "$X/build.txt"
cmp "$X/build.txt" "$M/out/build.txt"
printf '%s  %s\n' "$H" "$X/agent.py" | sha256sum --check
python3 -I -B "$M/compare.py" "$X/agent.py" "$H" "$X/gate" --jobs 11
```

[build.py](build.py) checks the source digest, compares helper definitions
and bindings against the reviewed plan, then compiles and measures every
stage. Use `--stage neutral`, `dispatch`, `stock`, `price`, `schedule` or
`refine` to stop earlier or produce the final source. Historical helper
transformations use exact occurrence checks. [compare.py](compare.py) redirects
the standard fork build into temporary storage, verifies byte equality of
the source and distribution, and deletes the temporary copy. Its reports
retain the original temporary path. Compare digests when rerunning.

The [build check](out/gate.json) passed against 390 public submissions.
The [raw team comparison](out/team.json) reports overlap. The
[public inheritance check](out/inheritance.txt) and [additional Git and local
comparisons](out/extras.txt) leave zero unexplained exact function or prompt
matches. The [source comparison](out/source.txt) found no unreachable new
or modified functions. These checks cover code similarity and reachability.
They cannot establish checkout quality.

```bash
for test in refusals transport_check evidence_check modes_check
do
  python3 -I -B "$M/$test.py" "$X/agent.py" "$H" "$X/$test.json"
done
python3 -I -B "$N/check.py" "$X/agent.py" "$H" "$X/check.json"
python3 -I -B "$E/cart_evidence.py" "$X/agent.py" "$H"
python3 -I -B "$E/checkout_review.py" --candidate "$X/agent.py" --sha256 "$H" --json "$X/supplement.json"
python3 -I -B "$E/checkout.py" --candidate "$X/agent.py" --sha256 "$H" --json "$X/original.json" || test "$?" -eq 1
python3 -I -B "$E/regression.py" "$X/agent.py" "$H" --only suite --jobs 6
python3 -I -B "$E/regression.py" "$X/agent.py" "$H" --only replay --jobs 8 || test "$?" -eq 1
python3 -I -B "$M/trace.py" "$X/agent.py" "$H"
python3 -I -B "$M/archived.py" "$X/agent.py" "$H" "$X/archived.json"
python3 -I -B "$M/veto.py" "$X/agent.py" "$H" "$X/veto.json" --compare
```

Two historical tools return a review status. Inspect the JSON even on an
expected exit code. The original checkout reader flags two real lost purchases.
The replay reader flags four changed action traces. [collect.py](collect.py)
requires the exact IDs and action changes and verifies that the accepted
orders differ only in step number. It also checks the historical sweater
and TV outcomes against the pinned repair. [trace.py](trace.py) supplies
empty recovery state on disconnected snapshots from B, where those fields
did not exist. The live replay path receives no injected fields.

## Stage comparison

These counts rerun each stage with the final transport code and readers.
The first row is the pinned repair. Every row uses the same scripts. The
[manifest](out/summary.json) retains exact source and reader digests,
counts, pairwise outcome transitions and previous-build comparisons.

| Stage | Bytes | Finish / 202 | Model / 202 | Evidence / 42 | Transport / 54 | Shared modes / 80 |
|---|---:|---:|---:|---:|---:|---:|
| Repair | 898,028 | 60 | 75 | 23 | 5 | 40 |
| Neutral | 890,447 | 60 | 75 | 23 | 5 | 40 |
| Dispatch | 892,944 | 152 | 152 | 32 | 54 | 80 |
| Stock | 896,017 | 172 | 172 | 34 | 54 | 80 |
| Price | 898,619 | 196 | 196 | 41 | 54 | 80 |
| Scheduling | 899,508 | 202 | 202 | 42 | 54 | 80 |
| Final | 899,686 | 202 | 202 | 42 | 54 | 80 |

Baseline transport counts require the new delivery contract, including the
single inner attempt and deliberate calls after a terminal result. A failed
test does not necessarily mean a duplicate purchase. [Physical requests and
charged steps](out/transport_check.json) are separate from logical actions.
[Independent evidence checks](out/evidence_check.json) exercise the final
dispatch path. [Shared-mode tests](out/modes_check.json) include nested
fields, reversed fixed arguments and mandatory sibling flags. The historical
checkout suite retained all 133 cases with four trials each, [30 review and
26 supplemental cases](out/check.json), [24 cart row checks](out/cart.txt),
and the [v3, v4, v6 and B checks](out/historical.json) with the documented v4
A2 exception. On 18,720 receipt histories the reader accepted 40,805 positive
additions. It classified 33 of 40 uncertain additions as unknown and refused seven.

The initial integrated build treated the first observation of an unavailable
listing as an availability transition. This changed 16 ordinary histories
before checkout. Requiring an observed transition restored those cases.
A separate replay exposed an explicit empty-selection rejection. Recognizing
this pre-execution result restored a legal decline. Public probes then
showed that shared ending tools needed their required sibling fields and
semantic yes/no modes. An independent operator still observed 15 fewer
declines in each [protected script](out/interfaces.json). Only aggregates
were returned to the builder.

## Limits

The 202-case result includes expected exhaustion, safe declines and foregone
orders. The [event histories](out/archived.json) stop at an unmatched request.
Do not score the remaining suffix. The [veto audit](out/veto.json) measures
proposed blocks on the repair's realized orders. It cannot measure a purchase
that a new schedule never reached. Neither the recorded calls nor the
scripted stores establish live performance.

The read budget is conservative. Short paths defer optional preflight reads,
and verification remembers inspected IDs across the episode. It can miss
a subsequent legitimate update. Stock notices in unfamiliar language,
unrecognized price fields, line totals without unit quotes, opaque shared
operations and multiple simultaneous changes can remain unresolved.
The agent does not infer a new payable amount from an unchanged catalog
quote or from the size of the old budget margin. Timeouts bound individual
waits. They do not prove an absolute wall-clock bound or exactly-once delivery.

For the December run, the local directory is
`/work/_tensor/oro/local-runs/anthony-2026-12-16/f3v8-recovery`. Its
`candidate/agent.py` and `candidate/dist/agent.py` match the final digest.
The full synthetic traces live under `try4/`. The collector reads those
traces, the separate `stage-*` directories, the isolated neutral and final
build reports and the independent interface counts. To validate that
retained run without changing this record, run the following command.

```bash
RUN=/work/_tensor/oro/local-runs/anthony-2026-12-16/f3v8-recovery
python3 -I -B "$M/collect.py" "$RUN" "$M/out/interfaces.json" "$X/collected"
diff -qr "$M/out" "$X/collected"
```
