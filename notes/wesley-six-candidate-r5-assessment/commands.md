# Fifth-review assessment: command and evidence index

All work runs from `/work/_tensor/oro/private/oro` on `master`, starting at
`142e6c7d18790192dd7b8545d4a7b5b4013d194d`. No current source, generated
candidate, test or build input changes in this assessment.

Python assessment commands use `PYTHONDONTWRITEBYTECODE=1` and
`PYTHONPATH=/tmp/oro-private-test-deps`. Source-focused pytest explicitly uses
`ORO_PARITY_ARTIFACTS=0`. Direct entrypoint runners identify their source and
artifact paths explicitly; their repeated targets are not independent samples.

## Common provenance and read-only checks

```sh
python3 prepare_six_miners.py --check
python3 review_history.py --check
python3 candidate_structure.py --output notes/wesley-six-candidate-r5-assessment/structure.json
python3 notes/wesley-six-candidate-r5-assessment/corpus_provenance.py
```

Outputs are [check-six.out](check-six.out), [check-history.out](check-history.out),
[check-structure.out](check-structure.out), [structure.json](structure.json),
[corpus-provenance-final.out](corpus-provenance-final.out) and
[corpus-provenance.json](corpus-provenance.json). `corpus-provenance.out` is the
initial substring-only check; the final script additionally distinguishes exact
literal repetition from a substring in a longer utterance. Do not equate its
`Do it.` suffix match with a repeated complete shopper answer.

[before.json](before.json) captures the 4589 paths, modes and Git blob identities
from the immutable starting tree. [identity.json](identity.json) records the six
exact current source/artifact pairs and authenticates all 177 prior-delivery
manifest files. This authenticates the earlier 5178-case result; no whole-suite
rerun or build is claimed for this assessment. The six-file, history and all-pair
checks above exited successfully.

## Family diagnostics

- [SINGLE report](single.md), [commands](single/commands.md),
  [new entrypoint records](single/entrypoints.json) and
  [prior-style controls](single/legacy-controls.json): 232 current diagnostic
  episodes plus 16 exact prior-style controls, and separate unchanged published
  reruns. This includes explicitly identified prior private implementation Git
  blobs to verify the historical contradiction, not archived winner execution.
- [MULTI report](multi.md), [commands](multi/commands.md),
  [main records](multi/entrypoint-results.json),
  [supplemental records](multi/supplemental-results.json) and
  [adverse whole-answer controls](multi/veto-controls-results.json): 208 initial
  rows, including 24 invalid exploratory rows excluded from findings; 96 corrected
  supplemental rows and 16 adverse controls. The valid diagnostic total is
  184 + 96 + 16, including source/artifact duplicates. No exceptions or hangs
  were recorded, but many outcomes deliberately reproduce the reviewed defects.
- [MIXED report](mixed.md), [commands](mixed/commands.md),
  [entrypoint records](mixed/entrypoint-results.json) and
  [analysis](mixed/analysis.json): 472 episodes, with 236 source/artifact pairs
  agreeing and all 184 published artifact rows matched. The unchanged existing
  R4 source module also passes 264 cases; this focused gate does not replace a
  whole generated-artifact suite.

Diagnostic counts, published-script reruns and pytest counts overlap and must
not be summed into a purported unique passing acceptance score. Scripted
failures, valid controls and invalid exploratory fixtures are separated in each
family report. The original probes and saved outputs are never overwritten.

## Final preservation and assessment manifest

After all family reports and root documents are frozen:

```sh
python3 notes/wesley-six-candidate-r5-assessment/verify_assessment.py
git diff --check -- '*.md' '*.py' '*.json'
```

The verifier authenticates every original path against its starting Git blob,
checks all six exact candidate pairs and every prior delivery witness, parses
the new Python/JSON, validates local documentation targets, and checks the clean
pinned public reference. It writes [manifest.json](manifest.json), binding all
new reports, scripts and raw evidence without a self-hash cycle. Its console
output must not be redirected into a file that it is concurrently hashing.

The final commit contains assessment and prepared feedback only. Future source
repairs require source gates, frozen committed inputs, committed-input builds,
a fresh complete artifact suite and delivery/preservation checks. No live or
paid inference, wallet operation, submission, external message or push occurred.
