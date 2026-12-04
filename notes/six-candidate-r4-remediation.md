# Fourth six-candidate remediation and validation

Status: implemented and verified offline. All six committed-input builds,
the complete generated-artifact suite and the source/delivery/preservation
checks passed.

The authorized scope is the [fourth independent review assessment](wesley-six-candidate-r4-assessment.md)
and [prepared feedback](wesley-six-candidate-r4-feedback.md). The starting
checkpoint is `3eb15a75931a9a8c535152cc3806c599ab06a16e`.
[before.json](six-candidate-r4-remediation/before.json) authenticates all 4333
original tracked paths against the starting Git tree and blob bytes.

There remain three families with two independent candidates each, named
`agent.py` and `agent_v1.py`. The new primary identities are v7; the independent
alternatives are v5. Original development bases, preserved controls, reviews,
assessment decisions, probes, saved output, validation manifests and winner
archives retain their historical bytes. The single existing test revision
selector names the new mixed alternate; its behavioral assertions remain
unchanged.

The implementation targets source-clause ownership, complete source monetary
comparisons, and the existing scoped answer/permission paths. It does not
introduce a shared controller, promote either candidate, enable thinking,
change approved model roles or relax cost, stock, procedure, dispatch, budget
or deadline guards. Published review corpora are development evidence; no
future reviewer-held-out corpus is used.

New family implementation records and actual intermediate/final evidence belong
under [single](six-candidate-r4-remediation/single.md),
[multi](six-candidate-r4-remediation/multi.md), and
[mixed](six-candidate-r4-remediation/mixed.md). Offline scripted validation
establishes controller behavior in those worlds, not live model accuracy,
competitive ranking or server acceptance.

## Six current artifacts

Each artifact is byte-identical to its own standalone source; the alternative
source is `implementations/<family>/alternate.py`.

| Family | Artifact | Implementation identity | UTF-8 bytes |
| --- | --- | --- | ---: |
| SINGLE | [agent.py](../miners/01_single_precision/agent.py) | `single_precision.verification_fsm.v7` | 270949 |
| SINGLE | [agent_v1.py](../miners/01_single_precision/agent_v1.py) | `single_precision.obligation_graph.v5` | 192223 |
| MULTI | [agent.py](../miners/02_multi_optimizer/agent.py) | `multi_optimizer.constraint_table.v7` | 254004 |
| MULTI | [agent_v1.py](../miners/02_multi_optimizer/agent_v1.py) | `multi_optimizer.basket_frontier.v5` | 169692 |
| MIXED | [agent.py](../miners/03_mixed_adaptive/agent.py) | `mixed_adaptive.orchestrator.v7` | 428667 |
| MIXED | [agent_v1.py](../miners/03_mixed_adaptive/agent_v1.py) | `mixed_adaptive.transaction_workflow.v5` | 147691 |

All six are strictly below 900000 bytes; the largest has 471333 bytes of room
before that boundary. [The current inventory](../miners/six-candidates.json)
records exact SHA-256 hashes, committed source provenance and unchanged
development-baseline identities. No candidate is promoted to a new frozen base.

## Implemented repairs

**SINGLE:** Both independent controllers now require positive local ownership
for each shopper clause. An earlier answer, scalar change or no-preference
response cannot account for an unrelated sibling obligation. Imperative and
nominal requirements, first-position conditions, reversed clause order and
dishonest neutral/omitted labels remain pending until actually represented or
withdrawn in scope. Atomic answers retain their referent and polarity. Exact
scalar confirmation can reconcile that scalar without releasing a separate
note or other duty. See the [SINGLE record](six-candidate-r4-remediation/single.md).

**MULTI:** The existing independent `basis` and `response_to` response paths now
account for ordinary permission, refusal and explained fact answers in their
actual question scope. Every comma/dash member needs its own witness; broad
source alignment and absence of familiar veto words do not prove ownership.
A refusal remains owned when a new committed requirement invalidates old
approval, allowing selection of a compliant alternative and fresh permission.
Fact answers cannot supply purchase consent. See the
[MULTI record](six-candidate-r4-remediation/multi.md).

**MIXED:** The existing `reply_interpretations` and `responses` transaction paths
handle ordinary conversational approval/refusal without requiring a formal
consent noun. Wrong source, action, proposition, payable, currency, quantity,
request revision, phase and basket binding remain guarded. An actual optional
property response can have a null purchase proposition and commits no purchase
or membership vote. Explained answers and scoped no-preference coexist with
independent sibling conditions. Omitted metadata can receive one exact proposal
reask and a fresh canonical Yes; this cannot withdraw a separate requirement.
See the [MIXED record](six-candidate-r4-remediation/mixed.md).

**Complete monetary comparisons:** Each controller parses the complete relation
around the exact operand and literal currency, including inclusive forms,
strict comparatives and negation. An inner strict substring cannot override an
inclusive expression. SINGLE and MULTI validate decoded strictness as an actual
boolean; MIXED derives its payable relation from source evidence without that
decoded field. SINGLE/MULTI revision ownership distinguishes an explicit
same-amount inclusive replacement from an added conditional ceiling that cannot
relax an earlier bound. Cropped quotes and short confirmations require the full
relevant source/question scope.
SINGLE and MULTI leave unsupported lower-bound relations unresolved; MIXED
retains its own supported directional lower-bound behavior. No conversion,
arbitrary surcharge, price lock or product ontology was added.

The six algorithms remain separate. Store profiling, hard eligibility,
NOT/OR/fallback semantics, joint basket rules, stock/quantity, current payable,
repeatable procedure, approval invalidation and finishing reserves remain
covered by their existing contracts. No shared controller, winner engine copy,
cosmetic detector transformation or extra candidate slot was introduced.

## Qualified review claims and fixture corrections

The original review, independent decisions and prepared feedback remain
unchanged. In particular, Q08's randomized compiler omitted the real shopper's
lowest-total objective in 33 of 120 seeds; its old oracle treated any feasible
result as OPT when the scripted objective was `none`. That mismatch does not
establish an optimizer defect under an accurate contract. The optimizer was
not changed to satisfy that expectation. New corrected-compilation checks
enumerate actual feasible baskets and costs for all 33 affected seeds in both
controllers: 54 true minima and 12 infeasible outcomes across 66 supplemental
episodes. Shared-SKU quantity, stock, same-seller rules, voucher arithmetic and
the hard budget are included. Historical probe code and outputs are preserved.

Intermediate implementation failures also remain separate evidence. SINGLE's
earlier ownership gates had liveness regressions and one genuinely unsafe
alternate path involving contradictory decoded polarity; these were repaired
before its final passing gate. The focused root audit and alternate trace are
preserved under the new evidence directory. MIXED's new mutation fixture once
supplied a fresh legitimate Yes on reask and then incorrectly expected no
purchase; only that new fixture was corrected to keep later replies
non-permissive. No prior behavioral assertion was weakened.

## Validation and provenance

The [command index](six-candidate-r4-remediation/commands.md) records the exact
environment, commands, committed checkpoints and evidence paths. Source gates
explicitly used `ORO_PARITY_ARTIFACTS=0`, before artifact generation:

| Gate | Passing cases | Scope |
| --- | ---: | --- |
| SINGLE final family gate | 2056 | Historical source/parity contracts and new SINGLE cases |
| MULTI broad family gate | 1347 | Prior contracts and the 392 new cases collected at invocation |
| MULTI complete new-file gate | 394 | Includes two additional fact-versus-permission phase cases |
| MIXED final family gate | 861 | 591 prior, 264 new and six TF6 cases |
| Common full-request TF6 | 18 | All six sources, ordered fallback and insertion stockout |

These gates overlap and must not be summed as unique tests. MULTI's two
additional cases passed separately and in its complete new-file gate; there
was no single 1349-case run. Its supplemental current-protocol replay passes
150 exact selection/scope/message assertions. The shared TF6 fixture retains
the complete recorded request and tool schemas at the 459-PHP boundary with a
synthetic three-row catalog; it is not the complete historical trajectory.

The six final sources and unchanged `InferenceModelPolicy` ASTs passed
[standalone preflight](six-candidate-r4-remediation/source-preflight-final.json).
[source-freeze.json](six-candidate-r4-remediation/source-freeze.json) binds those
exact bytes before the source checkpoint
`cc54c5b784308b54c593183e586cdd626110d168`.
Primary outputs were built and committed as
`8c4a90fd5c94367da89169f5cff5d273b6a2c100`; the six-candidate builder uses that
committed input checkpoint. Generated artifacts were not edited by hand.

The complete generated-artifact pytest run uses `ORO_PARITY_ARTIFACTS=1`.
Its actual invocation binds all six artifact hashes and all 59 test-file
hashes to the committed test tree. It passed **5178 tests**, with zero failures,
errors or skips and exit code 0: the prior 3786 cases plus 1392 new cases
(734 SINGLE, 394 MULTI and 264 MIXED). The actual result is recorded in
[artifact-suite-result.json](six-candidate-r4-remediation/artifact-suite-result.json)
and [full-suite.out](six-candidate-r4-remediation/full-suite.out).

Read-only six-candidate rebuild, history, delivery and all-pair structure checks
passed. [structure.json](six-candidate-r4-remediation/structure.json) records six
distinct normalized architectures and all 15 pairs. These descriptive local
metrics do not implement the server's detector or guarantee acceptance.
Within-family structural Jaccard values are 0.035815 (SINGLE), 0.049397
(MULTI) and 0.015131 (MIXED). The MULTI pair has seven identical normalized
helper-function pairs, including the scoped fact-reply grammar; the other two
family pairs have zero at the report's minimum size. These shared local
patterns are retained in the report rather than concealed by cosmetic changes.
Distinct whole-controller architecture does not imply zero shared primitives.
[preservation.json](six-candidate-r4-remediation/preservation.json) verifies
4303 unchanged original files and exactly 30 authorized existing-file changes,
with zero violations. The sole prior test edit changes only the current MIXED
alternative identity selector from v4 to v5. All original reviews, assessments,
probes, saved outputs, manifests, winner archives, frozen bases and controls
retain their original bytes. The public reference remains clean at
`cded183d1f67b74677a2e5600734a5b1064f9e90`.

## Inference policy and remaining limits

OpenRouter-only approved Haiku, Sonnet and Luna roles, explicit pins,
non-thinking controls, the two-actual-dispatch Sonnet cap, unknown-billing
suppression, cost budgets and deadlines are unchanged. No live or paid
inference, network access, archived agent execution, wallet operation,
registration, submission, external message or push occurred.

These finite scripted tests establish behavior in the exercised offline
worlds. They do not measure unrestricted natural-language accuracy, unseen
review-corpus success, race performance, reservations, future price/stock
guarantees or server acceptance. Ambiguous unsupported clauses remain pending
and may consume clarification budget. Published probes are development
evidence; no future held-out corpus was inspected. The final
[manifest](six-candidate-r4-remediation/manifest.json) binds the delivery files
and new evidence after the complete artifact gate.
