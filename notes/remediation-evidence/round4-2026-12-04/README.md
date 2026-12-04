# Round-four implementation validation

This evidence accompanies the [implementation record](../../round4-remediation.md).
It concerns the repaired active sources and generated submissions, rather than
the unchanged historical review-probe targets.

- `suite.xml` is the raw JUnit result for the complete private offline suite.
- `summary.json` records its outcome, exact invocation and per-module counts.
- `manifest.json` binds the implemented sources, generated artifacts, focused
  tests, build inputs, baselines, preserved control and validation reports to
  their UTF-8 byte lengths and SHA-256 digests.
- `reproducibility.json` records byte-identical default/selected builds across
  all 35 miner files, including baselines and the preserved snapshot.
- `initial-suite.xml` and `initial-summary.json` retain the first integration
  run's three fixture failures and exact inputs. The implementation record
  explains the grounded fixture corrections; production safety was retained.

All inference and store calls in these tests are scripted. Passing assertions
establish the represented contracts; they do not measure real model extraction
accuracy, provider compliance, cost, practice/race score, registration or
server acceptance. The original Wesley scripts and replay evidence retain
their historical hashes and defect-oriented expectations.
