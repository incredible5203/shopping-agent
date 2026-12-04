# MIXED fifth-review implementation and source validation

## Changes and identities

Both independent MIXED controllers now account for the actual bound reply act before discharging the complete shopper source. Ordinary current-protocol approvals complete directly, genuine refusals are committed once, and optional property answers/rationales no longer need to be described as conditions to withdraw in the demonstrated cases. The scope follows the [independent assessment](../wesley-six-candidate-r5-assessment/mixed.md) and [prepared feedback](../wesley-six-candidate-r5-feedback.md).

| Source | Implementation | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| `implementations/mixed_adaptive/agent.py` | `mixed_adaptive.orchestrator.v8` | 435,638 | `cb544d28cd1d95cd20b6b543353ac2ef39ce4780eaadd5d52a73ab57ac26155c` |
| `implementations/mixed_adaptive/alternate.py` | `mixed_adaptive.transaction_workflow.v6` | 158,118 | `f102a3d84d7dedfa467c2b868588b602aecf8ef1ece24dd4b4abbfd4d652f781` |

The strict source limit remains below 900,000 bytes. The two sources retain 464,362 and 741,882 bytes of headroom respectively. [source-validation.json](mixed/source-validation.json) binds these bytes, syntax/static preflight and the approved model contract. Both `InferenceModelPolicy` class ASTs are unchanged against assessment checkpoint `0b1e5a649c71b657c33cd8efdefcb2b0939710b2`.

### X0: orchestrator ownership handoff

`semantic_permission` now consumes the individually validated `reply_interpretations.parts`, rather than treating complete source coverage as a reason to run only a narrow whole-reply frame. Each part is decomposed into actual clauses and normalized to an independently verified transaction act, current-payable qualifier, discourse production or existing semantic-act fallback. Compilation stores an `ownership` proof with source spans, roles and actual vote, and commits the vote only after every clause has an owner and all actual votes agree with the typed claim.

The positive act recognizer is compositional: bounded courtesy, deictic transaction objects, commands, selection evaluation and explicit refusal are separate productions. Unknown nouns, opaque attributes, money and independent directives cannot be stripped as harmless modifiers. The earlier formal semantic-act path remains available. Negative commands, negative evaluation and refusal verbs return negative meaning; a contradictory `accept` label cannot turn `Skip it.`, `Leave it.` or an unhappy evaluation into permission.

The existing exact source/action/span checks, runtime-authored proposition, requirement revision, cart fingerprint, payable, literal unit, quantity, procedure and membership checks remain in force. Only the verified complete result is handed to raw-source accounting. An accepted first act does not give its sibling clause the same owner.

`property_reply_accounted` connects the actual delivered field/item question to same-source committed property decisions. Property noun references derive from that observed field. Quantified alternatives and local negative attitude can express optional indifference, while property choice and scoped rationale remain distinct. A rationale adds no product fact or eligibility certificate. The existing null-proposition property route stays separate from purchase and membership permission. Earlier hard requirements are not withdrawn by no-preference.

### X1: workflow journal and staged source reconciliation

The alternative implements the same behavioral contract through its own transaction workflow. `response_meaning` reduces separately validated `responses.pieces` into its own committed `journal`, retaining original ranges, piece roles and actual vote. A token-based local act reducer handles commands, deictic objects, evaluation and refusal independently of an unrelated courtesy production. `commit_responses` accepts the result only when all actual votes agree with the typed claim and the exact delivered proposition. The workflow retains its own staged update model, document ledger, approval state and basket/membership stamps.

`optional_property_response`, `property_indifference` and `reconcile_sources` retain complete independent source accounting. New optional field dispositions do not create a transaction vote. A valid property answer can account for its local rationale; neither that answer nor a whole-source `context`/`yes` annotation accounts for a separate accessory, delivery requirement, opaque attribute or contradictory negative clause.

The reducer's existing conditional-update guard has one narrow extension: an actual delivered property answer may add a **soft** test for that same item and field under an explicit optional qualifier. All changes in that batch must be soft additions; budget, quantity, withdrawal, replacement, strengthening and unrelated field changes cannot use this route. Any other unresolved conditional remains blocked. This extension does not make an optional phrase hard or erase another source's condition.

### Conditional strength and retained safeguards

The published decoder emits a hard LED rule for `LED if you can — they last longer.`. The implementation does not adopt that fixture assumption. An inaccurately hardened conditional source remains unresolved; accurately scoped soft optional additions retain `hard=False` and can complete through the actual entrypoints. Additional insurance or battery requirements in the same soft-answer source still block. The explanation is shopper rationale, not a proved claim about the selected product's lifetime.

No product-kind/property ontology, new family, extra inference call or complete-corpus sentence inventory was introduced. OpenRouter model roles, non-thinking controls, actual specialist dispatch cap, fixed-pin behavior, unknown-billing suppression, budgets, deadlines, cart/stock/cost/procedure gates and finishing reserves remain unchanged. The old explicit condition-withdrawal recovery still retains genuine unresolved conditions; a later ordinary purchase Yes cannot clear them.

## Validation and intermediate evidence

[The new test module](../../tests/test_mixed_r5_remediation.py) contains **220 actual-entrypoint contracts**. Its assertions cover direct one-message round-11 approvals, actual committed refusal state, negative-act/dishonest-accept twins, command/courtesy composition, committed ownership/journal proofs, property/no-preference scope, rationale and independent siblings, omitted/dishonest labels, proposition/dependency mutations, conditional strength and soft-answer sibling safety. The tests inspect actual runtime commitments so a safe stall cannot masquerade as a consumed refusal. No existing behavioral assertion was changed.

The source gates used `ORO_PARITY_ARTIFACTS=0`, `PYTHONPATH=/tmp/oro-private-test-deps` and `PYTHONDONTWRITEBYTECODE=1`. [commands.md](mixed/commands.md) records exact invocations. Raw stdout, stderr and JUnit reports remain separate for every attempt:

| Attempt | Result | Interpretation |
|---|---|---|
| `first-source-gate` | 451 passed, 19 failed | Intermediate failures exposed comma-level courtesy ownership, a primary money-frame ordering regression, leading property-command handling and a soft-add conditional guard. They were liveness/fixture failures, not new unsafe purchases. The original output is retained. |
| `second-source-gate` | 470 passed | The first 206 new contracts plus 264 existing round-four contracts passed. |
| `third-new-source-gate` | 208 passed | Added actual commitment/journal assertions passed. |
| `broad-source-gate` | **1,077 passed, 12 deselected**, 123.72 seconds | All 861 prior MIXED/recorded-request TF6 contracts plus the then-current 216 new cases passed. The 12 deselections are other-family TF6 cases. |
| `final-new-source-gate` | **220 passed**, 26.83 seconds | Four additional soft-answer independent-sibling cases were added after the broad run. No implementation bytes changed. The complete final new module passed. |

All currently collected MIXED cases have therefore been exercised with the frozen source bytes: 861 prior contracts and 220 new contracts. The broad run and final new-module run are separate invocations; this record does not claim that a single 1,081-case family run occurred. The later whole generated-artifact suite is the delivery authority.

The broad gate includes the complete public TF6 request at its recorded 459-PHP boundary in the established synthetic catalog, with its ordered fallback and stockout contracts. It is not a replay of every historical episode action. Earlier negative-clause union, NOT/OR, stale evidence, cart reconciliation, price and stock recovery tests pass unchanged. [source-validation.json](mixed/source-validation.json) binds the source hashes, both final gate reports and final test bytes.

## Preservation, delivery boundary and limits

This family work changed only the two active implementation sources, the new test module and new implementation records/evidence. The root delivery owns current identity selectors, builders, source docs, committed-input builds and generated artifacts. All old reviews, assessments, scripts, raw outputs, manifests, frozen bases, preserved controls and winner records remain untouched. No build, commit, registration, submission, external message, network call, paid inference or archived-winner execution was performed by this family work.

Direct-completion claims above use the declared current typed reply protocol. Missing, invalid or unsupported interpretation metadata still relies on compatibility/recovery and may stop safely on unfamiliar wording. The implementation does not claim universal natural-language meaning or universal legacy-format coverage. Unknown substantive clauses retain uncertainty instead of receiving blanket “no known veto” clearance. The finite productive recognizers and existing semantic fallback are safeguards with practical limits, not proofs for every possible utterance.

Published round 11 is now development evidence. No future reviewer-held-out corpus was inspected. Source hashes are frozen for subsequent independent review, committed-input builds, all-six model/size checks, structural/preservation checks and a fresh complete generated-artifact suite. Offline scripted success does not establish live model accuracy, race improvement or server acceptance.
