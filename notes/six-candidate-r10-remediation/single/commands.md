# SINGLE R10 commands and provenance

All commands ran from `private/oro`, offline. Test/evidence commands used:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0
```

The ordered development runs were:

```bash
python -m pytest -q tests/test_single_r10_remediation.py --tb=short --maxfail=8
python -m pytest -q tests/test_single_r10_remediation.py
python -m pytest -q tests/test_single_r10_remediation.py
```

Their distinct raw outputs are `new-first`, `new-second` and `new-third`
`.stdout/.stderr`. The first run stopped after eight failures: the S0 diagnostic
was initially placed in `compile_semantics`, where its constructor-local variable
was undefined. The block was moved into `compile_checked`; no old assertion was
changed. The second run passed 100 and failed four: two exposed the earlier
invalid rich-context assessment and two disproved an overly strong NEW fixture
expectation that the baseline could not complete its simple permission case.
The explanation source proof was repaired with independent-duty controls. The
baseline-completion comparison was changed to the actual monetary diagnostic
case; permission is reported as a semantic question-kind change, not an invented
completion gain. The third run passed 126. Four wrong-owner controls were then
added; all 130 final new cases are included in the following gate.

```bash
python -m pytest -q \
  tests/test_single_r10_remediation.py \
  tests/test_single_r8_remediation.py \
  tests/test_single_specialization_common.py \
  tests/test_single_partial_money_direction.py \
  tests/test_single_specialization_policy.py \
  tests/test_active_model_contract.py \
  tests/test_specialist_candidate_parity.py \
  -k 'not multi_optimizer' \
  > notes/six-candidate-r10-remediation/single/focused-source.stdout \
  2> notes/six-candidate-r10-remediation/single/focused-source.stderr
```

Result: **1,525 passed, 217 deselected in 124.67 seconds**, exit 0. No SINGLE
test is excluded by a broad `not multi` selector. No source or new test edit
occurred during or after this successful gate. Root explicitly accepted this
focused family gate and directed against repeating a large family run; root's
coordinated generated-artifact suite covers the remaining old assertions.

Independent native comparisons:

```bash
python notes/six-candidate-r10-remediation/single/replay.py \
  > notes/six-candidate-r10-remediation/single/native-comparison.stdout \
  2> notes/six-candidate-r10-remediation/single/native-comparison.stderr
python notes/six-candidate-r10-remediation/single/fresh_property.py \
  > notes/six-candidate-r10-remediation/single/fresh-literal-property.stdout \
  2> notes/six-candidate-r10-remediation/single/fresh-literal-property.stderr
python notes/six-candidate-r10-remediation/single/fresh_property.py fresh-literal-property-v2.json \
  > notes/six-candidate-r10-remediation/single/fresh-literal-property-v2.stdout \
  2> notes/six-candidate-r10-remediation/single/fresh-literal-property-v2.stderr
```

All exited 0. The v2 literal recorder additionally captures final native state;
its initial successful record is retained separately. Each control is read with `git show` at full commit
`91307180f1887677429de67a94ae1bb53b814b59` and validated against its expected
source hash. `native-comparison.json` binds unchanged source/new-fixture hashes
before and after its 72 native runs; it was recorded while the focused gate ran
on those same source/test bytes. `fresh-literal-property-v2.json` retains the exact
style, query, actual messages, interpretations and final state/event evidence
for eight fresh literal original-world runs, as well as unchanged hashes of the
original fixture/harness/style and frozen old wrapper. The earlier assessment's
shared-style driver is not imported or executed.

The first input-seal invocation was:

```bash
PYTHONDONTWRITEBYTECODE=1 python notes/six-candidate-r10-remediation/single/seal.py source-freeze.json
```

Its failed raw `.stdout/.stderr` are preserved as `source-freeze.*`: its initial
global protection check detected other workers' authorized changes, not a SINGLE
source regression. Root confirmed its three primary version-selector changes,
alternate selector changes and MIXED's identity-only old-test version assertion.
The scoped seal records those external changes and checks this worker's own
protected old tests and history:

```bash
PYTHONDONTWRITEBYTECODE=1 python notes/six-candidate-r10-remediation/single/seal.py source-freeze-v2.json
git diff --check -- implementations/single_precision/agent.py implementations/single_precision/alternate.py tests/test_single_r10_remediation.py
```

The corrected seal exited 0, binds 85 source/test/helper paths and verifies exact
approved-model-policy AST equality. `git diff --check` exited 0 with no output.
The final after-seal and structured result record verify matching input hashes:

```bash
PYTHONDONTWRITEBYTECODE=1 python notes/six-candidate-r10-remediation/single/seal.py source-after.json
PYTHONDONTWRITEBYTECODE=1 python notes/six-candidate-r10-remediation/single/verify.py
```

No old probe, old review, prior assessment, winner, frozen control, source builder
or other family's implementation was changed by this worker.
