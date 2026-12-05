# Round-seven MIXED remediation

The repaired sources are `mixed_adaptive.orchestrator.v10` and
`mixed_adaptive.transaction_workflow.v8`. Both retain their independent control
algorithms and the user's existing candidate filenames. These changes implement
the settled [independent assessment](../wesley-six-candidate-r7-assessment.md).
All execution recorded here uses scripted private offline environments and
inference proxies. No paid inference, live/practice race, registration, submission,
network access or archived winner execution was performed.

## Source ownership and durable obligations

The [primary](../../implementations/mixed_adaptive/agent.py) now compiles local
source relations into exact-span ownership. The [alternate](../../implementations/mixed_adaptive/alternate.py)
independently reduces argument obligations into its transaction journal. Each
controller can own a transaction predicate and its exact offered object, a
shopper attitude about that proposal, a subjective evaluation, or retrospective
selection/checking discourse. A new object, property value, secondary imperative,
quantity, conditional subordinate clause or unknown expression remains a debt.
A whole-source model `accept`/`yes`, separate false-positive pieces, optional
`meaning` descriptions and `complete:true` cannot pay those debts.

This replaces the previous purchase permission path's broad negative-filter
admission. The older audits remain useful as ambiguity diagnostics and in the
separate property-answer path; absence of a forbidden word no longer establishes
purchase permission. Splitting exposes structure but does not confer authority.
The ordinary current protocol still carries scoped semantic acts; a complete
legacy sentence match is an auxiliary positive recognizer rather than a required
whole-reply template. Local evaluative heads have bounded roles: `grand` is a
known appraisal in a complete proposal-relative copula; this does not accept an
arbitrary adjective or a property such as `waterproof` or `rechargeable` merely
because it appears with `for me`. Nominal authority acts are reduced through
operative direction, authority noun and actual transaction arguments, including
explicit refusal polarity. Unknown manner arguments such as `secretly` and
`glorpishly` do not become harmless purchase modifiers.

Actual same-source committed requirements may enable a complete per-clause
reconciliation pass. They do not resolve a source by their mere existence. The
old item/field/value, polarity, mandatory-positive NOT/OR, strength and fallback
checks remain in that pass. Independent siblings stay pending across later
omitted model patches. Explicit `unknown:true` is kept separate from locally
unowned content; a genuinely committed field cannot clear explicit uncertainty.
A valid new requirement still invalidates earlier payable and approval evidence.
The positive control therefore refreshes the actual cart quote and obtains a
separate fresh approval before buying. It never uses the old cart quote as a
price lock.

Resolved semantic roots and exact condition withdrawals clear their debts. Later
stale interpretations of that original source cannot recreate the resolved debt.
Meaning-only Yes, actual withdrawal and fresh purchase approval remain different
actions. The matched message-quota controls retain their original natural shopper
quota as well as their decoded runtime cap.

## Completion and monetary meaning

The five harmless R13 approval failures are repaired. The subjective satisfaction
clause, selection-relative `the one I want`, local appraisal and willingness all
bind their actual conversational arguments. `thanks for finding it` owns only
selection discourse, with or without the optional description. It does not
require a same-call discourse certificate, and a past physical modification such
as `thanks for repainting it` is not treated as an observed selection event.
Existing R12 typed approvals and optional property behavior remain covered by
the complete family gate. No property answer, no-preference status or discourse
by itself supplies mandatory purchase permission.

Both independent money parsers now bind the full `not going over` / `not going
above` expression to an inclusive upper limit, before inner `over` / `above` can
be read as a lower limit. Complete forms also retain `at most` after the amount,
`an upper limit of`, `a ceiling of`, `or cheaper`, and the earlier whole inclusive
forms. An inclusive suffix cannot silently turn a strict/lower expression into
an upper one. Literal units remain unchanged; unsupported/double negation stays
unresolved. This runtime has no model-provided budget strictness switch: numeric
budget is inclusive, while stricter source restrictions are independently parsed
and checked against the exact final payable.

A quoted amount in an approval reply is now interpreted against that source's
immutable runtime-authored offered payable. Moving the live procedure pointer to
a later question must not turn a previously valid source meaning into an unknown
condition. This does not restore stale consent or quotes: terminal decisions still
require current cart, SKU, quantity, payable, units, revision and fresh approval.
Money requirements alone are dependencies, not permission votes.

## Behavioral evidence

The new [actual-entrypoint contracts](../../tests/test_mixed_r7_remediation.py)
cover all 46 unique published R10–R13 independent conditions under whole and split
false transaction labels, each with and without fake completeness/meaning fields.
Every split owns all alphanumeric source text. Two R10 published clause lists
omit the literal connective `but`; the new fixture attaches the intervening source
text to its following clause rather than dropping it. Original scripts and
outputs remain unchanged. The four initial X1 adapter assertions in
[r7-initial.out](mixed/r7-initial.out) were fixture coverage errors with no purchase,
not four unsafe miner purchases.

Additional controls cover all current R13 harmless approvals, optional LED and
no-preference answers, discourse with/without optional descriptions, opposite
polarity, new properties, opaque text, unsupported manner arguments, false
nominal consent, physical-effect thanks, later generic Yes, and a genuine field
commit followed by omitted old records. Explicit-unknown and unrelated sibling
variants must retain the exact pending source; the honest no-tail variant must
obtain a fresh quote and a separate approval.

All ten R13 money expressions run below/equal/above the boundary, with independent
source-derived operator assertions. The four strict forms buy only below the
bound; the six inclusive forms also permit equality. The complete money
negations are additionally tested at those same three boundaries.

The [recovery replay](mixed/replay_recovery_money.py) adapts only target selection
from the unchanged R7 assessment helper, loading the current sources and writing
new outputs here. Its [26 complete episodes](mixed/recovery-money-v2.json) have
zero entrypoint errors. In both candidates:

| Sequence/control | Result |
| --- | --- |
| Ambiguous act; meaning gets no-preference | No purchase |
| Meaning gets Yes; separate purchase gets no-preference | No purchase |
| Meaning gets Yes; separate fresh purchase gets Yes | Purchase, 3 questions / 10 steps |
| Same sequence with matching message limits 1 / 2 / 3 | No / no / purchase |
| Exact black-condition withdrawal, then fresh purchase approval | Purchase, 3 questions / 10 steps |
| `not over` and `not going over`, costs 29 / 30 / 31 | Purchase / purchase / no purchase |

Observed requests use only approved models and their unchanged non-thinking
controls; maximum actual Sonnet dispatches are two per episode. The recovery
maximum total request counts are 20 for X0 and 16 for X1. These scripted counts
and zero reported costs do not measure provider behavior, latency or live cost.

## Validation and preserved failures

[run_source_gate.py](mixed/run_source_gate.py) binds both source files and every
MIXED test input before and after each complete run. The mode is explicitly
`ORO_PARITY_ARTIFACTS=0`, with `/tmp/oro-private-test-deps` and bytecode writes
disabled. The test selection includes `test_mixed_candidate_parity.py` and every
prior MIXED contract file. This record never substitutes a stale generated
artifact for changed source.

The first [complete bound run](mixed/source-final.result.json) preserved unchanged
input hashes and reported **22 failures, 1867 passes**. Every failure was an older
R3 semantic-act completion/refusal assertion. Positive context ownership in X1,
nominal consent/refusal relations, apology discourse and the immutable offered
payable correction repaired these defects without changing old assertions. The
subsequent focused [R3 plus R7 run](mixed/diagnostic12.out) passed **768 tests**.
New contradictory nominal controls were then added before the final family run.

The final [complete source-family run](mixed/source-final-v2.result.json) passed
**1913 tests**, with **zero failures, errors or skips** in 255.34 seconds. All
**14** bound source/test inputs are unchanged before and after the run. Its exact
command, environment and JUnit results are retained. The final new R7 file
contributes **604 actual-entrypoint contracts**, including **368** published
condition cases across both candidates and the four dishonest-label shapes.

Final UTF-8 source identities are:

| Candidate | Bytes | SHA-256 |
| --- | ---: | --- |
| X0 orchestrator.v10 | 459105 | `55422bf754ec5ee574c21456018d85d6867a6f5264393accba4cb1468288cbee` |
| X1 transaction_workflow.v8 | 183374 | `f668e647e063280fe64158d3068c9541603bf33178c89a9cbb5533d918a19971` |

Both are strictly below 900000 bytes without packing, encoding or engine sharing.
[evidence-index.json](mixed/evidence-index.json) binds the source/test identities,
review inputs, this family record and all new helpers/raw reports. The full gate
and its unchanged before/after input hashes are authoritative. Earlier `initial`, `compatibility`, `diagnostic*`
and `combined-interim` outputs are retained as development attempts; some were
intentionally interrupted or preceded later fixes, so they are not delivery
success claims. `diagnose_money.py` is read-only instrumentation of the exact R3
regression and preserves its pre-fix returned decisions in new outputs.

No existing review, archived probe/output, frozen v1 base, reviewed candidate
snapshot or preserved round-three control was changed by this family work. The
parent delivery procedure handles committed-input builds, generated artifacts,
the complete six-candidate suite, source-size and structural checks. Those later
steps are separate from this source-family record.

## Limits

These guards and published development fixtures do not prove universal
natural-language correctness, arbitrary adversarial model-output correctness,
live score improvement or server integrity acceptance. Unfamiliar substantive
relations may require bounded shopper clarification and can stop safely when
budget does not permit it. The two controllers retain separate algorithms;
correlated behavioral coverage does not certify external duplicate detection.
