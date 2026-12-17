# Reproduce the fork 2 v28 development checks

December 17, 2026 · [Build findings](../../build-log-agent-v28-Codex.md) · [Protocol](protocol-Codex.md) · [Plan](../../update-plan-agent-v28-Codex-2026-12-17.md) · [Audit](audit-Codex.json)

Use CPython 3.12 from `private/oro`. Assertions must be enabled. All checkout actions are simulated locally. Private records are read only by the archive-dependent tests. No credentials, remote requests or paid inference are needed. Start from the v27 file in `f2efc774fc5447f3d4452e93006a5c610020feee`. The audit checks both current files unless given a reconstructed candidate path.

## Reconstruct and exercise the changes

```bash
set -eu
F=forks/fork_2
B=$F/analysis/v28-build
P=$F/analysis/v28-plan
T=$(mktemp -d)
A=$T/arms
git show f2efc774f:forks/fork_2/agent_v27.py | cmp - "$F/agent_v27.py"
python3 -IB "$B/source-Codex.py" "$A" > "$T/source.json"
cmp "$T/source.json" "$B/source-Codex.json"
cmp "$A/proposed.py" "$F/agent.py"
cmp "$A/proposed.py" "$F/dist/agent.py"
python3 -IB "$B/independent-Codex.py" --trials > "$T/independent.json"
cmp "$T/independent.json" "$B/independent-Codex.json"
set -- "$A/short.py" "$A/raw.py" "$A/forced.py" "$A/plain.py" "$A/early.py" "$A/proposed.py"
for suite in independent revision; do
  python3 -IB "$B/$suite-Codex.py" "$@" > "$T/$suite-build.json"
  cmp "$T/$suite-build.json" "$B/$suite-build-Codex.json"
done
for suite in conversation dispatch; do
  python3 -IB "$B/$suite-Codex.py" "$A" > "$T/$suite.json"
  cmp "$T/$suite.json" "$B/$suite-Codex.json"
done
python3 -IB "$B/timing-Codex.py" "$A" > "$T/timing.json"
python3 -IB "$B/audit-Codex.py" > "$T/audit.json"
cmp "$T/audit.json" "$B/audit-Codex.json"
```

The [source generator](source-Codex.py) applies conditional return simplifications, guard merging, empty returns, immutable assignments and fixed prompt assembly to a verified v27. [Graph comparison](graph-Codex.py) checks the conditional paths before the separate assignment and prompt checks. [Candidate logic](candidate-Codex.py) supplies the four new decision boundaries. The diagnostic versions have distinct purposes.

| Name | Interpretation |
|---|---|
| `short` | Space changes alone, without the new decisions |
| `raw` | All new decisions on v27 alone. Over the size limit and for offline isolation only. |
| `forced` | Rejected conversion of a missing approval into a structured duty |
| `plain` | Earlier experiment releasing a restriction on any nonempty delivered answer |
| `early` | Earlier restriction with chronology, role and literal-question regressions |
| `slow` | Final request and reply checks without the narrowly scoped loop change |
| `proposed` | Working v28 development bytes |

[Independent controls](independent-Codex.md) document earlier experiments. The build comparison adds [revised baskets](revision-build-Codex.json), [literal questions](conversation-Codex.json), [the complete loop and role checks](dispatch-Codex.json) and [time per batch](timing-Codex.json). Compare the recorded actions across runs. Timing samples vary with host load. The stored agent and validator charges in the grouped audit are zero. The full loop fixture uses a synthetic price of USD 0.0004 per simulated request to exercise the internal budget.

## Replay with the existing private archives

```bash
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
D27=../../local-runs/fork2-v27-2026-12-17/paid
python3 -IB "$B/exposure-Codex.py" "$D24" "$D25" "$D26" "$D27" > "$T/exposure.json"
cmp "$T/exposure.json" "$B/exposure-Codex.json"
python3 -IB "$B/preservation-Codex.py" "$A/proposed.py" "$T/variants" "$D25" > "$T/preservation.json"
cmp "$T/preservation.json" "$B/preservation-Codex.json"
python3 -IB "$B/safety-Codex.py" "$A" "$D26" > "$T/safety.json"
cmp "$T/safety.json" "$B/safety-Codex.json"
python3 -IB "$P/replay-Codex.py" "$A" short,raw,proposed 7 "$D27" "$D26" "$D25" "$D24" > "$T/replay.json"
cmp "$T/replay.json" "$B/replay-Codex.json"
python3 -IB "$P/gates-Codex.py" "$A/proposed.py" "$T/check" "$D24" > "$T/verification.json"
cmp "$T/verification.json" "$B/verification-Codex.json"
cmp "$T/check/team.txt" "$B/team-Codex.txt"
```

The [preservation runner](preservation-Codex.py) runs the old equality assertion unchanged, requires its known failure on the five corrected purchases and independently accounts for the exact differences. A changed historical continuation is never guessed. The eight unmatched continuations are recorded by version and first differing event. Local team and public comparisons depend on the comparison set present during the run.

## Rebuild the current distribution

Only run this section against the matching working source. The standard command rewrites `dist/agent.py`. It leaves frozen files untouched. The comparison set can evolve as other forks change.

```bash
cmp "$F/agent.py" "$A/proposed.py"
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$T/build.json"
cmp "$F/agent.py" "$F/dist/agent.py"
python3 -IB - "$T/build.json" "$F/agent.py" <<'PY'
from hashlib import sha256
import json,sys
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_bytes())
assert r["ok"] and r["artifact_sha256"]==sha256(Path(sys.argv[2]).read_bytes()).hexdigest()
PY
```

A passing local build does not qualify the candidate for release. See [the remaining authority failures](audit-Codex.json) and the [decision record](../../build-log-agent-v28-Codex.md).
