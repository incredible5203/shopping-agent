# Offline evidence for the fork_2 v35 development build

December 18, 2026 in Berlin · [Build record](../../build-log-agent-v35-Codex.md) · [Protocol](protocol-Codex.md) · [Approved plan](../../update-plan-agent-v35-Codex-2026-12-18.md) · [Audit](audit-Codex.json)

The working source, builder output and regenerated proposal have the same digest. The [builder](build-Codex.json) passed its size and originality checks. The [scope comparison](../v35-plan/structure-Codex.json) limits behavioral edits to four methods. All 46 distinct JSON reports in the planning folder were reproduced byte for byte. Twenty are central comparisons. The [entry](entry-replay-Codex.json), [stock](stock-replay-Codex.json) and [choice](choice-replay-Codex.json) comparisons cover the remaining 26 after counting the common source manifest once. Each joint comparison receives the installed distribution under the expected trial name.

## Additional stores

| Store and decision | v34 clean | v35 clean | Remaining faults on v35 |
|---|---:|---:|---|
| [Teapot, permission during selection](entry-results-Codex.md) | 11/32 | 25/32 | Six prohibited charges, two prohibited writes and a wrong product on a permitted purchase |
| [Trivet, repeated restrictions after stock loss](stock-results-Codex.md) | 96/240 | 188/240 | 44 prohibited payments, including 12 substitutions. 28 paths with unauthorized edits. Eight missed restarts |
| [Notebook and bookend, finish and ownership](choice-results-Codex.md) | 234/364 | 312/364 | 52 prohibited payments and four prohibited edit paths. Eight separate ambiguous labels remain ungraded |
| [Compass, independent condition and fee](terms-results-Codex.md) | 196/240 | 228/240 | 12 prohibited payments following an unclosed quotation |

Errors can overlap. An edit count can refer to multiple store operations within a path. See the individual reports for action counts and assumptions. The [audit](audit-Codex.py) compares error sets on each graded path and requires public behavior to remain identical on every prior clean path. No new fault category or lost clean path was observed in the four stores. The known failures block submission. These scripted scenarios do not provide a qualification or race score.

## Reproduction

Run at the v35 development snapshot from the `private/oro` Git root with CPython 3.12 and assertions enabled. Keep the Git objects for the preceding plan and build. The following comparison needs no private recordings. It regenerates the sources, checks the installed pair, verifies the retained reports, reruns the new stores and tests the expected release refusal.

```bash
set -euo pipefail
T=forks/fork_2/analysis/v35-build
K=$(mktemp -d)
for study in entry stock choice terms
do
    python3 -IB "$T/$study-Codex.py" | cmp - "$T/$study-Codex.json"
done
python3 -IB "$T/audit-Codex.py" | cmp - "$T/audit-Codex.json"
code=0
python3 -IB "$T/audit-Codex.py" --release > "$K/audit" 2> "$K/why" || code=$?
test "$code" = 1
cmp "$K/audit" "$T/audit-Codex.json"
grep -Fx "Release blocked by prohibited payments and cart writes" "$K/why"
```

Run `bash "$T/reproduce-Codex.sh"` for the [full comparison](reproduce-Codex.sh), including the older trials, rejected approaches, individual changes, combined stores and historical replays. The script reads v24, v25, v26, v27 and v29 recordings under `${ARCHIVES:-../../local-runs}`. The audit accepts the generated `v35` scratch directory as an optional argument and verifies each newly produced central report directly. The original build comparison also depends on the set of locally available agents. No inference provider is contacted.
