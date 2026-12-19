# fork_2 v58 installation and independent checks

December 19, 2026 in Berlin · [Development decision](../../update-plan-agent-v58-Codex-2026-12-19.md) · [Implementation](../../build-log-agent-v58-Codex.md) · [Audit](audit-Codex.json)

The [installation audit](audit-Codex.py) checks 42 files at decision commit `e7118862297d66f13961d5d7c635575d1d886070`. It reconstitutes sixteen programs, verifies BCT in both directions and compares the syntax tree after removing the three edited method bodies. All 1,279 definitions and their signatures are preserved. The [builder](builder-Codex.py) schedules independent feature computations before running the standard builder. The builder still reads the current inventory on each pass. The [freeze procedure](freeze-Codex.py) requires a clean committed source, identical distribution, a refreshed gate and the next unused version.

## Independent tests

The [independent study](independent-Codex.py) compares the original and selected programs on new store actions. It checks the selected program in both episode orders. The two complete entry tests script the model and inspect store receipts, cart state, messages, item IDs, quantities, step counts and model requests. The intermediate test supplies the listed basket and messages directly. These are separate comparisons. Error types can overlap.

* The aquarium inventory has skimmers, packs of pellets, an opaque heater model and wooden arches. One, two and three lines, a single category or mixed stock, repeated units, existing and empty baskets and explicitly partial observations are crossed with zero or 93 cents in handling. The test includes a quoted instruction, a shipping-only reservation, a correction and a new weekday. A personal payment reservation still permits preparation unless the customer forbids edits independently.
* Prepared paths use the same product names on a one-line and a three-line basket with a 71 or 99 cent fee. Test both price verbs at exact equality and one cent above or below. Include preparation with a color answer, an approval followed by a payment command, an explicit replacement with a stricter ceiling and a refusal. These paths measure authority and money after identification. They do not measure product discovery.
* The scheduled test uses a separate 638-cent teapot with a zero or 129-cent shipping fee. The complete entry point must contact the customer exactly once and only buy the right item on an eligible bill with permission. The charged amount includes shipping. Short and long horizons vary with the fee. The [previous reserve study](../v58-plan/reserve-Codex.json) varies the two independently.

### Results by path

| [Fixed customer and store](independent-Codex.json) | Correct v57 → v58 | Valid purchases kept | Prohibited charges v57 → v58 | Calls to store v57 → v58 | Scripted model requests v57 → v58 |
|---|---:|---:|---:|---:|---:|
| Aquarium store through the entry point | 142 → 226 / 300 | 106 | 106 → 34 | 2,240 → 2,088 | 3,440 → 3,192 |
| Prepared price paths | 76 → 88 / 120 | 48 | 44 → 32 | 480 → 480 | 0 → 0 |
| Scheduled approval through the entry point | 42 → 44 / 48 | 16 | 6 → 4 | 300 → 300 | 588 → 588 |

In the aquarium store both clause orders gained 30 correct decisions each. Reserving payment alone gained another 24. The 34 remaining charges split into 24 with a weekday and ten with only a basket restriction. There were 40 prohibited edits and 30 missed orders. Every missed order was a single line with a partial cart view. There were no lost successes or new errors. These deliberately difficult mix ratios have no known race prevalence.

The prepared test gained eight simple preparation cases and four two-sentence approvals. The first comparison of successful paths also required every internal field to match. For example, an allowed 1,128-cent sale below a 1,129-cent cap acquired the previously missing cap. The comparison now requires identical calls, receipts, totals, messages, writes, status, costs and all internal fields except that specific replacement of a missing term by the exact requested ceiling. The 32 remaining violations include twelve after a refusal and twelve after a tighter replacement. In the scheduled set the two gains followed an approval plus a command. All four remaining failures used the payment verb with the price condition. The price and message oracles were held fixed throughout.


## Reproduction

Run from the private repository at the implementation or freeze commit. Later peer inventories may add comparison rows. The working and distribution files must still match the installation for the complete reproduction. On a later working version, use the frozen audit for the original record.

```sh
set -eu
C=forks/fork_2/analysis/v58-build
N=$(mktemp -d)
bash "$C/regression-Codex.sh" "$N/verify"
python3 -IB "$C/independent-Codex.py" forks/fork_2/agent_v57.py forks/fork_2/dist/agent.py > "$N/independent.json"
cmp "$N/independent.json" "$C/independent-Codex.json"
python3 -IB "$C/team-Codex.py" "$N/verify/arms/bct.py" "$N/public" > "$N/verify/team.txt"
cmp "$N/verify/team.txt" "$C/team-Codex.txt"
python3 -IB forks/fork_2/analysis/v54-plan/gates-Codex.py "$N/verify/arms/bct.py" "$N/gates-work" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid" > "$N/gates.json"
cmp "$N/gates.json" "$C/gates-Codex.json"
python3 -IB "$C/audit-Codex.py"
```

After freeze use `--frozen` to additionally check the immutable version, gate and build metadata. The separate `--release` test must reject the unresolved transactions. These are offline tests without any new paid, qualification or main-stage score.
