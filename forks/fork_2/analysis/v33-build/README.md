# Reproducing the fork 2 v33 build

December 18, 2026 in Berlin · [Approved scope](../../update-plan-agent-v33-Codex-2026-12-17.md) · [Decision protocol](protocol-Codex.md) · [Build record](../../build-log-agent-v33-Codex.md) · [Audit](audit-Codex.json)

Use the Git checkout containing the v33 working pair, CPython 3.12 with assertions enabled and the original local fixtures. The eight older incomplete transcript continuations remain ungraded. The independent stock, choice, entry and basket panels have overlapping scenarios. Their rates should never be combined into a predicted race score.

| Check | Evidence |
|---|---|
| Which bytes ran? | [Repository build](build-Codex.json), [team check](team-Codex.txt), [source manifests](../v33-plan/revised-Codex.json), [structural boundary](../v33-plan/structure-Codex.json) |
| Can each change execute from the public entry? | [Protocol](entry-protocol-Codex.md), [results](entry-results-Codex.md), [traces for all stages](entry-Codex.json) and [unchanged basket stores](basket-Codex.json) |
| Can a preference or cancellation allow an edit? | [Independent design](stock-protocol-Codex.md), [stock report](stock-results-Codex.md), [548 exercises and 16 gate comparisons](stock-Codex.json) |
| Can an item choice erase a ceiling or approval requirement? | [Independent design](choice-protocol-Codex.md), [choice report](choice-results-Codex.md), [receipts](choice-Codex.json), [clarification](choice-clarified-Codex.json) |
| Did the result differ from planning? | [Digest comparison](audit-Codex.json) and [original trials](../v33-plan/README.md) |

## Verify the checked-in evidence

From `private/oro` run the audit with no network or private replay archive. It verifies the installed pair, reconstructs the approved stages, checks the frozen control against Git and validates the stored reports. It does not rerun the model or the shops. The separate `--release` test intentionally fails when unauthorized actions or incomplete safety checks remain. It must reach that precise error after producing the same audit output.

```bash
set -euo pipefail
T=forks/fork_2/analysis/v33-build
K=$(mktemp -d)
python3 -IB "$T/audit-Codex.py" | cmp - "$T/audit-Codex.json"
if python3 -IB "$T/audit-Codex.py" --release > "$K/strict.json" 2> "$K/strict.log"
then
    echo "Unexpected release clearance" >&2
    exit 1
fi
cmp "$K/strict.json" "$T/audit-Codex.json"
grep -Fx 'Submission blocked by unresolved store violations.' "$K/strict.log"
```

## Reproduce the independent tests

```bash
set -euo pipefail
T=forks/fork_2/analysis/v33-build
L=forks/fork_2/analysis/v33-plan
K=$(mktemp -d)
python3 -IB "$L/revision-Codex.py" "$K/revised" | cmp - "$L/revised-Codex.json"
cmp "$K/revised/reop.py" forks/fork_2/dist/agent.py
python3 -IB "$T/entry-Codex.py" "$K/revised" | cmp - "$T/entry-Codex.json"
python3 -IB "$T/stock-Codex.py" | cmp - "$T/stock-Codex.json"
python3 -IB "$T/choice-Codex.py" | cmp - "$T/choice-Codex.json"
python3 -IB "$T/choice-Codex.py" --clarify | cmp - "$T/choice-clarified-Codex.json"
python3 -IB "$T/basket-Codex.py" | cmp - "$T/basket-Codex.json"
```

## Reproduce all comparisons

[The command script](reproduce-Codex.sh) includes the independent runs above. It rebuilds the working distribution in place, checks its identity and copies those bytes into the selected temporary source. It never writes a version or submits an agent. The original `../../local-runs/fork2-v{24,25,26,27,29}-2026-12-17/paid` archives and the same public and team files are necessary for the complete comparison. The script runs jobs sequentially. The original build used concurrent jobs and the same controls.

```bash
bash forks/fork_2/analysis/v33-build/reproduce-Codex.sh
```

The full audit checks 33 regenerated planning outputs by their SHA-256 digests. These include the three source manifests, the comparison of all 13 admissible sources, revised history, original store tests and adverse variants. The other two planning records are the isolated builder and the summary for all three design rounds. The installed builder has its own output path. The earlier CO and COP aggregate regressions remain rejection evidence in the planning folder. Neither discarded design is installed. The current build repeats the final REOP comparison, including the actual team scan and paired traces. A repository change can legitimately affect the builder or team lists. Resolve any difference using the corresponding checkout.
