# MULTI common native verification commands

Working directory: `/work/_tensor/oro/private/oro`.
All inference/store behavior is scripted offline. No network, paid inference,
build, commit, registration or submission was performed by this family worker.

The provisional commands below are retained with their original input hashes in
[`source-final-seal.json`](source-final-seal.json):

```bash
PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 PYTHONPATH=/tmp/oro-private-test-deps python3 -m pytest -q tests/test_multi_r6_remediation.py --tb=short -x
PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 PYTHONPATH=/tmp/oro-private-test-deps python3 -m pytest -q tests/test_multi_specialization_common.py tests/test_specialist_candidate_parity.py tests/test_r3_recorded_tf6.py --tb=short
```

Their untouched outputs are `r6-twentieth.{out,err}` and
`source-final-21.{out,err}`. Post-gate SHA-256 verification is in
`source-final-verification.json`.

Earlier uniquely named raw runs retain stdout/stderr without normalization:

| Prefix | Selection | Role |
| --- | --- | --- |
| `existing-first` | R8 and R4 tests | Initial implementation failures |
| `new-first`, `new-second` | New common tests | Initial safety/quoted-object repair and retest |
| `focused-third` | New common, R8 and R4 | Developmental broad gate |
| `new-fourth` | New common | Refusal/liveness diagnostics |
| `refusal-fifth` | New common `-k 'refusal_with or unknown_rejection'` | Scoped negative/need diagnostics |
| `focused-sixth` | New common, R8 and R4 | Developmental 1762-pass run before later additions |
| `new-seventh` | New common | Later-revision fixture/implementation diagnostics |
| `later-eighth` | New common `-k later_money` | Later debt routing |
| `new-ninth` | New common | Fresh typed meaning diagnostics |
| `family-tenth` | All MULTI tests, specialist parity and recorded TF6 | Changing-input developmental run, not final |
| `meaning-eleventh` | New common `-k 'typed_meaning or later_money'` | 20-pass recovery controls |
| `early-twelfth` | V2, R2 and R3 tests, `-x` | Unknown-size source retention |
| `r3-thirteenth` | R3 tests | Act arguments and opaque physical predicates |
| `later-old-fourteenth` | R5, R6 and R7 tests, `-x` | Opaque-head guard |
| `affected-fifteenth` | New common, R3, R5, R6, `-x` | Original negative direction |
| `material-sixteenth` | R6 material/forged/wrong-scope subset | Source polarity diagnostics |
| `material-seventeenth` | Same subset | Rejected temporary recursive direction experiment |
| `source-eighteenth` | New common, R3, R5, R6 and specialist parity, `-x` | Negated particle direction discovered after 1054 passes |
| `source-material-nineteenth` | R8 `-k all_published_independent_conditions_survive` | 580-pass developmental material retention set |

Developmental processes overlapped edits and therefore do not bind one complete
final source state. Their causal failures are retained; they are not added to
final pass totals. The final two commands ran after the last source repair.

The later lower-direction audit discovered an unsafe new partial-money path
before C-common completion; therefore that provisional seal is superseded by
[`source-correction-seal.json`](source-correction-seal.json). The corrective
50-case expansion and neutral direction question are tested with:

```bash
PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 PYTHONPATH=/tmp/oro-private-test-deps python3 -m pytest -q tests/test_multi_specialization_common.py --tb=short
PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 PYTHONPATH=/tmp/oro-private-test-deps python3 -m pytest -q tests/test_multi_specialization_common.py tests/test_multi_r6_remediation.py tests/test_specialist_candidate_parity.py tests/test_r3_recorded_tf6.py --tb=short
```

Outputs: `correction-22.{out,err}` and `correction-final-23.{out,err}`.
The read-only audit output `lower-direction-audit.json` remains unchanged.

The final narrow typed-meaning negative-direction repair is sealed in
[`source-final-24-seal.json`](source-final-24-seal.json). It runs the same
second command against 278 new common cases plus unchanged R6/parity/TF6 tests.
Outputs are `correction-final-24.{out,err}`. The two read-only scope controls in
`meaning-negative-audit.json` and the two natural negative reproductions in
`meaning-negative-natural-audit.json` retain their original bytes.
# Protected common floor correction

The first complete rebuilt-artifact run (12,601 passed / 65 failed) and its
provisional artifacts were retained by the root at `379fa64`. Native diagnosis
stdout/stderr, state traces and temporary-overlay reproduction scripts are
preserved under `protected-floor/`; their `/tmp` paths identify the original
read-only diagnostic setup. Those overlays were not used for final acceptance.

The first stable native family gate retained six deictic-identity regressions:

```bash
PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 PYTHONPATH=/tmp/oro-private-test-deps \
python3 notes/six-candidate-specialization-update/run_check.py \
  multi-common-protected-floor-source -- \
  python3 -m pytest -q tests/test_multi*.py tests/test_specialist_candidate_parity.py --tb=short
```

Result: 4,627 passed / 6 failed, 309.14 seconds; wrapper inputs stable.

After the local closed-identity distinction and 16 positive/adverse controls,
the complete stable native gate uses a separate label and preserves all old
assertions:

```bash
PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 PYTHONPATH=/tmp/oro-private-test-deps \
python3 notes/six-candidate-specialization-update/run_check.py \
  multi-common-protected-floor-final-source -- \
  python3 -m pytest -q tests/test_multi*.py tests/test_specialist_candidate_parity.py --tb=short
```

See `../multi-common-protected-floor-final-source.json` for the final exact
command, all before/after input hashes, raw-log digest and result.

Final result: **4,649 passed**, zero failures/skips/errors, 305.24 seconds
(309.27-second wrapper), return code zero and unchanged before/after inputs.
The final post-gate source/test hash comparison is
`protected-floor/source-final-verification.json`; approved model policy and
native algorithm AST comparisons are
`protected-floor/model-and-algorithm-preservation-final.json`.
