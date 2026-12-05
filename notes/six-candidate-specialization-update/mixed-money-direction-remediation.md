# MIXED original monetary relation preservation

This supplements the unchanged [read-only audit](mixed-money-direction-audit.md)
and the provisional [common record](mixed-common.md). The common checkpoint was
explicitly withheld after the audit reproduced incorrect purchases. The
provisional artifacts, audits and original raw outputs remain historical
evidence; they are not accepted controls for later optional-policy comparisons.

## Finite accepted repair

The two confirmed R2 defects are repaired in the existing X0/X1 controllers,
retaining provisional identities v12/v10:

* The original applicable source money bounds are evaluated even when there
  is no scalar upper budget and an unknown-relation declaration is rejected.
  Correctly read lower bounds therefore remain hard constraints. False partial
  metadata cannot erase a readable strict/inclusive upper bound either.
* An original source-bound equality debt retains independently recovered
  equality rows while a fresh ordinary upper/lower clarification is added.
  `At most 30 credits` no longer turns an original equality to 30 into permission
  to buy at 29. The retained original relation and the new relation both hold.

A genuinely intended correction can replace only the complete exact quoted
debt object. The runtime's registered question explicitly describes that
operation. The fresh actual answer must use:

```text
Replace "equal to 30 credits" with "at most 30 credits"
```

Both quoted operands are decoded as JSON strings. A partial/wrong original
quote, unowned trailing material, an unsupported replacement relation, a
foreign literal unit or changed question scope cannot authorize replacement.
Every other source operand and independent duty remains intact. This is a
source correction, never purchase consent; separate current final approval is
still mandatory.

For other original directions that remain unproved, a plain replacement bound
does not discharge the source. It needs that exact whole-object correction.
An explicitly approximate `around <amount> <unit>` target can still be clarified
into a precise upper/lower/exact/range requirement without inventing a tolerance
or cap. A quote cannot exclude an outer source negation to manufacture this
approximate/equality ownership.

The complete general money parser was not relaxed to accept previously
incorrect fully compiled inclusive-cap records. In particular, adding these
partial-recovery witnesses is distinct from blessing an old fake complete
interpretation of an equality/non-upper request as an inclusive upper cap.
All ordinary source, procedure, cost, stock, literal-unit, quantity, message,
step, approval and unknown-effect guards remain in their native controllers.

## R6 direction check

Six actual-entrypoint controls deliberately label the fresh meaning response
as acceptance despite `No, that was a new request.`,
`No, that is a separate condition.`, or
`Not at all; I meant a requirement.`. All six block purchase. The existing
MIXED meaning-answer direction checks already reject these forged claims, so
no additional meaning implementation was changed for that MULTI counterexample.

## Validation and freeze

The common test file now has 260 cases: its prior 140 plus 120 initial/later
lower/equality/below/equal/above, null-cap malformed metadata, exact/partial/
wrong-unit/sibling correction, outer-negation and negative-meaning controls.
All **260 passed in 33.29 seconds** in `repair-common-all.stdout`.

The first new-control attempt passed 118/120 and failed two *fixture* assertions:
the test incorrectly required rejecting 30 under `not under 30`, which actually
means `>= 30`. The control now uses 29. The original failure and telemetry
remain in `repair-first.stdout`; no valid behavioral assertion was weakened.

The final exact source/test identities are in
[repair-freeze.json](mixed-money-direction-audit/repair-freeze.json):

| Source | UTF-8 bytes | SHA-256 |
| --- | ---: | --- |
| X0 orchestrator v12 | 489110 | `a31119a8982ffea231050fa750b9807dd4126facd0f0ba8e8dde02b2d0c2bddd` |
| X1 transaction workflow v10 | 211452 | `85f650c5fdc5c71b037781cfb41ac36c01773f1f6e95cf67394ff78a41a9cc99` |

Both inference-model policy ASTs remain unchanged from `60a8794`. The stable
follow-up gate runs the new common cases, all MIXED R8 cases, alternate
contracts, the original round-four actual cart/recovery entrypoints and the
shared specialist parity cases, with source mode explicitly selected:

```bash
env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 -m pytest -q -p no:cacheprovider tests/test_mixed_r8_remediation.py tests/test_mixed_specialization_common.py tests/test_mixed_alternate_contracts.py tests/test_mixed_round4_remediation.py tests/test_specialist_candidate_parity.py --tb=short
```

Its unedited outputs are `mixed-money-direction-audit/repair-final-source-gate`
with `.stdout`/`.stderr` suffixes: **1556 passed in 194.44 seconds**. The four
frozen source/test hashes remain unchanged afterward, as recorded in
`mixed-money-direction-audit/repair-final-check.json`. The root's committed-input rebuild and new
complete artifact suite remain required before declaring the common checkpoint
complete. No optional specialization, source-wide grammar investigation,
network/inference dispatch, build, submission or commit was performed by this
family repair task.
