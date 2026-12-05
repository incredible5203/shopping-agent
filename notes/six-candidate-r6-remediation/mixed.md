# R6 MIXED implementation and validation

This implements the settled R6 repairs for both requested MIXED candidate slots, starting from `cdfa78b946406d4d9f07f0a38734bb13f665d81a`. The existing orchestrator and independent transaction workflow remain separate implementations. Neither slot is discarded or promoted to the frozen development baseline.

## Representation and handoff

- **X0 — `mixed_adaptive.orchestrator.v9`:** `semantic_permission` consumes an exact current `reply_interpretations` record through `scoped_model_reply`. A valid typed accept/reject no longer needs a second successful positive `_reply_frame`/`_conversational_frame` production. Actual source, delivered action, exact runtime proposition, nonoverlapping character spans, source coverage and actual polarity checks still apply. The committed ownership ledger retains each part's role and vote. See [the scoped handoff](../../implementations/mixed_adaptive/agent.py#L3099).
- **X1 — `mixed_adaptive.transaction_workflow.v7`:** `response_meaning` consumes the existing scoped `responses.pieces` into the workflow's journal. `transaction_act` remains a contradiction/compatibility diagnostic; an unrecognized positive sentence is not itself a reason to reject an otherwise valid current model decision. Exact call/proposition/stamp and clause coverage remain mandatory. See [the workflow handoff](../../implementations/mixed_adaptive/alternate.py#L1509).
- Both existing interpreter prompts describe optional same-call `meaning` fields for scoped role, action, proposition, property arguments, strength, unknown status and residuals. These supplement the existing current-format records; all twelve published current-format R12 approvals work without requiring those new fields. No extra routine model call, reasoning mode or new provider/model is introduced.
- Optional property interpretation is question-bound. X0 checks the actual question attempt and its committed clarification result/requirement IDs; X1 checks same-source committed property tests. Answered, no-preference and unresolved remain different states. A property response has an actual **null proposition**, and no property result creates membership or purchase permission. Stronger witness item, field, value, role and strength must agree with the committed result. See [X0 property accounting](../../implementations/mixed_adaptive/agent.py#L3205) and [X1 property accounting](../../implementations/mixed_adaptive/alternate.py#L1604).

A semantic role or complete-record flag is a model claim, not independent verification or a mathematical proof. Stronger fields do not certify every sibling harmless. Runtime clause boundaries, independent fragments/directives, observed property vocabulary, contradictory polarity, hard/soft strength and explicit unknown/residual state remain separate checks. No product-kind-to-property ontology or published-corpus whole-sentence inventory is installed.

## Safety and uncertainty

The new actual-entrypoint tests cover current R12 approvals/refusals, LED choices, optional dispositions, published minimal variations, non-template discourse/rationale witnesses and adversarial current/complete records. They exercise both controllers through `agent_main`, rather than merely testing speech helpers.

Controls include `Count me out`, `Skip it`, `Leave it`, unhappy dispositions and the opposite of optional indifference (`I'm picky about that`, `I have a preference`). A dishonest positive label cannot reverse those tested polarities. Independent nominal, imperative, factual, numeric/opaque and personal-desire clauses stay pending, in both source orders and separate pieces, even when the record claims completeness. A literal `LED` value does not consume an unrelated battery request. Ordinary later assent does not withdraw an independent condition. Scope mutations retain quantity, payable, literal unit, revision, phase and binding dependencies.

Conditional LED wording is not universally decoded as a hard requirement. A hard decoder for `if you can`/`if possible`/`if available` is rejected; a source-backed soft result may retain its actual soft strength. The existing negative-clause union and previous hard requirements remain protected by the historical contracts.

Explicit model unknown/residuals use a rooted detail question, at most once for the unchanged source. A bare Yes to that open detail question does not resolve its meaning. An unknown imperative inside an otherwise scoped purchase reply instead permits one exact-action meaning question. Its actual affirmative response resolves only that original ambiguity, under the unchanged proposal scope/stamp. It does **not** complete purchase approval; the normal fresh purchase approval is still required. Other pending conditions and all established requirements stay.

`Go on then, grab it` illustrates that distinction. With the published adapter's later **No preference** response, its unknown imperative remains unresolved. A correctly modeled shopper who answers the explicit meaning question Yes, then separately approves the purchase, allows recovery. Same-prefix `rotate it`/`repaint it` fake-complete twins do not gain authority from `Go on then`. The test's direct-grab expectation was replaced with affirmative-versus-nonaffirmative clarification controls, rather than weakening that boundary.

The first recovery fixture also incorrectly marked every AskShopper Yes as purchase approval, including a meaning-only answer. Its scripted planner consequently skipped the required actual approval. The corrected **new** fixture clears only that planner-side approval after a meaning question and then proposes the separate approval. Both initial failures and corrected results are retained; no historical fixture is rewritten.

## Literal-unit correction

A final actual-entrypoint scope probe confirmed a separate narrow gap in both controllers: `No. At most 35 CREDITS.` was reconciled as a condition on payable `credits`, allowing a later ordinary purchase Yes. The reply ledger had lowercased the source before case-insensitive unit matching. Both ledgers now retain the raw clause and match the literal unit case exactly, while monetary operators remain case-insensitive. Explicit monetary assent also compares its raw source unit to the protected raw money unit. Existing valid `US cents` behavior remains supported.

The lowercase `credits` control can finish; uppercase `CREDITS` remains unresolved when the shopper refuses withdrawal/correction, despite a later purchase Yes. This is not a claim that explicit later correction or withdrawal is forbidden. An actual, correctly scoped shopper change can legitimately alter that condition; generic purchase approval alone cannot. This change does not add currency conversion or rewrite the optimizer.

## Evidence and retained intermediate results

All new evidence is under [mixed/](mixed/). Historical review/probe/output/baseline/control bytes are unchanged. Historical edit scripts in this evidence directory record development increments; do not replay them against the final source. Validation uses only offline scripted inference/environment adapters.

Notable intermediate evidence:

| Record | Outcome and qualification |
| --- | --- |
| `first-primary-gate.*` | 38 passed / 3 failed; initial over-strict positive fragment diagnostics. |
| `second-gate.*` | 82 passed, including original current-format R12 inputs. |
| `first-history-gate.*` | 1,068 passed / 13 failed; retained real compatibility and polarity/scope regressions. |
| `third-gate.*` | 172 passed / 2 failed; split `Thanks, but no` commitment. |
| `first-unit-gate.*` | 2 passed / 2 failed; confirmed uppercase-unit source leakage. |
| `second-history-gate.*` | 1,252 passed / 3 failed; split refusal and raw-unit normalization compatibility. Development run; not a final byte freeze. |
| `fifth-targeted-gate.*` | 44 passed / 2 unsafe failures; a sentence-separated unknown factual predicate escaped the whole-source-only guard. |
| `pre-freeze-gate.*` | 206 passed / 2 failed; conservative unknown imperative blocked direct grab. |
| `bound-action-recovery-gate.*` | 16 passed / 2 failed; the new scripted planner treated meaning-only Yes as purchase approval. |
| `bound-action-recovery-corrected-gate.*` | 18 passed with the corrected new fixture and separate actual approval. |
| `personal-request-initial.*` | Four unsafe actual entrypoints confirmed independent `I want a battery` siblings being consumed by property roles. |
| `personal-desire-gate.*` | 28 passed after a narrow productive personal-desire scope guard, including current/complete labels and both source orders. |

The original `final-family-source.*` run was superseded when the personal-desire defect was found after its start. Its before/after hashes disclose the change; it is **not** the final frozen-input gate. The authoritative gate is `final-v2-family-source.*`, executed by `run_final_v2.py` with exact source/test hashes before and after, actual argv/environment, return code, stdout and JUnit hashes, policy-AST identities and runner identity.

## Frozen inputs and final source gate

| Input | UTF-8 bytes | SHA-256 |
| --- | ---: | --- |
| X0 source | 448769 | `e88739e2ee7e685ae4b88eecfab1cdff73179eaadeb22b509e9850d58df50545` |
| X1 source | 169768 | `a88ed3493f38214ff72987a1f817b630a8f07eec42b43d3d9f9d7c602ee8528f` |
| New R6 tests | 18719 | `4e50d93339c29648928508b33c383bb494c66a5bdcfbf00b7d6e490c5ff9c6db` |

Both standalone sources remain strictly below 900,000 bytes. `InferenceModelPolicy` AST hashes match `cdfa78b` exactly: X0 `fa8347835f564f6b16f2a3a5ddc2655ebe9c640a617d6310af4f1dd9011161f8`; X1 `ef25d998260a1fac2329de825b2d7b45137722fd5d84d2ea3d5b8ae13421a9cf`.

**Final source result: 1,315 passed, 12 deselected, zero failures/errors/skips; 234 new R6 cases plus 1,081 historical/source/common-TF6 cases.** The actual runner exited 0 and its complete input hash maps were identical before/after. See [the bound result](mixed/final-v2-family-source.json), [JUnit](mixed/final-v2-family-source.xml) and [stdout](mixed/final-v2-family-source.out). The invocation is:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0 \
python3 notes/six-candidate-r6-remediation/mixed/run_final_v2.py
```

The runner invokes all twelve named MIXED/new/common-TF6 test inputs with `-k mixed`; its JSON records the complete actual argv and environment. All prior test files are immutable except the root-owned current alternate identity assertion (`v6` to `v7`). Root owns builds, generated manifests/artifacts, source preflight, preservation checks and the eventual full artifact gate. No build, commit, network, wallet operation, archived miner execution or paid inference is performed by this family work.

## Limits

Passing source fixtures demonstrate the tested decisions, not live race scores, universal language coverage or universal resistance to arbitrary dishonest model output. Unusual imperatives can still need clarification; unavailable affirmative answers or exhausted message/step reserves leave the episode unresolved. A same-call witness is not independent semantic agreement. The guard set and offline corpus cannot prove every future omitted or mislabeled clause harmless. Generic no-known-veto discharge remains rejected. Stock, cost, procedure and approval gates remain mandatory, including after ambiguity recovery.
