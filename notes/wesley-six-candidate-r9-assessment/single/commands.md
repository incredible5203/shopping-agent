# SINGLE assessment commands

All commands ran from `/work/_tensor/oro` or the explicit private cwd recorded
by the runner. `PYTHONDONTWRITEBYTECODE=1` was set for every artifact replay.
No live inference, network request, build or submission was performed.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 private/oro/notes/wesley-six-candidate-r9-assessment/single/run_published.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 private/oro/notes/wesley-six-candidate-r9-assessment/single/independent_probe.py
PYTHONDONTWRITEBYTECODE=1 python3 private/oro/notes/wesley-six-candidate-r9-assessment/single/compare_previous.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 private/oro/notes/wesley-six-candidate-r9-assessment/single/supplemental_controls.py
PYTHONDONTWRITEBYTECODE=1 python3 private/oro/notes/wesley-six-candidate-r9-assessment/single/summarize.py
```

All five command exit codes were 0. Published/current and previous probe
subprocess invocation records preserve their exact command arrays, raw
stdout/stderr paths and hashes. The independent and supplemental commands
serialize complete proxy events and actual tool actions directly to their
separate result JSON files; their brief console summaries are not used in
place of those raw structured traces. `summary.json` derives its counts from
saved raw output, not Wesley's pre-existing output files.

The weight supplemental is a compiler-ownership control, not a fully modeled
unitful product fixture: its numeric stock/product field does not itself
declare an observation unit. Both files progress past compilation; S0 later
requests evidence and does not finish. This result is retained without
classifying that later difference as a new miner defect.
