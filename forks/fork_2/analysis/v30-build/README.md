# Reproducing the fork_2 v30 development build

December 17, 2026 · [Development record](../../build-log-agent-v30-Codex.md) · [Approved scope](../../update-plan-agent-v30-Codex-2026-12-17.md) · [Plan inputs and evidence](../v30-plan/README.md)

The [builder result](build-Codex.json) and [audit](audit-Codex.json) refer to the installed development pair. The last frozen version remains [v29](../../agent_v29.py). All checks here use local fixtures or historical records. No paid inference, submission or freeze is executed.

- [Independent receipt tests](payment-results-Codex.md) examine the active operation limit when the cart is prefilled or a replacement is proposed. They cover a valid grant, denied payment and known failures.
- [Independent offer tests](offer-results-Codex.md) exercise a second duty, stale group choices, mismatched owners, late evidence and both endings. Compare external actions as well as local work. Two deliberately faulty implementations are included.
- [Structural review](structure-Codex.md) verifies executable scope, caller paths and unchanged code. [Installed replay](installed-Codex.json) repeats the 74 histories directly against the distributed file, measures choice preparation and runs the separate authority and monetary panels on those bytes.
- [Audit program](audit-Codex.py) regenerates the source combinations, checks the installed pair, verifies the independent evidence and checks prior per-case reports against their committed digests. With a scratch directory it also requires fresh output from all 16 repeated suites. Identical results are referenced by content hash to avoid committing duplicate reports. The quick audit alone does not run the full suites.

## Quick audit and packaging

Use CPython 3.12 with assertions enabled in `private/oro`. Retain the original Git commits. The quick audit makes no change to the working files.

```bash
set -euo pipefail
F=forks/fork_2
A=$F/analysis
E=$A/v30-build
Y=$A/v30-plan
T=$(mktemp -d)
Z=$T/arms
M=$T/pins.json
python3 -IB "$E/audit-Codex.py" | cmp - "$E/audit-Codex.json"
python3 -IB "$Y/sources-Codex.py" "$Z" > "$M"
cmp "$M" "$Y/sources-Codex.json"
cmp "$F/agent_v29.py" "$Z/base.py"
cmp "$F/agent.py" "$Z/ac.py"
cmp "$F/dist/agent.py" "$Z/ac.py"
```

The following packaging command rewrites the distribution from the working source. Run only on the matching v30 checkout. Verify `ok`, the artifact pin, size, identity and similarity. The comparison corpus can change over time.

```bash
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$T/build.json"
cmp "$F/dist/agent.py" "$Z/ac.py"
```

## Re-run the tests

Continue in the same shell. The commands below need the existing private paid archives for v24–v27 and v29. The archive replay authenticates each original trajectory first and withholds all replies after the first differing request or operation. The eight unmatched older prefixes contribute no inferred outcome.

During installation the choice-only check ran with both original working files still pinned to v29. The [baseline wrapper](choice-baseline-Codex.py) reconstructs those three input files from the plan commit for later reruns. The installed pair is checked independently. The precommitted plan uses `base` for v29, `a` for the permission branch, `c` for offer preparation, `b` for the rejected comparison display and `ac` for the selected combination. All inputs are isolated under the scratch directory.

```bash
paid() { printf '%s' "../../local-runs/fork2-v$1-2026-12-17/paid"; }
N=$(paid 29)
all=base,a,c,b,ac,ab,cb,acb
python3 -IB "$E/choice-baseline-Codex.py" > "$T/choice-check.json"
python3 -IB "$Y/authority-check-Codex.py" "$Z"/{c,b,ac,ab,cb,acb}.py > "$T/authority-check.json"
python3 -IB "$Y/authority-boundary-Codex.py" "$Z"/{ac,acb}.py > "$T/authority-boundary.json"
python3 -IB "$Y/authority-amount-Codex.py" > "$T/authority-amount.json"
for n in joint property retention
do
    python3 -IB "$Y/$n-Codex.py" "$Z" "$M" > "$T/$n.json"
done
python3 -IB "$Y/recovery-Codex.py" "$Z" "$M" base,ac > "$T/recovery.json"
python3 -IB "$Y/matrix-Codex.py" "$Z" "$(paid 26)" "$M" > "$T/matrix.json"
python3 -IB "$A/v29-review/compare-Codex.py" "$Z" "$M" > "$T/compare.json"
python3 -IB "$A/v29-plan/endpoints-Codex.py" "$Z" "$M" "$all" > "$T/endpoints.json"
python3 -IB "$A/v29-plan/reserve-check-Codex.py" "$Z" "$M" "$all" > "$T/reserve.json"
python3 -IB "$Y/replay-Codex.py" "$Z" "$M" a,c,b,ac,ab,cb,acb 4 "$N" > "$T/grid.json"
python3 -IB "$Y/replay-Codex.py" "$Z" "$M" ac 4 "$(paid 27)" "$(paid 26)" "$(paid 25)" "$(paid 24)" > "$T/past.json"
python3 -IB "$Y/paired-Codex.py" "$Z/ac.py" "$T/paired-ac" "$(paid 25)" "$M" > "$T/paired.json"
python3 -IB "$A/v28-plan/gates-Codex.py" "$F/dist/agent.py" "$T/gates-ac" "$(paid 24)" > "$T/gates.json"
python3 -IB "$E/installed-Codex.py" "$N" | cmp - "$E/installed-Codex.json"
for n in payment offer
do
    python3 -IB "$E/$n-Codex.py" "$Z" "$F/dist/agent.py" | cmp - "$E/$n-Codex.json"
done
python3 -IB "$E/audit-Codex.py" "$T" | cmp - "$E/audit-Codex.json"
```

Use the [structural review](structure-Codex.md) for the additional execution traces. The [gate summary](../v30-plan/gates-Codex.json) records the historical suite baselines and the public corpus at build time. Investigate any change to the corpus before comparing a later run. A different result must be reviewed before it can serve as new evidence.
