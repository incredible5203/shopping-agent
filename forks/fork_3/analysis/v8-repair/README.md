# Reproduce the v8 checkout repair

Use the repository root `private/oro` and the existing Python environment. The two commands
below rebuild the working agent and its distribution copy, run the binding checks, then
replay archived data. They make no provider calls. The build refuses an unexpected working
source or distribution digest. Keep the paid build and its reports in `../v8-build` intact.

```bash
N=forks/fork_3/analysis/v8-repair
H=65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2
W=$(mktemp -d)
bash "$N/build_checks.sh" "$H" && bash "$N/evidence.sh" "$W"
```

The public corpus, the original local fork comparisons (including the fork_2 v19e draft),
the v4 through v7 saved histories, the v8 paid KL ledgers and the historical receipt corpus
must be available for a full repeat. The regression and KL readers use the original local
paths in [regression_inputs.py](../v8-build/regression_inputs.py) and
[replay_kl.py](replay_kl.py). A missing or mismatched input fails the check. The independent
interface operator runs separately. Only aggregate counts may enter this folder.

## What to check

- [build.py](build.py) reads the paid source at its Git commit and verifies its digest.
  Use `--factor-only` for the six shared methods. It compares syntax trees and bindings
  before substitution. Each intermediate source must compile and fit in 899,999 bytes.
- [check.py](check.py) loads the archived review harness by digest. It tries both input
  orders with diagnostics on and off. The first ordinary trial records calls to selected
  functions. The other three run without tracing. Approval and price tests use the store's
  ledger. The original paid build is expected to exit 1 with 8/30 and 12/26. A missing
  report, setup failure or changed baseline fails collection. The repair must exit 0.
- [evidence.sh](evidence.sh) prints a new work directory. Its regression logs identify
  the raw run directories. The two archived checkout programs cover 133 controls. The 36
  refusal comparisons check for changes to inherited behavior. They include failures.
- [replay_kl.py](replay_kl.py) verifies the archived build first, then the candidate. It
  reproduces both locally refused attempts and compares recorded requests, store actions,
  observations, accepted orders, declines and verdicts. The report is diagnostic only.
- [collect.py](collect.py) binds the evidence to exact source bytes. It compares the
  factored and repaired playback reports with the original v8 report, checks the old
  sweater and TV endings, tallies uncertain receipts and checks the binding comparisons.
  Recollect from an existing work directory with
  `python3 -I -B "$N/collect.py" "$RUN" "$RUN/neutral.log"`, where `RUN` is the printed path.
  Keep any independently supplied aggregate report in `out/` when collecting.

See the [build record](../../build-log-agent-v8-repair.md) for results, limits and disposition.
