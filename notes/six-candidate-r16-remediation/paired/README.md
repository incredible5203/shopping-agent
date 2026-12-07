# R16 paired native behavioral gate

Implements update-plan W09 items 6–7 for R16. Tools were copied from
`notes/six-candidate-r15-remediation/paired/` (unchanged R15 records stay
there) and adapted here. Nothing in this directory is staged or committed by
this tool; exit codes and console text are never success criteria.

## What changed from R15

| Area | R16 behavior |
|---|---|
| Control | Recorded parameter. Default: source commit `73beee99` **bound** to the reviewed delivery `497a90f0` (all six `implementations/*` objects at `73beee99` must equal the six `miners/*` artifacts at `497a90f0`; verified and recorded per run). `62b7640` remains an optional historical comparator: `--control-commit 62b7640 --control-artifact-commit none`. |
| Current | `--current-commit <committed source commit>` (Git objects). Without it the working tree is snapshotted (diagnostic only). |
| Test selection | Mirrors `../run_source_suite.py`: every `tests/test_*.py` of the run-start snapshot minus the node IDs in `../source-gate-exclusions.json`, passed as `--deselect` to the shard holding them. The runner's selection markers are checked and its SHA-256 recorded; the exclusions file's SHA-256 and node list are recorded; executed excluded nodes fail the run. `--allow-missing-exclusions` exists only for pre-creation validation and is recorded. |
| Replays | All 23 R15 assessment cases plus 16 R16 cases (`replays/cases.py`): SINGLE `a04`–`a07` and Kevin `r16_gates2`, `r16_quote_control`, `live_indiff` run directly from the tree (their candidate is the tree's `miners/` file), `r16_single_focused_unit.py`, MULTI `reproduce`/`unit-mislabel`, MIXED `probe.py` modes `f3`, `nopref`, `conflict-{x0,x1}-{current,control}`. `make_replays.py` generated the adapted copies by exact substitutions only (root from `ORO_PAIRED_ROOT`; the *current* slot reads the tree's `miners/` file instead of the `497a90f0` object; `62b7640`/`4520891` objects unchanged); original/adapted SHA-256 and diffs in `replay-origins-r16.json` (`replay-origins-r15.json` keeps the R15 origins). Every replay case now yields a record even without episodes, and per-case normalized console digests are reported. |
| Historical inventory | Imported, unmodified `../historical_replay.py` (R16 labels) and a run-start snapshot of `../historical_child.py`. Recorded in-process extensions (written to each manifest, the file itself is not edited): `R16_HELPERS` = `llib`, `tasks`, `x0drive`, `x1drive` (library modules with setup-only top levels, imported by 7/9/6/3 drivers; stems unique in the archive); `R16_EXCLUDED` = zero-score `collect_evidence.py` (live API collector) and `summarize_evidence.py` (aggregate writer); `EXTRA_ROOTS` = `notes/submissions/primary-v19-4520891/zero-score-analysis` (its archive root is passed to the child per invocation); `R16_ARGUMENT_SETS` = Kevin's R16 `review-mixed/fresh` selector drivers with current-candidate selectors only (`f_another`, `f_conflict_read`, `f_conflict_sweep`, `f_followup`: `x0:new`, `x1:new`; `f_nopref`: `x0|x1 × None|1|2`; `f_scalar`: `X0|X1 new`). |
| Restore declarations | Materialized, never executed: every `git_show <rev>:implementations/... "$HERE/<dest>"` line of Kevin's `restore_old_agents.sh` scripts and Anthony's three declared `45208916:miners/<family>/agent.py` objects (`restore_submitted.sh`, printed SHA-256 prefixes verified) are written from immutable Git objects into the adapted archive copy (identical in both trees; recorded under `restored_controls`). The child's runtime aliases for Kevin's declarations still apply unchanged. |
| Pin rules | `adaptation-rules.json`: all 18 R15 rules plus 3 R16 current-slot rules, one per helper: Anthony `single/llib.py` (only `S0cur`/`S1cur`; `S0sub` submitted pins stay), Anthony `r15-rerun/single/alib_v19_pins.py` (both slots current), Wesley round-20 `base7.py` (relaxed only while `SINGLE_TARGET_DIR` is unset). `not_relaxed` lists the remaining pinned helpers and reasons. |
| Console | `console.py` normalizes stdout (quarantine header, addresses, temp paths, timings). For console-only invocations a changed digest is categorized `console_only_same_outcome_console_changed` (adjudication required); equality never establishes success. |
| Trace roots | `notes/submissions` added (zero-score probes). |
| Storage | Historical raw files gzip at job end; test/replay raw traces/logs gzip after comparison (`raw-storage.json`); `compare.py` and `rawstore.py` read either form; recorded SHA-256 values are of uncompressed bytes. |
| Tags | R15 families retained; R16 families added: unsafe orders (Kevin SINGLE S-N5/S-N6 `r16_gates*`, `r16_quote_*`; Kevin MULTI N1/N2/N3 `gates/g1–g5`; Kevin MIXED X-N2 `f_conflict_*`; Wesley r14 F3 `r20_x3`/`r20_x4`), completion losses (Kevin MIXED N5 `f_another`, N6 `f_followup`, no-preference `f_nopref`/`nopref0/1`/Wesley `mixed_live_nopref`; Kevin SINGLE/MULTI live liveness; Anthony R16 live-shaped probes; Wesley q12 still lost), Anthony's M0 extra-question resource regression, and the zero-score probes as candidate-independent fixed controls. |

## Release commands (after the final sources are committed)

From `private/oro`; output directories must not exist.

```
ENV="PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0"
P=notes/six-candidate-r16-remediation/paired
FINAL=<final committed source commit>

# Test/replay comparison against the reviewed delivery (73beee99 bound to 497a90f0):
env $ENV python3 $P/run_paired.py $P/release-tests --current-commit $FINAL \
    --control-commit 73beee99 --control-artifact-commit 497a90f0 --replays all --workers 8 --shards-per-tree 4

# Historical corpus against the reviewed delivery:
env $ENV python3 $P/run_paired_historical.py $P/release-historical --current-commit $FINAL \
    --control-commit 73beee99 --control-artifact-commit 497a90f0 --workers 8 --timeout 300

# Optional additional historical comparator (62b7640, not the R16 control):
env $ENV python3 $P/run_paired_historical.py $P/release-historical-62b7640 --current-commit $FINAL \
    --control-commit 62b7640 --control-artifact-commit none --workers 8 --timeout 300

# Fidelity of the control side against R15 historical-release-2/current (same bytes as the R16 control):
python3 $P/analyze_historical.py $P/release-historical --output $P/release-historical-analysis.json
```

## Tracer/isolation fixes found by the null runs

* **Abandoned harness threads (tests-null-1).** Several harnesses run each agent
  in a daemon thread joined with a real-time watchdog (`r15_multi_worlds.run`,
  the R16 multi acceptance `h.run(..., watchdog=150)`, `r16_live_worlds.run_engine`).
  Under load a watchdog can expire; the abandoned thread keeps calling its proxy
  into a later test. R15's tracer attributed episodes by drain time, so 8
  `test_mixed_r3_remediation.py` nodes received a stray MULTI-alternate `view`
  episode (world with 26-28 calls) on one side. Fix (`paired_tracer.py`): a
  drained node's proxies are finalized; later calls on them, and new episodes
  opened by threads started during an earlier node (`Thread.start` records the
  scope), are recorded as `late_calls` with origin/current node, thread and
  action, reported and never compared. Unit-checked; 0 late calls since.
* **Concurrent roster children (tests-null-2).** The R16 W07 roster tests run
  up to 30 children in concurrent threads sharing a budget; totals were equal
  but first-call order (episode pairing) varied, giving 5 `resource_only_change`
  nodes. Fix (`compare.py`): when both sides have >=2 non-main-thread episodes,
  they are paired as an order-independent canonical multiset
  (`concurrent_nodes_sorted`, 90 nodes); re-comparing the stored null-2 records
  gives 20213/20213 identical (`tests-null-2-recompared.json`).
* **Symlinked notes module leak (tests-null-3).** `notes/` children were
  symlinks; `development_matrix.py` computes `ROOT = Path(__file__).resolve()
  .parents[2]`, which resolved to the real repository, so tests using it
  (`test_r11_incomplete_inventory_contract.py`, `test_specialization_matrix_contract.py`,
  `test_mixed_r11_remediation_finishing.py`) loaded the live working-tree
  `implementations/` on both sides; a concurrent edit produced "Source changed
  during import". Fix (`materialize.py`): non-adapted notes children are real
  directories of hardlinks (copies where `protected_hardlinks` forbids a link),
  so paths resolve inside each tree. The same leak affected these three files
  in the R15 paired gate (`../../six-candidate-r15-remediation/paired`).
* **Winner-source label.** The extra real-path winner guard now raises the
  snapshot child's own label, so `outcome()` classifies it as a blocked effect.

## R16 validation records

| Record | Result |
|---|---|
| tests-null-1 / -2 / -3 | Superseded diagnostic runs (findings above); raw records retained. |
| tests-null-4 | Final tooling, control and current both 73beee99, exclusions file in force (4 nodes, none executed): 20047 test nodes + 194 replay labels from 39 cases = 20241 records, 20762 episodes, all identical; 90 concurrent nodes multiset-paired; 0 late calls, 0 timeouts, 0 replay console changes; 1068 s. |
| determinism-tests-null-3-vs-4-{control,current}.json | Per side 20225/20241 identical; the 16 differing nodes are all `test_r11_incomplete_inventory_contract.py` and are exactly the fixed symlink leak (null-3 loaded the live working tree). |
| historical-null-1 / -2 | 947 invocations each: identical process outcomes, 780 traced (51762 episodes identical), 167 console-only same outcome, 0 timeouts at 300 s; 2410 s / 2449 s. |
| determinism-historical-null.json | 944/947 identical per side; 3 differ only by the winner-label fix (execution error -> blocked effect). |
| historical-null-2-analysis.json | All 785 invocations shared with R15 reproduce R15 historical-release-2/current (same bytes) in process outcome and every episode; 162 new R16 invocations. |
| historical-null-env-subset | The five Wesley round-20 live probes with recorded TARGETS: all traced and identical (276 episodes), 33 s. |
| historical-sensitivity-62b7640 | Control 73beee99 vs current 62b7640, 16 tagged R15/R16 invocations: 15 changed, 1 identical (r11 `exp1_tf6`, both stop); e.g. S-N1 two-unit `h1-r` orders (28 episodes), prohibitions (52), refusal approvals (8), MIXED-N5 picks (20), r11 `exp5` F1 losses (6), q12 both directions; 129 s. |
