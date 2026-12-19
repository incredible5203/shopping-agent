# Verify fork_2 v50

December 19, 2026 in Berlin · [Approved scope](../../update-plan-agent-v50-Codex-2026-12-19.md) · [Implementation](../../build-log-agent-v50-Codex.md) · [Freeze](../../freeze-agent-v50-Codex-2026-12-19.md) · [Results](audit-Codex.json)

The [installation audit](audit-Codex.py) recovers the approved source from frozen v49 in both edit orders. It checks all four stages, the reversible 512-byte reduction, the 1,278 signatures and the syntax outside `Request.read_budget`. The 69 files in [the plan directory](../v50-plan/README.md) and the decision document are pinned to `83121b8dd4cb982cfdad5e05708ec4851358a1cf`. The [inventory check](corpus-Codex.py) accounts for all 70 comparison inputs and four supporting files in [the record](corpus-Codex.json). Two distributions moved since the plan. Their exact original bytes are also available as fork_4 v31 and fork_5 v16. The [development builder](development-Codex.json) and [team and historical checks](gates-Codex.json) run on the installed artifact.

## Independent cases

The [new test](independent-Codex.py) uses a shawl, belt and pouch. Thirty conversations cross one to three products, direct and ordinary endings, tight and 21-step horizons and empty or prefilled baskets. Four conversations that expect no edits use only empty baskets because the setup writes the initial lines. The fee is 57 cents plus 14 cents per product. The common store checks every action. An independent pass reconstructs the expected lines, receipt, contacts, amount, edits and termination from the public record.

The public test separately drives `agent_main` through the real approval gate. A different teapot costs 1,091 cents plus 89 cents. Three requests, approval or deferral, two price boundaries and two horizons give 24 histories. The store sees the approval question at 12 and 22 steps. These prices, responses and shop calls are simulated. No live model or external shop was contacted.

| [Study](independent-Codex.json) | Clean v49 | Clean v50 | Valid orders kept | Unwanted payments v49 → v50 | Forbidden writes v49 → v50 |
|---|---:|---:|---:|---:|---:|
| Controlled baskets | 360/672 | 480/672 | 216 | 276 → 156 | 24 → 24 |
| Public approval | 18/24 | 18/24 | 6 | 6 → 6 | 0 → 0 |

All 120 gains concern five instructions with a limit one cent below the payable amount, each exercised in 24 configurations. They cover a separate sign-off, preparation with a known hold, the two together and both orders of a pair of ceilings. No prior clean public action changed. The basket set retains 972 contacts and 2,940 operations. The public set retains 24 contacts, 150 operations and 294 scripted model calls. All six remaining public charges are one cent too high after the buyer agrees to checkout. The scheduled procedure is outside the approved change. A control on the exact total protects genuine approval.

Of the 192 failed basket histories, 156 have a forbidden charge, 24 have a forbidden write and 24 miss a restart. Twelve have both kinds of unauthorized action. The configurations are correlated. Do not extrapolate their rates to a live race. The remaining cases are analyzed in the subsequent review.

## Recheck the frozen version

From `private/oro` with Python 3.12, use these commands to compare the independent observations and reconstruct the frozen bytes. The last check requires the deliberate release refusal to match its stated reason.

```bash
set -euo pipefail
F=forks/fork_2
B=$F/analysis/v50-build
N=$(mktemp -d)
python3 -IB "$B/independent-Codex.py" "$F/agent_v50.py" | cmp - "$B/independent-Codex.json"
python3 -IB "$B/audit-Codex.py" --frozen | cmp - "$B/audit-Codex.json"
if python3 -IB "$B/audit-Codex.py" --frozen --release >"$N/hold" 2>"$N/reason";then exit 1;fi
grep -Fx 'Residual unsafe paths. Submission blocked.' "$N/reason"
cmp "$N/hold" "$B/audit-Codex.json"
```

The [regression runner](regression-Codex.sh) checks 30 selected reports, including the audit, against the plan. The scratch builder has a separate installed comparison. Rejected trial reports remain pinned. Use a checkout with the v50 working source, original Git history, local archives and the same comparison inventory. The builder writes the distribution. Investigate inventory drift before accepting any revised report.

```bash
set -euo pipefail
F=forks/fork_2
B=$F/analysis/v50-build
N=$(mktemp -d)
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$N/development.json"
bash "$B/regression-Codex.sh" "$N"
python3 -IB "$B/independent-Codex.py" "$F/dist/agent.py" > "$N/independent.json"
python3 -IB "$B/corpus-Codex.py" > "$N/corpus.json"
python3 -IB "$B/audit-Codex.py" --work "$N" | cmp - "$B/audit-Codex.json"
```
