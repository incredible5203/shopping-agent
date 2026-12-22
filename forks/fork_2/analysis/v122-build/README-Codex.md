# Reproduce the train v122 build and evaluation freeze

Use Python 3.12 from the private repository with assertions enabled. [Build review](../../build-log-agent-v122-Codex.md) · [Decision](../../update-plan-agent-v122-Codex-2026-12-22.md) · [Validation](validation-Codex.json) · [Independent results](history-Codex.json).

```bash
f=forks/fork_2
a=$f/analysis
p=$a/v122-plan
j=$a/v122-build
python3 -IB "$p/evidence-Codex.py" --source
python3 -IB "$j/verify-Codex.py" --source
python3 -IB "$j/index-Codex.py" "$f/agent_v122.py" --check
```

The verifier re-creates the candidate, checks the immutable source, both copies in the build commit, the common gate, the complete variable mapping, historical references and the file digests. The original proposal triggered a private structural match. [The amendment](implement-Codex.py) drops that helper and reuses an existing closure. The selected file is 899,890 bytes. [Initial comparison](initial-comparison-Codex.txt) and the `team` field of [history](history-Codex.json) record both results.

## Recompute observations outside the fork

```bash
root=$(mktemp -d)
q=$root/verified
h=$root/history
out=$root/final
mkdir -p "$out" "$root/again"
python3 -IB "$j/implement-Codex.py" "$q"
cmp "$q/arms/combined.py" "$f/agent_v122.py"
python3 -IB - "$j" "$h" <<'PY'
from pathlib import Path
import runpy,sys
v=runpy.run_path(sys.argv[1]+'/implement-Codex.py')
assert v['sha']((v['F']/'agent.py').read_bytes())==v['PIN']
v['history'](Path(sys.argv[2]))
PY
python3 -IB "$p/authority-Codex.py" "$q" "$out" term selected combined
for name in air conditions transition joint omission
do
    python3 -IB "$p/panels-Codex.py" "$q" "$out" "$name" term combined
done
for name in merchants cross
do
    python3 -IB "$p/$name-Codex.py" "$q" "$out" term combined
done
for name in entry mixed
do
    python3 -IB "$p/$name-Codex.py" "$q" "$out" combined
done
for name in isolated retry
do
    python3 -IB "$p/$name-Codex.py" "$q" "$out"
done
python3 -IB "$j/relations-Codex.py" "$q" "$out" combined
python3 -IB "$j/interruptions-Codex.py" "$q" "$out"
for name in full dialogue approval constraints products screen
do
    python3 -IB "$a/v120-plan/history-Codex.py" "$h" "$out" "$name"
done
python3 -IB "$a/v120-plan/trials-Codex.py" "$h" "$out" revisions selected
python3 -IB "$j/profile-Codex.py" --repeat "$root/again" "$f/agent_v122.py"
python3 -IB "$a/v59-build/team-Codex.py" "$f/agent_v122.py" "$root/team" > "$h/team.txt"
python3 -IB "$a/v112-plan/replay-Codex.py" "$h" compat ../../local-runs/fork2-v24-2026-12-17/paid selected
```

The independent adapter uses only local historical inputs. Its serializer spelling is pinned to this digest. Reproduce the builder in a disposable checkout of the build commit with matching peer files. Run `v59-build/builder-Codex.py "$root/features" --prepare` and then `build-Codex.py "$root/features" > "$h/development.json"` under `python3 -IB`. The latter writes the distribution. Run `owners-Codex.py "$root/owners"` in a precreated directory under `python3 -B -P -s` for `PYTHONHASHSEED=0` and `11` and compare using `--compare`. Owner lookup counts can vary with hash iteration. Every visit is checked against its complete expected observation. The original capture used `verify-Codex.py "$root" --capture --source`. The one-time writer is [freeze-Codex.py](freeze-Codex.py).

## Read the evidence

[Functions](functions-Codex.tsv), [bindings](variables-Codex.tsv.xz), [fields](state-Codex.tsv), [conditional reads](conditional-Codex.tsv), [static graph](graph-Codex.json.xz), [data flow](flow-Codex.json.xz) and [mapping](map-Codex.json.xz) cover the final source. The mapping includes every prior name, its target scopes, changed binding flags, field access paths, callers, computed keys and the new inventory. Use [profile](trace-Codex.json), [owner attribution](owners-Codex.json) and [residuals](residual-Codex.json) for observed paths. Static reachability and observed execution answer different questions.

In the 15 current and 15 historical comparisons, source metadata can change. Whole-entry traces compare the same 56 paths after accounting for the one removed line and restricting prior data to the two requested programs. The dependency map is deliberately regenerated. Other observable case rows must match exactly. Previous raw cases live in the v121 and v122 plan archives under `rows/<reference>.xz`, keyed by [history](history-Codex.json). No inference credentials are needed.
