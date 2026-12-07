# R17 paired native behavioral gate, reachability ledger and classifier audit

Implements update-plan §7 items 1 and 4 for R17 and the assessment's
"Historical-gate coverage correction". Tools were copied from the committed
`notes/six-candidate-r16-remediation/paired/` (root's copy-based materializer:
notes children are independent copies, never hard links); R15/R16 records are
untouched. Nothing here is staged or committed; exit codes and console text are
never success criteria.

## Changes from R16

| Area | R17 behavior |
|---|---|
| Control | Default `4519e72f` (R16 final sources) **bound** to `e8bb2e5b` artifacts; the six source objects must equal the six generated artifacts (verified and recorded per run). Optional comparators: `--control-commit 73beee99 --control-artifact-commit 497a90f0`, `--control-commit 62b7640 --control-artifact-commit none`. |
| Selection | Mirrors `../run_source_suite.py` (whole `tests/` minus `../source-gate-exclusions.json`, deselected per shard); selection markers checked, runner/exclusions hashes recorded. |
| Historical inventory | Imported, unmodified `../historical_replay.py` (R17 labels). Recorded in-process extensions: helpers (R16 `llib`, `tasks`, `x0drive`, `x1drive`; R17 `hlib`, `live_world`, library modules with setup-only top levels), zero-score collector/aggregate exclusions, extra roots (zero-score analysis, `notes/six-candidate-r17-assessment`), recovered argv (`argv-recovery.json`), `TARGETS` environment sets (Wesley rounds 20-21 live drivers incl. `unit_relabel.py`), and the extracted matrix entrypoint. |
| Argv recovery | `make_argv_recovery.py` -> `argv-recovery.json` (102 scripts: 135 current argv sets, 42 historical selector sets, 52 explicit status rows; provenance per row). Anthony's R17 reserve-verification reproductions (commit 37c1f1cb) take one argv set per line of his `scripts/run_all.sh` (`$B/control`, `$B/current` -> `{root}`, labels as written; 35 sets) with the saved output of each set; his four `show*.py` printers are analysis-only. The 11 legacy Kevin R15 MIXED drivers use Kevin's own `r17-e8bb2e5b/rerun_all.py` SPECIAL table (their `v18`/`v16` selectors alias the current file through `common0`/`common1`); R16/R17 `fresh` drivers, team drivers (`run_team` ENGINE REGIME, `run_para`, `run_vocab`, `teamlive` regimes from `runall.sh`), `p_appr17`, Wesley `sanctioned`/`ideal_multi_live`/`perturb_*` and Anthony `money_gate` use their parsers, usage docstrings and saved output names. Selectors of immutable old/submitted copies are recorded as historical rows and executed only with `--include-historical-selectors`. Rows without recoverable or meaningful argv carry an explicit status and reason. |
| Blocked utilities | Kevin `live/matrix.py` (R16) and `live16/matrix.py` (R17) spawn `one.py` per configuration: never run. `replays/r17_live_matrix.py` executes only their literal configuration-building statements (side-effect check, SHA-256 printed) and runs `one.py`'s unmodified body in-process per configuration under tracing (chunked). `liveness/cmp.py` is analysis-only (diffs saved rerun outputs, writes into the archive): never run; its case parameters are the traced historical rows of the drivers it compares. |
| R17 assessment | `single/replay.py` and `mixed/replay-wrapper.py` run as replay cases in the test/replay gate (`replay-origins-r17.json`: the SINGLE copy reads the tree's candidate for its current slot; the MIXED wrapper needs only argv). Since paired-final-3 the SINGLE copy's defect-reproduction assertions are recorded, not raised: each assertion on an engine outcome (run completed, compiled, order count, world steps, source-cap exceedance, first charge, harness verdict, order presence, declines) becomes an `assessment_expectation` entry `{expected, observed, met}` on its row with a per-row `assessment_expectations_met` flag, so every case runs for every slot and all 76 rows are written; fixture preconditions (`"38 steps"`, `"405 US cents"` in the query) and the compiled-contract shape check remain asserts. Unmet rows are printed as `ASSESSMENT-EXPECTATION-NOT-MET` lines (the console is unchanged when all are met). The original assertion text is in the recorded origin diff. `make_replays.py` is unchanged and reproduces only the current-slot substitutions; `replay-origins-r17.json` records all nine substitution pairs, which reproduce the file exactly. |
| Pin rules | `adaptation-rules.json`: all 21 R15/R16 rules plus 4 R17 current-slot rules (Anthony `hlib.py` unless `HLIB_OLD=1`, Anthony `llib_v21_pins.py` current slots only, Anthony R17 `single/r15/alib.py`, Wesley round-21 `base7.py` while `SINGLE_TARGET_DIR` is unset). Old/submitted/historical pins remain asserted. |
| Restores | Kevin `restore_old_agents.sh` declarations, Anthony's R16 `restore_submitted.sh` and R17 `restore_controls.sh` objects are materialized from immutable Git objects (never executed). |
| Tracer | Per environment call `events` markers (event-like keys/kinds, stock/loss/price words) recorded and compared (`env_events`). The historical child now also emits episodes grouped by `tracer.mark()`. The winner-source label is read from the child snapshot. |
| Ledger | `build_ledger.py` (see below). |
| Classifier audit | `classifier_audit.py` (see below). |

## Reachability ledger (§7.1)

`build_ledger.py HISTORICAL_RUN --tests TESTS_RUN --output ledger.json` writes
one row per non-driver inventory entry, per executed historical invocation, per
recovered-but-unexecuted historical selector or recorded status, and per replay
case, with: intended-case evidence (saved reviewer outputs matched to the argv,
result-line counts, explicit case ids for JSON lines), expected candidate
references (labelled heuristic), invocation argv/env and provenance, expected
reachability, observed reachability per side (process outcome, timeout, trace
status, current-candidate vs historical-candidate episodes; a candidate is
*current* if its file is a tree slot or its bytes equal one of the side's six
sources) and a coverage status (`covered`, `immutable_historical_only`,
`diagnostic_zero_episode`, `analysis_only`, `unreachable:<outcome>`,
`timeout_context`, `not_executed:<status>`). Zero-episode and analysis-only
rows never enter the episode denominator. `ledger-review.json` records reviewed
reasons for zero-episode and unreachable rows.

## Classifier audit (§7.1)

`classifier_audit.py HISTORICAL_RUN --output classifier-audit.json` audits
Kevin's `g_source.py` grey-stock control (exact SKU and stock), `g_n1.py` and
R16 `g1_conditionals.py` (actual model by SKU and real loss delivery before the
order) and re-derives their outcomes from traced episodes. The probes' own
printed verdicts are recorded per side and split into trusted and untrusted
rows (`printed_verdicts_recorded_untrusted`); untrusted rows are never counted
as correct or incorrect.

## Ready for family --select runs

The historical tool is ready for family-level regression checks against a
working tree. From `private/oro`:

```
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \
python3 notes/six-candidate-r17-remediation/paired/run_paired_historical.py \
    <YOUR_SCRATCHPAD>/r17-<family>-<n> --select '<SELECTOR>' --workers 3 --timeout 300
```

* **Control** defaults to `4519e72f` bound to the `e8bb2e5b` artifacts (checked and
  recorded). **Current** is a snapshot of the six working-tree sources taken at
  start (all six files, including other families' in-progress edits; their
  SHA-256 values are in `manifest.json`). Use `--current-commit <sha>` for a
  committed candidate.
* **Output**: a new directory in *your own scratchpad* (the runner refuses
  paths inside the checkout other than `paired/`, which is reserved for release
  records, and refuses an existing directory). The two trees (~2.3 GB) are built
  beside the output and deleted at the end (`--keep-trees` keeps them).
* Keep `--workers 3` while the repair agents share the machine.
* Once `control-results-4519e72f/comparison.json` exists, add
  `--control-results notes/six-candidate-r17-remediation/paired/control-results-4519e72f`
  to run only the current side wherever the strict bindings hold (see
  "Control-side reuse" below; roughly halves the work).

| Selector | Invocations | Measured wall time at 3 workers* |
|---|---:|---:|
| SINGLE | 358 | ~27 min |
| MULTI | 311 | ~96 min |
| MIXED | 375 | ~109 min |
| CROSS (multi-family/early bundles, tally/regress, independence) | 52 | ~2 min |
| RECOVERED16 (the 16 recovered Kevin MIXED argv drivers + extracted matrix) | 40 | ~6 min |
| RESERVE (Anthony's R17 reserve-verification reproductions, 5 drivers) | 35 | measured in `control-results-4519e72f-reserve` |

*From per-invocation times of `historical-null-2`, measured under heavy machine
load (pessimistic); add ~2 min for materialization. For quick iteration select a
tag family or a single review round, then run the full family selector.

Selectors (pass as one quoted `--select` argument):

```
SINGLE      kevin-probes/r11-7a65782/S[01]/|kevin-probes/r1[2-7]-[0-9a-f]+/(review-single|rerun/r1[45]single_patched|forensics/single)/|wesley-probes/round[0-9]+-[0-9a-f]+/single/|wesley-probes/round2[01]-[0-9a-f]+/live/(single_|perturb_S|unit_relabel|sanctioned)|anthony-probes/r1[5-7]-[0-9a-f]+/(single|r15-rerun/single|r16-rerun/single)/|wesley-round4-2026-12-03/single|wesley-reply-2026-12-04/single|zero-score-analysis/single/|anthony-probes/r16-497a90f0/live/
MULTI       kevin-probes/r11-7a65782/M[01]/|kevin-probes/r1[2-7]-[0-9a-f]+/(review-multi|forensics/multi)/|wesley-probes/round[0-9]+-[0-9a-f]+/multi/|wesley-probes/round2[01]-[0-9a-f]+/live/(multi_|perturb_M|ideal_multi|sanctioned)|anthony-probes/r1[5-7]-[0-9a-f]+/multi/|wesley-round2-2026-12-03/optimizer|wesley-reply-2026-12-04/multi|wesley-round4-2026-12-03/multi|zero-score-analysis/multi/
MIXED       kevin-probes/r11-7a65782/X[01]/|kevin-probes/r1[2-7]-[0-9a-f]+/(review-mixed|forensics/mixed)/|wesley-probes/round[0-9]+-[0-9a-f]+/mixed/|wesley-probes/round2[01]-[0-9a-f]+/live/mixed_|anthony-probes/r1[5-7]-[0-9a-f]+/mixed/|wesley-round4-2026-12-03/mixed|zero-score-analysis/mixed/|r17_live_matrix
CROSS       wesley-probes/round[1-3]-[0-9a-f]+/|wesley-probes/round9-30333ee/|/independence/|wesley-probes/round[0-9]+-[0-9a-f]+/(tally|regress|regress_json)\.py$|wesley-probes/round21-e8bb2e5b/live/dbg_spend|wesley-2026-12-03/|wesley-reply-2026-12-0[34]/(binding_proposal|compare_reruns|membership|decline-scope)|wesley-round[23]-2026-12-03/(plain|recheck|routing)|wesley-round4-2026-12-03/stockout|kevin-probes/r12-4ff492d/compare\.py|kevin-probes/r16-497a90f0/forensics/scripts/
RECOVERED16 kevin-probes/r15-62b7640/review-mixed/(p0_events_search|p_another|p_appr|p_bool|p_conflict|p_money|p_refuse|p_trig|p_trig2|s0_sweeps|s1_sweeps)\.py$|kevin-probes/r16-497a90f0/review-mixed/live/|r17_live_matrix
RESERVE     anthony-probes/r17-reserve-verification/scripts/
```

Every inventory invocation falls in SINGLE, MULTI, MIXED, CROSS or RESERVE
(Wesley's `live/sanctioned.py` exercises both SINGLE and MULTI and is in both).
RESERVE is Anthony's R17 reserve verification (commit 37c1f1cb): `s1_repro`
(item 1, S1), `m1_refine_repro` (item 2, M1), `reply_failure_repro` (item 3,
M1; M0 extra), `m0_repro` (items 4(a)/4(b), M0) and `m0_page_repro` (item
4(b), M0; M1 extra). Items 3 and 4(b) are adopted for R17 (tag
`anthony-r17-reserve-verification-adopted`); changed rows for items 1, 2 and
4(a) are expected D.1-scope behaviour and non-blocking unless they show a wrong
order (tag `anthony-r17-reserve-verification-d1-scope`; the ledger rows carry
`item` and `adjudication_scope`). Run RESERVE with `--timeout 900` (his
`run_all.sh` bound). The
16 recovered Kevin MIXED drivers are the eleven `r15-62b7640/review-mixed`
drivers (argv from Kevin's own `r17-e8bb2e5b/rerun_all.py` SPECIAL table) and
the five `r16-497a90f0/review-mixed/live/` drivers (`nopref0` with `x0`;
`one`/`try0`/`try0v`/`try1` and `matrix` via the extracted
`paired_replays/r17_live_matrix.py` entrypoint, 10 chunks of the 90
configurations per round). Tag families (unsafe-order, completion-loss,
classifier-untrusted, recovered) are in `TAGS` in the runner; each record lists
its tags.

Reading results: `comparison.json` -> `summary.categories` and per-record
`category`, `tags`, both sides' process outcome and episode counts; `changed`
records carry the episode differences (order/target/quantity/payable,
dialogue, resources, events). Then, optionally:

```
python3 notes/six-candidate-r17-remediation/paired/build_ledger.py <run> --output <scratch>/ledger.json
python3 notes/six-candidate-r17-remediation/paired/classifier_audit.py <run> --output <scratch>/classifier-audit.json
```

Zero-episode and console-only rows are never safety evidence. Under load, the
Wesley round 16-21 `x2_dishonest_labels`/`x4_nominal_variants` sweeps can hit
the 300 s bound (`timeout_or_incomplete_trace_context`); use `--timeout 900` for
full MIXED/MULTI runs if they matter. The five multiprocessing drivers run
serially with a 2400 s bound. Do not pass `--include-historical-selectors` for
family checks (those rows run immutable old copies only).

## Control-side reuse (`--control-only`, `--control-results`)

Every historical run (and every R17 family `--select` run with this tool) now
records, per side and invocation, what the child process actually read:
`<stem>.reads.json.gz` lists files opened for reading (SHA-256), directory
listings (digest of sorted names), stat/existence probes (kind and size) and
environment variables (value digests only, never values), with paths
normalized to `tree:` / `public:` / `abs:` (run scratch, trace and output files
are run products, not inputs). `control_reuse.py` defines the bindings.

* `--control-only` runs only the control side (4519e72f bound to e8bb2e5b):
  a reusable control result set (`category: control_only`).
* `--control-results RUN` reuses RUN's control side per invocation. Global
  bindings (control commit, artifact binding, six control source digests,
  child wrapper/tracer/quarantine-snapshot digests, read-record format,
  interpreter version/path/SHA-256, locale/TZ/PATH/HOME/Python-flag
  environment digests, ORO_PARITY_ARTIFACTS) must all be equal, else no
  invocation is reused. Per invocation the key (script, argv, job
  environment), original and executed driver digests must be equal; the
  source control side must have completed with a complete trace within the
  new effective timeout, with a complete read record and no fork; the driver
  must not be listed in `control-reuse-exclusions.json` (drivers that timed out
  or were not reproducible in the R17 null runs: the seven Wesley round 16-21
  `x2`/`x4`/`m2` sweeps); and every recorded read and environment variable
  must have the same state in the new control tree. Any failed check runs that
  control side fresh. Timeouts are never reused; reused records are never
  reused again (no chains).
* Records: `manifest.json` -> `control_reuse` (source run, source
  manifest/comparison SHA-256, exclusions SHA-256, the global bindings, any
  global mismatches, planned reuse and fresh counts by reason); each record's
  `sides.control.reuse` is either `{reused: true, source_run, source_index,
  source_elapsed_seconds}` or `{reused: false, reason}`; reused raw files are
  copied (byte-identical, digests re-checked) into this run's `control/`;
  process outcome and console digest are recomputed from the copied raw
  output; `comparison.json` -> `control_reuse` totals.
* Import-system directory listings (FileFinder caches) are bound only on the
  entries whose name matches a component of a module name the invocation
  imported, so new unrelated files in `tests/` do not invalidate drivers that
  import test worlds; every other listing is bound in full.

Reusable control set: `control-results-4519e72f/` (`--control-only --timeout
900 --workers 3`, nice 10; 1103 invocations: the null-2 1094 plus nine
`anthony-probes/r17-reserve-verification/scripts/` jobs without argv, which are
superseded by the RESERVE supplement below). Completed 2026-12-07 in 3815 s:
0 timeouts, 1103 complete read records, 0 forks, 24 invocations that iterate
the environment (their reuse requires the whole normalized environment to
match), 69064 control episodes. Validation (events compared,
`determinism-null-2-vs-control-results.json`): 1094 invocations in common with
`historical-null-2`, 1087 identical, 7 differing only because null-2 timed out
at 300 s (the seven sweeps); against `historical-null-3-changed` (900 s) all
43 common invocations including those seven are identical
(`determinism-null-3-changed-vs-control-results.json`). Use it with:

```
... run_paired_historical.py <scratch>/r17-<family>-<n> --select '<SELECTOR>' --workers 3 \
    --control-results notes/six-candidate-r17-remediation/paired/control-results-4519e72f \
    --control-results notes/six-candidate-r17-remediation/paired/control-results-4519e72f-reserve
```

`--control-results` is repeatable: each source must pass the global bindings
on its own (a failing source is skipped and listed with its mismatches), and
for each invocation the first source holding its key is the only candidate.
`control-results-4519e72f-reserve/` is the supplement for the 35 RESERVE
invocations recovered after the main set started (`--control-only --timeout
900 --workers 2 --select 'anthony-probes/r17-reserve-verification/scripts/'`).

Check `manifest.json -> control_reuse.global_mismatches` (must be empty) and
`planned_reuse` / `planned_fresh` at start. Expected saving, from null-2
per-invocation times: control process time that can be reused is 45% of a full
run's process time (SINGLE 50%, MULTI 48%, MIXED 41%, CROSS 49%, RECOVERED16
50%; MIXED is lower because the seven excluded sweeps are long). Invocations
whose recorded inputs changed since the set was built (e.g. an edited test
world or new review evidence in a listed folder) run their control side fresh.

Reuse validation (scratch runs): a 13-invocation control-only set reused for
11 invocations (2 source timeouts ran fresh), all comparisons identical or
same-outcome; a copy of that set with one recorded read digest altered ran
exactly that invocation fresh (`input_changed:opened:tree:...a1_table.py`) and
reused the other; a 4-invocation set with import-listing binding was reused
4/4 (including a Wesley live driver that imports test worlds); a unit check
of the import-listing state is unchanged by a new unrelated `test_*.py` and
changed by a file that would shadow an imported name; a run with `TZ=UTC` was refused globally
(`c_environment`) and ran fresh. Control sides recorded by the new child
(read recording on) are identical to `historical-null-2` control sides for all
15 completed common invocations (events compared).

## Release commands

From `private/oro`, once the repair agents have finished (use `--workers 6` for
both runs unless the load average is still above 20, then `--workers 3`):

```
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0
P=notes/six-candidate-r17-remediation/paired
python3 $P/run_paired.py $P/release-tests --current-commit <SHA> --workers 6
python3 $P/run_paired_historical.py $P/release-historical --current-commit <SHA> --workers 6 --timeout 900 \
    --control-results $P/control-results-4519e72f --control-results $P/control-results-4519e72f-reserve
python3 $P/build_ledger.py $P/release-historical --tests $P/release-tests --output $P/release-ledger.json
python3 $P/classifier_audit.py $P/release-historical --output $P/release-classifier-audit.json
```

`--timeout 900` lets the seven Wesley sweeps complete (they exceed 300 s under
load). Check `release-historical/manifest.json -> control_reuse` before reading
results (empty `global_mismatches`; `planned_fresh` reasons).

## R17 validation records

Control `4519e72f` bound to `e8bb2e5b` in every run: all six artifact files equal
the six control sources (`control_binding.bound = true`, per-file SHA-256 in each
`manifest.json`).

| Record | Result |
|---|---|
| tests-null-1 | Control and current both `4519e72f`, HEAD `dd33abab` (135 test files): 21742 pytest nodes + 203 replay labels = 21945 records, 22854 episodes, all identical; 568 failed on both sides (prospective R17 acceptance); 0 late calls, 0 replay console changes. |
| tests-null-2 | Same, HEAD `40d35efe` with the R17 acceptance files present in the working tree before their freeze commits `dd18a844`/`f12b639b` (138 test files, 4 excluded nodes none executed, 48 replay cases): 23104 pytest nodes + 203 replay labels = 23307 records, 24413 episodes, all identical; 22069 passed / 1035 failed on both sides; 122 concurrent nodes multiset-paired; 0 late calls; 1861 s. |
| determinism-tests-null-1-vs-2-{control,current}.json | Per side, keyed by node id with `--ignore-events`: 21945 common records identical (22854 episodes), 0 changed; 1362 nodes exist only in null-2 (test files added to the tree between the runs). |
| historical-null-1 / -2 | 1094 invocations each (1074 inventory/recovered + 20 extracted matrix chunks); null-2: 953 identical, 134 console-only same outcome, 7 timeout context (Wesley round 16-21 `x2`/`x4`/`m2` sweeps at 300 s under load); 66016 traced episodes identical; 34 traced rows differ in console digest only (wall-clock-dependent request-byte counters printed by cost/matrix probes, and the timeout rows' truncation); 3126 s / 5315 s under heavy machine load. |
| determinism-historical-null-1-vs-2.json | Keyed by (script, argv, env) with `--ignore-events`: control 1056 identical + 7 timing-dependent timeouts, current 1057 + 6; rows only in one run are rows whose execution changed between the two tooling versions (serial-pool, `{scratch}`, `PYTHONPATH+`, extracted matrix) and are re-checked below. |
| historical-null-2-analysis.json | Against R16 `release-historical-2` current side (also `4519e72f`): 892 shared invocations reproduce the R16 record in process outcome and every episode, 4 timeout in either, 198 new R17 invocations. |
| historical-null-3-changed | The 43 invocations whose execution changed between tooling versions or that timed out in null-2 (serial-pool drivers, Wesley round 20/21 `live/`, the seven `x2`/`x4`/`m2` sweeps), `--timeout 900`, 3 workers: 43 identical, 8859 episodes identical, 0 timeouts; 3724 s. |
| determinism-historical-null-2-vs-3-changed.json | 43 common: control 36 identical + 7, current 37 + 6; every difference is a null-2 300 s timeout that completed at 900 s (`timing_dependent_timeout_or_incomplete`). These seven sweeps are the only entries of `control-reuse-exclusions.json`. |
| historical-sensitivity-73beee99 | Control `4519e72f` vs current `73beee99` (R16 control), 183 invocations (R17-round drivers of all three reviewers, the R17 assessment drivers, RECOVERED16 incl. the 20 matrix chunks; the long sweeps excluded): 118 changed, 1 console-only outcome change (`p10_heldout_gates.py` completes on 4519e72f, execution error on 73beee99), 2 console-only console changes, 43 identical, 18 console-only same, 1 timeout. Episodes: 6583 identical, 1576 target/quantity/payable changes, 1335 lost completions, 178 new orders, 893 resource-only. By family: SINGLE 13/36 changed, MULTI 29/48, MIXED 77/97, RECOVERED16 34/40 (all 20 matrix chunks). 5059 s at nice +15. |
| tests-sensitivity-73beee99 | Same commits, the ten R16 acceptance files plus the 25 R16/R17 replay cases: control passes all 2599 nodes, current fails 938; 1321 nodes changed, 221 outcome-only; episodes 1828 identical, 633 lost completions, 487 target/quantity/payable, 241 new orders, 379 resource-only, 92 episode-set; 20 of 25 replay cases changed (unchanged: the two `-control` immutable slots, `a04` (zero-episode), `a06`, R17 `search`); the R17 SINGLE assessment replay's own assertion fires on 73beee99 (recorded replay error). |
| control-results-4519e72f-reserve | Control-only, the 35 RESERVE invocations (`--timeout 900`, 2 workers, nice 10): all 35 completed with traced episodes (125 current-candidate episodes), 52 s. The 20 control-labelled runs reproduce Anthony's saved `outputs/*.jsonl` row for row (all fields except his runs' file paths; his S1 outputs predate the later `catalog` field, absent from his rows). |
| ledger-reserve-control.json | Ledger of that set: 32 covered, 3 `immutable_historical_only` (the `gate=reserve` rows trace Anthony's counterfactual copy written to scratch, not a tree candidate), 4 `show*.py` analysis-only, `candidate_tests_full.py` a definition file; rows carry `item`, `adjudication_scope`, tags and each argv set's saved output. |
| control-results-4519e72f | Reusable control set (see "Control-side reuse"): 1103 control-only invocations, 0 timeouts at 900 s, 3815 s; vs null-2 1087/1094 identical (7 = null-2 timeouts), vs null-3-changed 43/43 identical. |
| ledger-null-2.json | See the reachability summary below. |
| classifier-audit-null-2.json | See the classifier summary below. |

### Reachability summary (ledger-null-2.json)

1460 rows: 1094 executed invocations (974 inventory argv, 100 recovered argv, 20
extracted matrix chunks), 48 replay cases, 42 recovered historical selectors
(not executed), 48 recorded-status rows, 228 non-driver inventory rows (165
definitions/fixtures, 53 helpers, 10 aggregate/restorers). Executed coverage:
501 covered + 491 covered with a static-heuristic miss (current-candidate
episodes on both sides), 8 immutable-historical-only, 32 diagnostic
zero-episode, 67 analysis-only, 7 timeout context (the seven sweeps at 300 s;
completed and identical at 900 s in null-3), 36 unreachable (12 blocked
archive/external effect, 4 diagnostic assertions, 19 execution errors of
obsolete internal interfaces or analysis, 1 cwd-relative fixture). Every
zero-episode or unreachable row carries a reviewed reason
(`ledger-review.json`, 16 rules, 75 scripts). Episode denominator 56480
current-candidate episodes; 99 zero-episode/analysis rows excluded.

### Classifier summary (classifier-audit-null-2.json)

Identical on both sides of null-2. `g_source.py`: the V-control (grey) rows
print `WRONG` for all four candidates; the traces contain exactly four orders
of a grey product and all four are the in-stock `p-f7e8db23a2e2` (correct by
exact SKU and stock), alongside 30 other orders and 22 episodes without an
order. `g_n1.py`: 29 B-stockout rows print `WRONG-model` but no loss was
delivered before any order (58 other-model orders without prior loss, 11 no
order, 11 non-TF6). R16 `g1_conditionals.py`: 2 `WRONG-model` stockout rows
decided from console text; traces show 8 BL22B and 4 other-model orders, none
after a delivered loss. These printed verdicts are recorded as untrusted.
