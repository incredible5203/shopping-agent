# MIXED post-build scope-order correction

The first rebuilt-artifact suite completed 13478 cases with 13476 passing and
two failures. Both are the positive exact-payable cases in the unchanged
`test_matched_suite_money_and_incompatible_unit_control` test. Fresh isolated
source and artifact replays reproduce two failures and two passing wrong-unit
controls per mode. This record supplements the earlier sealed MIXED record;
it does not rewrite it or treat that first whole suite as accepted.

## Exact diagnosis

The initial monetary hypothesis was rejected by the captured state. In both
candidates the exact `2400 US cents` approval is already committed and payable
verification returns true. No monetary bound or financial debt is created by
the new nominal classifier. Instead, the classifier incorrectly retained the
earlier **property** answer `LED, please.` as an independent transaction
argument, even though its actual fresh field answer had been committed.

The legacy adapter attaches an `accept`-shaped record to that property answer.
The source has **no transaction proposition**. The new defensive capture call
inside `propose_reply_role` / `offer_role_transition` ran before the existing
non-null actual-proposition and exact copied-proposition validation. Its
side effect therefore survived a role proposal that was immediately rejected
for invalid scope. That pending nominal debt blocked an otherwise valid later
purchase. X0 additionally asked a needless withdrawal; its negative answer
created another unnecessary pending debt. A stale/incorrect payable or a
currency conversion is not the cause.

[payable-state.json](payable-state.json) contains eight fresh runs with complete
actual calls, source propositions, committed approvals, pending/debt state and
bound-creation traces. `native_bounds_created` is empty throughout. The
pre-correction source/artifact hashes are authenticated in [before.json](before.json).

## Minimal native correction

Only the two existing capture calls move: X0 now validates the non-null actual
reply scope and copied proposition before `retain_reply_arguments`; X1 validates
the actual response proposition before `remember_selection_units`. See
[scope-order.diff](scope-order.diff). No monetary parser, unit/amount comparison,
model policy, inference attempt, optional scheduler, protocol label, sentence
inventory or product/price exception changes.

Actual transaction sources still enter the argument ledger, including a
registered generic meaning reconstruction. A field answer's wrong act label
cannot give it transaction scope, grant purchase consent or erase an
independent sibling. Its actual committed field answer is accounted for by
its existing native property path. Genuine later consent is still needed.

[after/payable-state.json](after/payable-state.json) repeats the same eight
fresh runs on the corrected sources and still-old artifacts. Both corrected
sources complete the exact-payable purchase and block the wrong-unit reply.
The old artifacts still reproduce the failures, as expected before rebuilding.
Do not treat this source result as acceptance of those old artifacts.

## Regression and boundaries

The new artifact-aware [test file](../../../tests/test_mixed_r10_post_build.py)
adds 24 actual entrypoint cases. It varies the observed price across 850, 1750
and 2400; checks exact amount/unit, wrong amount/unit, an additional strict
spending condition, transaction Green/negative-Green arguments, independent
property siblings and detached slash values. The test target loader preserves
source/artifact mode. The original R3 test and the earlier new R10 file remain
byte-identical.

The stable affected source gate runs the **whole old MIXED R3 file**, the new
R10 and post-build files, common source protections and R6 semantics:
**876 passed in 129.78 seconds**. Exact command, stdout/stderr hashes and source
preservation are in [commands.json](commands.json) and
[freeze-after.json](freeze-after.json). Root owns the new all-six source gate,
committed-input rebuild, final structural/model checks and second entire
rebuilt-artifact suite.

[boundary/boundary-results.json](boundary/boundary-results.json) repeats the
24 Git-9130718/control and current source episodes on these corrected hashes.
The previously disclosed **unsafe** unobserved preposed Green + deictic-command
case remains; observed contrary Blue and post-vote slash/ampersand values remain
blocked. This minimal property-scope correction does not claim to solve that
inherited semantic ambiguity, generalize arbitrary rationale ownership, measure
live scores or promote either candidate.

| Source | Identity | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| X0 | `mixed_adaptive.orchestrator.v14` | 500929 | `3445c544ac46452eead4a86eacadb0ef6d2d5b5256ae1934ab20c55e48e97e03` |
| X1 | `mixed_adaptive.transaction_workflow.v12` | 228350 | `6aa5082c05280a178d5415b31076ff43ddb07330aa8ecb1b6793841d6bd80a97` |

Both model-policy ASTs and the native optional policy methods match the earlier
sealed checkpoint exactly. Source sizes are unchanged and below 900000 bytes.
This worker changed no artifacts, old tests, earlier sealed records, winner
sources, controls, baselines, builders or other family implementations, and
performed no network, paid inference, registration, submission or commits.
