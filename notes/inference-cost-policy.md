# Non-thinking inference cost policy

Recorded: 2026-12-03; active implementation status updated 2026-12-04.
This records the user's cost preference as a requirement for
the miner implementations, alongside the
[Wesley round-two decisions](wesley-round2-decisions.md). It is a selected
development policy, not a measured claim that thinking is always less useful
for every model or task.

All three families use non-thinking inference for planning, action selection,
shopper-reply interpretation and recovery. No complexity, error or deadline
fallback may automatically enable thinking or select a reasoning-only model.
An exception requires an explicit user instruction. Do not request long
reasoning transcripts in prompts; request the bounded structured plan or
action needed by the runtime.

Keep hard-condition, cost, freshness and approval checks in deterministic
code. Reduce unnecessary protocol/context duplication and redundant calls;
retain bounded output budgets and retries. Do not reduce a hard correctness
gate or silently truncate essential evidence as a token-saving shortcut.

The [December 3 model-selection research](openrouter-model-selection-2026-12-03.md)
records REIGN's actual model roles, the current public ORO allowlist,
OpenRouter prices/capabilities and recommended non-thinking candidates.
It identifies Sonnet 5.5 as incompatible with fully disabled thinking and
retains Haiku 5.5/Luna as the primary comparison pair. This research does
not change the runtime or establish measured performance or savings.

## Current configuration and implementation boundary

The [Ken-inspired routing update](ken-model-routing-update.md) introduced
explicit OpenRouter model-specific off controls. The independent single/multi
replacements retain the same approved roles: Haiku 5.5 for ordinary extraction,
Sonnet 5 for bounded shopper-reply interpretation, and GPT-6 Luna for fallback.
The active mixed orchestrator retains its own planning/action/repair design
under the same approved non-thinking policy. Its immutable historical control
retains the original implementation separately.
Sonnet 5.5 is excluded. Specialist attempts are capped at two per episode
and suppressed during finishing or after unknown cost. OpenRouter is the only
supported provider. Other provider settings and legacy model IDs stop before
inference; no compatibility branch or automatic ID translation remains.
The only allowed models are the three role models above, including explicit
single-model overrides. The builder and delivery verifier enforce that same
set and its off controls on the final bundles. See the [current contract audit](
active-agent-contract-audit-2026-12-03.md) for the broader response review.

Every request and retry receives the selected off control; rejected controls
are never removed to retry with provider defaults. Unsupported overrides stop
before inference. Observable returned reasoning is rejected and quarantines
that model. Missing reasoning usage stays unknown. Offline tests verify the
outgoing contract, not provider-side compliance or billing behavior.

The local [proxy client](../../../public/oro/src/agent/proxy_client.py) sends
raw JSON. The [inference proxy](../../../public/oro/docker/proxy/validate_model.js)
does not currently inject a thinking control and preserves other allowed
request fields. An SDK-style `extra_body` object is not automatically
flattened here; the runtime writes the actual wire contract directly.

All three active implementations ignore the harness reference variable
`SANDBOX_MODEL` when selecting models. Their optional explicit pin is
`ORO_MINER_MODEL_PIN`; an unsupported value stops before client construction,
and an approved pin cannot silently fall back to another model. The immutable
mixed control still uses its older `SANDBOX_MODEL` contract and retains the
documented default-practice configuration defect; it is not the active v2.
The upstream sandbox does
not automatically forward the new pin; setting a host environment variable
alone is not evidence that a validator run received it. Default role selection
does not require a pin.

The active implementations distinguish successful missing-cost responses, definite
request rejection and indeterminate dispatched failures. Valid reported costs
are accumulated even on rejected responses. Unknown billing stays unknown;
successful missing receipts and dispatched uncertainty conservatively suppress
specialist escalation. Every Sonnet HTTP attempt consumes its two-attempt
allowance. Compatibility quarantine is scoped to the task/request shape;
served-model or observed-thinking violations remain model-wide. Controls are
never stripped to recover from rejection. Actual token/cost/timing metadata
and content hashes support later measurement; synthetic zero-cost receipts
in tests are not measured provider costs.

Acceptance requirements for subsequent updates:

1. Verify the actual selected provider/model and the local proxy's accepted
   and forwarded controls. Use the supported non-thinking setting or a
   compatible non-thinking model. Do not guess a universal `thinking:false`
   parameter or rely on a prompt instruction to control provider billing.
2. Apply the same cost policy to every inference path, including retries and
   any new semantic/revision interpreter. Do not introduce hidden thinking
   fallbacks through model selection or environment overrides.
3. If the selected configuration cannot honor the policy, report that
   incompatibility explicitly. An unsupported or silently discarded control
   is not a successful implementation of the policy.
4. Where actual usage metadata is available, retain input, output and
   reasoning token usage with model/provider and call purpose. Removing a
   returned reasoning field does not undo tokens already generated or billed.
   Do not report unobserved reasoning usage or cost savings as measured data.
5. Add offline request-capture checks for planner, actor, interpretation and
   recovery paths. Verify that retries preserve the non-thinking setting.
   Rebuild the changed active families and retain the existing source-size,
   frozen-baseline and exact historical mixed-control preservation checks.
   The repaired mixed candidate has its own version and source; never rebuild
   the preserved control snapshot.

No paid inference, provider experiment, practice evaluation or live submission
was performed for the routing update. Performance, latency and monetary savings
remain unmeasured. Historical winner sources and frozen v1 baselines are
unchanged. All three active outputs remain development candidates. Mixed's
original artifact, child registry and README remain byte-for-byte unchanged
in their immutable snapshot. See the [current implementation and validation
record](round4-remediation.md) and [historical independent-family
record](independent-family-remediation.md).
