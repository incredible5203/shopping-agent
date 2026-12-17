# Fork 2 v33 planning evidence

December 17, 2026 · [Development decision](../../update-plan-agent-v33-Codex-2026-12-17.md) · [Frozen control](../../freeze-agent-v32-Codex-2026-12-17.md) · [Original trial design](protocol-Codex.md) · [Final audit](audit-Codex.json)

This folder contains offline experiments on the frozen v32 bytes. No proposed agent is installed here. R shares an input expression, E carries a prior stock stop on an exact cancellation, O protects a verified product choice and P preserves a stock stop through a narrow preference. C was the earlier attempt to keep the order dialogue open. It lost valid switches.

## Read the evidence

| Question | Report | Inspect |
|---|---|---|
| Can a correct refusal hide unauthorized cart writes? | [Cart state, stock, cancellation and regrant](cart-results-Codex.md) | [First trial](cart-check-Codex.json), [new stores](cart-stores-Codex.json), [restart challenge](cart-regrant-Codex.json), [revised comparison](cart-followup-Codex.json) |
| Can a property answer erase an independent condition? | [Offer and replacement tests](choice-results-Codex.md) | [New catalogue](choice-store-Codex.json), [scripted entry](choice-entry-Codex.json), [replacement failures](choice-revision-Codex.json), [revised equality](choice-revised-Codex.json) |
| Can the two changes interact, and will the questions run? | [Order, stock and offer sequences](cross-results-Codex.md) | [Receipts](cross-Codex.json), [instrumented channels](cross-trace-Codex.json), [actual gate scheduling](route-Codex.json) |
| Why defer the budget change? | [Competing limits](budget-results-Codex.md) | [All ledger and integrated rows](budget-Codex.json) |
| Should the agent reorder questions or relax proof? | [Basket and single-item evidence](basket-results-Codex.md) | [Question timing](basket-stores-Codex.json), [fallback proof](basket-evidence-Codex.json), [contrasting fields](basket-fields-Codex.json), [archived baskets](basket-history-Codex.json) |
| Is the change contained? | [Structure](structure-Codex.json) and [input equivalence](request-Codex.json) | [Preservation](preserve-Codex.json), [builder](build-final-Codex.json), [local gates](gates-final-Codex.json) |

The [first four files](sources-Codex.json) tested C and O. [Adding P](extension-protocol-Codex.md) yielded [eight files](extended-Codex.json). The [regrant challenge](cart-regrant-protocol-Codex.md) invalidated C even when the ordinary regression screens stayed unchanged. The [revised protocol](revision-protocol-Codex.md) generated [all 16 subsets](revised-Codex.json) in forward and reverse order. Thirteen fit. Cases in these studies overlap. A store test forces a particular sequence. The scripted entry and gate runner use production control flow with simulated model responses. An exact transcript match inherits only the old outcome.

## Check the committed results

Run from the `private/oro` Git root with CPython 3.12 and assertions enabled. Keep the Git object for `5cc2794cb` and the earlier analysis folders available. The first command checks the exact nine retained final comparisons against their historical controls. The second regenerates the source sets in a temporary directory, tests the recorded adverse cases, reruns the cart and basket result checks, and recomputes the receipt and file summaries. Neither command needs a provider or the private evaluation archives.

```bash
set -euo pipefail
L=forks/fork_2/analysis/v33-plan
python3 -IB "$L/regression-Codex.py" | cmp - "$L/regression-Codex.json"
python3 -IB "$L/audit-Codex.py" | cmp - "$L/audit-Codex.json"
```

The [comparison summary](regression-Codex.json) stores measurements and hashes for 27 outputs across CO, COP and REOP. Only the nine REOP outputs are retained in full. Those cover [v29](grid-final-Codex.json), [v24–v27](past-final-Codex.json), [49 earlier groups](matrix-final-Codex.json), the [common review](compare-final-Codex.json), [endpoints](endpoints-final-Codex.json), [reserve](reserve-final-Codex.json), [matched variants](paired-final-Codex.json), [isolated build](build-final-Codex.json) and [local checks](gates-final-Codex.json). The prior matched comparisons use different seed sets derived from each candidate hash. Equality is checked within each matched pair. The two control-only review families are excluded from the common denominator. Missing continuations after the eight inherited transcript divergences carry no verdict.

## Reproduce the experiments

[The command script](reproduce-Codex.sh) lists each invocation. It regenerates the panels, uses the original independent runners, and compares all three sets against the retained hashes. It prints a temporary work directory for inspection. Run it at the planning snapshot with the local `../../local-runs/fork2-v{24,25,26,27,29}-2026-12-17/paid` archives and the original team and public comparison files. There is no network or new inference step. A later repository snapshot can change the comparison set. Reconcile those differences before accepting any new build.

```bash
bash forks/fork_2/analysis/v33-plan/reproduce-Codex.sh
```

The component reports include shorter reproduction commands. To isolate the crossed stores, budget readers and source analysis without a historical archive, run the following in a fresh shell.

```bash
set -euo pipefail
L=forks/fork_2/analysis/v33-plan
K=$(mktemp -d)
python3 -IB "$L/revision-Codex.py" "$K/revised" | cmp - "$L/revised-Codex.json"
for n in structure request cross cross-trace route budget preserve
do
    python3 -IB "$L/$n-Codex.py" "$K/revised" | cmp - "$L/$n-Codex.json"
done
```

[The protocol for budget changes](budget-protocol-Codex.md), [the joint sequence protocol](cross-protocol-Codex.md) and [the gate reachability protocol](route-protocol-Codex.md) distinguish measured changes from diagnostic state restorations. Several concurrent jobs ended with signal 15 before producing a report. Affected checks were restarted from the pinned inputs in fresh processes. Only complete checked outputs are represented here.
