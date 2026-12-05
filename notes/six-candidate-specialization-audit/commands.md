# Specialization audit commands

Working directory: `/work/_tensor/oro/private/oro`, master checkpoint
`5599202efec1eb5f19e9c5d7e77cffa7372ab7c5`. All inference/store outputs are
scripted locally. Every current target is explicitly loaded from its generated
filename and authenticated against its source/manifest.

Family sources, commands and full evidence are linked in `single.md`, `multi.md`
and `mixed.md`. All new output belongs to this audit; no old result destination
was reused. The authoritative focused records have 14 SINGLE, 8 MULTI, 8 MIXED
and 16 cross-specialist episode traces. Overlapping task shapes and superseded
attempts are not additional independent competition samples. MIXED additionally
ran the existing 24-test generated-artifact parity selection; it is not a niche
performance benchmark. The entire historical suite was not rerun.

The root cross-specialist command was:

```bash
env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=1 python3 notes/six-candidate-specialization-audit/compare_specialists.py > notes/six-candidate-specialization-audit/compare-specialists.json 2> notes/six-candidate-specialization-audit/compare-specialists.stderr
```

The first attempt used `compare-specialists-first.stdout` and
`compare-specialists-first.stderr`, retained unchanged. Its reporter incorrectly
expected a top-level `id` for a line-array order; the runtime episode had not
failed. The final reporter flattens the supported actual order lines before
checking exact quantity and eligible/cheapest identifier. All final episodes
have `failure: null`; twelve complete correctly and four tight-optimum episodes
remain safely unresolved. A safe unresolved result is not called task success.

The record/seal command, after all notes and family evidence are complete:

```bash
env PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-specialization-audit/record_audit.py
env PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-specialization-audit/record_audit.py --verify-only
```

It checks every starting tracked file against its Git blob, verifies the clean
pinned public reference and six current source/artifact identities, records
implementation history, validates new Python/JSON and Markdown links, and seals
the new records. The new manifest excludes itself; the final English Git commit
binds it. After commit, append `--committed` to the verification command to
compare each new record and the manifest with committed bytes. Reruns of probe
commands must use new destinations to preserve these raw outputs.
