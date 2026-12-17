# Reproduce the fork 2 v25 planning experiments

December 17, 2026 · [Plan and decisions](../../update-plan-agent-v25-Codex-2026-12-17.md) · [Frozen source](../../agent_v24.py) · [Source recordings and limitations](../v24-paid/basket-and-blocking-Codex-2026-12-17.md)

Run in Bash from `private/oro` with CPython 3.12.15. All commands below are offline. Use a fresh scratch folder. The source remains untouched. The only candidate written by these commands is a disposable copy with the two code cleanups applied.

## Scripted controls and source size

```bash
set -euo pipefail
F=forks/fork_2
P=$F/analysis/v25-plan
K=$F/analysis/v24-freeze
H=$F/analysis/v24-build
T=$(mktemp -d)
pin=21f30e2bfe00ee56b644112d3dd88d03ec3267c2adc7ec1bf97122f6436fcd51
echo "$pin  $F/agent_v24.py" | sha256sum -c -
python3 -IB "$P/choice-Codex.py" "$F/agent_v24.py" > "$T/choice.json"
cmp "$P/choice-Codex.json" "$T/choice.json"
python3 -IB "$P/space-Codex.py" --scratch "$T/space.py" > "$T/space.json"
cmp "$P/space-Codex.json" "$T/space.json"
python3 -IB "$H/verify.py" "$T/space.py" "$T/checks" --workers 4 > "$T/checks.json"
```

[Choice probe](choice-Codex.py) extends [the existing scripted shop](../../checks/v23_choice.py). It supplies the process step directly, exercises the final transaction, and records the messages, initial reserve and resulting order. The [13 rows](choice-Codex.json) contain 11 control cases and two intentionally altered cases labeled `removal`. Only the former measure native behavior. An unchanged report reproduces the four observed gaps. End-to-end language interpretation remains a future test.

[Size probe](space-Codex.py) checks syntax and recursively compares executable code using the existing [size helper](../v23-review/size_trials.py). The [measurement](space-Codex.json) includes a separate signature experiment in memory. It is excluded from the scratch source. The [verification record](space-checks-Codex.json) contains summaries, including the five historical diagnostics. Only normalize the two source-based names and elapsed seconds from one summary. Compare full logs separately before a build.

```bash
python3 -IB - "$T/checks.json" "$P/space-checks-Codex.json" "$K/checks-Codex.json" "$P/space-Codex.json" <<'PY'
import json, re, sys
from pathlib import Path
run, saved, base, size = [json.loads(Path(p).read_bytes()) for p in sys.argv[1:]]
assert run["source"] == saved["source"] == size["combined"]["sha256"]
assert base["source"] == size["frozen"]["sha256"]
def normalized(data):
    for row in data["checks"]:
        row = row.copy()
        row["name"] = row["name"].replace(data["source"][:10], "SOURCE_SEED")
        if row["name"] == "v22_basket":
            row["last_line"] = re.sub(r'"seconds": [0-9.e+-]+', '"seconds": TIME', row["last_line"])
        yield row
assert len(run["checks"]) == 54
assert sum(not r["historical"] and r["exit"] == 0 for r in run["checks"]) == 49
assert list(normalized(run)) == list(normalized(saved)) == list(normalized(base))
print("54 normalized summaries matched")
PY
```

## Replays requiring the local December 17 recordings

Use the same shell and variables. The [loader](../v24-paid/diagnose-Codex.py) checks recording digests from the [paid manifest](../v24-paid/results-Codex.json). The basket probe also uses the [prior diagnosis](../v24-paid/causes-Codex.json). Raw recordings are stored outside the private Git checkout. Without them the saved summaries can be inspected, but the following replays cannot be rerun.

```bash
paid=../../local-runs/fork2-v24-2026-12-17/paid
for name in retries handoff basket
do
    python3 -IB "$P/$name-Codex.py" "$paid" > "$T/$name.json"
    cmp "$P/$name-Codex.json" "$T/$name.json"
done
```

- [Retry probe](retries-Codex.py) records [overlapping pairs](retries-Codex.json) without changing tool behavior. It compares selected state fields, shop dispatch counts, pending work, buffered observations, the observed reason and the model's ordered tool calls. The wrapper infers a local reason from the call site and state. A production change needs direct per-call reasons. State equality in this probe does not establish that every useful recovery has been exhausted. The proportional clock matches 73 runs. A provider-time estimate crosses the half-time warning at the matching request in the remaining four-item run.
- [Handoff probe](handoff-Codex.py) reads the saved retry report, so compare that report first. It exits the model loop after the first strict pair and lets v24 finish. The [five branches](handoff-Codex.json) match the recorded prefix and use no different model reply. The omitted suffix cost is the sum of original call charges beyond the matched prefix. These are hypothetical reductions on the old trajectories.
- [Basket probe](basket-Codex.py) compares the original branch with in-order and uncovered-item detail reads. Each alternative in the [two paired cases](basket-Codex.json) stops before the first changed model request would receive a reply. `attributes_met` refers to the listing's item evidence only. It cannot certify the basket, availability at purchase, payment authorization or final grade.
