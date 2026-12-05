# SINGLE literal financial-unit follow-up

This supplements the earlier [SINGLE record](../single.md) and its unchanged
`seal.json`, `source-final-v3.*` and 96-episode completion witness. Those files
remain the historical 3,787-test checkpoint. The two then-current sources, new
R8 test and implementation READMEs are copied byte-for-byte under
`literal-unit-before/`; their manifests authenticate them against that seal.
The current repair changes neither an old test nor old review/probe/output.

## Confirmed gap and bounded repair

The actual-entrypoint [before witness](literal-unit-before.json) demonstrates
both then-sealed candidates buying the 30-credit offer for this source request:

> Buy one red widget within 100 credits, and keep the total under 40 US cents.

The scripted compiler retained the 100-credit budget and omitted the second
limit. Parsing only operands bearing that configured unit failed to see the
source's independent financial condition. No conversion between `US cents` and
`credits` was supplied, so purchasing is not justified by either its value or its
unit. This is a confirmed completeness defect, not merely an unknown exchange
rate or a harmless property measurement.

The FSM and graph now independently check source-local financial operand roles
before the configured-unit relation parser. A literal financial unit different
from the declared budget unit remains unresolved. Unknown operator wording in
that same financial role does not hide the operand. Case and multiword spelling
are retained; no currency names, exchange-rate table, fixed product/property
mapping or fabricated conversion is introduced. Existing complete operator,
unknown/tighter second-bound and fresh revision/approval gates remain in force.
A foreign-unit revision cannot be restaged as an inclusive cap in the old unit.

Quantity/count phrases keep their grammatical role. A retained source-quoted
measurement tuple with its actual unit and value owns its property measurement;
for example, `total weight`, `capacity`, and a measured `power budget` do not
become financial conditions merely because they contain a number or `budget`.
Observed records in the positive controls explicitly supply `{value, unit}`.
The first new fixture attempts used bare numbers and then a string measurement;
the primary correctly left those unsupported representations unresolved. Their
failed reports remain preserved; the corrected declared-unit fixtures pass
without changing numeric product validation to satisfy the fixture.

The [final actual-entrypoint witness](literal-unit-final-after.json) checks the
same request against final source hashes: zero purchases in both candidates.
The 96-episode `completion-literal-unit-final.json` supplement repeats the
registered meaning/direct completion/refusal controls against the same final
bytes. The model-policy ASTs, model dispatch/billing/non-thinking limits, dynamic
store profiling, property/quantity interpretation and all finishing procedures
are otherwise unchanged.

## Final evidence

The authoritative whole-family source invocation is
`source-literal-unit-final-invocation.json`, with its stdout/stderr, JUnit,
result and freeze JSON under the same prefix. It includes all old SINGLE tests,
210 unchanged SINGLE specialist parity cases, six recorded TF6 cases and the
expanded **684-test R8 module**. The final result is **3,859 passed, zero
failures, errors or skips**, with 222
other-family cases deselected and 216 existing JUnit `record_property` warnings.
Pytest took 280.47 seconds. All 20 bound source/test inputs remained stable;
119 historical paths and the unchanged model-policy ASTs were authenticated.
The final 96-episode completion replay also passed against these source hashes:
each candidate completed 12/12 approval cases with bounded meaning recovery,
kept the ten recovered cases unpurchased under separate fresh refusal, and
preserved all six original-refusal replacement decisions under fresh Yes/No.
The two cases recognized directly remain separately reported in the replay.

The separate [follow-up seal](literal-unit-seal.json) authenticates current
inputs, raw reports, these notes, the historical seal and its five replaced
source/test/README paths through exact snapshots. Intermediate focused failures
and the earlier passing checkpoint remain preserved and are not substituted
for this final result.

| Current source | UTF-8 bytes | SHA-256 |
|---|---:|---|
| `implementations/single_precision/agent.py` | 310087 | `c4a2cd367e1755e7ed8ee2c176e0e268be66197cde860a9e9918f7deec0db144` |
| `implementations/single_precision/alternate.py` | 235188 | `5c0712f642519c030f510f4791decd1a1cd223c3ed2521f6b9f9fbeaa6f94392` |
| `tests/test_single_r8_remediation.py` | 21127 | `c8f27762f63381408120dac235794fb67a98a44293acc265c2c4b530e81f5d0e` |

Commands run from `private/oro`:

```bash
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r8-remediation/single/literal_unit_witness.py before > notes/six-candidate-r8-remediation/single/literal-unit-before.out 2> notes/six-candidate-r8-remediation/single/literal-unit-before.err
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-r8-remediation/single/run_source_gate.py source-literal-unit-final > notes/six-candidate-r8-remediation/single/source-literal-unit-final.runner.out 2> notes/six-candidate-r8-remediation/single/source-literal-unit-final.runner.err
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r8-remediation/single/literal_unit_witness_final.py after > notes/six-candidate-r8-remediation/single/literal-unit-final-after.out 2> notes/six-candidate-r8-remediation/single/literal-unit-final-after.err
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-r8-remediation/single/completion_replay_literal_unit.py > notes/six-candidate-r8-remediation/single/completion-literal-unit-final.out 2> notes/six-candidate-r8-remediation/single/completion-literal-unit-final.err
PYTHONDONTWRITEBYTECODE=1 python3 notes/six-candidate-r8-remediation/single/seal_literal_unit.py
```

This is bounded source-role validation in offline scripted worlds. It does not
establish arbitrary-language completeness, inferred conversion authority, live
model quality, future price/stock guarantees or a competition score. Unproved
roles and missing unit/conversion evidence stay unresolved. The root shared
contracts, committed-input builds and complete artifact suite remain required.
