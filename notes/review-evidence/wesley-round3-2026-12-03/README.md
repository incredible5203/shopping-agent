# Round-3 routing reproduction

`routing-probes.py` loads the three current generated submission bundles and
reuses the synthetic request/plan/product fixtures from
`tests/test_mining_runtime.py`. A recording `ProxyClient` replacement answers
every inference and environment call in memory using the verbose proxy
interface. A fixed synthetic clock removes real waits. No network, wallet,
paid inference, actual practice world, archived winner, or frozen baseline is
used. The script asserts that the current artifact bytes remain unchanged.

Run with the same dependencies as the offline test suite:

```bash
cd /work/_tensor/oro/private/oro
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps \
  python3 notes/review-evidence/wesley-round3-2026-12-03/routing-probes.py \
  > notes/review-evidence/wesley-round3-2026-12-03/routing-results.json
```

`/tmp/oro-private-test-deps` is the current workspace's existing offline test
dependency directory; use the installed test environment instead on another
machine. The imported fixture module needs the test dependencies, including
`pytest`, even though these probes are a standalone script.

The saved result records each input artifact's full SHA-256 and byte count.
It reproduces the local-default configuration rejection (M1), intentional
non-OpenRouter configuration rejection (M2), approved-model pin behavior,
unconditional missing-cost accounting (M3), and an actor-only 400 removing the
same model from subsequent planner requests (M4). These observations establish
code-path behavior; they do not establish live failure frequency, billing
semantics, model quality, server acceptance, or race scores.

The assertions describe the current defect behavior. Once repairs are made,
replace them with the agreed acceptance criteria and retain these results as
the pre-change record. A transport timeout can leave billing unknown; this
record does not assert that every failed request is free.

## Recheck of the existing round-two probes

`recheck-round2.py` imports the existing round-two synthetic probe functions
and applies them to the three current delivered bundles. It runs 13 plain-tool
groups and ten optimizer scenarios per family, including their assertions and
positive/negative controls. It writes no historical result or miner file.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps \
  python3 notes/review-evidence/wesley-round3-2026-12-03/recheck-round2.py \
  > notes/review-evidence/wesley-round3-2026-12-03/round2-recheck-results.json
```

The saved result confirms the current blocked ordinary-language, revision,
scope and optimizer paths. These are pre-remediation reproductions, not tests
asserting that the defects should remain in a replacement implementation.

An independent targeted regression run also passed:

```bash
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
python3 -m pytest -q \
  tests/test_ken_model_routing.py tests/test_strategy_engine.py \
  tests/test_wesley_inventory.py tests/test_wesley_engine.py \
  tests/test_wesley_payable.py \
  --basetemp /tmp/oro-round3-multi-audit
```

Result: **220 passed in 0.61s**. The round-three input reviews report 745 full
suite passes; this task did not rerun or claim that full suite.
