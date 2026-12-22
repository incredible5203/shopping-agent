# Reproduce the train v124 evaluation build

22 December 2026 in Berlin · [Decision](../../update-plan-agent-v124-Codex-2026-12-22.md) · [Build](../../build-log-agent-v124-Codex.md) · [Archive](../../agent_v124.json)

Use Python 3.12 from the private repository, with assertions enabled. Check the existing archive without writing to it.

```bash
f=forks/fork_2
a=$f/analysis
j=$a/v124-build
python3 -IB "$a/v124-plan/evidence-Codex.py" --source
python3 -IB "$j/verify-Codex.py" --source
python3 -IB "$j/index-Codex.py" "$f/agent_v124.py" --check
```

For an independent replay use a disposable checkout of the build commit with the original local fixtures. The compatibility runner reads prior local runs and makes no live requests. The peer lists can grow in later checkouts.

```bash
root=$(mktemp -d)
python3 -IB "$j/implement-Codex.py" "$root/approved"
cmp "$root/approved/arms/combined.py" "$f/agent.py"
python3 -IB "$j/replay-Codex.py" "$root"
python3 -IB "$a/v59-build/builder-Codex.py" "$root/features" --prepare
python3 -IB "$j/build-Codex.py" "$root/features" > "$root/development.json"
python3 -IB "$a/v59-build/team-Codex.py" "$f/agent.py" "$root/private" > "$root/projected/team.txt"
python3 -IB "$a/v112-plan/replay-Codex.py" "$root/projected" compat ../../local-runs/fork2-v24-2026-12-17/paid selected
python3 -IB "$j/verify-Codex.py" "$root" --source
```

The original capture used `--install` on the parent, `--capture` on the verified replay and the [one-time writer](freeze-Codex.py) after committing the build. The writer refuses existing versions. [Verification](verify-Codex.py) requires all 42 regenerated summaries and compressed case digests to match the [plan archive](../v124-plan/observations-Codex.zip). It separately checks program bytes, peer results, the installed report, historical inputs, graph, flow and repeated profile. A new profile can have a different count of three short-circuited owner reads. Compare [owner counts](owners-Codex.json) and profile metadata independently if those change.

## Navigation

[Functions](functions-Codex.tsv), [bindings](variables-Codex.tsv.xz), [state](state-Codex.tsv), [conditional reads](conditional-Codex.tsv), [graph](graph-Codex.json.xz), [flow](flow-Codex.json.xz), [runtime coverage](trace-Codex.json), [residuals](residual-Codex.json), [validation](validation-Codex.json) and [replay results](history-Codex.json) all describe the same program. [Old-to-new bindings](../v124-plan/bindings-Codex.tsv.xz) include role and site changes. [Field paths](../v124-plan/dependencies-Codex.tsv) connect each writer and reader to its entry route. A path is a static possibility. The trace distinguishes observed uses.
