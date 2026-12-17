# Reproduce the fork 2 v25 paid evaluation offline

December 17, 2026 · [Freeze and findings](../../paid-eval-agent-v25-Codex-2026-12-17.md) · [Frozen source](../../agent_v25.py) · [Version record](../../agent_v25.json) · [Earlier evaluation](../../paid-eval-agent-v24-v18-Codex-2026-12-17.md)

Run in `private/oro` with CPython 3.12 and the private local recordings. The commands below use no provider key and generate no new paid calls. The aggregate reports and compact episode records in this directory omit the raw model exchanges. The two local run directories are required for an independent replay.

```bash
set -euo pipefail
probe=forks/fork_2/analysis/v25-paid
old=../../local-runs/fork2-v24-2026-12-17/paid
new=../../local-runs/fork2-v25-2026-12-17/paid
out=$(mktemp -d)
pin=3bcd9f4e0fd144fd3905eb4f9d7ab0b03c2ea121a1b11d8d34faf9422ff02df3
echo "$pin  forks/fork_2/agent_v25.py" | sha256sum -c -
python3 -IB "$probe/audit-Codex.py" "$old" "$new" "$out"
python3 -IB "$probe/blocking-Codex.py" "$old" "$new" > "$out/blocking-Codex.json"
for test in footwear disclosure
do
    python3 -IB "$probe/$test-Codex.py" "$new" > "$out/$test-Codex.json"
done
for file in results-Codex.json episodes-Codex.jsonl blocking-Codex.json footwear-Codex.json disclosure-Codex.json
do
    cmp "$out/$file" "$probe/$file"
done
```

## What each record establishes

- [run-Codex.py](run-Codex.py) is the original launcher. It defaults to simulated replies and requires a fresh output directory. In paid mode it checks the dry assignment and the first synthetic call for each group. The empty simulated replies exercise timeout handling. They do not predict model performance. The source staged from Git must be identical to the frozen v25 file and to the digest in its record.
- [audit-Codex.py](audit-Codex.py) checks the source, plans, cost on every call, recorded actions, shop observations, orders, stock and limits. It uses the [prior audit](../v24-paid/audit-Codex.py) with an optional launch identity for v25. It compares all 148 previously recorded rows and their group summaries with the published files. [Results](results-Codex.json) contain all three versions. [Episode records](episodes-Codex.jsonl) cover only the new v25 wave. The [earlier rows](../v24-paid/episodes-Codex.jsonl) contain v18 and v24. In a pair key the first digit indicates credit for the comparison version and the second for v25. Thus `10` means a loss. Each basket position receives one independent label, including missing labels and declines.
- [blocking-Codex.py](blocking-Codex.py) counts model proposals and store actions separately. It counts internal holds only on fully matched histories. The [trace](blocking-Codex.json) uses scaled elapsed time for 73 v24 and 72 v25 cases. The remainder reproduce on a clock estimated from provider timestamps. It also runs v24 on each v25 history with the matching clock. An unmatched request stops replay before any response is supplied. The selected cases include historical failures, all new holds, changed grades and unmatched cross-version requests. Totals cover all 74 pairs.
- [footwear-Codex.py](footwear-Codex.py) and [disclosure-Codex.py](disclosure-Codex.py) test controlled changes to the recorded item description, instruction or property. The [footwear trials](footwear-Codex.json) stop after the question and cart branch. The [basket trials](disclosure-Codex.json) stop at the disclosure. The additional seed and wording controls are synthetic and excluded from all paid scores.

The [team comparison](team-Codex.txt) and the [gate](../../dist/gate-v25.json) describe the source sets present at the time of freezing. Future additions to those sets may change a new comparison.
