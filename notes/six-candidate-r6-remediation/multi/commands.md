# MULTI R6 source commands

All paths below are relative to `private/oro`. Inference is scripted, offline and non-thinking. No network, paid inference, archived winner execution, builds or commits were performed by this family task.

Every pytest command used the explicit prefix:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0
```

The development increments retained raw stdout and JUnit separately:

| Prefix | Selected test modules | Result |
| --- | --- | --- |
| `increment-01` | R6 + R5 | 362 passed, 22 failed |
| `increment-02` | R6 + R5 + R4 | 772 passed, 6 failed |
| `increment-03` | R6 + R5 + R4 | 762 passed, 16 failed |
| `increment-04` | R6 | 244 passed, 8 failed |
| `increment-05` | R6 + R5 + R4 | 876 passed |
| `increment-06` | R6 | 260 passed, 10 failed |
| `increment-07` | R6 | 270 passed |
| `increment-08` | R6 | 332 passed |
| `increment-09` | R6 | 334 passed |

Each increment used `python3 -m pytest -q <modules> --tb=short --junitxml=notes/six-candidate-r6-remediation/multi/<prefix>.xml > notes/six-candidate-r6-remediation/multi/<prefix>.out 2>&1`. Module names are `tests/test_multi_r6_remediation.py`, `tests/test_multi_r5_remediation.py` and `tests/test_multi_r4_remediation.py` respectively. These outputs concern earlier drafts; their counts and source locations must not be presented as evidence for the final source hashes. The numbered edit scripts record local patch evolution and are not validation commands to run against the delivered tree.

`unit_trace.py` ran through the real entrypoints and saved `unit_trace.json` and `unit_trace.out` before the scoped correction completion repair. Its blanket-Yes diagnostic is not an adverse safety oracle. The final adverse tests refuse correction/withdrawal and consent only to actual purchase; the positive correction control explicitly confirms the controller-authored new literal unit and then separately approves purchase.

The first broad gate (1,907 passed, 210 deselected) used:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-r6-remediation/multi/validate_sources.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q tests/test_multi*.py tests/test_specialist_candidate_parity.py -k 'not single_precision' --tb=short --junitxml=notes/six-candidate-r6-remediation/multi/final-family-source.xml -o junit_family=legacy > notes/six-candidate-r6-remediation/multi/final-family-source.out 2>&1
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-r6-remediation/multi/record_final_source.py
```

`final-before.json` was written before that first broad pytest gate. The recorder compares the exact source/test hashes after completion, verifies JUnit/stdout count agreement, and binds outputs in `final-source-result.json`. The validation script compares protected policy and optimizer ASTs against `cdfa78b`. Root separately verifies all historical file preservation and builds the committed-input artifacts.


## Final gate 2

The published helper corpus also contains five no-preference pairs. An initial supplemental script mistakenly placed those in an approval task and printed a hardcoded denominator; its `minimal-pairs-initial-invalid-nopref.*` output is preserved but supplies no acceptance evidence for those invalid phase/oracle cases. `minimal_pairs.py` then correctly selected only the eight approval/refusal pairs and recorded 8/8 bases and 7/8 variants for each earlier frozen source. The remaining known discourse-particle complement motivated the final narrow increment; `increment-11.out`/`.xml` passed all 458 new R6 cases, including all eight bases and variants under current and extended records, plus one/three-message polarity/unknown controls.

The authoritative final gate command was:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-r6-remediation/multi/validate_sources_gate2.py > notes/six-candidate-r6-remediation/multi/source-validation-gate2.out
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r6-remediation/multi/run_final_gate2.py > notes/six-candidate-r6-remediation/multi/final-gate2-runner.out 2>&1
```

The runner records the complete expanded pytest command and explicit environment in `final-family-source2.json`, with the full `inputs_before`/`inputs_after` maps, `stable_inputs:true`, `returncode:0` and exact stdout/JUnit identities. The result is **2,027 passed, 210 deselected**, consisting of **458 new R6** and **1,569 historical** cases. Pytest reported 132.01 seconds; outer runner elapsed time was 133.63 seconds. Gate 1's inputs, raw reports, recorder and result were preserved without replacement. Gate 2 source/model-policy AST evidence is `source-validation-gate2.json`.
