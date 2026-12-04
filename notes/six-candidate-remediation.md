# Six-candidate remediation and validation

Status: implemented, rebuilt from committed inputs and verified offline. All six
current candidates are prepared for Wesley's renewed review. This does not
constitute a live score, baseline promotion or submission acceptance.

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

## Current generated review files

All six use source-input checkpoint `85eba17e9990f7ca47f59e145008ee957f3ce0e7` on `master`.
The [six-candidate inventory](../miners/six-candidates.json) binds their complete
source/artifact hashes, architecture identities, inference contracts and frozen
family baseline identities. Generated files equal those committed sources byte
for byte; the `agent_v1.py` filename identifies the current independent
alternative, not an overwritten historical v1 base.

| Family | Primary artifact | UTF-8 bytes | Alternative artifact | UTF-8 bytes |
| --- | --- | ---: | --- | ---: |
| Single precision | [agent.py](../miners/01_single_precision/agent.py) | 230201 | [agent_v1.py](../miners/01_single_precision/agent_v1.py) | 150560 |
| Multi optimizer | [agent.py](../miners/02_multi_optimizer/agent.py) | 211001 | [agent_v1.py](../miners/02_multi_optimizer/agent_v1.py) | 128487 |
| Mixed adaptive | [agent.py](../miners/03_mixed_adaptive/agent.py) | 388006 | [agent_v1.py](../miners/03_mixed_adaptive/agent_v1.py) | 106016 |

Each readable standalone source is strictly below 900000 bytes and has exactly
one synchronous `agent_main`. The largest retains 511994 bytes of headroom.
There is no encoding, compression, dynamic execution or dead padding to fit.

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

The complete suite ran against the generated filenames with
`ORO_PARITY_ARTIFACTS=1`: **2669 passed in 166.46 seconds**, zero failures,
errors or skipped cases. Raw evidence:
[full-suite.xml](six-candidate-remediation/full-suite.xml).

```bash
env ORO_PARITY_ARTIFACTS=1 PYTHONPATH=/tmp/oro-private-test-deps \
  PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests \
  --basetemp /tmp/oro-six-remediation-complete \
  --junitxml notes/six-candidate-remediation/full-suite.xml \
  -o junit_family=legacy --tb=short
```

The new source-aware regression files also run unchanged at artifact paths:

| New test file | Collected cases in the full artifact run |
| --- | ---: |
| `tests/test_single_six_remediation.py` | 226 |
| `tests/test_multi_six_remediation.py` | 166 |
| `tests/test_mixed_six_remediation.py` | 89 |
| `tests/test_delivery_evidence_output.py` | 2 |

These contribute 483 cases. Existing tests also gained billing parameterizations
and shared parity coverage. The earlier assessment's 2177-case result is
preserved separately; it is not overwritten. Focused source runs passed 707
single, 651 multi and 284 mixed cases. Those commands overlap the full suite and
one another; their counts must not be added as distinct coverage.

The regression worlds include both successful completion and deliberately
unresolved outcomes. Actual entrypoints test full-source contrast/negation,
model-omitted conditional tails, separately required clauses, exact withdrawal,
strict money bounds, and declared nested shopper statements after definite
no-order refusal. Unconditional budget changes retain successful recovery with
fresh consent. Missing conditions are not tested as safe merely because another
unrelated gate happens to block purchase. Source text is checked independently
of decoded `conditions_accounted`, revision or unresolved flags.

| Final gate | Evidence and scope |
| --- | --- |
| Six reproducible builds | `prepare_six_miners.py --check` passes against the inventory's committed inputs; all six generated files equal their own source. |
| Static source/model policy | The builders validate all six UTF-8/Python sources, entrypoint, size and approved non-thinking OpenRouter role/pin controls. |
| Family delivery/archive validation | [delivery-validation.json](six-candidate-remediation/delivery-validation.json) passes the three primary family registries, designated bases and static research/archive checks, including 274 available raw-leader sources. Archived source was never executed. |
| Historical preservation | [preservation.json](six-candidate-remediation/preservation.json) verifies all 2891 indexed historical files, the additional unchanged prior delivery report, 16 reviewed snapshot files and all three frozen bases; the six size/identity comparisons do not measure performance. |
| Independent structure | [structure.json](six-candidate-remediation/structure.json) records all 15 pairs and six distinct normalized architectures. |
| Bound evidence set | [manifest.json](six-candidate-remediation/manifest.json) binds the current inventory, sources, artifacts, tests, documentation and new evidence with SHA-256. |

Within-family structural Jaccard values are 0.027835 for single, 0.035111 for
multi and 0.010344 for mixed; corresponding prompt-shingle values are 0.030340,
0.040574 and 0.002188. Seven normalized helper/math function shapes coincide in
the multi pair (path assignment, schema validation, normalization, aggregation,
retention, dominance and quote membership); neither other pair has an identical
normalized function of the report's minimum size. These are transparent local
fingerprints, not a reconstruction of the server detector or a proof of
originality clearance.

Build sequence on `master`:

```bash
python3 prepare_miners.py
# Commit exact changed source, builders and primary build inputs.
python3 prepare_six_miners.py --source-commit 85eba17
python3 prepare_six_miners.py --check
python3 review_history.py --check
python3 verify_strategy_delivery.py --output notes/six-candidate-remediation/delivery-validation.json
python3 candidate_structure.py --output notes/six-candidate-remediation/structure.json
```

The source/input commit is `85eba17` (`Repair six independent miners and add
behavioral regressions`). Generated alternatives, the updated six-candidate
inventory and final evidence are recorded in the subsequent delivery commit.
Repeated checks reuse the manifest's source checkpoint; they do not rewrite
provenance to a later documentation commit. The previous validation report and
original assessment/review manifests remain historical bytes. The public
reference checkout remains clean at its inspected commit.

## Remaining boundaries

Synthetic scripted execution validates executor behavior for specified model
proposals. It does not measure live extraction accuracy, competition scores or
server originality acceptance. Unknown stock, incomplete competitive coverage,
unsupported money conversion, unsatisfied conditions and uncertain order effects
cannot be converted into positive evidence to make an episode finish. No live
inference, registration, submission, wallet action, deployment or push belongs
to this repair task.
