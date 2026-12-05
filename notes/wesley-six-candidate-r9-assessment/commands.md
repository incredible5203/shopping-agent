# R9 assessment command record

Working repository: `/work/_tensor/oro/private/oro`, branch `master`.
Starting review checkpoint: `68e8b5df79bb6b1613fbd349a50e6bb058d1e877`.

The assessment reads the three `REVIEW_Wesley_six_candidates_r9.md` files, the
R8 feedback reply, current source/artifact/manifest bytes, published round-15
scripts and their dependencies, and the pinned public reference. Original
archived winner code is not imported or executed.

Shared read-only checks and inventories:

```bash
env PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-r9-assessment/audit_shared.py
```

This writes only new assessment evidence. `before.json` authenticates every
starting tracked file by its Git blob and SHA-256. `targets.json` binds all six
submissions to source/manifest identities. `corpus-scan.json` scans the immutable
delivery Git archive, not the now-published corpus in the working tree.
`constants-and-models.json` compares long AST string constants and model policy
classes with the preceding delivery. `public-tf5-contract.json` retains the
unmodified public query and the adapted q07/q12 differences.

Exact check argv, return codes, unmodified stdout and stderr are saved in
`shared-checks.json` and its named files. The shared checks are:

```bash
python3 prepare_six_miners.py --check
python3 review_history.py --check
python3 candidate_structure.py
python3 verify_strategy_delivery.py --output notes/wesley-six-candidate-r9-assessment/strategy-delivery-validation.json
```

Family records document their fresh entrypoint commands and scripted offline
substitutions. Each uses separate output files; original reviewer outputs are
preserved. Supplemental tests and runtime interventions are explicitly labelled
and saved alongside their results. Historical and newly executed evidence are
reported separately. No entire-suite rerun, build, live model call, network
evaluation or submission is part of this assessment.

After all family records are complete, authenticate every starting file and
seal the new records:

```bash
env PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-r9-assessment/seal_assessment.py
env PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-r9-assessment/seal_assessment.py --verify-only
```

After the English assessment commit, repeat the second command with
`--committed` to compare each sealed record and the manifest with its committed
Git blob. The manifest excludes itself; the final Git commit binds it.
