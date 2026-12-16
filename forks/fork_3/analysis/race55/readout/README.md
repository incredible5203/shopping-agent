# Race 55 public readout

These Python files reproduce the December 16 local readout. Execute them in
a run directory under `local-runs/anthony-2026-12-16` so they find the repository tools and keep
the downloaded episodes outside Git. Only `gather.py --fetch` or `--status` makes public requests.
For an offline replay from `private/oro`, keep the historical status snapshots and use a new directory.

```bash
set -e
base=$(realpath ../../local-runs/anthony-2026-12-16)
run=$(mktemp -d "$base/race55-check.XXXXXX")
cp forks/fork_3/analysis/race55/readout/*.py "$run/"
cp "$base/race55/status55.json" "$base/race55/current.json" "$run/"
cd "$run"
python3 -I -B readout.py --raw "$base/race55/raw"
python3 -I -B supplement.py
python3 -I -B manual_ground55.py > supplement55/manual_r16.txt
```

Check `report55/progress.json` for completeness and the input directory. Read `report55/summary.txt`,
`supplement55/summary.txt` and the per-episode review files. A nonzero supplement exit may indicate
a v5 receipt shape that v7 B misses. Review the exact notes, cart changes, approvals, exclusions
and R13 cases manually before drawing conclusions. Refreshing current status would change the
race 56 roster snapshot used for R1.

These readers infer cart roles with the fork_2 v21 instruments. The older shape-only estimates
are retained separately for comparison. Task size, the available steps, message limits and hidden
requirements are estimates from three versions. The official raw scores and final order outcomes
come from public records.

## Calibration and verification

The first automated readout stopped because world `w-5b4ef211636c` lacks a separate view tool.
The second attempt found a control order without a visible checkout. The raw harvest was complete.
[cart55.py](cart55.py) implements the race-specific checks. It builds carts from edit arguments and
uses store results only to verify them. It checks all 1,687 edits and 358 separate views, then installs
the mapping in memory. It stops on a mismatch. The shared v21 instruments are unchanged.
Compare the [original](out/unadapted_roles.json) and [verified](out/roles.json) roles.

- `stash_selection` sets a quantity. A zero removes the line. All 493 full post-edit carts matched.
  Treating the value as an increment failed six checks.
- `setSelection` adds or subtracts `amountWanted` for `place` or `withdraw`. There were 458 exact
  line receipts and 156 exact `myItemsSummary` views.
- `SelectionStash` adds or subtracts `Pieces`, defaulting to one. All 736 full-cart responses and
  202 independent `ItemsBag` views matched.

One sasu_v8 order has 200 recorded calls for 201 steps. The exception checks the exact episode ID,
agent, counts, ending and absence of a confirmed checkout. It retains the official score, excludes
this order from size inference and final checkout evidence, and keeps visible edits for R13.

A second run in a fresh directory reproduced the report, carts, role mapping, R13 details, hearing
outputs, supplement and manual R16 table byte for byte. The original automated failure log remains
available alongside the corrected local reports. No model calls are needed for this readout.
