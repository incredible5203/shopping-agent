# SINGLE round-four assessment commands

Working directory: `/work/_tensor/oro/private/oro`. All Python commands used
`PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1`. No network or
live inference was used. No miner, build, test, old review or old evidence bytes
were changed. The new runners use the published harness and exact frozen miner
modules, replacing only the current target loader and excluding historical
comparison execution. `replay.py` documents its in-memory summary-key edit.

For each target `source` and `artifact`, the following command was run for each
listed probe, with `STEM` equal to the probe basename without `.py`:

```bash
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-r4-assessment/single/replay.py TARGET PROBE notes/wesley-six-candidate-r4-assessment/single/TARGET-STEM.jsonl > notes/wesley-six-candidate-r4-assessment/single/TARGET-STEM.stdout 2> notes/wesley-six-candidate-r4-assessment/single/TARGET-STEM.stderr
```

| Probe | Actual entrypoint runs per target |
| --- | ---: |
| `r10_s1_heldout_replies.py` | 150 |
| `r10_s2_heldout_budget.py` | 56 |
| `r10_s3_heldout_property.py` | 18, including six `q02` import controls |
| `r8_s1_inclusive_budget.py` | 28 |
| `r8_s3_h4_restore.py` | 2 |
| `r8_s4_natural_corpus.py` | 120 |
| `r8_s5_condition_pairs.py` | 48 |
| `r8_s6_parent_facts_atmost.py` | 22, including imported controls |
| `q09_order_errors.py` | 6 |
| `r08_time_and_ranking.py` | 10: four JSONL ranking runs and six clock runs printed directly by the original script |
| `r04_parent_facts.py` | 22, including six imported controls |
| **Published replay total** | **482** |

New focused scripts were each run for both targets:

```bash
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-r4-assessment/single/focused.py TARGET notes/wesley-six-candidate-r4-assessment/single/TARGET-focused.jsonl > notes/wesley-six-candidate-r4-assessment/single/TARGET-focused.stdout 2> notes/wesley-six-candidate-r4-assessment/single/TARGET-focused.stderr
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-r4-assessment/single/channels.py TARGET notes/wesley-six-candidate-r4-assessment/single/TARGET-channels.jsonl > notes/wesley-six-candidate-r4-assessment/single/TARGET-channels.stdout 2> notes/wesley-six-candidate-r4-assessment/single/TARGET-channels.stderr
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-r4-assessment/single/clock_scope.py TARGET notes/wesley-six-candidate-r4-assessment/single/TARGET-clock_scope.jsonl > notes/wesley-six-candidate-r4-assessment/single/TARGET-clock_scope.stdout 2> notes/wesley-six-candidate-r4-assessment/single/TARGET-clock_scope.stderr
```

The focused counts per target are 164, 52 and 12 respectively. This is **710
final, applicable actual-entrypoint executions per target; 1,420 total**. There
are no exceptions in final runs. Source/artifact outcomes and action sequences
agree. Repeated controls and source/artifact duplicates are counted as runs,
not distinct scenarios. No full pytest suite or build was run by this family
assessment; the root owns shared checks.

Experimental failures were preserved separately, excluded from the applicable
total, and inspected rather than called defects:

- `TARGET-focused.failed-first.stderr`: the first helper start failed because
  AST-only extraction omitted the original `sys.path.insert` call; zero miner
  executions occurred. The helper now sets that search path itself.
- `TARGET-focused.invalid-withdrawal.*`: 164 earlier executions per target.
  The approval-money shopper returned `Yes` to an explicit withdrawal question;
  expecting its old bound to remain was an invalid oracle. The final script
  returns `No. Keep that condition.` for this question. The first 124
  non-money-tail controls were already applicable but are not double-counted.
- `TARGET-channels.invalid-unasked-fact.*`: 52 earlier executions per target.
  A directly proven red alternative let the miner finish without asking about
  scarlet. The hypothetical fact/note answer was never received, so expecting
  it to restrict the purchase was invalid. The final fact world removes that
  alternative and confirms the fact answer actually appears in observations.

These are **432 additional experimental executions**, giving **1,852 actual
executions including discarded experiments**. All raw outputs remain saved.
The `matched` field in a focused record compares an exploratory expectation;
it is not automatically a defect label. The assessment explains pending-safe
money-tail cases and benign withdrawal/recovery limits separately.
