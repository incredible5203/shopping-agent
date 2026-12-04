# Six-candidate remediation and validation

Status: all six source repairs are implemented and have passed their focused
source gates. The committed build and complete artifact-level validation are
pending; this record will be finalized after those gates.

## Scope and provenance

This implements the independently assessed work in
[the six-candidate assessment](wesley-six-candidate-assessment.md). The user
authorized repairs to both versions in each family. Current filenames remain
`agent.py` and `agent_v1.py`; no new submission family or baseline promotion is
introduced. Sources remain under `implementations/<family>/` and each artifact
is a readable, standalone copy of its own committed source.

The preceding complete checkpoint is `8b3d444`. Its original review documents,
assessment, diagnostic runners/results, earlier delivery evidence, winner
archives, development bases and preserved controls remain historical records.
[before.json](six-candidate-remediation/before.json) binds their bytes and the
six reviewed candidate identities to Git. Historical diagnostic runners retain
assertions demonstrating old defects; they are not silently changed into new
passing regression suites.

| Family | Current primary source identity | Current alternate source identity | Family implementation record |
| --- | --- | --- | --- |
| Single precision | `single_precision.verification_fsm.v4` | `single_precision.obligation_graph.v2` | [Single](six-candidate-remediation/single.md) |
| Multi optimizer | `multi_optimizer.constraint_table.v4` | `multi_optimizer.basket_frontier.v2` | [Multi](six-candidate-remediation/multi.md) |
| Mixed adaptive | `mixed_adaptive.orchestrator.v4` | `mixed_adaptive.transaction_workflow.v2` | [Mixed](six-candidate-remediation/mixed.md) |

The FSM, obligation graph, constraint table, heap/frontier, broad orchestrator
and transactional workflow retain independent implementations. Shared external
world fixtures and expected behaviors do not turn one implementation into an
import, wrapper or renamed copy of another.

## Required repair groups

1. Prevent unsafe variant-fact inheritance, contradicted revisions, dropped
   approval conditions and pre-cart mutation without required authorization.
2. Restore grounded cart/cost acquisition, local interpretation recovery,
   requirement/consent lifecycle and Pareto selection; bound unproductive work.
3. Validate decoded shapes and revision transactions, retain delivered-action
   and uncertain-effect records, and cap each actual dispatch by time remaining.
4. Support natural scoped replies and declared tool/data capabilities while
   keeping source authority, literal units, complete proof and actual procedure
   budgets separate.
5. Improve observed-field questions and inference routing within the existing
   approved OpenRouter non-thinking policy. No product/property lookup table,
   unmeasured recall claim, automatic reasoning, extra provider or new model is
   introduced.

The family records identify concrete implemented changes, external regression
cases, compatibility boundaries and any remaining limits. An unavailable exact
Wesley fixture remains unresolved; a future implementation does not retroactively
prove his reported frequency, latency or extraction-accuracy measurements.

## Compatibility decisions

In both single implementations, variant attributes require exact SKU evidence or an affirmative shared-field
declaration; parent display context does not fill a missing variant property.
Natural-value inequality without a meaning witness remains unknown. Positive
and negative membership/fact answers retain their own scoped meaning, including
inside NOT; an explanatory refusal cannot be reduced to its first token.

A conditional reply creates an obligation separate from the approval attempt.
Changing a budget must not consume an unrelated delivery condition. Fresh
unconditional approval can replace a stale approval-only attempt, but cannot
erase a live condition, counter-question or unrelated revision. Every cart
mutation path respects any required before-cart permission, including cost
acquisition and recovery paths.

This boundary also applies when a model omits the condition from its decoded
reply. Actual source wording such as "as long as", "only when" or "on condition
that" cannot disappear because another valid budget clause was accepted or a
later ordinary approval arrived. Source-bound residual checks and persistent
condition records require representation/proof or fresh exact withdrawal.

The multi search shortcut applies to a verified joint basket, not merely one
individually eligible offer per item. Joint seller, quantity, shared stock,
relation, choice and fallback rules remain active. Known Pareto incomparability
does not mean an unknown vector; a complete frontier still needs an output
contract.

Known HTTP rejection and unknown billing are separate observations. Existing
positive rejection fixtures now include explicit `usage.cost:0` when testing
continued optional specialist eligibility. Additional absent-billing controls
require suppression instead, including pinned retries. No missing bill is
reported as a known zero charge. Existing approval-rendering assertions now
check title, exact identity/quantity, relevant observed properties and payable
amount; prescribed fixed-text duties retain their exact wording. Historical
review/probe evidence is unchanged.

## Validation and build workflow

Focused regression suites first exercise the current source modules. Their
loaders also accept `ORO_PARITY_ARTIFACTS=1` to exercise the generated delivery
paths after rebuilding. They contain corrected positive outcomes and adversarial
controls, including conditions that must remain unresolved safely.

The complete final suite, preservation checks, source-size/model checks and
15-pair structural comparison are recorded after implementation. Until that
evidence is present, this draft makes no claim that the six repairs are complete.

Build sequence on `master`:

```bash
python3 prepare_miners.py
# Commit exact changed source, builders and primary build inputs.
python3 prepare_six_miners.py --source-commit <committed-input-checkpoint>
python3 prepare_six_miners.py --check
python3 review_history.py --check
python3 verify_strategy_delivery.py --output notes/six-candidate-remediation/delivery-validation.json
```

The delivery verifier's new report is saved under this remediation's evidence
directory; the prior validation report remains historical evidence. Repeated
six-candidate checks reuse the manifest's source checkpoint and must not rewrite
its provenance to a later unrelated commit.

## Remaining boundaries

Synthetic scripted execution validates executor behavior for specified model
proposals. It does not measure live extraction accuracy, competition scores or
server originality acceptance. Unknown stock, incomplete competitive coverage,
unsupported money conversion, unsatisfied conditions and uncertain order effects
cannot be converted into positive evidence to make an episode finish. No live
inference, registration, submission, wallet action, deployment or push belongs
to this repair task.
