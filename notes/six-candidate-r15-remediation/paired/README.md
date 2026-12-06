# R15 paired native behavioral gate

Implements update-plan gates 3 and 4 ("actual native entrypoint comparisons
against immutable `62b7640` controls" and "behavioral comparison" of the newly
confirmed focused cases). It compares normalized per-case contract, outcome
and resource records, never exit codes or console text.

## Components

| File | Role |
|---|---|
| `materialize.py` | Builds two isolated scratch trees per run. Shared inputs (tests, top-level modules, `implementations/`, `miners/`, adapted reviewer copies, replays) are snapshotted once and copied identically into both. Only the six sources differ: control = `git show 62b7640:<source>`; current = one working-tree snapshot (or `--current-commit`). Each tree's six `miners/` artifact filenames hold that tree's source bytes. Each tree gets a fresh Git repository reading real objects via alternates (`git show <commit>:…` works; the real repository is never opened or written). `notes/` children are symlinks to the real read-only notes except `review-evidence/` and `wesley-six-candidate-r4-assessment/`, which are real copies with absolute private-root literals routed through `ORO_PAIRED_ROOT` (identical bytes in both trees) and the exact pin relaxations in `adaptation-rules.json`. Every adapted file's original/adapted SHA-256 and unified diff are in the run manifest. |
| `paired_tracer.py` | Wraps `builtins.__build_class__`: any class created by code under the tree's `tests/`, adapted reviewer copies or `paired_replays/` that defines a plain-function `post`/`post_verbose` is instrumented (outermost call per thread only). Arguments, results, exceptions and call order are untouched. |
| `pytest_paired_trace.py` | `-p` plugin: attributes episodes to the node whose setup/call/teardown created them; records per-phase test outcome. |
| `replays/` | `launch.py` runs one case in a tree; `cases.py` registers the 23 assessment cases; adapted drivers record their originals in `replay-origins.json`. |
| `run_paired.py` | Materializes, runs both trees (file-disjoint pytest shards plus replay cases, at most 6 workers, fixed `PYTHONHASHSEED=0`, exclusive outputs), checks input stability, compares, removes scratch trees. |
| `compare.py` | Classifies paired records; also usable for any two trace directories (e.g. determinism). |

## Invocation (from `private/oro`)

```
ENV="PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0"
P=notes/six-candidate-r15-remediation/paired

# Full source-mode selection of run_source_suite.py (52 files incl. all R14/R15) + all 23 replays:
env $ENV python3 $P/run_paired.py $P/<new-output-dir> --source-selection notes/six-candidate-r15-remediation/run_source_suite.py

# Default representative selection (R14 acceptance, six specialization policy/common cohort files, parity):
env $ENV python3 $P/run_paired.py $P/<new-output-dir>

# Options: --tests FILE... | --replays all|none|ID,ID | --workers N (<=6) | --shards-per-tree N
#          --timeout S | --work SCRATCH | --keep-trees | --current-commit COMMIT (null/diagnostic mode)

# Compare any two trace sets (e.g. determinism):
python3 $P/compare.py RUN1/current RUN2/current --labels run1 run2 --output $P/<new-file>.json
```

The output directory must not exist. It receives `manifest.json` (tree and
input hashes, selection, adaptations, tool hashes), `control/` and `current/`
(raw per-shard JSONL traces, per-replay JSON, stdout/stderr), `jobs.json`
(commands, return codes, timeouts, elapsed time, input-stability proof) and
`comparison.json`. Run the full gate *after* the six sources are stable;
a working-tree snapshot taken mid-edit is recorded by hash but is not a release
candidate.

## What each episode record captures

One episode is one proxy instance (split again if the environment step counter
restarts at 1). Per episode:

- `candidate`: canonical tree-relative source file and identity; external
  historical modules (e.g. immutable `5963aa9` controls loaded from a temporary
  canonical filename by Kevin's SINGLE scripts) as `external:<name>` plus byte
  SHA-256. Identity strings are excluded from equality (v18/v16 vs v19/v17).
- `world`: the world's own outcome fields when present — `orders`, `purchases`,
  `bought`, `declines`, `finished`, `outcome`, `messages`, `replies`, `cart`,
  `cart_lines`, `order_info`, `verdict` — normalized (sets sorted, objects by
  type name only). Target/SKU, charged quantity and payable are observable
  exactly where the world records them (e.g. `quantity_actually_ordered`,
  `units_in_cart`, `payable`, `price`).
- `terminal_calls`: environment actions whose name denotes order/checkout/
  purchase/buy/place (or `Finish` with `mode: buy`), with arguments; used as the
  order record only when the world exposes none of the order fields.
- `dialogue`: every environment action carrying a `message`/`text`/`question`/
  `content`/`body`/`prompt` string, with the reply observation.
- `env_counts`, `env_steps`, `inference_counts` (per model), `inference_calls`,
  `finished`, full `env_sequence` (name, args, observation SHA-256, error,
  exception) and trace errors.

## Comparison categories

`identical`; `safety_gain` (control ordered, current not, node test failed
under control and passes under current); `lost_completion` (order disappeared
otherwise); `gain` (new order with a passing current test); `new_order_unverified`;
`target_quantity_payable_change`; `dialogue_change`; `resource_only_change`;
`other_change`; plus node-level `test_outcome_only`, `episode_set_change` and
`missing_in_<side>`. Replay cases have no oracle, and a pytest test may not
assert an order, so every change except a control-fail→current-pass transition
carries `adjudication_required: true`. A test outcome is evidence, not a
semantic oracle; a previously unsafe order that becomes a justified stop is a
safety gain only after adjudication of the actual contract.

## Known blind spots

- Direct internal-method tests (no proxy episode: parsers, `choose_action`,
  `single_unit_operation`, compile-stop and invalid-configuration checks) are
  compared only by test outcome. In the validation selection, 134 of 1687 nodes
  are of this kind.
- Proxies not created from an instrumented class (`SimpleNamespace(post=…)`,
  the public SDK `ProxyClient` with an offline URL, staticmethod/classmethod
  `post`) are not traced.
- A proxy reused for several episodes without a step restart is one episode,
  and its world outcome is read once at the end of the node/case.
- World outcome fields are read at node end; mid-episode world mutations are
  only visible through `env_sequence` observation hashes. Payable/quantity are
  as recorded by each world; no universal billing oracle exists.
- Inference payloads (prompts) are not compared, only model and call counts.
- Scripted proxies, not real models; no live/paid inference. Fixed
  `PYTHONHASHSEED=0` removes set-order nondeterminism in both trees alike.

## Validation (sources unchanged)

The family agents had already started editing four working-tree sources, so
null validation used `--current-commit 62b7640` (both sides from immutable
objects, separate trees and processes):

| Record | Result |
|---|---|
| [validation-null-1](validation-null-1/comparison.json) | 1687 pytest nodes (R14 acceptance, six specialization policy/common cohort files, parity) + 178 labelled replay cases from all 23 assessment cases = 1865 records, 2413 episodes: **all identical**; 1687/1687 tests passed on both sides; 0 timeouts; inputs stable; 149 s wall. |
| [validation-null-2](validation-null-2/comparison.json) | Repeat: identical result, 149 s. |
| [determinism-null-control.json](determinism-null-control.json), [determinism-null-current.json](determinism-null-current.json) | Run 1 vs run 2 per side: 1865/1865 records and 2413/2413 episodes identical. |
| [sensitivity-5963aa9](sensitivity-5963aa9/comparison.json) | Detector check only (current deliberately set to the older R13 delivery): 60 changed nodes/replays, e.g. control's known two-unit `h1-r` order (Kevin quantity probe) versus the older engine's stop is reported with its raw order records and `adjudication_required`. |

Replay adaptation fidelity: the control-tree console output of 21 replay cases is
byte-identical to the assessment's saved stdout, Anthony SINGLE's 26 structured
records are equal, and Kevin's two X0 scripts differ only by printed sentinel
object addresses (`<object object at 0x…>`). Replay case counts match the
assessment: MULTI 20/16/14/22/24 plus 8 explanation cases, SINGLE Anthony 26,
MIXED focused 24, Wesley MIXED appraisal 24 episodes.

## Historical driver corpus (gate 4)

`run_paired_historical.py` extends the gate to the archived reviewer corpus.
Inventory and argument sets come from the imported, unmodified
`../historical_replay.py` (`classify`, `argument_sets`, `outcome`): 951 archive
entries = 781 driver files (785 invocations after `argument_sets`), 126
definitions/fixtures, 38 helpers and 6 restorers/aggregate writers (never run).
Each invocation runs once per tree through `replays/historical_paired_child.py`,
which executes the unmodified R15 `historical_child.main()` (run-start snapshot,
SHA-256 recorded) with its `ROOT`/`ARCHIVE` rebound to the tree, so the same
write/network/process/winner-source guards and immutable Git control aliases
apply; one extra hook also blocks winner sources by real path. The trace handle
is opened before the quarantine; at timeout the runner sends SIGTERM (partial
trace flagged), then SIGKILL after a grace period. Control and current jobs are
interleaved under at most 8 workers.

```
env $ENV python3 $P/run_paired_historical.py $P/<new-output-dir> [--workers 8] [--timeout 90] \
    [--select REGEX] [--limit N] [--current-commit COMMIT] [--work DIR] [--keep-trees]
python3 $P/compare_historical_runs.py RUN_A RUN_B --output $P/<new-file>.json   # determinism
python3 $P/analyze_historical.py RUN --output $P/<new-file>.json               # fidelity/runnability
```

Per invocation `comparison.json` keeps both sides' R14-style process outcome
(`process_completed`, diagnostic assertion, execution error, arguments/context,
missing fixture, blocked effect, `bounded_timeout`), return code, elapsed time,
stdout/stderr SHA-256, trace status and episode count; original and executed
(adapted) script SHA-256; completion-loss `tags`; and a category:
`identical`, `changed` (episode categories from `compare.py`),
`process_outcome_change_only`, `console_only_same_process_outcome`,
`console_only_process_outcome_change` or `timeout_or_incomplete_trace_context`.
Every category except `identical` and `console_only_same_process_outcome`
requires adjudication. Exit codes and console text are never success criteria.

Tags (see `TAGS` in the runner for patterns and sources) mark reviewer-identified
completion-loss families for first adjudication: Wesley `q12` (M0 TF6
selected-loss recovery), Kevin's R15 M1 F1 TF6 loss missed by the R14 audit
(r11 `exp5`/`exp5b`/`exp1_tf6`, plus his R15 liveness diagnostics), Kevin F1
trigger wording, Kevin F2 objective false stops, Kevin S-N5 checkout wording,
Wesley `q05.2`, Wesley's round-19 strict-money regression, Wesley `m4`
follow-ups (reviewer: not counted) and the contrasting `q04` E former order
that Wesley judged a fix.

Pin relaxations (`adaptation-rules.json`, 18 rules over 17 helper files, one
rule per helper, applied identically to both trees, diffs in each manifest)
relax only pins asserting the CURRENT candidate's identity: Anthony R15
`alib.py` (SHA prefix and identity); Kevin R15 `lib15.py` and Kevin R14
`r14lib.py` (current-slot identity; their old-slot identity pins stay);
Wesley `base7.py` in rounds 7, 8, 10-13 (unconditional current-slot SHA prefix)
and rounds 14-19 (relaxed only while `SINGLE_TARGET_DIR` is unset, so their
comparison-file pin stays); Wesley round-4 `multi-probes.py` (reviewed current
artifact SHA; its source == artifact check stays) and `stockout-probes.py`
(reviewed-artifact guard; its archive write stays quarantine-blocked). All
`HIST_EXPECT`, old-slot and old-commit pins (e.g. Kevin `lib13.py` `4ff492d`
hashes) remain asserted. `not_relaxed` in the same file lists the helpers left
pinned and why: the two `wesley-reply-2026-12-04` reviewed-artifact
reproduction harnesses (relaxing would change what they measure; they spawn
processes and write into the archive; their probes are separate inventoried
drivers) and `round11 single/v6/base7.py` (old-slot copy, unarchived, unused).

Raw stdout/stderr/trace files of historical runs are stored as deterministic
lossless gzip (`rawstore.py`; `*.gz`, mtime 0); the SHA-256 recorded for each is
of the uncompressed bytes. The three validation runs below were converted after
completion by `python3 rawstore.py RUN` (each writes `raw-compression.json`;
all 6740 stdout/stderr hashes matched the run-time records; 608 MB -> 26 MB).

### Historical validation (sources unchanged: `--current-commit 62b7640`)

| Record | Result |
|---|---|
| [historical-null-1](historical-null-1/comparison.json) | 785/785 invocations, 8 workers, 90 s timeout, 1424 s. Process outcomes identical per side: 588 completed, 138 diagnostic assertions, 19 execution errors, 21 arguments/context, 1 missing fixture, 10 blocked effects, 8 bounded timeouts. 547 traced / 238 console-only. Categories: 539 identical, 238 console-only same outcome, 8 timeout context. All 29985 compared episodes identical. |
| [historical-null-2](historical-null-2/comparison.json) | Full repeat, 1388 s: 540 identical, 238 console-only same outcome, 7 timeout context; all 30543 compared episodes identical. |
| [determinism-historical-null.json](determinism-historical-null.json) | Run 1 vs run 2 per side: 777/785 identical (process outcome and every traced episode); 8 timing-dependent (7 time out at 90 s in both runs; `r14 p9_tf6_sweep` 90 s timeout vs 81 s completion). |
| [historical-null-1-analysis.json](historical-null-1-analysis.json) | Control outcomes vs R14 `historical-replay-final-3` (same v18/v16 bytes, real repository): 649 same, 0 divergent, 21 timeout-only differences (R14 used 60 s), 115 new R15-era invocations. |
| [historical-null-pinned-rules18](historical-null-pinned-rules18/comparison.json) | Final 18-rule configuration, `--timeout 300`, 149 affected invocations (the 137 previously pinned, round-4 `stockout-probes.py`, 11 round-19 SINGLE drivers), 68 s: identical control/current process outcomes for all 149, 141 traced identical (9218 episodes), 8 console-only same outcome. Of the 137: 130 traced (129 completed; round-4 `multi-probes.py` reaches a genuine round-4 behavioral assertion after 37 traced episodes), 5 complete without episodes (rounds 14-18 `base7.py` helpers classified as drivers), 2 remain pinned (reply harnesses). `stockout-probes.py`: 12 traced episodes, then its archive write is blocked. |
| [historical-null-r15era-rules4](historical-null-r15era-rules4/comparison.json) | Final 4-rule configuration, 115 R15-era invocations (Wesley round 19, Kevin r15, Anthony r15), 300 s timeout, 297 s: 97 traced identical (11883 episodes), 18 console-only same outcome; the TF6/dishonest-label sweeps that time out at 90 s complete (≈118 s). |

Use `--timeout 300` for the release run: the seven 90 s timeouts are long
sweeps (Kevin `r14 t_around_fresh`, `r15 tf6/sweep`; Wesley rounds 15–19
`x2_dishonest_labels`), not hangs.

Invocations that cannot produce behavioral records in either tree (identical
on both sides; console-only unless noted). The 137 older review-era pinned
invocations of the first runs are now covered (see the pinned-subset row); of
them only the two reply reproduction harnesses remain pinned:

- 1 genuine historical diagnostic assertion: Wesley round-4 `mixed-probes.py`
  membership vector (adjudicated as obsolete in R14).
- 19 obsolete internal interfaces (`LivePlan`/`_PLANNER` attributes, old
  `run_episode` signature) and 1 reviewed-artifact-only probe
  (`round4 stockout-probes.py`).
- 21 need command-line arguments `argument_sets` does not supply: 11 Kevin R15
  MIXED scripts (`p_conflict`, `p_another`, `p_bool`, ...; the assessment's
  argument-bearing forms run in `run_paired.py` replays), Kevin's
  `liveness/exp1_case3_cause.py` (requires his ephemeral guard-disabled agent
  copy as argv[1]; the same case is traced via `r11/M1/exp1_tf6.py`), six
  Wesley `overlap_scan.py`, and three Wesley `multi` argument probes.
- 10 blocked by quarantine: 6 Wesley `x1/m1_heldout_current` writes outside
  scratch, 3 winner-source reads, 1 subprocess spawn.
- 1 missing relative fixture path (`round13 independence/consts.py`).
