# Reproducible evidence for the Wesley review decisions

These are offline audit probes of the unchanged `b7d8c6c` development
candidates. Their outputs describe current behavior, including defects;
they are **not regression specifications that the defective behavior should
be preserved**. Acceptance criteria are in the
[decision record](../../wesley-review-decisions.md).

Only private current code, private test fixtures and the public transport
interface are imported. Transport and time are scripted before any episode
runs. No archived winner is imported/executed, and no probe makes network,
paid inference, practice, wallet or submission calls.

| Script | Saved output | Coverage |
|---|---|---|
| [ledger_probes.py](ledger_probes.py) | [ledger-results.json](ledger-results.json) | W1, W3–W6, W14; 28 scenarios for each current bundle; exact bundle/hash checks |
| [inventory_ranking_probes.py](inventory_ranking_probes.py) | [inventory-ranking-results.jsonl](inventory-ranking-results.jsonl) | W2, W7, W15, unopened optimum and unit-price/final-total distinction; 27 observations across all bundles |
| [runner_probes.py](runner_probes.py) | [runner-results.json](runner-results.json) | W8–W11 and W16; each current bundle; optional and required queue controls, finish limits and required-context overflow |
| [family_probes.py](family_probes.py) | [family-results.json](family-results.json) | W12/W13 for all family settings, remaining family policies, identical W-sections, normalized bundle AST equality |
| [basket_probe.py](basket_probe.py) | [basket-result.json](basket-result.json) | Explicit cheapest-total same-seller basket counterexample using manually supplied per-line criteria |

The final-total and basket probes explicitly supply the compiled plan. They
show engine/objective boundaries; they do not measure how often a model
would choose those bindings. Scripted timing is not real provider latency.
The upstream idempotent session contract for W10 was inspected as source at
the commit recorded in the decision document; no live retry was attempted.

From the private repository root, use the development dependencies in
`requirements-dev.txt` and Python 3.12:

```bash
python3 notes/review-evidence/wesley-2026-12-03/ledger_probes.py
python3 notes/review-evidence/wesley-2026-12-03/inventory_ranking_probes.py
python3 notes/review-evidence/wesley-2026-12-03/runner_probes.py
python3 notes/review-evidence/wesley-2026-12-03/family_probes.py
python3 notes/review-evidence/wesley-2026-12-03/basket_probe.py
```

The scripts print observations to standard output. Saved outputs are a
historical snapshot; do not overwrite them when later fixes change behavior.
Use the supplied `PYTHONPATH` dependency location in the manifest to reproduce
the exact local review environment, or an installed development environment.

[validation-5e7da36.json](validation-5e7da36.json) and
[validation-b7d8c6c.json](validation-b7d8c6c.json) are exact bytes retrieved
from those Git commits, recording 226 and 344 tests respectively. The
[manifest](manifest.json) records the current independent 344-test rerun,
source/artifact hashes, command provenance and evidence file hashes.
These validation records establish offline outcomes only.
