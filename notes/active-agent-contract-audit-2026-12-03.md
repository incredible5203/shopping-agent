# Active agent model-contract audit

Date: December 3, 2026. Scope: the three current submission candidates, all
five shared source modules, the builder, delivery verifier and inference
integration tests. This review follows the user's instruction to remove
unselected models and inspect the agents as a whole. Winner sources were
read only as research data in earlier audits; none were imported or executed.

## Findings and changes

| Finding | Evidence and correction |
|---|---|
| Unselected models were still callable | The override whitelist admitted DeepSeek V3.2 and GPT-6 Sol; a DeepSeek-only temperature branch remained. Both overrides and that branch are removed. |
| Requested model did not constrain accepted responses | The served model was logged but not checked. A response explicitly naming another model is now rejected and quarantines the requested model. |
| Error replies could carry executable plans | A body containing an error plus valid-looking choices was accepted after quarantine. Transport/body/choice errors are now rejected before plan or action application. |
| Refused or truncated choices could be accepted | Finish reasons `error`, `content_filter` and `length`, and explicit refusals now trigger bounded recovery rather than execution. |
| Quarantine could hide an available approved fallback | Specialist order includes Luna after Sonnet/Haiku, while each invocation still makes at most two attempts. Already quarantined preferred models do not prevent an available Luna from being selected. |
| Generation checked packaging but not the complete model policy | A static final-bundle validator now checks one unrebound policy, the exact three fixed roles, their exact off controls and unsupported model literals. All three bundles are validated before any candidate is written. Delivery verification repeats the check and compares registry metadata. |

The accepted model set is exactly:

| Role | Exact model ID | Request control |
|---|---|---|
| Ordinary planning/actions | `anthropic/claude-haiku-5.5` | `reasoning.enabled: false` |
| Bounded reply interpretation/plan repair | `anthropic/claude-sonnet-5` | `reasoning.enabled: false` |
| Independent fallback/recovery | `openai/gpt-6-luna` | `reasoning.effort: "none"` |

Explicit `SANDBOX_MODEL` pins must belong to this same set. Unsupported
provider/model settings fail before any inference or environment call. No
silent translation or ignored unsupported pin changes the requested selection.
The runtime request builder independently checks the selected model, rather
than relying solely on environment validation or the static build validator.

A reported served model may be the requested exact ID or that same ID followed
by a hyphen and eight decimal date digits. Different approved models are also
rejected when they were not requested; their off contract may differ. Missing
served-model metadata remains unknown and does not prove which model ran.
Response metadata is accounted before rejection; discarded replies can still
cost money. Telemetry does not contain model content or provider error text.

## Review of the surrounding agent paths

- The active bundle has one model policy and one shared inference wrapper.
  Planner and actor requests both pass through it. The other four shared
  modules contain no independent inference client or hidden model selection.
- Every inference attempt receives the selected explicit off control. Recovery
  never deletes that control to retry with provider defaults. Reasoning
  metadata/content checks and model quarantine remain active.
- Sonnet's two-attempt episode allowance, 2,500-token output cap, unknown-cost
  suppression and finishing suppression remain. The 80-call/270-second limits
  and existing finishing reserves remain. These are not a hard USD ceiling.
- Planner and tool-output requests stay separate. Only one selected environment
  action is executed per step. Existing schema, atomic plan, evidence freshness,
  cart-cost, approval, quantity and terminal guards remain in the common path.
- Three family policies remain distinct and all use the same validated model
  layer. Each standalone candidate is rebuilt from shared sources, is bound
  to its preserved development baseline, and remains below 900,000 UTF-8 bytes.

## Historical references and remaining limits

The earlier root `agent.py`, frozen `miners/*/baselines/v1/agent.py`, archived
winner sources, and historical research snapshots retain their original model
references and hashes. They are not current submission files, are not imported
by the active runtime, and are not inputs to the bundle's executable source.
Negative tests and build rejection rules deliberately name disallowed models.
Thus a repository-wide text match is different from an active selection path.

The static validator is a contract check, not a proof of arbitrary Python
control flow or external provider behavior. The [Wesley round-two decisions](
wesley-round2-decisions.md) still describe separate pending semantic,
ordinary-tool evidence, coverage and optimizer repairs. This update does not
claim those repairs, an increase in race score, actual provider acceptance,
or measured savings. No paid inference, practice scoring or submission ran.

## Validation

The full offline suite passes **745 tests in 14.44 seconds**, including
37 routing cases and 50 active-model contract cases. The three rebuilt files
are **272,014**, **272,013**, and **272,012** UTF-8 bytes for single precision,
multi optimizer, and mixed adaptive respectively. Delivery validation verifies
their model contracts, exact source hashes, frozen bases and size limits.

Exact artifact sizes and hashes are recorded in [offline-validation.json](offline-validation.json),
[strategy-delivery-validation.json](strategy-delivery-validation.json) and
the [submission registry](../miners/registry.json).
