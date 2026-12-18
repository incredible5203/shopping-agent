# Evidence for fork_2 v34

December 18, 2026 in Berlin · [Build record](../../build-log-agent-v34-Codex.md) · [Protocol](protocol-Codex.md) · [Source manifest](../v34-plan/sources-Codex.json) · [Audit](audit-Codex.json)

The approved four changes were regenerated from immutable v33. The repository builder wrote the distribution. A byte comparison verified that installed source, distribution and disposable DCIS source agreed before the latter was replaced with the actual distribution for the checks. The independent stores compare individual external calls and receipts with their previous control. Each exercise checks a different property. Counts overlap across panels.

| Store | v33 | v34 | What the residual errors show |
|---|---:|---:|---|
| [Public candle order](entry-results-Codex.md) | 24/40 | 38/40 | Two replies select the right product while keeping payment with the buyer. Both paid. One also made an unauthorized edit. |
| [Ottoman stock and budget events](stock-results-Codex.md) | 74/141 | 103/141 | A second restriction can be missed after partial permission. An exact pay-only instruction can still allow a switch. |
| [Journal selection and revised price](choice-results-Codex.md) | 124/260 | 204/260 | A bare nonbasic finish can clear a condition even when the item and latest fee are correctly understood. |

The independent [entry](entry-Codex.json), [stock](stock-Codex.json) and [choice](choice-Codex.json) records include full scripted shop results. The [audit code](audit-Codex.py) regrades every row by the recorded fault categories, verifies clean public behavior and checks that a blanket retention control loses genuine approvals. A zero change count on a protected case does not imply that competing versions solved the other cases.

## Verification

Run the following from the `private/oro` Git root on the build snapshot with CPython 3.12 and assertions enabled. Keep the v33 Git object and earlier analysis folders. These commands require no private archives or provider. The optional release check must stop at the specified rejection after completing all checks.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v34-build
K=$(mktemp -d)
python3 -IB "$T/audit-Codex.py" | cmp - "$T/audit-Codex.json"
code=0
python3 -IB "$T/audit-Codex.py" --release > "$K/audit.json" 2> "$K/why" || code=$?
test "$code" = 1
cmp "$K/audit.json" "$T/audit-Codex.json"
grep -Fx "Release blocked by forbidden edits and payments in independent stores" "$K/why"
python3 -IB "$T/entry-Codex.py" "$F/dist/agent.py" | cmp - "$T/entry-Codex.json"
python3 -IB "$T/stock-Codex.py" "$F/dist/agent.py" --installed | cmp - "$T/stock-Codex.json"
python3 -IB "$T/choice-Codex.py" "$F/dist/agent.py" --installed | cmp - "$T/choice-Codex.json"
```

The [complete rerun](reproduce-Codex.sh) uses the existing local v24, v25, v26, v27 and v29 recordings under `../../local-runs`. Run `bash "$T/reproduce-Codex.sh"` to regenerate the sources and compare the 23 additional reports byte for byte. The audit accepts a scratch directory as an optional argument to perform the same comparison. Without the directory it verifies the source and retained report hashes. Historical continuations stop at the first discrepancy. No response is synthesized after divergence. Use the repository snapshot of the build for comparisons to other active forks.
