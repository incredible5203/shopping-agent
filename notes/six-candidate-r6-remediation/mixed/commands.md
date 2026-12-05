# MIXED R6 commands and evidence

All commands ran from `private/oro` with `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=/tmp/oro-private-test-deps`, `ORO_PARITY_ARTIFACTS=0` for source tests. Tests use offline scripted proxies; none call external inference.

The exact final broad invocation, input identities, output hashes and exit code are machine-recorded by `run_final_v2.py` in `final-v2-family-source.json`. `final-v2-before.json` is written before pytest starts. `run_source_gate.py` and the earlier `final-family-source.*` preserve the superseded run, whose input-change flag must not be interpreted as a final pass.

Intermediate pytest commands used `python3 -m pytest -q`, `--tb=short`, `--junitxml=notes/six-candidate-r6-remediation/mixed/<label>.xml`, `-o junit_family=legacy`; stdout/stderr were redirected to the same fresh label `.out`/`.err`. The family test input list appears in each final runner. Focused selectors are visible in their test names/JUnit:

- `first-primary-gate`: new test file, `-k X0`.
- `second-gate`, `third-gate`, `pre-freeze-gate`: the evolving new test file.
- `first-history-gate`, `second-history-gate`: historical family inputs, then combined new and historical inputs.
- `first-unit-gate`: `-k literal_monetary`.
- `second-unit-gate`: `-k 'literal_monetary or stronger_witness'`.
- `fourth-targeted-gate`: new and R3 files, `-k 'current_refusal or matched_suite_money or literal_monetary'`.
- `fifth-targeted-gate`: new and R3 files, `-k 'current_refusal or matched_suite_money or generic_deictic or witness_arguments or runtime_envelope'`.
- `semantic-handoff-gate`: `-k scoped_model`.
- `continuation-gate`: `-k 'contextual or generic_deictic or scoped_model'`; superseded unsafe continuation-exemption increment, never final.
- `bound-action-recovery-gate`, `bound-action-recovery-corrected-gate`: `-k 'continuation or stronger_witness'`.
- `personal-desire-gate`: `-k 'personal_desire or continuation or scoped_model'`.

`debug_recovery.py` preserves actual calls/runtime state while investigating the meaning-question planner issue. `personal_request_probe.py` preserves the four unsafe property entrypoints that justified reopening the initial freeze. `apply_*.py` are historical edit records, not final validation commands and must not be replayed against final source files.

Only new MIXED sources/test/report/evidence were authored here. All older review/probe/corpus/output files were read-only imports. The sole historical test identity update and all shared documentation/build work belong to root.
