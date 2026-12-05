# Independent MIXED monetary-direction audit

Status: **confirmed blocking common-checkpoint defects; not repaired by this
audit**. The parent requested a read-only review before the common checkpoint
was accepted. Both MIXED sources, all tests and the matrix adapter retain their
committed bytes. The provisional build is not evidence that these semantics
are correct.

The audit executes 60 synthetic episodes through the real current X0/X1
entrypoints, with ordinary declared cart, detail, quote, shopper and purchase
tools. The semantic oracle supplies `budget:null` and exact source-bound
partial monetary metadata, then a separately fresh purchase Yes. No network or
real inference is used. Every query, source hash, parser result, registered
debt, retained answer, shopper message and actual action appears in
[results.json](mixed-money-direction-audit/results.json).

## Two confirmed mechanisms

### A. Original equality can be replaced by an ordinary weaker answer

For **both** controllers, `equal to 30 credits` and `exactly 30 credits` are
classified as unresolved numeric operands, not equality. The original source
record is accepted into the partial monetary registry. The runtime asks a
relation clarification, accepts `at most 30 credits`, then buys at 29 after
the distinct final purchase Yes.

The source alignment, unit, action and question freshness are real. The defect
is that these witnesses do not establish that an independently stated equality
was withdrawn. A relation answer to a generic clarification is not an explicit
whole-object replacement of the original hard constraint. Separate purchase
consent cannot perform that replacement either.

Controls: a fresh `exactly 30 credits` answer correctly blocks 29 and allows
30. Fresh `around 30 credits` and bare Yes remain unresolved and do not buy.
Thus this is a demonstrated original-relation ownership defect, not failure
of every current money-answer or approval guard.

### B. A null scalar budget skips already recognized source bounds

For **both** controllers, the original parser already recognizes
`no less than 30 credits`, `not lower than 30 credits` and
`at least 30 credits` as inclusive lower bounds. The supplied unknown-relation
metadata is rejected because the relation is not unresolved. That rejection
is silent. With no registered debt and a null scalar upper budget, the final
payable function skips reading the original source at all. The miner buys at
29 after only the ordinary purchase approval: no financial question occurs.

A lower bound is not a scalar upper cap, so null is an appropriate scalar
budget representation; the separately recognized source lower relation must
still be enforced. Calling this merely an unrecognized-lower spelling would
be incorrect: the saved original parser rows have the correct direction.

The same skip also permits 31 for original `at most 30 credits` and
`under 30 credits` when the scripted decoder supplies a null scalar budget
and falsely calls the recognized relation unknown. Those upper-bound partial
claims are **not a truthful complete representation**. They demonstrate that
rejected partial metadata does not currently force fail-closed handling of an
independently readable source constraint; they are not evidence that the old
correctly compiled numeric-cap path fails.

## Intentional approximate/unknown clarification

`around 30 credits` does not independently establish a hard upper or lower
bound. Its source-bound clarification can legitimately establish an explicit
current upper/lower relation. Both controllers buy at 29 under the stated
upper bound and at 31 under the stated lower bound, while blocking the opposite
side. No tolerance, conversion or implied cap is assumed. These valid examples
must be kept separate from discharging an original explicit equality/lower
condition.

## Settled recommendation for a repair decision

1. Retain every original applicable financial relation even when there is no
   scalar upper budget or a partial record is rejected. Unknown/invalid partial
   metadata cannot remove an independently readable source operand.
2. Before discharging a debt, prove that the fresh bound preserves the original
   relation's source-owned direction/equality and relevant operator/amount/unit
   scope. Keep independent and stricter sibling operands.
3. If that preservation is unknown or the user intends to change the relation,
   obtain explicit authority replacing the **whole exact quoted original
   object**, with a fresh registered readback of its replacement. Do not treat
   a plain `At most ...` reply or a later purchase Yes as that authority.
4. Preserve real relation changes through the native revision/confirmation
   mechanisms, actual message/step reserves and separately fresh final approval.
   Approximate source intent and complete financial operators remain distinct.
5. Add actual-entrypoint below/equal/above and dishonest partial-record controls,
   including multiple operands, null scalar budgets, original lower/equality
   versus weaker answers, exact replacement versus generic Yes, literal units
   and changed scope. Re-freeze the affected sources before any accepted common
   build. This audit itself makes no such source changes.

## Reproduction

```bash
env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 python3 notes/six-candidate-specialization-update/mixed-money-direction-audit/probe.py
```

The script refuses to overwrite an existing `results.json`; copy it into a new
evidence directory for a new checkpoint. The original raw stdout/stderr are
`probe.stdout` and `probe.stderr`, including unsanitized runtime telemetry.
The source hashes in all sixty results match the provisional common inputs:
X0 `b188add4e4c72854e02977da5d584beecd20b6c15037f972afecc9daeb67d245`,
X1 `e4e4b26e5559f2f417f4a8167135466e27e501cd000249c6e2933cfa077cf681`.

No competition score, frequency estimate, future stock/price guarantee or
native strategy superiority follows from these deterministic safety controls.
