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
