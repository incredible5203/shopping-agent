# Reproduction commands

Run from the private repository root. All pytest commands below use:

```sh
export PYTHONPATH=/tmp/oro-private-test-deps
export PYTHONDONTWRITEBYTECODE=1
export ORO_PARITY_ARTIFACTS=0
```

The temporary dependency directory supplies pytest only; no test relies on an earlier `/tmp` source export. Exact historical miner controls are exported by `git show bad55bb:implementations/multi_optimizer/<source>` into a pytest-owned temporary directory.

The final stable complete family run is:

```sh
python3 -B notes/six-candidate-r11-remediation/multi/run_gate.py family-source-final
```

The helper saves the actual complete pytest argument list, environment, exact source/test hashes before and after, elapsed time, return code, JUnit executed counts and raw-output hashes in `family-source-final.json`. Its raw pytest output is `family-source-final.stdout`/`.stderr`; the caller's own output is `.runner.stdout`/`.runner.stderr`. No test is selected away by the default command: every `tests/test_multi*.py` file plus `tests/test_specialist_candidate_parity.py` is included.

The original failed complete source run used the same helper with label `family-source-1`. It remains a failed stable run, not superseded raw evidence. The coordinator-owned six-case R8 current-protocol migration occurred after that run and before the final one; its exact test-file hashes appear in both JSON records.

Focused diagnostic commands (each redirected to its corresponding `.stdout` and `.stderr` files):

```sh
python3 -B -m pytest -q tests/test_multi_optimizer_v2.py tests/test_multi_r10_remediation.py tests/test_multi_r11_remediation.py tests/test_multi_r8_remediation.py tests/test_multi_specialization_common.py tests/test_multi_six_remediation.py -k 'nonverbose_none_response or generic_403 or closed_negative_identity or published_assent_direct or fresh_meaning_confirmation_of_rejection or explicit_scoped_withdrawal_matches or unknown_role_recovers or plain_upper_readback or punctuation_spanning or failed_listing or informative_same_operand or actual_scoped_withdrawal or unowned_argument or same_native_old_control' --junitxml=notes/six-candidate-r11-remediation/multi/phase6-focused.xml
python3 -B -m pytest -q tests/test_multi_r8_remediation.py tests/test_multi_specialization_common.py tests/test_multi_r11_remediation_interfaces.py -k 'published_assent_direct or unknown_role_recovers or optional_question_cannot' --junitxml=notes/six-candidate-r11-remediation/multi/phase7-focused.xml
python3 -B -m pytest -q tests/test_multi_r11_remediation_interfaces.py -k 'missing_route_on_one' --junitxml=notes/six-candidate-r11-remediation/multi/route-floor.xml
python3 -B -m pytest -q tests/test_multi_r8_remediation.py tests/test_multi_specialization_common.py tests/test_multi_r11_remediation.py tests/test_multi_r11_remediation_interfaces.py -k 'published_assent_direct or unknown_role_recovers or optional_question_cannot or missing_route_on_one or unowned_argument or actual_scoped_withdrawal or informative_argument' --junitxml=notes/six-candidate-r11-remediation/multi/phase8-focused.xml
```

Phase1–phase5 and `focused-first` are development outputs. Their mutation scripts are preserved as development provenance, not runtime miner dependencies. The source-patch scripts are not production tools and must not be rerun on the already-patched sources. `source-preservation.json` uses AST parsing of exact `bad55bb` Git source and current source, not a trusted model response, to verify unchanged `InferenceModelPolicy` and enumerate changed versus unchanged native functions.
