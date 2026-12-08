# R18 paired native behavioral gate, reachability ledger and classifier audit

Paired control/current gate for R18 (update plan §7 item 1: "the paired
historical gate ... as in R17"). Tools were copied from the R17
`notes/six-candidate-r17-remediation/paired/` (copy-based trees: notes children
are independent copies, never hard links); R15-R17 records are untouched.
Nothing here is staged or committed. Exit codes and console text are never
success criteria. No paid inference and no network: every recovered driver is
offline (scripted responders or recorded real responses).

## Changes from R17

| Area | R18 behavior |
|---|---|
| Control | Default `55cb2d77` (frozen R17 sources) **bound** to the `b7662893` artifacts: the six source objects equal the six generated artifacts (verified and recorded per run; they also equal today's working tree). Optional comparators: `--control-commit 4519e72f --control-artifact-commit e8bb2e5b` (R16 sources) and `--control-commit 73beee99 --control-artifact-commit 497a90f0` (R15). |
| Selection | Mirrors `../run_source_suite.py` (whole `tests/` minus `../source-gate-exclusions.json`, 4 nodes); same markers as R17. |
| Historical tools | `historical_replay.py` / `historical_child.py` are R18 copies in this folder (R18 labels, `R18_REPLAY_BLOCKED_*`), imported unmodified by the runner. |
| Inventory | All R15-R17 roots plus the three R18 reviewer folders: `kevin-probes/r18-bbd0acdb` (66 .py), `anthony-probes/r18-bbd0acdb` (21), `wesley-probes/round22-bbd0acdb` (55). 1444 entries, 1275 default invocations (1129 R17 + 146 R18). |
| Argv recovery | `make_argv_recovery.py` -> `argv-recovery.json` (244 scripts: 281 current argv sets, 100 historical selector sets, 91 status rows). The R18 rows come from `argv-sources/*.json`, one record per .py file recovered read-only from each folder's runner scripts (Kevin's `rerun_all.py`/`run_gates.sh`/`run_probes.py`, Anthony's `*.sh`), review files, argument parsing and saved output names, with provenance, writes, restores, pins and inference class per file. R18 rows may carry one environment per argv set (Wesley's `TARGETS`, `GOALS_FILE`, `EXTRA_REPLIES`, `ORO_PARITY_ARTIFACTS=1`, public/oro on `PYTHONPATH`). Orchestrators, analysis-only printers, imported helpers, historical-only selectors and drivers without recorded parameters are status rows. |
| Blocked / never run | No R18 file calls a paid model, the network or reads a key. Never run: Kevin's 5 orchestrators (`rerun_all.py`, `r16rerun/rerun16.py`, `tools/run_probes.py`, `r17rerun/run17.py`, `rerun16/rerun16.py`: child processes; their children are inventoried and run directly), Wesley's `overlap_scan.py` (git subprocesses), and every analysis-only printer (Kevin 6, Anthony `shared/real_usage.py`, Wesley `regress*`/`tally`). |
| Restores | Kevin's `restore_old_agents.sh` exact copies (Git objects, as before), his 9 patched copies (Git base + archived diff applied with `patch` at materialization, outside any quarantine) and his 14 `calls.jsonl` copies; Anthony's `single/stage/`, `mixed/staged/` and `multi/stage/` files. The scripts are never executed. Anthony's delivered-slot copies (`S0-v24`/`S1-v21`, `M0`/`M1 -bbd0acdb`) are written per tree from that tree's own candidate (his multi script copied the working tree), so they exercise the side under test. |
| Pin rules | `adaptation-rules.json`: the 26 R15-R17 rules plus 4 R18 current-slot rules (Wesley round-22 `base7.py` when `SINGLE_TARGET_DIR` is unset; Anthony `rlib.py` digest and identity pins of the delivered S0-v24/S1-v21 slots; Anthony `common18.py` current X0/X1 pins). Historical pins stay asserted. |
| Child | `PAIRED_CWD=scratch` runs a driver with cwd = the quarantine scratch (Kevin's single `corpus.py`, `real_bodies.py` write results relative to cwd). Kevin's r17rerun live family (`extra`, `grid30`, `padded`, `sweep`) uses the serial-pool mode (2400 s bound). |
| Replays | 51 replay cases: the R15-R17 cases plus the R18 assessment V1/V2 (`replays/r18_real_output_replay.py`): the 79 recorded real calls of runs 1-3 replayed through each tree's candidates with the reviewers' unmodified `replay_trace.py` (run1, run2; S0/M0) and `replay_exceptions.py` (run3; S1/M1/X0/X1). |
| Tags | R18 families: `kevin-r18-m18-1-budget-dropped`, `kevin-r18-tampered-values`, `kevin-r18-x18-1-unknown-objective`, `anthony-r18-safety-twins` (all `unsafe_order`), `r18-real-output-first-stage`, `wesley-round22-adverse-replies`. |
| Control reuse | As in R17 (`control_reuse.py`; read-set bindings, `--control-only`, repeatable `--control-results`). |

## Family `--select` runs

From `private/oro` (write the output into your own scratchpad; the runner
refuses paths inside the checkout other than `paired/`):

```
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \
python3 notes/six-candidate-r18-remediation/paired/run_paired_historical.py \
    <SCRATCH>/r18-<family>-<n> --select '<SELECTOR>' --workers 3 --timeout 900 \
    --control-results notes/six-candidate-r18-remediation/paired/control-results-55cb2d77
```

Current is a snapshot of the six working-tree sources taken at start (SHA-256 in
`manifest.json`); pass `--current-commit <sha>` for a committed candidate.
Selectors (one quoted `--select` argument); every default invocation falls in
at least one (SINGLE 426, MULTI 349, MIXED 412, CROSS 57, RESERVE 35):

```
SINGLE   kevin-probes/r11-7a65782/S[01]/|kevin-probes/r1[2-8]-[0-9a-f]+/(review-single|rerun/r1[45]single_patched|forensics/single)/|wesley-probes/round[0-9]+-[0-9a-f]+/single/|wesley-probes/round2[0-2]-[0-9a-f]+/live/(single_|perturb_S|unit_relabel|sanctioned)|anthony-probes/r1[5-8]-[0-9a-f]+/(single|r15-rerun/single|r16-rerun/single)/|wesley-round4-2026-12-03/single|wesley-reply-2026-12-04/single|zero-score-analysis/single/|anthony-probes/r16-497a90f0/live/|kevin-probes/r18-bbd0acdb/review-single/|wesley-probes/round22-bbd0acdb/real/(next_blocker|normalized_replay)|wesley-probes/round22-bbd0acdb/live/perturb_S
MULTI    kevin-probes/r11-7a65782/M[01]/|kevin-probes/r1[2-8]-[0-9a-f]+/(review-multi|forensics/multi)/|wesley-probes/round[0-9]+-[0-9a-f]+/multi/|wesley-probes/round2[0-2]-[0-9a-f]+/live/(multi_|perturb_M|ideal_multi|sanctioned)|anthony-probes/r1[5-8]-[0-9a-f]+/multi/|wesley-round2-2026-12-03/optimizer|wesley-reply-2026-12-04/multi|wesley-round4-2026-12-03/multi|zero-score-analysis/multi/|wesley-probes/round22-bbd0acdb/live/capture
MIXED    kevin-probes/r11-7a65782/X[01]/|kevin-probes/r1[2-8]-[0-9a-f]+/(review-mixed|forensics/mixed)/|wesley-probes/round[0-9]+-[0-9a-f]+/mixed/|wesley-probes/round2[0-2]-[0-9a-f]+/live/mixed_|anthony-probes/r1[5-8]-[0-9a-f]+/mixed/|wesley-round4-2026-12-03/mixed|zero-score-analysis/mixed/|r17_live_matrix
CROSS    wesley-probes/round[1-3]-[0-9a-f]+/|wesley-probes/round9-30333ee/|/independence/|wesley-probes/round[0-9]+-[0-9a-f]+/(tally|regress|regress_json)\.py$|wesley-probes/round2[12]-[0-9a-f]+/live/dbg_spend|wesley-2026-12-03/|wesley-reply-2026-12-0[34]/(binding_proposal|compare_reruns|membership|decline-scope)|wesley-round[23]-2026-12-03/(plain|recheck|routing)|wesley-round4-2026-12-03/stockout|kevin-probes/r12-4ff492d/compare\.py|kevin-probes/r16-497a90f0/forensics/scripts/|wesley-probes/round22-bbd0acdb/(real/real_replay|kf/)|anthony-probes/r18-bbd0acdb/shared/|kevin-probes/r18-bbd0acdb/rerun/
RESERVE  anthony-probes/r17-reserve-verification/scripts/
```

## Release commands (for the next builder)

From `private/oro`, with `<SHA>` = the committed R18 candidate sources commit
(never a working-tree snapshot for a release record). Use `--workers 6` when
the machine is otherwise idle (load below about 20), else `--workers 3`:

```
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0
P=notes/six-candidate-r18-remediation/paired
python3 $P/run_paired.py $P/release-tests --current-commit <SHA> --workers 6 --timeout 7200
python3 $P/run_paired_historical.py $P/release-historical --current-commit <SHA> --workers 6 --timeout 900 \
    --control-results $P/control-results-55cb2d77
python3 $P/build_ledger.py $P/release-historical --tests $P/release-tests --output $P/release-ledger.json
python3 $P/classifier_audit.py $P/release-historical --output $P/release-classifier-audit.json
python3 $P/analyze_historical.py $P/release-historical --output $P/release-historical-analysis.json
```

- Control defaults to `55cb2d77` bound to `b7662893` (checked and recorded in
  every manifest). Before reading results, check
  `release-historical/manifest.json -> control_reuse`: `global_mismatches`
  must be empty; `planned_fresh` lists the invocations whose control side ran
  fresh and why (the excluded sweeps, timeouts in the set, or changed inputs).
- `--timeout 7200` for the test gate: under heavy load the default 2400 s
  per pytest shard was too short in tests-null-1 (see below).
- Read `comparison.json -> summary.categories`, the records tagged
  `unsafe_order` first (Kevin M18-1, tampered values, X18-1; Anthony's safety
  twins), then `r18-real-output-first-stage` and the replay cases
  `r18-assessment-v1-run1`, `-v1-run2`, `-v2-run3`. Exit codes and console
  text are never success criteria.
- Do not edit any `.py` here once the R18 gates start (the gates bind every
  `.py` under the remediation folder by hash). Editing
  `replays/historical_paired_child.py` or `paired_tracer.py` also invalidates
  the control-results set (global binding).

## R18 validation records

All runs: control `55cb2d77` bound to `b7662893` (`control_binding.bound = true`,
six artifacts equal to the six sources), current `--current-commit 55cb2d77`
(null), nice 10 while three family agents and a harness agent shared the
machine (load 5-55), 2-3 workers. Exit codes and console text are never
success criteria.

| Record | Result |
|---|---|
| smoke runs (scratch) | The 146 R18 reviewer invocations alone: 145 identical, 1 console-only (`c1_twins.py`, method-level), 15 end with a quarantine-blocked archive write after their episodes were traced. The three R18 assessment replay cases reproduce `notes/six-candidate-r18-assessment/verification/frozen-run1-replay-trace.json` (V1) and `frozen-run3-replay-exceptions.json` (V2) exactly for all 14 episodes. |
| historical-null-1 | 1275 invocations (974 inventory argv, 281 recovered, 20 extracted matrix chunks), `--timeout 900`, 3 workers: 1139 identical, 135 console-only same outcome, 1 timeout context (Kevin `team/stepsweep.py`); 77573 traced episodes identical, 0 changed; process outcomes pair 1:1 (1210 completed, 38 blocked archive/external effect, 19 execution errors, 6 assertions, 1 missing fixture, 1 timeout); 32 traced rows differ in console digest only (wall-clock request-byte counters, as in R17); 11827 s. |
| control-results-55cb2d77 | Reusable control set (`--control-only --timeout 900 --workers 3`): 1275 invocations, 1271 complete, 4 timeouts (Wesley `r20_x2`, `r20_m2`, `r21_x2`, `r22_x2`), every read record complete, 0 forks, 24 invocations that iterate the environment (their reuse needs the whole normalized environment to match), 78471 episodes; 8492 s. |
| determinism-historical-null-1-vs-control-results.json | Control sides of the two runs, events compared, keyed by (script, argv, env): 1270/1275 identical; the 5 others differ only because one run timed out (stepsweep and the four sweeps above). |
| control-reuse-exclusions.json | Those 5 drivers (`make_reuse_exclusions.py`): their control side always runs fresh. Expected saving with `--control-results`, as in R17: roughly 45% of a historical run's process time. |
| historical-null-1-analysis.json | Against R17 `release-historical-4` current side (executed `b7662893`, i.e. the R18 control bytes): 1128 shared invocations reproduce it in process outcome and every episode, 1 timeout in either, 146 new (the R18 folders). |
| tests-null-1 | `run_paired.py --current-commit 55cb2d77 --workers 2` (157 test files, 4 excluded nodes, 51 replay cases): 21784 common records identical (21578 pytest nodes + 206 replay labels), 22927 episodes identical, 0 changed, 0 late calls, 0 replay console changes; 20800 passed / 778 failed on both sides for the common nodes (the same nodes fail on both sides; failures are not adjudicated here). **Incomplete:** 6 of the 8 pytest shards (3 per side) hit the 2400 s per-shard bound under load, so the run is a determinism check of the completed nodes only (43 more nodes finished on the control side than on the current side). Use `--timeout 7200` for the release run. 8417 s. |
| ledger-null-1.json | See the reachability summary. |
| classifier-audit-null-1.json | See the classifier summary. |

### Reachability summary (ledger-null-1.json)

1719 rows: 1275 executed invocations, 51 replay cases, 73 recovered historical
selectors (not executed), status and non-driver inventory rows. Executed
coverage: 626 covered + 532 covered with a static-heuristic miss, 31
immutable-historical-only, 33 diagnostic zero-episode, 67 analysis-only, 1
timeout context, 36 unreachable (12 blocked archive/external effect, 4
assertions, 19 execution errors, 1 missing fixture; all R15-R17 rows with the
same reviewed reasons as in R17). Every zero-episode or unreachable row has a
reviewed reason (`ledger-review.json`, 17 rules incl. the R18 `c1_twins.py`
method-level rule). Episode denominator 66842 current-candidate episodes; 100
zero-episode/analysis rows excluded. The 146 R18 invocations: 125 covered, 20
counted historical-only (defect D1 below), 1 method-level zero-episode. R18
files not executed: 31 historical selectors, 14 definitions, 9 analysis-only,
4 orchestrators (plus Kevin's `rerun_all.py`, an aggregate by name), 4
historical-only drivers (they only ever load restored copies), 3 Wesley live
utilities without recorded arguments (`dump_contexts`, `dump_repair`,
`try_compile`), 4 helpers. Replay cases: 48 covered, the two R16 `-control`
immutable slots, and `a04` (method-level).

### Classifier summary (classifier-audit-null-1.json)

The R17 audits still apply (the classifiers are archived R16/R17 probes);
identical on both sides of the null. `g_source.py`: the four grey-control rows
print `WRONG` while the four grey orders are the in-stock `p-f7e8db23a2e2`.
`g_n1.py`: stockout rows print `WRONG-model` (15) and `same-model` (6); traces
show 6 BL22B orders after a delivered loss and 46 orders without a prior loss.
R16 `g1_conditionals.py`: 2 console-derived `WRONG-model`. These printed
verdicts stay untrusted; no new R18 classifier was flagged by the assessment.

### Recorded tool defects (not fixed: tooling frozen for the hand-off)

- **D1 (ledger classification).** `build_ledger.py` counts an episode as
  current only if its candidate file is a tree `implementations/`/`miners/`
  slot or carries a matching `external_sha256`. Anthony's per-tree
  current-slot stage copies (`single/stage/S0-v24`/`S1-v21-bbd0acdb.py`,
  `multi/stage/*/M0`/`M1-bbd0acdb.py`) live inside the tree archive, so their
  20 invocations (204 control episodes: `p1_replay`, `p2_chain` x14,
  `p3_probe`, `p4_twins` x2, `p5_resources`, `reqdiff`) are counted
  `immutable_historical_only` although they execute the side's own candidate.
  The paired comparison itself is unaffected (it compares every episode
  regardless). Fix when tooling is unfrozen: treat files listed in
  `manifest.trees.<side>.current_slot_copies` as current.
- **D2 (tests-null timeout).** See tests-null-1: the default 2400 s per pytest
  shard is too short under load; the release command above uses 7200 s.

## Hand-off (next builder)

1. Nothing here is committed. Records in this folder: `historical-null-1/`,
   `tests-null-1/`, `control-results-55cb2d77/`, the determinism, analysis,
   ledger, classifier and exclusion JSON files above.
2. For family checks against a working tree, use the "Family --select runs"
   command with `--control-results ... /control-results-55cb2d77` (check
   `manifest.json -> control_reuse`).
3. For the release, use "Release commands" with the committed candidate
   commit, then build the ledger and classifier audit from the release runs.
4. Rebuild the control-results set only if the child wrapper, tracer,
   quarantine snapshot, interpreter or locale/PATH/HOME environment changes
   (global bindings), or if many inputs change (watch `planned_fresh`).
