# Ken-inspired non-thinking model routing update

Date: December 3, 2026. This note describes the shared implementation in
[mining_runtime.py](../mining_runtime.py), not measured race performance.
It applies to all three existing submission families. The full offline suite
and OpenRouter-only validation are recorded below.

## Decision and relationship to Ken

Ken v8 uses Haiku 5.5 for ordinary action selection, Sonnet 5.5 for selected
interpretation/review work, and GPT-6 Luna for fallback and recovery. The
[static Ken audit](../winners/research/model-usage/ken-audit.md) records the
reachable call paths and the limitations of that evidence. Ken's source does
not explicitly disable thinking and does not establish historical provider
defaults or the contribution of any individual model to its results.

The update adopts that division of work while preserving the user's strict
non-thinking policy. It substitutes **Sonnet 5** for Sonnet 5.5 because the
current documented Sonnet 5.5 contract requires thinking. This is an intentional
compatibility adaptation, not a claim that the two versions perform equally.
The [December 3 model research](openrouter-model-selection-2026-12-03.md)
contains the saved catalog, endpoint and ORO allowlist evidence.

| Inference purpose | Default OpenRouter order | Conditions |
| --- | --- | --- |
| Ordinary planner refresh | Haiku 5.5, then GPT-6 Luna | Includes the initial request compilation |
| Ordinary environment action | Haiku 5.5, then GPT-6 Luna | Existing tool-schema and deterministic action checks remain |
| Action recovery | GPT-6 Luna, then Haiku 5.5 | Selected after invalid actions or actor inference failures |
| Fresh shopper-answer compilation | Sonnet 5, then Haiku 5.5 | Only when a pending source has the actual shopper role and specialist use remains allowed |
| Plan repair | Sonnet 5, then Haiku 5.5 | The second refresh pass after a failed compilation or inference, subject to the same specialist restrictions |

The exact model IDs are `anthropic/claude-haiku-5.5`,
`anthropic/claude-sonnet-5`, and `openai/gpt-6-luna`. Specialist requests
share a maximum of **two attempted calls per episode**, each capped at
**2,500 output tokens**. Failed requests consume this allowance. Specialist
selection is suppressed during the finishing phase, after any call with
missing or invalid cost metadata, or after the specialist allowance is spent.
The ordinary light/fallback policy then applies. Models quarantined for the
episode are removed from the available order.

No additional reviewer runs after every successful action, and no separate
question-planning or cart-audit model loop is introduced. Existing planner
compilation receives the specialist role where applicable; deterministic
eligibility, freshness, cart and procedural checks remain authoritative.

## Provider selection and explicit overrides

An unset or blank `INFERENCE_PROVIDER` selects the **OpenRouter request
policy**. The runtime normalizes the explicit provider value and accepts only
`openrouter`. The earlier Chutes compatibility constant, selection branch,
request builder and legacy model-ID translation have been removed following
the user's decision to use OpenRouter exclusively.
Unsupported providers or model overrides produce an
`inference_configuration_unresolved` episode record and return without making
inference or environment calls.

This setting chooses request IDs and controls. It does **not** change proxy
credentials or switch a funded account to another provider. The upstream
[proxy](../../../public/oro/docker/proxy/validate_model.js) selects its actual
route from the authorization-token prefix. Deployment must supply an
OpenRouter-backed route; changing an environment variable does not change
proxy credentials. Allowlist membership does not guarantee account access
or endpoint availability.

`SANDBOX_MODEL`, when set, pins a supported model instead of traversing the
default role-based chain. Supported OpenRouter overrides are the three role
models above only. Other models and old provider-specific IDs are rejected,
without silently translating them to another model. A pinned Sonnet 5
still obeys the specialist allowance and suppression rules; pinning does not
authorize unlimited specialist use. An unsupported or reasoning-only override
is rejected rather than sent with a guessed control.

## Request contracts and recovery behavior

The adapter writes controls directly into the actual JSON request body; the
raw proxy client does not flatten SDK-style `extra_body` objects.

| Provider and model | Explicit non-thinking request |
| --- | --- |
| OpenRouter Haiku 5.5 or Sonnet 5 | `reasoning: {enabled: false}` |
| OpenRouter GPT-6 Luna | `reasoning: {effort: "none"}` |

The adapter removes preexisting reasoning/thinking controls, `extra_body`,
client routing fields, `parallel_tool_calls`, and the `temperature`, `top_p`
and `top_k` sampling fields before applying the selected contract. All three
selected models omit temperature because their inspected endpoint records do
not advertise support. Non-thinking mode does not imply deterministic
generation.

The current [agent contract audit](active-agent-contract-audit-2026-12-03.md)
documents the final three-model restriction, response checks and build guards.
The registry records each candidate's validated `inference_policy`. All three
bundles must pass the model contract before the builder writes any candidate;
the delivery verifier independently repeats that static check.

Planner requests retain JSON-object formatting without tools. When tools are
present, the adapter removes final-answer `response_format` and uses automatic
tool selection. This avoids conflating the action step with a JSON final
answer. The runtime still parses planner output and validates each selected
action against the supplied schema and existing guards; a formatting request
does not certify correctness. It executes only the selected environment
action, not a batch of model-proposed actions.

Each inference invocation attempts at most two raw model requests. A refresh
may invoke inference twice through its existing repair loop, so two requests
per invocation is not a two-request limit for an entire refresh or episode.
The proxy client retains `max_retries=1`, avoiding an additional hidden retry
multiplier. The existing **80-call** and **270-second** episode limits remain,
including the finishing-phase timeout and finishing reserve. Neither a
difficult input nor deadline pressure enables thinking.

HTTP/error statuses `400`, `402`, `403`, `404` and `422` quarantine the
requested model for the rest of the episode. Retriable failures can proceed
through the bounded compatible model chain. If preferred specialist/light
models are quarantined, an available Luna can fill the remaining bounded
attempt. Error envelopes or transport errors are rejected even when they
contain plausible choices. Truncated, filtered, errored or refused choices
are rejected. An explicitly reported served model must match the requested
ID, optionally with an eight-digit dated snapshot suffix; a mismatch rejects
the response and quarantines the requested model. Missing served-model
metadata remains unknown. No error path removes the off
control and retries with the provider default. Nonzero reported reasoning
tokens, returned reasoning fields, or explicit thinking/reasoning content
blocks cause the response to be rejected and the model quarantined. This
detects observable violations; it cannot detect provider work omitted from
both content and usage metadata, nor recover money already spent.

## Cost and telemetry boundaries

Inference telemetry records the role, selected policy provider, requested
model, served model/provider when supplied, attempt, status, output limit,
latency and available usage. Input, output, cached and reasoning token values
are retained only when actual valid metadata is supplied. Missing reasoning
usage remains unknown; it is not recorded as proof of zero thinking.

Only finite nonnegative numeric `usage.cost` values contribute to the
reported-dollar total. A real reported zero is distinguished from absent,
invalid or unavailable cost. Unknown costs increment a separate counter and
suppress further specialist selection; ordinary light/fallback work remains
subject to the call/time limits. These totals are reported response costs,
not an independent billing reconciliation.

There is **no hard USD spending ceiling** in this update. The two-call
specialist allowance limits request count and output, not input length,
provider pricing or the entire episode's financial exposure. It must not be
described as a guaranteed dollar budget or measured savings.

## Preserved scope and outstanding work

Single precision, multi-constraint and mixed adaptive retain their existing
family policies and use this same shared model-routing layer. The change
creates zero additional submission families. Frozen `baselines/v1/agent.py`
files and their baseline identities remain the development reference; current
rebuilt artifacts are development candidates, not automatically promoted
baselines or measured improvements. Existing hard-condition, cost-evidence,
approval, revision and terminal gates remain in force.

The [Wesley round-two decisions](wesley-round2-decisions.md) contain separate
planned fixes for natural-language interpretation, evidence scope, revisions,
coverage and optimization. This model-selection change does not implement
those unrelated fixes or claim that a stronger model resolves those defects.

No paid inference, practice evaluation, live submission or archived-agent
execution was performed for this update. Offline request capture can verify
routing and invariants; provider acceptance, latency, success rates and actual
cost improvements require separate representative evaluation.

## Primary contract references

- [OpenRouter reasoning controls](https://openrouter.ai/docs/guides/best-practices/reasoning-tokens)
  document explicit disable controls, mandatory reasoning metadata and the
  distinction between disabling and hiding reasoning.
- [Claude thinking reference](https://platform.claude.com/docs/en/build-with-claude/thinking)
  and [Sonnet 5.5 migration guide](https://platform.claude.com/docs/en/models/sonnet-5-5/migration-guide)
  explain the different disabled-thinking capabilities of the Claude versions.
- [Haiku 5.5 prompting guidance](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-haiku-5-5)
  describes the thinking-off/tool-use/structured-output interaction.
- [OpenAI GPT-6 Luna reference](https://developers.openai.com/api/docs/models/gpt-6-luna)
  documents its `none` effort option.

## Final validation

- `python3 prepare_miners.py` rebuilt all three standalone candidates.
- `PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests --basetemp /tmp/oro-model-contract-tests --junitxml /tmp/oro-model-contract-results.xml` passed **745 tests in 14.44 seconds**.
- The 87 model-routing and contract cases capture actual outgoing planner, actor,
  interpretation and repair requests; they cover provider defaults/overrides,
  every off control, fallback, model quarantine, specialist bounds, missing
  cost, finishing suppression, reasoning-usage conflicts and telemetry privacy.
- `python3 verify_strategy_delivery.py` passed its exact-bundle, frozen-base,
  size and provenance checks. Each candidate remains below 900,000 bytes:
  single precision **272,014**, multi optimizer **272,013**, mixed adaptive
  **272,012**.
- [offline-validation.json](offline-validation.json) records exact source and
  artifact hashes. [strategy-delivery-validation.json](strategy-delivery-validation.json)
  records the separate delivery/provenance checks. No live performance or
  provider acceptance claim follows from these checks.
