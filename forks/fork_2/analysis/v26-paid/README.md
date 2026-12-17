# Fork 2 v26 evaluation records

December 17, 2026 · [Findings](../../paid-eval-agent-v26-Codex-2026-12-17.md) · [Frozen source](../../agent_v26.py) · [Record](../../agent_v26.json) · [Local gate](../../dist/gate-v26.json) · [Pre-evaluation controls](../v26-build/README.md)

## Reproduce the analysis without paid calls

Run from `private/oro` with CPython 3.12. The commands below use the original private recordings and make no provider requests. Keep the compact episode rows next to the scripts. The order and intervention reports read their historical controls there. These reports omit raw model and shopper transcripts.

```bash
set -eu
F=forks/fork_2
B=$F/analysis/v26-paid
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
T=$(mktemp -d)
pin=11dd9b19c0b06ebb5de83baff9fe1bcd2d4bcbc4818a196cdbebe90dd969e221
echo "$pin  $F/agent_v26.py" | sha256sum -c -
git show db1c050757b434cb11a8afceeff6d3c99eed9a96:forks/fork_2/agent.py | cmp - "$F/agent_v26.py"
python3 -IB "$B/audit-Codex.py" "$D24" "$D25" "$D26" "$T"
cmp "$B/results-Codex.json" "$T/results-Codex.json"
cmp "$B/episodes-Codex.jsonl" "$T/episodes-Codex.jsonl"
python3 -IB "$B/details-Codex.py" "$D26" > "$T/details-Codex.json"
python3 -IB "$B/changes-Codex.py" "$D25" "$D26" > "$T/changes-Codex.json"
python3 -IB "$B/impact-Codex.py" --self-test "$D25" > "$T/self-test.json"
python3 -IB "$B/impact-Codex.py" "$D25" "$D26" > "$T/impact-Codex.json"
for file in details changes impact
do
    cmp "$B/$file-Codex.json" "$T/$file-Codex.json"
done
```

## What the evidence measures

- [Launcher](run-Codex.py) stages the source from Git, checks the frozen artifact and both relevant commits, and requires a fresh destination. Default mode stops after a simulated zero-cost response in each group. The separately authorized paid run used the same five assignments, worker counts, shopper seed, variants and limits as v25. The private key stays outside the repository.
- [Audit](audit-Codex.py) checks the plans, staged hashes, reported usage, calls and actions. It reproduces the local shop observations, labels, orders, stock and limits with the [existing judge](../v24-paid/audit-Codex.py). It verifies all 222 earlier entries against their reports. [Results](results-Codex.json) cover four versions. [Episode rows](episodes-Codex.jsonl) cover only the new v26 run. Pair codes put the earlier version first. `01` is a gain and `10` a loss.
- [Order details](details-Codex.json) give the final held positions separately from the credited items. Position numbers start at one in the original task order. [The check](details-Codex.py) distinguishes fallback searches, the first source of a purchased listing and missing product details.
- [Changes](changes-Codex.json) compare the two independent v25 and v26 recordings in request order. [The script](changes-Codex.py) compares the full inputs and visible model text and tool arguments. A difference identifies a point of divergence. It cannot establish why a later grade changed.
- [Intervention audit](impact-Codex.json) checks whether an advisory was in an actual request. [The replay](impact-Codex.py) reconstructs the native histories on a scaled clock or a clock estimated from provider timestamps. It runs the older agent on the same recorded inputs only while the request and shop history match. Internal action counts use reproduced histories. The self-test runs in the opposite direction and must detect both previously observed changes.
- [Team comparison](team-Codex.txt) records the source pool available at freeze. A later source pool may differ. The distribution and the version file matched at freeze.
