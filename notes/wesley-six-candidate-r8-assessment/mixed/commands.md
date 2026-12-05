# MIXED R8 assessment commands

Working directory: `/work/_tensor/oro/private/oro`.
All Python executions set `PYTHONDONTWRITEBYTECODE=1` and
`PYTHONPATH=/tmp/oro-private-test-deps`. Each output was absent before the
recorded execution. No old output was redirected, overwritten or normalized.

The source and artifact reproduction processes were independent concurrent
runs, each exit 0:

```bash
python3 notes/wesley-six-candidate-r8-assessment/mixed/reproduce.py --mode source > notes/wesley-six-candidate-r8-assessment/mixed/source-run.stdout 2> notes/wesley-six-candidate-r8-assessment/mixed/source-run.stderr
python3 notes/wesley-six-candidate-r8-assessment/mixed/reproduce.py --mode artifact > notes/wesley-six-candidate-r8-assessment/mixed/artifact-run.stdout 2> notes/wesley-six-candidate-r8-assessment/mixed/artifact-run.stderr
python3 notes/wesley-six-candidate-r8-assessment/mixed/compare_v9.py > notes/wesley-six-candidate-r8-assessment/mixed/v9-comparison.stdout 2> notes/wesley-six-candidate-r8-assessment/mixed/v9-comparison.stderr
python3 notes/wesley-six-candidate-r8-assessment/mixed/trace_recovery.py > notes/wesley-six-candidate-r8-assessment/mixed/recovery-money-traces.stdout 2> notes/wesley-six-candidate-r8-assessment/mixed/recovery-money-traces.stderr
python3 notes/wesley-six-candidate-r8-assessment/mixed/trace_refusal.py > notes/wesley-six-candidate-r8-assessment/mixed/refusal-traces.stdout 2> notes/wesley-six-candidate-r8-assessment/mixed/refusal-traces.stderr
python3 notes/wesley-six-candidate-r8-assessment/mixed/correct_split_coverage.py > notes/wesley-six-candidate-r8-assessment/mixed/corrected-split-coverage.stdout 2> notes/wesley-six-candidate-r8-assessment/mixed/corrected-split-coverage.stderr
```

Focused protected-contract commands, both exit 0:

```bash
ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q -p no:cacheprovider tests/test_mixed_r5_remediation.py::test_truthful_soft_conditional_keeps_its_strength_through_actual_entrypoint tests/test_mixed_r7_remediation.py::test_one_committed_field_cannot_own_a_sibling_or_clear_explicit_unknown_after_omission tests/test_mixed_r6_remediation.py::test_stronger_witness_retains_wrong_scope_polarity_and_explicit_unknown --junitxml=notes/wesley-six-candidate-r8-assessment/mixed/source-protected.xml > notes/wesley-six-candidate-r8-assessment/mixed/source-protected.stdout 2> notes/wesley-six-candidate-r8-assessment/mixed/source-protected.stderr
ORO_PARITY_ARTIFACTS=1 python3 -m pytest -q -p no:cacheprovider tests/test_mixed_r5_remediation.py::test_truthful_soft_conditional_keeps_its_strength_through_actual_entrypoint tests/test_mixed_r7_remediation.py::test_one_committed_field_cannot_own_a_sibling_or_clear_explicit_unknown_after_omission tests/test_mixed_r6_remediation.py::test_stronger_witness_retains_wrong_scope_polarity_and_explicit_unknown --junitxml=notes/wesley-six-candidate-r8-assessment/mixed/artifact-protected.xml > notes/wesley-six-candidate-r8-assessment/mixed/artifact-protected.stdout 2> notes/wesley-six-candidate-r8-assessment/mixed/artifact-protected.stderr
```

The reproduction helper intentionally does not run the archived adapter's
`main()` or `run_matrix()`, which would write historical report paths. It
calls only reviewed read-only episode functions. The `whole_complete` and
`split_complete` variants strengthen the adapted proposal after its ordinary
log copy is made, so `interpretations` retains that adapter's pre-decoration
journal; the actual modified proposal is specified by the new wrapper source.

Exact previous source bytes are obtained by `git show ec62c34:<source>` and
compiled in memory solely for the 30 named comparison episodes. They are
authenticated in `v9-comparison.json`. No archived winner is imported.

Before final indexing, source/artifact result rows were compared after
removing only the mode label; all 706 complete row pairs agreed. Existing
tracked files were compared against the assessed Git tree, and the MIXED
sources/artifacts were rechecked against their immutable tree bytes and
recorded hashes. The evidence index binds all final new family records and
raw outputs except itself; Git binds the index when committed by the root.

Episode totals: 1,412 initial attempts + 16 corrected split supplements + 30
exact-v9 comparisons + 44 recovery/money traces + 24 refusal traces =
**1,526 attempted episode invocations**. The initial matrix preserves eight
source-invalid rows per mode: four surfaced X1 assertions and four swallowed
X0 adapter failures. Those 16 initial rows do not count as semantic execution
successes. The corrected supplements retain all original text and cover `but`
in its exact source span; their current-protocol records are explicitly checked.
The 64 focused pytest invocations include overlapping behavioral controls
and are reported separately. These are not 1,590 independent shopper tasks
and are not a measured live score.
