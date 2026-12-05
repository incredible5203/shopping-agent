# Sixth-review assessment commands and evidence

Working directory: `/work/_tensor/oro/private/oro`, branch `master`.
Starting review commit: `ad1bc90abf92de1a95741a5de8f855a69c98a226`.
All Python commands use `PYTHONDONTWRITEBYTECODE=1`; scripted runtime checks
also use `PYTHONPATH=/tmp/oro-private-test-deps`. Source-only pytest explicitly
sets `ORO_PARITY_ARTIFACTS=0`. There is no live or paid model call.

## Shared read-only checks

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 prepare_six_miners.py --check > notes/wesley-six-candidate-r6-assessment/check-six.out 2>&1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 review_history.py --check > notes/wesley-six-candidate-r6-assessment/check-history.out 2>&1
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/wesley-six-candidate-r6-assessment/verify_identity.py > notes/wesley-six-candidate-r6-assessment/identity.out 2> notes/wesley-six-candidate-r6-assessment/identity.err
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/wesley-six-candidate-r6-assessment/corpus_provenance.py > notes/wesley-six-candidate-r6-assessment/corpus-provenance.out 2> notes/wesley-six-candidate-r6-assessment/corpus-provenance.err
```

All four commands exited 0. `identity.json` authenticates the six exact reviewed
source/artifact pairs, their static/model contracts, committed build provenance
and all 123 prior-delivery bound files. It authenticates the earlier 5924-pass
artifact-suite stdout/XML; it does not rerun or relabel that historical suite.
`corpus-provenance.json` checks 305 frozen Python test/probe files against 62
full corpus texts and records the two exact repeats and its limited scope.

`before.json` records every original Git mode/blob/path from the immutable
starting tree. Final preservation hashes actual bytes with Git's blob framing
and compares all 4845 original paths against that tree, rather than trusting
invented expected checksums.

## Family scripted replays

Exact commands, result inventories, helper/entrypoint distinctions and focused
existing-regression results are in:

- [SINGLE commands](single/commands.md) and [assessment](single.md).
- [MULTI commands](multi/commands.md) and [assessment](multi.md).
- [MIXED commands](mixed/commands.md) and [assessment](mixed.md).

Published probe modules are imported read-only or replayed through new wrappers
that place new results in this assessment directory. No original probe/result
destination is overwritten. Historical SINGLE controls use prior private miner
Git sources; no downloaded winner code is executed. New replay counts are
scripted episodes, and overlapping family controls are not unique benchmark
populations. A helper returning false/unknown is not itself a wrong purchase.

During final editorial review, wording was narrowed to the actual primary-line
recommendations and current underlying grammar, rather than attributing an
unmade claim that Wesley denied typed APIs or required dropping alternatives.
No replay result changed. SINGLE preserves its first check and binds the final
report in `single/final-check-after-fairness.json`; MULTI preserves `record.json`
and binds the final report in `multi/record-after-editorial-clarification.json`.
The root manifest covers both earlier and final metadata, and the final reports.

## Final preservation and evidence binding

After all family records and root assessment/feedback are finalized:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/wesley-six-candidate-r6-assessment/verify_assessment.py
git diff --check -- '*.md' '*.py' '*.json'
```

Run the manifest writer without redirecting stdout into the directory it is
hashing. It checks all original bytes, unchanged source/artifact identities,
prior delivery witnesses, new Python syntax, JSON, local Markdown links and
the clean pinned public checkout. Only new assessment documents, scripts and
outputs may be added. `manifest.json` binds those files without its own hash
cycle. Do not edit a bound file afterwards without a justified new validation.

No sources, generated miners, existing tests, builders, original reviews,
probes, saved reports, frozen bases, controls or winner records are changed.
No build, live inference, network request, wallet operation, submission,
external message or push occurs. A future implementation needs separate source
gates, committed-input builds and a new whole generated-artifact suite.
