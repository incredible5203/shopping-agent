# Fork 2 v29 paid evaluation records

December 17, 2026 · [Findings](../../paid-eval-agent-v29-Codex-2026-12-17.md) · [Frozen source](../../agent_v29.py) · [Version record](../../agent_v29.json) · [Freeze checks](../../freeze-agent-v29-Codex-2026-12-17.md) · [Offline development tests](../v29-build/README.md)

## Scope and accounting

Only v29 received new inference. All shopper responses and shop events were local. The [launcher](run-Codex.py) stages the source from `da4a2e5dd` after checking both Git revisions, the immutable version and its packaging report. It verifies the provider runner hash and compares the seed-zero assignments, store variants, group limits and concurrency to v27. The separate dry staging step checks a simulated response in all five groups. The paid invocation requires an explicit option and an evaluation key file. Raw provider logs belong outside Git.

The [previous ledger](../v27-paid/results-Codex.json) closed at $52.357563995 of $55. The five individual limits sum to $4.39. They cannot be reserved all at once. The first reservation covers the 30 ordinary tasks and both sets of four six-product baskets. The next covers the 30 checkout-event tasks and six four-product baskets. The launcher can split a reservation into individual groups if needed, checking available funds again each time. It settles actual provider charges before starting the next batch. Each group uses a fresh directory. The old runs incur no new charge.

| Group | Tasks | Products per task | Workers | Calls per task, maximum | Group limit |
|---|---:|---:|---:|---:|---:|
| Ordinary, `smoke-single` | 30 | 1 | 5 | 120 | $1.15 |
| Events enabled, `AE` | 30 | 1 | 6 | 120 | $1.35 |
| `smoke-basket` | 6 | 4 | 3 | 120 | $0.55 |
| `K6` | 4 | 6 | 3 | 160 | $0.67 |
| Events enabled, `KE6` | 4 | 6 | 3 | 160 | $0.67 |

Use the [previously registered floors](../v27-paid/results-Codex.json) without relaxing any of them. They require 52 full credits overall, 28 ordinary, 20 event-enabled, five complete baskets and 48 credited basket positions. Events are enabled by configuration. Some customers never reach the event. The same 30 underlying tasks recur across the five groups.

## Reproduce the analysis offline

Use CPython 3.12 with assertions enabled in `private/oro`. Keep the compact reports in place for scripts that authenticate private logs. These commands do not call the provider or read credentials. The v24 directory also contains v18 observations. No v28 paid archive exists.

```bash
set -eu
F=forks/fork_2
J=$F/analysis/v29-paid
H=$F/analysis/v27-paid
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
D27=../../local-runs/fork2-v27-2026-12-17/paid
D29=../../local-runs/fork2-v29-2026-12-17/paid
T=$(mktemp -d)
echo "d0192b6c6b9622d72aafd0a59ec37557434fbe76ed3d5c5b7559d954cbcb4014  $F/agent_v29.py" | sha256sum -c -
python3 -IB "$J/audit-Codex.py" "$D24" "$D25" "$D26" "$D27" "$D29" "$T"
python3 -IB "$J/details-Codex.py" --self-test "$D26" "$D27" | cmp - "$H/details-Codex.json"
python3 -IB "$J/details-Codex.py" "$D27" "$D29" > "$T/details-Codex.json"
python3 -IB "$J/impact-Codex.py" --self-test "$D27" > "$T/reverse.json"
python3 -IB "$J/choices-Codex.py" "$D27" "$T/reverse.json" | cmp - "$H/choices-Codex.json"
python3 -IB "$J/impact-Codex.py" "$D29" > "$T/impact-Codex.json"
python3 -IB "$J/choices-Codex.py" "$D29" > "$T/choices-Codex.json"
python3 -IB "$J/check-Codex.py" > "$T/check-Codex.json"
for file in results-Codex.json episodes-Codex.jsonl details-Codex.json impact-Codex.json choices-Codex.json check-Codex.json
do
    cmp "$T/$file" "$J/$file"
done
```

## Reading the evidence

- The [audit](audit-Codex.py) checks 370 archived control episodes and reconstructs the new shop observations, basket receipts, orders, stock changes, declines, spending and grades with the existing judge. The [aggregate report](results-Codex.json) includes the reservations, settlements and score thresholds. The [episode table](episodes-Codex.jsonl) contains only v29. The projected 30- and 90-task costs include an estimated $0.0067 per task for the validator.
- The [dispatch checker](order-Codex.py) requires a unique contiguous sequence of call numbers per episode. If concurrent calls finish in reverse order it creates a temporary ordered view, retaining both digests. The raw archive remains unchanged.
- The [paired analysis](details-Codex.py) compares purchases, item grades, message counts and visible model behavior with the last paid run. The [details](details-Codex.json) include one-based positions and the two terminal outcomes. Pair codes put v27 first. An earlier answer difference cannot establish the cause of the final score change.
- The [replay](impact-Codex.py) tries to reproduce each recorded v29 history with the original agent first. It supplies the same answers to frozen v28 and v27 only while model requests, store operations, observations and dialogue state agree. See the [matched histories and counters](impact-Codex.json). In the reverse check, v27 supplies the original histories. Deliberate mismatches test four stopping conditions.
- The [choice profiler](choices-Codex.py) traces failed offers on reproduced episodes with held cart proposals. [Exit rows](choices-Codex.json) record the source line and the candidate or field counts visible at that point. These are local decisions. A refused offer need not be a defect when a required selection remains unresolved.
- The [cross-check](check-Codex.py) joins the compact reports by group and task. It verifies episode costs, actions, orders, receipt amounts, ratings, contact totals and the [changed grades that replayed](check-Codex.json).
