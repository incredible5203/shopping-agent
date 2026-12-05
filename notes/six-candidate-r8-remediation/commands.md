# Eighth-repair command and evidence index

Working directory: `/work/_tensor/oro/private/oro`, branch `master`.
Python validations use `PYTHONDONTWRITEBYTECODE=1`. Behavioral checks add
`PYTHONPATH=/tmp/oro-private-test-deps` and explicitly select source mode (`0`)
or generated-artifact mode (`1`) through `ORO_PARITY_ARTIFACTS`.

The immutable starting inventory was recorded with:

```bash
python3 notes/six-candidate-r8-remediation/integration.py snapshot
```

Family records retain exact focused and broad invocations and intermediate
failures. The final shared source gate and freeze use distinct new paths:

```bash
python3 notes/six-candidate-r8-remediation/integration.py preflight --label source-preflight-final-v4
python3 notes/six-candidate-r8-remediation/integration.py source --label source-final-v5
python3 notes/six-candidate-r8-remediation/integration.py freeze --label source-final-v5 --preflight-label source-preflight-final-v4
```

Earlier `source-final` and `source-final-v2` each executed 2775 cases without
test failures, but both detected changed inputs during continued development.
They remain intermediate evidence and cannot authorize a build. Their earlier
preflight reports also remain intact; freeze explicitly binds the final matching
preflight rather than overwriting either report.
`source-final-v3` subsequently passed 3175 cases with stable inputs, but later
actual-entrypoint audits demonstrated additional literal-unit and local voucher
ownership gaps. That checkpoint and the subsequent provisional v4 run are also
historical development evidence, not the final build authorization. Each later
run retains its own input records and results.

The invocation/result bind actual mode, commands, input hashes, stdout, JUnit
and exit status. Freeze rechecks those passing source/test bytes. After the
source/test/build-identity checkpoint is committed, generation uses:

```bash
python3 notes/six-candidate-r8-remediation/builds.py primary
```

After primary outputs, registries and rendered READMEs are committed:

```bash
python3 notes/six-candidate-r8-remediation/builds.py six
python3 notes/six-candidate-r8-remediation/integration.py artifact --label artifact-final
```

The build wrapper records actual checkpoint Git objects and validates frozen
sources/tests against them. The complete generated-artifact run binds all
sources/tests/six outputs before and after the actual test command.

Read-only checks and new-path reporting use:

```bash
python3 prepare_six_miners.py --check
python3 review_history.py --check
python3 candidate_structure.py --output notes/six-candidate-r8-remediation/structure.json
python3 verify_strategy_delivery.py --output notes/six-candidate-r8-remediation/strategy-delivery-validation.json
```

The actual four independent checks ran through `checks.py`, which retains each
argv, stdout/stderr and exit status under unique new paths:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-r8-remediation/checks.py
```

Raw saved pytest failure outputs and JUnit retain their original whitespace.
Do not normalize those evidence bytes to silence whitespace diagnostics.
The metadata-only record validator authenticates relocated SINGLE snapshots
against the committed source checkpoint and earlier seal, then resolves their
relative links from the original documented paths. It does not rewrite a
preserved README to match its temporary snapshot directory. The observed first
context error and correction are recorded in `record-validation-correction.json`.

No winner archive file is changed. Its preservation is authenticated against
starting Git objects. Do not run `winners/verify_archive.py` in place merely as
a read-only check: that existing verifier overwrites the historical
`winners/verification.json`. No archived winner is imported or executed.

The final recorder runs directly after all gates and documents are finalized:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-r8-remediation/record_delivery.py
```

Do not redirect its live output into the directory whose files it indexes.
It authenticates every original path, the sole current test-identity edit,
unchanged model-policy ASTs, actual source/build/artifact evidence, new record
syntax and Markdown links. The new manifest excludes itself; the final Git
commit binds it. Never overwrite saved raw evidence; use a new label/path for
a justified additional run.
