# Mixed round-three implementation and source validation

This record implements the settled mixed plans in the [round-three assessment](../wesley-six-candidate-r3-assessment/mixed.md) and [reply assessment](../wesley-six-candidate-r3-reply-assessment/mixed.md). Original reviews, probes, saved outputs, assessment records, frozen bases and controls remain historical evidence. The generated candidates are left to the root delivery workflow; this is a source-only family record.

## Frozen inputs

| Source | Identity | UTF-8 bytes | SHA-256 |
| --- | --- | ---: | --- |
| [Primary](../../implementations/mixed_adaptive/agent.py) | `mixed_adaptive.orchestrator.v6` | 420825 | `170dc4a55bab29683538a08abc0fdf24aa4c209c0076e959289cdceb3823376b` |
| [Alternative](../../implementations/mixed_adaptive/alternate.py) | `mixed_adaptive.transaction_workflow.v4` | 140179 | `ef8634108f95a9d77d5d1a526b47b759545a06d817ebf7061275ba122b2bbcde` |

Both remain readable standalone Python below the strict 900000-byte limit, with 479175 and 759821 bytes of headroom respectively. [Source validation](mixed/source-validation.json) records syntax, entrypoint, static/model checks and unchanged `InferenceModelPolicy` ASTs against `d017022438be9dd40bcf8b6ae7ce965fa1774b50`. Model roles, OpenRouter-only inference, explicit non-thinking controls, approved pins, unknown-billing suppression and the two-dispatch Sonnet cap are unchanged. No provider, wallet, live inference, submission or archived winner execution was used.

## Repair mapping

| Settled package | Implementation and evidence |
| --- | --- |
| X0-A1 natural replies | `delivered_reply_scope` authors the actual delivered question, lines, quantity, payable/unit, revision and binding. The existing planner call supplies `reply_interpretations` with an exact copy of that proposition, the actual action/source and complete nonoverlapping character spans. `semantic_permission` checks polarity, referent, monetary qualifiers and independent material content before completing an exact current procedure or recording its refusal. It does not require the entire sentence to match `_reply_frame`. Four additional sentence structures outside that legacy grammar complete; material-tail, false-label, missing-span, wrong source/action and forged-proposition counterparts remain blocked. |
| X0-A2 optional property answer | `optional_answer` recognizes `Any bulb is fine` only for the actual asked observed field. Its budget reminder remains an independent existing budget dependency. An initial color rule survives; mandatory purchase/membership permission and revisions remain distinct. The same no-preference wording cannot authorize purchase. |
| X0-A3 bound retention | `observe_revision_answer` accepts `Nope, keep it at 100` only against that exact old value and optional matching unit in a delivered revision question. A compound reply consumes only the verified retention span, leaving a separate delivery/arrival condition pending. Real-entrypoint positives retain budget 100 and obtain fresh purchase consent; negative twins never purchase. |
| X1-A1 natural replies | The independent staged transaction reducer uses `responses`, `pieces`, actual document/call and runtime `response_proposition`. `response_meaning` checks the source independently of the older sentence-frame parser; `commit_responses` commits only a current basket/membership binding. A refusal is scoped to the actual proposal. This retains the transactional workflow rather than wrapping or copying X0 orchestration. |
| X1-A2 committed clause union | `reconcile_sources` separates comma-joined independent pronoun/negative clauses as well as sentence boundaries after the successful staged batch. Whole/split `eq(LED)` plus `ne(halogen)` updates now agree across comma/period forms. Only actually committed scoped predicates earn coverage. No LED/halogen ontology, optional `one_of` leaf, negated leaf, other-item rule or missing negative predicate supplies false evidence. Existing formula, polarity and source-accounting negatives remain in the family gate. |
| Both: bounded legacy recovery | A benign unclassified response can obtain one plain re-ask for the same current proposition, without a new interpretation-only inference call. Later generic assent cannot erase a genuine independent condition. Refusal and no-preference remain separate from permission. Existing phase, exact SKU/qualifier, fixed-text, quote and postapproval stock gates remain mandatory. Required null semantics cannot remove consent; optional-null/repair, combined-consent and deadline contracts are retained in the old regression suite. |
| Full TF6 and truthful discovery scope | Both controllers support an actual root discovery response declaring `complete:true` for an unfiltered call with matching distinct IDs, returned/total counts and no contradictory pagination. A count, product-level flag, filtered result or continuation alone remains insufficient. X0 additionally requires an initial pagination context for this single-response proof. An opened `@title` supports literal whole-token `contains` evidence, independently implemented in X0's constraint comparison and X1's atomic test; it creates no product ontology or parent model-property certificate. |

The published fixed literal readers are deliberately still narrow; their old direct-reader `0/8` observation is not relabeled as fixed. The new protocol and the legacy fallback are measured separately. All eight published genuine CartWorld approvals, with truthful new protocol records **and** with omitted records followed by a literal Yes to the bounded re-ask, complete without a condition-withdrawal question. This does not claim that endlessly repeating an unclassified approval will complete in a three-message world. The new source-bound protocol handles matching `2400 US cents` in the suite world; `30 credits` there remains incompatible. In the 30-credit cart, matching 30 credits completes and wrong amount/unit stays blocked.

## Validation

[The new regression file](../../tests/test_mixed_r3_remediation.py) contains **188 actual-entrypoint and bound-method cases**. The final source family gate passed **591 cases** in **62.23 seconds**: the 403 existing mixed contracts plus all 188 new cases. Raw [stdout](mixed/source-family-final-v2.out) and [JUnit](mixed/source-family-final-v2.xml) are retained.

```sh
env ORO_PARITY_ARTIFACTS=0 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps timeout 180s python3 -m pytest -q -p no:cacheprovider tests/test_mixed* --tb=short --show-capture=no --junitxml=notes/six-candidate-r3-remediation/mixed/source-family-final-v2.xml
```

The shared public-request TF6 gate separately passed **6 mixed cases**, with 12 other-family cases deselected, in **1.04 seconds**: both implementations in normal, insertion-stockout and different-model fallback modes. [Stdout](mixed/tf6-final-v2.out) and [JUnit](mixed/tf6-final-v2.xml) bind the actual final run.

```sh
env ORO_PARITY_ARTIFACTS=0 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps timeout 90s python3 -m pytest -q -p no:cacheprovider tests/test_r3_recorded_tf6.py -k mixed --tb=short --show-capture=no --junitxml=notes/six-candidate-r3-remediation/mixed/tf6-final-v2.xml
```

The TF6 helper uses the complete recorded request/tools, 459-PHP inclusive boundary and ordered red-BL22B / other-color-BL22B / other-model fallback in a **new synthetic three-row catalog**, not the entire historical trajectory. The adapter binds the query token to actual opened titles and variant options, opens plausible alternatives and obtains real shopper membership replies. It does not install an unseen fixture-derived title answer set or fabricate a shared parent-property contract. The common assertions require a real order, exact expected fallback SKU, removal of the unavailable line and at most 30 environment steps. Twenty-two additional actual-entrypoint response-completeness negatives and two unknown-earlier-tier controls prevent false fallback proofs.

Captured intermediate outputs are preserved separately, including the initial 52-failure run, the first protocol's invalid `CartLine.id` access, fixture-hook/quote-refresh mistakes, and the first full-family **590-pass/1-failure** run. That final regression exposed a genuine introduced bug: adding canonical title evidence changed a property-count equality and retained an older omitted property. Fresh detail replacement now compares actual property keys; the original unknown-under-NOT regression passes unchanged in the final 591-case run. No old behavioral assertion was weakened. The separate first empty validation output reflects an incorrect Git path prefix in the new evidence runner, subsequently corrected; it is not passing validation evidence. Only captured raw outputs are retained; missing earlier stderr is not reconstructed.

## Limits and delivery status

Source spans and exact proposition copies prove provenance and scope, not unrestricted natural-language semantics. The typed path still checks transaction referents, polarity and material operators/observed properties; unsupported speech acts or context remain unresolved. Legacy phrase handling is a bounded compatibility path, not a completeness argument. The finite development corpus establishes the listed outcomes, not live frequency, unbiased held-out accuracy, race scores, universal schema fit or server originality acceptance.

Restrictive-message, nullable-container, legal combination and deadline claims retain their fixture scope: required meanings are never truncated away, a required null is not no change, and a timeout-respecting slow request may stop before purchase. The family did not inspect a future reviewer-held-out corpus. Root-owned committed-input builds, generated-artifact parity, full-suite, preservation, static/model and all-pair delivery checks remain the authoritative delivery gates.
