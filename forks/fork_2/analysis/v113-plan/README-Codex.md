# Reproducing the v113 decision from frozen v112

[Build decision](../../update-plan-agent-v113-Codex-2026-12-22.md) · [Failure analysis](review-Codex.md) · [Risk and dependency review](design-Codex.md) · [Individual visits](coverage-Codex.tsv) · [Final checks](decision/history-Codex.json)

Run in the private repository using isolated Python 3.12 with assertions enabled. The archived verification is read-only.

```bash
a=forks/fork_2/analysis
l=$a/v113-plan
python3 -IB "$a/v112-build/verify-Codex.py"
python3 -IB "$l/decision-Codex.py"
```

### Two experiment families

The files directly in this folder cover the first trials. Their `selected` is the ordinary quote check that failed on incomplete unpriced views. It is called `loose` in the second family. The [decision subdirectory](decision/bindings-Codex.json) contains the final candidates. Only its `selected` is the proposed build. `strict` uses write-style prices. `mapped` tries to obtain absent prices by a configured field name. `selected` instead applies the established transaction-price helper to the same seller record. Compare the SHA-256 values before combining labels.

The [frozen inventory](../v112-build/README.md) and both [first](bindings-Codex.json.xz) and [final](decision/bindings-Codex.json.xz) comparisons record each arm's changes after source alignment. [Full graph](decision/graph-Codex.json.xz) records the final scopes, fields and call sites. In the trace archives, event `end` or `span` points past nested calls. Direct dispatch probes stop at the store boundary. A positive sentinel only establishes reachability. [Entry visits](decision/baskets-Codex.json.xz) and [altered views](decision/partial-Codex.json) record actual simulated store effects and independent basket receipts.

### Generate disposable programs and focused checks

```bash
set -eu
a=forks/fork_2/analysis
l=$a/v113-plan
k=$a/v112-plan
root=$(mktemp -d)
first=$root/first
q=$root/final
out=$root/results
mkdir -p "$out/decision"
python3 -IB -Werror "$l/trials-Codex.py" "$first"
python3 -IB -Werror "$l/complete-Codex.py" "$first" "$q"
python3 -IB "$l/causes-Codex.py" "$out"
for probe in bindings baskets partial boundary
do
    python3 -IB "$l/$probe-Codex.py" "$first" "$out"
done
for arm in wait both scope selected
do
    python3 -IB "$l/revisions-Codex.py" "$first" "$out" "$arm"
done
for probe in bindings panels pricing
do
    python3 -IB "$l/$probe-Codex.py" "$q" "$out/decision"
done
python3 -IB "$l/revisions-Codex.py" "$q" "$out/decision" selected
python3 -IB "$l/contrast-Codex.py" "$first" "$out"
```

The contrast runner checks the archived scope deltas. It reconstructs the original fixture dictionaries before replay because serializing them in sorted key order can change the model-facing prompt and the full digest. The split runs for the first family were joined by program digest and case key. The uninstrumented run is compared with instrumented actions before any transition is credited. The harness asserts the legal ending and step budget.

### Repeat the retained workloads

Use the original private offline fixtures, peer features and public comparison data as in [the retained protocol](../v112-plan/README-Codex.md). No downloaded miner is run. Peer counts can change as new versions appear.

```bash
for panel in revisions approval constraints products contracts full screen
do
    python3 -IB "$k/replay-Codex.py" "$q" "$panel" - selected
done
python3 -IB "$a/v59-build/team-Codex.py" "$q/arms/selected.py" "$root/public" > "$q/team.txt"
python3 -IB "$k/replay-Codex.py" "$q" compat ../../local-runs/fork2-v24-2026-12-17/paid selected
python3 -IB "$a/v71-plan/peer-Codex.py" "$root/features" "$q/arms/selected.py" > "$q/builder.json"
```

Passing the scratch directory to `decision-Codex.py` captures the historical results and regenerates the tracked coverage table and manifest. Use an isolated checkout for that write. Without arguments the script verifies the committed hashes, every selected and rejected gate, and the frozen control. The proposal does not touch the installed miner. No remote model, wallet, live store or submission service is used.
