# Reproducing the v24 follow-up experiments

December 17, 2026 · [Decisions and integration criteria](../../update-plan-agent-v24-followup-Codex-2026-12-17.md) · [Control build](../v24-build/README.md)

Run in Bash from `private/oro` with CPython 3.12.15. Use the working source at commit `2c76c52818e160c0598fcd3d023a6b9f127d6d50`. Several scripts intentionally verify its digest. For a later source, preserve these experiments and run a separately parameterized candidate comparison. All interventions below operate in memory or on scratch copies. Never add a fixture, its labels or its interventions to the agent.

## Behavioral comparisons

```bash
set -euo pipefail
F=forks/fork_2
J=$F/analysis/v24-plan
H=$F/analysis/v24-build
P=$F/analysis/v23-build
V=$F/agent.py
T=$(mktemp -d)
PIN=cb4b60fca53bc26ae2543d6bebd5edfa5d51a2fe82db4fe567af2eddc094b926
echo "$PIN  $V" | sha256sum -c -
cmp "$V" "$F/dist/agent.py"

python3 -IB "$J/scope.py" "$V" > "$T/scope.json"
python3 -IB "$J/recovery_frontier.py" > "$T/recovery-frontier.json"
for name in scope recovery-frontier; do
    cmp "$T/$name.json" "$J/$name-Codex.json"
done
for name in notice alias_probe discovery questions synthetic secondary; do
    key=$name
    if [ "$name" = alias_probe ]; then key=alias; fi
    python3 -IB "$J/$name.py" > "$T/$key.jsonl"
    cmp "$T/$key.jsonl" "$J/$key-Codex.jsonl"
done
```

- [Scope](scope-Codex.json) compares four representations over identical baskets. The test sets the parsed items, loads the cart, and records the actual checkout or block. Its oracle checks quantity and listing identity independently. A direct block may leave the episode open. Forced finish must decline. The last two arms are supplied the correct relationship. The fourth also wraps the existing allocator for disjoint groups. The 192 veto checks span all four arms.
- [Recovery](recovery-frontier-Codex.json) varies the refusal, replacement, permission and remaining actions over 672 states per arm. The broad and guarded alternatives replace the refresh method only in the loaded test module. The two spending experiments compare a general check with a check limited to the single explicit permission fixture. [Notice](notice-Codex.jsonl) exercises the same checks on a newly read payable total. It measures the order gate only. A stub attempt is a local failure response.
- [Field binding](alias-Codex.jsonl) reads the recorded briefs in `eval/run*-replica` and the local replica catalogue used by `checks/vocab_binding.py`. Its transfer labels are explicit test hypotheses. [Discovery](discovery-Codex.jsonl) tests one optional detail read with scripted results. Both use a scripted finish and no remote inference.
- [Questions](questions-Codex.jsonl) needs the practice pack at `../../harvest/practice-world-2026-12-11/extracted` and the four local `eval/probe0[34]-planner-*-13/results.jsonl` records. The choice task is a subset of qualifying. The two-message trial suppresses later optional questions. Mandatory steps remain active. [Ranking](synthetic-Codex.jsonl) first holds answers fixed, then lets the reply depend on the prompt. [Later preferences](secondary-Codex.jsonl) runs interview and finish with scripted planning and reply interpretation. Arm 3 is v24, arm 2 caps optional contacts after a choice and arm 1 stops them immediately after that choice.

## Space and regression checks

```bash
python3 -IB "$J/space_trial.py" "$V" "$T/space" > "$T/space.json"
cmp "$T/space.json" "$J/space-Codex.json"
for arm in base prune share locals combined; do
    key=$arm
    if [ "$arm" = base ]; then key=baseline; fi
    python3 -IB "$H/verify.py" "$T/space/$arm.py" "$T/$key" --workers 4 > "$T/$key.json"
done
python3 -IB "$J/space_compare.py" "$T" > "$T/comparison.json"
cmp "$T/comparison.json" "$J/space-comparison-Codex.json"
python3 -IB "$J/scope.py" "$T/space/combined.py" > "$T/scope-combined.json"
python3 - "$T" <<'PY'
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
arms = json.loads((root / "space.json").read_text())["arms"]
a, b = [json.loads((root / name).read_text()) for name in ("scope.json", "scope-combined.json")]
assert a.pop("source") == arms["base"]["sha256"]
assert b.pop("source") == arms["combined"]["sha256"]
assert a == b
PY
```

The [size report](space-Codex.json) records every scratch digest. The [comparison](space-comparison-Codex.json) checks full logs and exit codes after normalizing source digests and elapsed times. The two source-seeded suites also run with the common control seed. Each arm's own seeded counts remain in the report. Agreement on 54 invocations includes historical results of 38/42 for v21, 1/4 for interview, 3/4 for approval, 15/25 for review and 5/7 for validation. No expectation was changed.

## Optional local archive replay

Use the same local `P2` and `CHECKOUT` directories as the [v24 replay](../v24-build/README.md#archived-states-and-strict-replay). No wallet, service or model access is required. This comparison covers only the combined size edits.

```bash
git show 5d2577ce5:forks/fork_2/agent.py > "$T/failed.py"
git show dd58245f9:forks/fork_2/agent.py > "$T/corrected.py"
TRIAL=$T/space/combined.py
SHA=$(sha256sum "$TRIAL" | cut -d' ' -f1)
python3 -IB "$P/replay.py" "$P2" "$CHECKOUT" "$T/failed.py" "$T/corrected.py" "$TRIAL" "$SHA" --workers 6 > "$T/replay.jsonl"
tail -n +2 "$T/replay.jsonl" > "$T/rows.jsonl"
tail -n +2 "$H/replay-Codex.jsonl" | cmp - "$T/rows.jsonl"
echo "a721597d3ce885df15c87bf79d1ce4d078dc36cf250b5dcc42929986a53ea89f  $T/rows.jsonl" | sha256sum -c -
```

The first line identifies each source. The remaining 176 episode summaries and four aggregates matched the [v24 records](../v24-build/replay-Codex.jsonl). Equal summaries include the same early stops and native mismatches. No changed model request received an old answer.
