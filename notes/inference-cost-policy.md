# Non-thinking inference cost policy

Date: 2026-12-03. This records the user's cost preference as a requirement for
the next miner update, alongside the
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

The current [runtime](../mining_runtime.py) submits `model`, `messages`,
temperature and output limits, plus the relevant structured-output or tool
fields. It contains no explicit thinking/reasoning enable or disable field.
That establishes absence of an explicit opt-in, not the selected provider's
actual default or billing behavior. This documentation change does not claim
that the shipped candidates already force thinking off.

The local [proxy client](../../../public/oro/src/agent/proxy_client.py) sends
raw JSON. The [inference proxy](../../../public/oro/docker/proxy/validate_model.js)
does not currently inject a thinking control and preserves other allowed
request fields. An SDK-style `extra_body` object is not automatically
flattened here; use the actual wire contract when implementing the setting.

During the next shared-code update:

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
   Rebuild all three bundles and retain the existing source-size and
   frozen-baseline checks.

No inference, provider experiment, paid evaluation or live submission was
performed to record this policy. Performance, latency and monetary savings
have not been measured by this change. Existing historical review/evidence
records and generated candidates remain unchanged.
