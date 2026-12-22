# Reproduce the train v119 evaluation

Use Python 3.12 with assertions enabled in the private repository. The numbered archive and the source of the build commit are the reference after a later installation. All sellers and model transports in these tests are local.

```bash
f=forks/fork_2
a=$f/analysis
b=$a/v119-build
p=$a/v119-plan
python3 -IB "$b/verify-Codex.py" --source
python3 -IB "$b/index-Codex.py" "$f/agent_v119.py" --check
```

The first command verifies the complete [manifest](validation-Codex.json), reconstructs the source, checks the common writer's output and reconciles every measured intervention against [the architecture trials](../v119-architecture/README-Codex.md). Omit `--source` for the faster archive check. The second regenerates the source graph and compares the detailed indices. Never run the one-time install or freeze operations to verify a build.

## Independent scratch replays

```bash
root=$(mktemp -d)
q=$root/build
out=$root/out
mkdir -p "$out"
python3 -IB "$b/trials-Codex.py" "$q"
python3 -IB "$b/implement-Codex.py" "$q"
for name in resource accounting
do
    python3 -IB "$b/resources-Codex.py" "$q" "$out" "$name"
done
python3 -IB "$b/adverse-Codex.py" "$q" "$out"
for arm in base selected
do
    python3 -IB "$p/panels-Codex.py" "$q" "$out" "$arm"
    python3 -IB "$p/panels-Codex.py" "$q" "$out" "$arm" --reverse
done
python3 -IB "$p/revisions-Codex.py" "$q" "$out" selected
for name in properties sellers quantity entry
do
    python3 -IB "$b/scope-Codex.py" "$q" "$out" "$name"
done
python3 -IB "$p/bindings-Codex.py" "$q" "$out"
python3 -IB "$b/inventory-Codex.py" "$q" "$out"
for mode in approval constraints products full screen
do
    python3 -IB "$a/v112-plan/replay-Codex.py" "$q" "$mode" - selected
done
```

[History](history-Codex.json) stores the two builder reports and the independent peer list. [Contracts](contracts-Codex.py) consumes the three dialogue digests from the older contracts replay. That old run asserts full equality of internal state against an earlier agent and fails at `retained`. This remains a recorded discrepancy. The replacement check requires the three new dialogue orders to agree, compares every changed dialogue record against the predeclared reference and reruns the old and new focused cases in three orders. [Verification](verify-Codex.py) limits the additional 112 records to three exact field transitions and checks the full seller, buyer, result and effort payloads.

`*-Codex.json.xz` files contain JSON compressed with XZ. Most reports hash the compressed payload. The graph, flow and access trace identify the decompressed bytes. [Variable origins](variables-Codex.tsv.xz), [field accesses](state-Codex.tsv), [functions](functions-Codex.tsv) and [conditional reads](conditional-Codex.tsv) cover the full installed source. [Inventory](inventory-Codex.json.xz) retains every old and new parameter, default, constant, index and mapping expression. Line mapping identifies the old order gate by its buy expression, since a new statement precedes it. [Trace pairs](trace-pairs-Codex.json.xz) capture changing locals at selected decision sites. A probe that changes a decision fails the paired replay. Static reachability, observed access and seller effects answer separate questions.
