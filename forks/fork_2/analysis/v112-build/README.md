# Reproduce the fork_2 v112 build and inventory

Use Python 3.12 from the private repository. These commands read the immutable archive and do not install a miner.

```bash
j=forks/fork_2/analysis/v112-build
python3 -IB "$j/verify-Codex.py"
python3 -IB "$j/index-Codex.py" forks/fork_2/agent_v112.py --check
python3 -IB "$j/profile-Codex.py" forks/fork_2/agent_v112.py --check
```

[Implementation](implement-Codex.py) consumes the [four reversible changes](patch-Codex.json). It verifies v111 and the signed-off local decision against Git, applies each edit at its original preimage, checks the inverse, compiles each stage and compares the remaining syntax tree with the compact control. The [verifier](verify-Codex.py) checks the source, distribution and archive at the recorded build commit along with local reports. The [version writer wrapper](freeze-Codex.py) is only for the original freeze.

## Evidence map

* [Variable sites](variables-Codex.tsv.xz), [owner-qualified state](state-Codex.tsv), [conditional reads](conditional-Codex.tsv) and [callers and callees](functions-Codex.tsv) come from the actual distribution. The [graph](graph-Codex.json.xz) resolves method order, aliases and field access. The [flow archive](flow-Codex.json.xz) connects 45,638 loads to possible origins. The 1,726 with multiple origins are joins. A reachable origin does not establish that a run followed that branch.
* [Binding reconciliation](../v112-plan/bindings-Codex.json.xz) is reproduced byte for byte for all arms, including the selected graph before compression. Match v111 by scope and mapped line, then inspect the changed columns and operations in `selected`. Of 19,168 old bindings, 19,082 match exactly and 86 change positions or uses. Nineteen additions give 19,187. No names disappeared. Six indirect sites were added and four removed. The [plan's reconciliation](../v112-plan/README-Codex.md) and [build log](../../build-log-agent-v112-Codex.md) identify their consumers.
* [Observed state](trace-Codex.json.xz) and [other component accesses](components-Codex.json) cover 1,222 replay visits. Ten of 320 Loom fields were unseen. Dynamic paths, arbitrary tool keys and unvisited exceptions remain uncertain. [Case records](cases-Codex.json.xz) and the [residual ledger](residual-Codex.json) reuse v110 physical labels only after checking unchanged per-case observations on this build. The 16 edit-only mistakes remain failures.
* [Fresh history](history-Codex.json) retains the digests of the full store, dialogue, chronology, revision, approval, obligation and product runs, together with current peer checks. The [previous decision](../v112-plan/decision-Codex.json) pins the matching [individual histories](../v112-plan/history-Codex.json), [entry records](../v112-plan/entry-Codex.json.xz) and [measurement records](../v112-plan/evidence-Codex.json.xz). The new [cost record](cost-Codex.json) compares operation counts. CPU medians depend on machine load.

For a new replay follow [the harness instructions](../v112-plan/README-Codex.md) with scratch paths `root/final` and `root/out`. Run the selected history panels, local peer checks and the four probes `entry evidence cost bindings`. The live build used the installed distribution check, retained its result as both `development.json` and `builder.json`, and ran `verify-Codex.py "$root/final" --capture` before committing. A new peer set may change the builder record. The archived verification is independent of the current installed version.
