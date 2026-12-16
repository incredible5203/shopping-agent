# Reproduce the isolated v9 checkout build

[Decision and measurements](../../build-log-agent-v9.md) · [Plan](../../update-plan-agent-v9-2026-12-16.md) · [Output manifest](out/summary.json)

Run from the root of `private/oro` with assertions enabled and the original
Git history. The builder reads the [retained v8 recovery source](../../candidates/v8-recovery/agent.py).
It refuses an existing output or any destination inside the fork. The
experiments run offline. Historical playback needs the archived local recordings.

## Build and public checks

```bash
set -eu
F=forks/fork_3
P=$F/analysis/v9-build
M=$F/analysis/v8-recovery
E=$F/analysis/v8-build
T=$(mktemp -d)
A=$T/agent.py
H=163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10
python3 -I -B "$P/build.py" "$A" > "$T/build.txt"
cmp "$T/build.txt" "$P/out/build.txt"
printf '%s  %s\n' "$H" "$A" | sha256sum --check
python3 -I -B "$M/compare.py" "$A" "$H" "$T/gate" --jobs 8
python3 -I -B "$P/controls.py" "$A" "$H" "$T/controls"
python3 -I -B "$P/operation_tests.py" "$A" > "$T/operation.json"
cmp "$T/operation.json" "$P/out/operation.json"
for check in choice_tests sibling_tests
do
  python3 -I -B "$P/$check.py" "$A" "$H" "$T/$check.json"
done
```

[The build check](../v8-recovery/compare.py) verifies the isolated source
against its generated distribution in a temporary directory. The working
distribution is unchanged. Check the raw overlap, public inheritance and
additional comparisons together. A similarity check cannot establish safe
checkout behavior.

The [control runner](controls.py) verifies the specific two historical
price-warning losses before accepting the original reader's review status.
The old 34/36 comparison, the 36/36 expected policy decisions and the raw
24/36 store grade answer different questions. [The independent terminal
probe](operation_tests.py) reports individual results on stdout. Compare
the report with the checked-in reference even after a successful exit.

## Replay, audit and review

```bash
python3 -I -B "$E/regression.py" "$A" "$H" --only replay --jobs 8
python3 -I -B "$E/regression.py" "$A" "$H" --only suite --jobs 8
python3 -I -B "$M/trace.py" "$A" "$H"
python3 -I -B "$M/archived.py" "$A" "$H" "$T/archived.json"
python3 -I -B "$P/shadow.py" "$A" "$H" "$T/shadow.json"
```

[The KL study](kl/README.md) has its own instructions. The trace reader
adds missing initial state only to detached historical snapshots. The
[shadow reader](shadow.py) compares independent runs with and without
observation. It applies the new checks to the repair's realized orders
using visible evidence at the actual read boundary. The separate comparison
uses identical store histories and recorded model consumption up to each
preflight. A missing match leaves the decision open.

D43 requires an independent operator. Only [aggregate counts](out/interfaces.json)
are available to the builder. Do not copy the protected inputs into this
directory. The historical sealed practice run is excluded under D44.

## Experiments and records

Use `build.py --stage NAME NEW_FILE` for one arm. The [stage list](build.py)
records the order of transformations. Each stage compiles under the size
limit. All experiments draw from the same retained input. The stage called
`full` predates the independent safety correction. Only `final` generates
the hash at the top of this file.

- `neutral` shares equivalent helpers and keeps the separate spelling histories.
- `price` and `endings` test the primary changes independently. The validation-only
  function in [payable.py](payable.py) is excluded from all generated agents.
- `combined`, `evidence`, `schedule` and `both` separate the two preflight changes.
- `expanded` tests the additional descriptions independently. `full`,
  `operation`, `choice`, `binding` and `final` trace the integrated terminal changes.
  The rejected `binding` experiment remains reproducible for diagnosis.

[collect.py](collect.py) audits the original experiment directory. It takes
the directory, the independent aggregate file and a fresh export path.
The first argument for this run was
`../../local-runs/anthony-2026-12-16/f3v9`. Its subdirectory mapping is
`RUNS`. Each has a separate source, stage log, control outputs and, where
applicable, a gate directory and replay, suite or trace logs that reference
the historical readers' output directories. The two comparison inputs are
the archived [v8 operation report](out/copied-operations.json) under
`copied/v8_operations.json` and the [earlier integration report](out/full-operations.json)
under `full/operation.json`. All ordinary, checkout and KL results are
playback evidence. There is no new inference score.
