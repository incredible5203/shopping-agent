# SINGLE round-six assessment commands

Working directory: `/work/_tensor/oro/private/oro`.
Assessment HEAD: `ad1bc90abf92de1a95741a5de8f855a69c98a226`.

The following exact process commands ran successfully. Existing probe bytes
were read only and stdout went to new paths. Do not overwrite these records on
a later rerun.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/review-evidence/wesley-probes/round12-6a2e845/single/r12_s1_heldout_replies.py > notes/wesley-six-candidate-r6-assessment/single/r12-s1-rerun.out 2>&1

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/review-evidence/wesley-probes/round12-6a2e845/single/r12_s2_heldout_budget.py > notes/wesley-six-candidate-r6-assessment/single/r12-s2-rerun.out 2>&1

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/review-evidence/wesley-probes/round12-6a2e845/single/r12_s3_heldout_property.py > notes/wesley-six-candidate-r6-assessment/single/r12-s3-rerun.out 2>&1

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/wesley-six-candidate-r6-assessment/single/assess_entrypoints.py > notes/wesley-six-candidate-r6-assessment/single/entrypoints.out 2>&1

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/wesley-six-candidate-r6-assessment/single/history_and_guards.py > notes/wesley-six-candidate-r6-assessment/single/history-and-guards.out 2>&1
```

All five exited zero. Diagnostic completion is not a behavioral pass count:
the outputs deliberately include reproduced safe failures. No pytest suite was
run, so no `ORO_PARITY_ARTIFACTS` test mode was selected. All actual entrypoints
used local scripted inference/tool proxies; no paid or live calls occurred.

`ORO_PRIVATE_ROOT`/`ORO_PUBLIC_ROOT` were not assigned by these commands. The
published portable base resolves the repository from its own file path; the
new scripts explicitly prepend the published round-12 `single/` directory to
`sys.path` before importing it. Artifact digests are asserted by that base.

Coverage:

- Published R12-S1: 180 episodes = two current candidates × three label modes
  × (12 approvals + 12 requirements + six refusals).
- Published R12-S2: 40 episodes = two candidates × ten phrases × two prices.
- Published R12-S3: six synthetic world/objective combinations × four current/
  previous-private modules, plus six transitive TF6-helper controls. The
  recorded tool shapes are used with synthetic catalogs, not the complete
  historical public episode. These previous modules are our private code,
  not archived winner agents.
- New current runner: 136 episodes = 72 one-message approval controls (R11 and
  R12, including the current scoped-owner format), 40 Q03 minimal pairs, 16
  explained-property factorial controls, four Q04 controls and four Q08b controls
  at 30/45 steps. The small approval/Q08b catalog is synthetic; Q03 uses the exact
  published catalog and task declarations. Full actions, messages and model
  input contexts are saved in `entrypoints.json`.
- New history/guard runner: 16 historical Q03 episodes from Git `06c1461` and
  `bc55fe9`, plus ten current fabricated-owner controls. Historical source
  bytes, hashes and identities are saved in `history-and-guards.json` and loaded
  only into temporary files. No frozen base or historical control was edited.

An inline read-only parser checked all 180 reply lines for exceptions and
group/mode counts, and all 40 budget rows against their printed expected
outcomes; `published-summary.json` saves those counts and raw-output SHA-256
values. Current source/artifact identities are saved in the focused runner's
JSON and rechecked during final authoring validation. No current source, test,
builder, AGENTS file, review, baseline, winner or old output was modified.
