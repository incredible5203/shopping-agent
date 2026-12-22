# Reproduce the v121 evaluation freeze

Use Python 3.12 from the private repository with assertions enabled. These commands do not overwrite a working agent.

```bash
f=forks/fork_2
a=$f/analysis
p=$a/v121-plan
j=$a/v121-build
python3 -IB "$p/evidence-Codex.py" --source
python3 -IB "$j/verify-Codex.py" --source
python3 -IB "$j/index-Codex.py" "$f/agent_v121.py" --check
```

The [verifier](verify-Codex.py) checks the source, the numbered artifact, the committed build, the common gate and the hashes in [validation](validation-Codex.json). The actual implementation differs from the original proposal after the independent seller experiment. Recreate the programs in a fresh directory as follows.

```bash
root=$(mktemp -d)
q=$root/verified
out=$root/final
mkdir -p "$out" "$root/again2"
python3 -IB "$p/bounded-Codex.py" "$root/bounded"
python3 -IB "$j/stock-Codex.py" "$root/bounded" "$q"
python3 -IB "$j/implement-Codex.py" "$q"
python3 -IB "$j/transition-Codex.py" "$q" "$out" base planned shared stock selected
python3 -IB "$j/map-Codex.py" "$q" "$out" selected
python3 -IB "$j/profile-Codex.py" --repeat "$root/again2" "$f/agent_v121.py"
python3 -IB "$a/v59-build/team-Codex.py" "$q/arms/selected.py" "$root/public" > "$q/team.txt"
python3 -IB "$a/v112-plan/replay-Codex.py" "$q" compat ../../local-runs/fork2-v24-2026-12-17/paid selected
```

The last command needs the existing local records. No inference provider is contacted. Reuse the [v121 experiment commands](../v121-plan/README-Codex.md) with `q` and `out` above for the existing panels. Use the actual `selected` in place of the old proposal. The [history](history-Codex.json) pins the 28 reference reports. The verifier compares outcomes and compressed rows with the planned stage after normalizing program metadata. Two reports depend on the exact source locations. The [mapping](map-Codex.json.xz) and [248 paths](paths-Codex.json.xz) for those reports are retained directly. The new [transition records](transition-Codex.json.xz) contain the seller ledger, proposed and dispatched calls and observations for five arms.

[Function calls](functions-Codex.tsv), [field ownership](state-Codex.tsv), [scoped variable uses](variables-Codex.tsv.xz), [conditional loads](conditional-Codex.tsv) and [data flow](flow-Codex.json.xz) describe the final bytes. [Dynamic observations](trace-Codex.json.xz) and [component reads](components-Codex.json) cover 1,222 interleaved visits. [Fixed hash seeds](owners-Codex.json) isolate changes in short-circuit owner lookup counts. Replay compares the complete outcomes. [Differences](profile-changes-Codex.json.xz) record internal state and any changed veto reason on an already withheld action.

The one-time implementation used `implement-Codex.py --install` with the scratch argument first, the [common builder wrapper](build-Codex.py) with the content cache from `v59-build/builder-Codex.py --prepare`, and a fresh verification with `--capture`. [freeze-Codex.py](freeze-Codex.py) requires a committed build and calls the common writer once. Do not use the installation or capture commands to validate an existing freeze.
