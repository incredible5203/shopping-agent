# Reproducing the train v113 review and v114 decision

[Summary and selected scope](../../update-plan-agent-v114-Codex-2026-12-22.md) · [Failure analysis](review-Codex.md) · [Mechanisms and alternatives](design-Codex.md) · [3,424 cases](coverage-Codex.tsv)

From the private repository root, use the same Python 3.12 compiler with assertions enabled. These commands check the archives without installing another version or using external inference.

```bash
f=forks/fork_2
a=$f/analysis
v=$a/v114-plan
python3 -IB "$a/v113-build/verify-Codex.py"
python3 -IB "$v/decision-Codex.py"
```

The [decision manifest](decision-Codex.json) pins the control, candidate and evidence files. Each compressed JSON file is XZ data. Use the paired JSON for its digest and details. A machine-level flow digest covers the uncompressed canonical bytes. The [full history report](history-Codex.json) includes the offline builder, current and historical gates, team results and the three-order revision comparison. [Products](products-Codex.json.xz) reconstruct against the v110 common rows and v111 reference already matched by v113. Of the 120 product histories that differ from v113, 48 fresh, 40 lighting and 32 museum histories match the corresponding revision records byte for byte after canonical serialization. Only eight change final outcomes. Do not count those visits twice.

## Static and dynamic evidence

* The [index](graph-Codex.json.xz) uses owner-qualified sites. The [flow map](flow-Codex.json.xz) covers 45,754 compiled loads, 48,214 arcs and 1,731 joins with multiple possible origins. The [binding comparison](bindings-Codex.json.xz) also checks the indirect sites in the rejected sources. The control [inventory](../v113-build/README.md) remains available for location comparisons.
* In [1,222 retained visits](trace-Codex.json), 313 of 324 Loom fields have at least one observation. Some are optional reads of missing values. The workload reads `waived_swap` 321 times and `waived_grant` 1,289 times without exercising their writes. It reads `grant_note` 1,264 times and sets it 167 times. The 280 [focused pairs](contrast-Codex.json.xz) show 32, 32 and 368 respective changes across the actual reply methods. The separate [cart traces](baskets-Codex.json.xz) set `initial_read` in 92 of 102 instrumented visits.
* The ten other unobserved fields in the broad trace are `basket_choice, bindings, cancel_pair, card_ok, failed_scope, list_free, loop_sent, overruled_lines, renew_at, status_start`. They remain indexed dependencies. [Other components](components-Codex.json) record 210 fields and 395 sites. A static method resolution match cannot prove behavior for all future tools, speakers, locales or malformed envelopes.
* The [physical labels](residual-Codex.json) reuse an earlier classified set after rechecking the observed histories. [Failed cases](cases-Codex.json.xz) preserve the 16 edit-only examples. The [cart and quote controls](controls-Codex.py) reproduce the 190 openings, 66 altered seller responses, 22 price checks and eight ordered passes of the 252-item panel. The original unexplained assertion remains documented in the v113 build record.

## Regeneration

Use a disposable copy of the repository when regenerating tracked evidence. The no-argument verification above is read-only. Keep the synthetic sources outside the miner. The fixture adapters load trusted local project code and simulated stores. They do not execute external winners. The older compatibility harness reads saved observations from the existing private fixture directory.

```bash
set -eu
f=forks/fork_2
a=$f/analysis
v=$a/v114-plan
k=$a/v112-plan
root=$(mktemp -d)
q=$root/lab
python3 -IB -Werror "$v/trials-Codex.py" "$q"
python3 -IB "$v/causes-Codex.py" "$v"
for arm in compact factored wide swap waiver report literal waiver-report waiver-literal report-literal waiver-report-literal selected
do
    python3 -IB "$v/revisions-Codex.py" "$q" "$v" "$arm"
done
python3 -IB "$v/bindings-Codex.py" "$q" "$v"
python3 -IB "$v/inventory-Codex.py" "$q"
python3 -IB "$v/inventory-Codex.py" "$q" --check
python3 -IB "$v/contrast-Codex.py" "$q" "$v"
python3 -IB "$v/engraving-Codex.py" "$q" "$v"
python3 -IB "$v/interventions-Codex.py" "$q" "$v"
python3 -IB "$v/controls-Codex.py" "$q" "$v"
for mode in revisions approval constraints products contracts full screen
do
    python3 -IB "$k/replay-Codex.py" "$q" "$mode" - selected
done
python3 -IB "$a/v59-build/team-Codex.py" "$q/arms/selected.py" "$root/public" > "$q/team.txt"
python3 -IB "$k/replay-Codex.py" "$q" compat ../../local-runs/fork2-v24-2026-12-17/paid selected
python3 -IB "$a/v71-plan/peer-Codex.py" "$root/features" "$q/arms/selected.py" > "$q/builder.json"
python3 -IB "$v/decision-Codex.py" "$q"
```

The original comparison reused existing local peer features. Peer counts can change when other miners are added. Rebuild the fixture maps in their original insertion order for linked products. The diagnostic interventions alter one state edge at a time in memory, except for the deliberately scripted bridge that supplies the missed evidence for both interruption and quotation cases. Such interventions must never enter a submitted agent.
