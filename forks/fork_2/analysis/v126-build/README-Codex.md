# Reproduce the train v126 evaluation build

22 December 2026 in Berlin · [Decision](../../update-plan-agent-v126-Codex-2026-12-22.md) · [Build](../../build-log-agent-v126-Codex.md) · [Archive](../../agent_v126.json)

Use Python 3.12 from the private repository with assertions enabled. Check the original archive without writing to it.

```bash
f=forks/fork_2
a=$f/analysis
j=$a/v126-build
p=$a/v126-plan
python3 -IB "$p/evidence-Codex.py" --source
python3 -IB "$j/verify-Codex.py" --source
python3 -IB "$j/index-Codex.py" "$f/agent_v126.py" --check
```

For the full local replay use a disposable checkout of the build commit with the original local fixtures and comparison files. The peer population and iteration order of owner lookups can vary across checkouts. Pin both seeds as shown. A separate profile compares physical actions and every visited field site, allowing a common shift at the three reads in `CatalogRows.owner_of`.

```bash
root=$(mktemp -d)
q=$root/proposed
h=$root/history
mkdir -p "$root/owners" "$root/again"
python3 -IB "$j/implement-Codex.py" "$q"
cmp "$q/arms/combined.py" "$f/agent.py"
python3 -IB "$p/replay-Codex.py" "$root"
python3 -IB "$p/confirm-Codex.py" "$root"
python3 -IB "$p/fees-Codex.py" "$root"
python3 -IB "$p/freight-Codex.py" "$root"
python3 -IB "$j/profile-Codex.py" "$f/agent.py"
python3 -IB "$j/profile-Codex.py" --repeat "$root/again" "$f/agent.py"
python3 -IB "$j/index-Codex.py" "$f/agent.py"
for seed in 0 11
do
  env PYTHONHASHSEED=$seed python3 -B -P -s "$j/owners-Codex.py" "$root/owners"
done
python3 -IB "$j/owners-Codex.py" "$root/owners" --compare
python3 -IB "$a/v59-build/builder-Codex.py" "$root/features" --prepare
python3 -IB "$j/build-Codex.py" "$root/features" > "$root/development.json"
python3 -IB "$a/v59-build/team-Codex.py" "$f/agent.py" "$root/private" > "$root/team.log"
cp "$root/team.log" "$h/team.txt"
python3 -IB "$j/compat-Codex.py" "$h" ../../local-runs/fork2-v24-2026-12-17/paid
python3 -IB "$j/verify-Codex.py" "$root" --capture --source
```

The initial generation used `--install` once on v125. The [writer](freeze-Codex.py) requires a committed build, checks all source hashes and refuses an existing version. The [verifier](verify-Codex.py) matches each of the 58 report cards and compressed case digests against the [plan observations](../v126-plan/observations-Codex.zip). Compare the new capture in the disposable checkout with [history](history-Codex.json), [seed totals](owners-Codex.json), [validation](validation-Codex.json) and [coverage](trace-Codex.json).

[Functions](functions-Codex.tsv), [variable sites](variables-Codex.tsv.xz), [field ownership](state-Codex.tsv), [conditional reads](conditional-Codex.tsv), [graph](graph-Codex.json.xz), [flow](flow-Codex.json.xz), [residuals](residual-Codex.json), [binding transitions](../v126-plan/bindings-Codex.tsv.xz) and [field paths](../v126-plan/dependencies-Codex.tsv) connect the static inspection and actual visits. An unexercised possible path remains an open test obligation.
