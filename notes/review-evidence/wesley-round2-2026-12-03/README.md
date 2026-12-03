# Wesley round-two offline review evidence

Reviewed candidates: implementation `6280bf1`, unchanged by review commit
`a67909f`. See the [final update decisions](../../wesley-round2-decisions.md).
The original reviews and prior evidence are preserved.

These scripts import only the three actual generated development candidates
and local test/transport helpers. They provide invented tool observations and
shopper replies to `LivePlan`. No inference, network, practice environment,
wallet action, submission or archived agent execution occurs.

| Script | Retained output | Coverage |
|---|---|---|
| [plain-probes.py](plain-probes.py) | [plain-probes-results.json](plain-probes-results.json) | Thirteen probe groups per family: ordinary replies, length and reserve limits, decline/optimum, revisions, overlap, binding, approval and structured-shopper control. |
| [optimizer-probes.py](optimizer-probes.py) | [optimizer-results.json](optimizer-results.json) | Ten scenarios per family, 30 assertion cases: inferior/better/tied candidates, requested tie-breaker, actual payable totals, missing quotes, cross-item hits and distinct-kind basket coverage. |

Run from `private/oro` with the session's existing offline dependencies:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/review-evidence/wesley-round2-2026-12-03/plain-probes.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/review-evidence/wesley-round2-2026-12-03/optimizer-probes.py
```

A normal development virtual environment can supply `requirements-dev.txt`
instead of the session dependency path. Rerunning writes each script's own
result file. Set iteration order can change; compare scoped results rather
than relying on ordering of unrelated pending identifiers.

[manifest.json](manifest.json) binds the reviewed artifacts, shared source,
review inputs, scripts and outputs to exact SHA-256 values. Candidate hashes
also agree with the prior 657-test validation record. That earlier result
remains evidence for its original suite; these probes are additional review
assertions and are not added to its test count.

Observed failure paths are conditional on the explicit synthetic interfaces
and compiled plans. They do not measure how often a live world supplies those
conditions or a model produces those plans. The 231-character question and
18,818-character planner prompt are source/fixture measurements, not timing
results. The scoring and unpublished-world statements were checked against
the local upstream miner guide, not inferred from winner performance.

No production source, current candidate, frozen base or original Wesley review
was changed. The accompanying decision document specifies the next update;
its proposed fixes have not been implemented by this review.
