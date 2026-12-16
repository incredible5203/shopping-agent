# Verify the fork_3 v8 checkout build

The [build log](../../build-log-agent-v8.md) records the implementation, tests, paid
comparison and decision. The [paid record](out/paid/kl.json) is diagnostic only.
The KL threshold failed and the shared KL3 budget refused two attempts. The original
strict checks remain in place. Neither J5 nor CE ran.

## Rebuild and check the candidate offline

Use the repository root at `private/oro` and Python with assertions enabled.
The following commands write the rebuilt source and trial results to a scratch directory.
They use no inference.

```bash
F=forks/fork_3
E=$F/analysis/v8-build
SHA=cc3100c7cd4e4393e7984b54f45c1dce384341bbe2b554586a1c3bc258c05ef8
BUILD=24dbb11bd6dc8a48a3a9aee8c2e3c2d0e3d0e31d
WORK=$(mktemp -d)
python3 -I -B "$E/make_v8.py" "$WORK/rebuilt.py"
cmp "$WORK/rebuilt.py" "$F/agent.py"
cmp "$WORK/rebuilt.py" "$F/dist/agent.py"
python3 -I -B "$E/checkout.py" --candidate "$F/agent.py" --sha256 "$SHA" --json "$WORK/checkout.json"
python3 -I -B "$E/checkout_review.py" --candidate "$F/agent.py" --sha256 "$SHA" --json "$WORK/review.json"
python3 -I -B "$E/cart_evidence.py" "$F/agent.py" "$SHA"
```

The [regression guide](regression/README.md) describes the 634 paired histories,
historical probes and receipt corpus. The neutral source comes from `make_v8.py`
with `--parity`. The [offline manifest](out/final/offline.json) pins the evidence
and commands present at the build commit. The original local run root was
`../../local-runs/anthony-2026-12-16/f3v8`. The collector used the runs
`replay-fy4ilkxu`, `replay-qg6_h4tf` and `suite-29i470pm` in that order.
The full checker `build_checks.sh` regenerates working files and reports. Its team
comparisons depend on the files present at the time, including an untracked fork_2
comparison. The committed reports preserve the measured state.

## Reproduce the KL hold offline

The raw model and store histories remain local. The following commands reuse the
variables above and link the existing run directories into a temporary directory.
They cannot start another paid evaluation. Missing source files or a different
exit status require investigation.

```bash
RUN=$(realpath ../../local-runs/anthony-2026-12-16/f3v8/paid)
R=$WORK/kl
mkdir "$R"
ln -s "$RUN/plan.json" "$RUN/KL2-f3v8-s0" "$RUN/KL3-f3v8-s0" "$R/"
status=0
python3 -I -B "$E/paid_read.py" "$R" kl "$BUILD" "$SHA" || status=$?
test "$status" = 2
python3 -I -B "$E/kl_hold.py" "$R"
status=0
python3 -I -B "$E/paid_trace.py" "$R" kl "$BUILD" "$SHA" --diagnose-capped --json "$R/kl-trace.json" || status=$?
test "$status" = 1
python3 -I -B "$E/paid_decisions.py" "$R" kl
cmp "$R/kl-trace.json" "$RUN/kl-trace.json"
cmp "$R/kl-held.json" "$RUN/kl-held.json"
cmp "$R/kl-decisions.json" "$RUN/kl-decisions.json"
```

The strict reader exits 2 because the KL3 cell reports refused calls. The diagnostic
trace exits 1 because both refusals remain in the comparison. The diagnostics count
provider requests and local refusals separately. The [compact report writer](paid_record.py)
checks the source digests and combines the three reports into `out/paid/kl.json`.
