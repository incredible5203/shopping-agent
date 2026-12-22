# Reproduce the v120 evaluation

Use Python 3.12 with assertions enabled in the private repository. The numbered file, version record and archived source commit remain usable when a later version is installed.

```bash
f=forks/fork_2
a=$f/analysis
p=$a/v120-plan
j=$a/v120-build
python3 -IB "$p/evidence-Codex.py" --source
python3 -IB "$j/verify-Codex.py" --source
python3 -IB "$j/index-Codex.py" "$f/agent_v120.py" --check
```

The [validator](verify-Codex.py) pins the decision, byte count and hash, the builder result, the independent checks and every file listed in [validation](validation-Codex.json). [History](history-Codex.json) records the digests of the 23 regenerated reports. Each report and all of its compressed observations were compared with the `scope` stage of the [planned experiments](../v120-plan/observations-Codex.zip) before freezing. Use [the previous reproduction guide](../v120-plan/README-Codex.md) to regenerate the seller and conversation panels in scratch. The initial proposed program is available as `previous` in that stage. Only `selected` is the installed v120.

For extra checks in the same scratch layout use the following commands. The compatibility command reads the existing offline record directory on the original host. It cannot run without those private records. Neither this command nor the seller replays contact an inference provider.

```bash
python3 -IB "$j/implement-Codex.py" "$q"
python3 -IB "$a/v59-build/team-Codex.py" "$q/arms/selected.py" "$root/public" > "$q/team.txt"
python3 -IB "$a/v112-plan/replay-Codex.py" "$q" compat ../../local-runs/fork2-v24-2026-12-17/paid selected
mkdir -p "$root/again"
python3 -IB "$j/profile-Codex.py" --repeat "$root/again" "$f/agent_v120.py"
```

The one-time build used `implement-Codex.py` with `--install` on the verified v119 working source. The [builder](build-Codex.py) calls the shared fork builder with a content-keyed feature directory prepared by `v59-build/builder-Codex.py --prepare`. The [freeze operation](freeze-Codex.py) checks the committed files and calls the common writer once. Do not run these operations to verify a numbered file.

[Functions](functions-Codex.tsv), [field writers and readers](state-Codex.tsv), [variable sites](variables-Codex.tsv.xz), [conditional loads](conditional-Codex.tsv) and the [complete flow](flow-Codex.json.xz) cover the installed bytes. The exact mapping of old to new bindings, expressions, defaults, alias paths and compiled scopes is stored in `scope/bindings` and `scope/dependencies`. The latter is checked against the installed graph and flow. [Access observations](trace-Codex.json.xz) and [component reads](components-Codex.json) cover 1,222 interleaved visits. Optional hash ordering changes the number of short-circuited owner lookups. The [two fixed seeds](owners-Codex.json) isolate this effect by caller and replay every seller outcome. [Profile differences](profile-changes-Codex.json.xz) preserve the older controls and new states. Changed internal frames are recorded. The only permitted attempt change is a veto reason on a withheld operation.
