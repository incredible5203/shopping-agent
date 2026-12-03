# Models selected by archived miners

As of the **December 3, 2026 local archive snapshot**. This is static source
inspection, not a live deployment or model-availability check. Archived agents
were never imported or executed; no inference or network call was made.
Original source bytes and their recorded SHA-256 values are preserved.

The audit distinguishes actual request-selection paths from pricing tables,
unused definitions and fallback literals. Detailed source excerpts, hashes
and lines are in the [research evidence](../research/model-usage/README.md).

## Ken

Only **Ken v8** is available for Ken's recorded identity. It was submitted on
November 27 and released on November 30. Its actual model selection is:

| Work | Model selection |
|---|---|
| Main action director | Claude Haiku 5.5, then GPT-6 Luna on failure |
| Repeated replies without a tool call | GPT-6 Luna rescue |
| Initial request extraction | Haiku; Sonnet for repair/ambiguity |
| Hidden-preference question planning | Sonnet, then Haiku |
| Shopper reply interpretation | Usually Sonnet, then Haiku |
| Cart/procedure checks | Haiku/Sonnet according to the particular check, result and remaining model budget |

Exact source IDs:

- `anthropic/claude-haiku-5.5`
- `anthropic/claude-sonnet-5.5`
- `openai/gpt-6-luna`

The [main director call](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L6687)
uses `[LIGHT, SPARE]` with an output cap of 3,000. The
[actual interviewer](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py#L9422)
uses the separate Sonnet/Haiku chain. The later interviewer definitions do
not replace the main director's model selection.

Neither request builder explicitly enables or disables thinking. The wrapper
method name `think`, the prompt's statement that thinking costs nothing and
the later `KM_LOOP_TOKENS=8000` constant are not evidence of provider thinking
mode or a separate reasoning budget. There is no inspected DeepSeek request
path in Ken v8. See the [complete Ken audit](../research/model-usage/ken-audit.md).

Ken v1-v7 are unavailable in this archive, so their models or model changes
cannot be reconstructed. Similar code under other names is not treated as
Ken's history.

## Other selected miners

These are role summaries; a miner with several models does not necessarily
invoke all of them during one task. Provider-specific IDs and source excerpts
are retained in [selected-miners-audit.json](../research/model-usage/selected-miners-audit.json).

| Miner/version | Actual selection found in source | Thinking/reasoning request controls |
|---|---|---|
| [REIGN v2](../agents/06b105ae-7172-74b7-8000-55560959112a/agent.py) | Haiku 5.5 director, Sonnet 5.5 specialist work, GPT-6 Luna fallback | Conditionally requests `reasoning.effort=low` on tool calls after 90 seconds; retries without it after specified rejections. |
| [child v4](../research/raw-leaders/06b04862-d027-72e3-8000-e940138627b3/agent.py) | Haiku 5.5 director, Sonnet 5.5 checks, GPT-6 Luna fallback | No explicit thinking control in the request builder. |
| [Destroyer v1](../research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py) | GLM-5.2, then Kimi-K2.6 | Explicitly requests thinking off, using provider-specific fields. |
| [C.RONALDO v1](../agents/06ab8109-0710-7746-8000-ecd14be745d1/agent.py) | GLM-5.2, repeated GLM attempt, then Kimi-K2.6 | Explicitly requests thinking off, using provider-specific fields. |
| [C.RONALDO v2](../research/raw-leaders/06ad65a9-c635-737a-8000-816eb4d27e9b/agent.py) | GLM-5.2/Luna planning, GLM-5.3-flash checks, GLM-5.3 final decision; Qwen3.8-27b auxiliary writer | Low effort in selected GLM5.3 seats; high effort in the final flash fallback; ordinary GLM5.2/Luna/Qwen paths request off. |
| [hioro v4](../agents/06aa2d6f-df02-7958-8000-680be7bc9809/agent.py) | DeepSeek V3.2, then Qwen3-32B | No explicit thinking control. `SANDBOX_MODEL` can precede the defaults. |
| [K.MBAPPE v33](../agents/06b01de0-23cf-7a79-8000-6d6e432ae174/agent.py) | Haiku/Sonnet 5.5 with GPT-6 Luna director fallback | No explicit thinking control. |
| [COMET v3](../research/raw-leaders/06aff2ee-7280-7a6c-8000-e8d91381ed7d/agent.py) | Haiku/Sonnet 5.5 with GPT-6 Luna director fallback | No explicit thinking control. |
| [hiro v19](../research/raw-leaders/06b09cc3-a033-70aa-8000-d57213684441/agent.py) | Haiku/Sonnet 5.5 with GPT-6 Luna director fallback | Conditional low-effort request after 90 seconds, similar to REIGN. |

`hioro` and `hiro` are different names and sources. Our historical C.RONALDO
donor is v1; the more complex v2 configuration must not be attributed to v1.

For Destroyer and C.RONALDO v1, the provider-specific model pairs are:

| Provider branch | First model | Fallback model |
|---|---|---|
| OpenRouter-style IDs | `z-ai/glm-5.2` | `moonshotai/kimi-k2.6` |
| Chutes-style IDs | `zai-org/GLM-5.2-TEE` | `moonshotai/Kimi-K2.6-TEE` |

Their off fields are `reasoning:{enabled:false}` for OpenRouter and
`chat_template_kwargs:{thinking:false,enable_thinking:false}` for Chutes.
These are observed source requests, not a new verification of provider
support or billing. Omitting a control does not establish thinking is off;
requesting low effort also does not mean thinking is disabled.

Bno8 has model tables and fallback lists, but later obfuscated definitions
prevented a confident active-routing conclusion in this audit. Its literals
are retained in the inventory rather than presented as confirmed selection.

## Whole-archive inventory and limits

The static scanner verified and parsed **333 available source versions**:
181 original winner/former-top versions plus 152 additional raw-score leaders.
There were no parse failures. The inventory records which versions contain
recognizable literal model references; three other raw-leader versions remain
unreleased/unavailable.

[literal-model-inventory.json](../research/model-usage/literal-model-inventory.json)
includes every inspected source hash and literal location. Its frequencies
count source versions containing a reference, not distinct miners, request
shares, actual default choices or a performance ranking. Pricing tables,
dead code and fallback constants can contribute. Dynamically assembled or
unrecognized model IDs can be missed.

Actual environment overrides, external proxy routing, historical provider
acceptance, per-model token usage/cost and the contribution of model choice
to wins were not measured. Our own three current candidates still default
to DeepSeek V3.2; this research does not change their model or their
non-thinking development policy.
