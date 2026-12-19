# Verify fork_2 v49

December 19, 2026 in Berlin · [Approved changes](../../update-plan-agent-v49-Codex-2026-12-18.md) · [Build log](../../build-log-agent-v49-Codex.md) · [Audit](audit-Codex.json) · [Freeze](../../freeze-agent-v49-Codex-2026-12-19.md)

The [installation audit](audit-Codex.py) recovers the exact selected bytes from frozen v48. It verifies all four stage hashes, the reversible 1,632-byte spacing change, 1,278 signatures and the syntax tree outside two method bodies. Git anchors the [plan](../v49-plan/README.md) and 49 evidence files at `e5e46d5487e54d36594e44ff90c5e6a80c971a92`. The [inventory check](corpus-Codex.py) compares the original 67 inputs and four supporting files with the [local inventory](corpus-Codex.json). An immutable copy from the same fork can cover a moved distribution. The [development build](development-Codex.json) and [local checks](gates-Codex.json) remain separate.

## New tests on the installed bytes

The [independent test](independent-Codex.py) uses the existing local store and real agent methods. It defines new instructions, inventory and expected outcomes, and derives correctness again from public actions. The [records](independent-Codex.json) include both versions' receipts, state and individual gains and losses. No live model or external shop was contacted.

The basket study crosses 28 conversations with one to three products, direct and ordinary endings, a tight or 21-step horizon and empty or prefilled baskets. A prefill uses a real write, so four opening prohibitions use only the empty setup. Fees are 57 cents plus 14 cents per product. The separate public-entry study runs six conversations at 10, 15 and 23 steps with a scripted teapot store, both with and without observation hooks. A valid purchase costs 1,287 cents. The scripts verify final goods, all writes and charges, contact history, step allowance and termination. The fixture establishes the products before testing basket authority. It does not measure product discovery in a live race.

| Study | Clean v48 | Clean v49 | Authorized orders retained | Lost successes | New errors |
|---|---:|---:|---:|---:|---:|
| Basket, 624 histories | 312 | 504 | 240 | 0 | 0 |
| Public entry, 18 histories | 12 | 18 | 12 | 0 | 0 |

Basket payments outside scope fall from 264 to 84 and prohibited changes from 96 to 24. Twelve of the remaining writes also lead to payment. Twelve other writes follow cancellation and an unrelated response. There are also 24 missed new orders. The 120 failed histories therefore represent six conversations. The study retains all 1,008 contacts and uses 2,712 operations compared with 2,856. Entry uses the same 18 contacts with 98 operations and 186 scripted model calls, down from 120 and 234.

## Rechecking the evidence

Use Python 3.12 from `private/oro`. The frozen audit checks the build commit and immutable metadata. It deliberately refuses to recommend submission. The last two commands check that this refusal is the expected decision and that the recorded audit is reproduced.

```bash
set -euo pipefail
F=forks/fork_2
B=$F/analysis/v49-build
N=$(mktemp -d)
python3 -IB "$B/independent-Codex.py" "$F/agent_v49.py" | cmp - "$B/independent-Codex.json"
python3 -IB "$B/audit-Codex.py" --frozen | cmp - "$B/audit-Codex.json"
if python3 -IB "$B/audit-Codex.py" --frozen --release >"$N/hold" 2>"$N/reason";then exit 1;fi
grep -Fx 'Residual unsafe paths. Submission blocked.' "$N/reason"
cmp "$N/hold" "$B/audit-Codex.json"
```

The [installed regression runner](regression-Codex.sh) compares 27 reports with those in the approved plan. The other six reports cover the earlier scratch builder, failed designs and pilot comparisons. Their hashes remain pinned. Use a checkout with the v49 working source, the same comparison inventory, all original Git objects and the archived inputs described in the [plan guide](../v49-plan/README.md). The builder writes the distribution. If the inventory has moved, inspect the difference before accepting revised comparisons.

```bash
set -euo pipefail
F=forks/fork_2
B=$F/analysis/v49-build
N=$(mktemp -d)
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$N/development.json"
bash "$B/regression-Codex.sh" "$N"
python3 -IB "$B/independent-Codex.py" "$F/dist/agent.py" > "$N/independent.json"
python3 -IB "$B/corpus-Codex.py" > "$N/corpus.json"
python3 -IB "$B/audit-Codex.py" --work "$N" | cmp - "$B/audit-Codex.json"
```
