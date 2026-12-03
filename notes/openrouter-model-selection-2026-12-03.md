# OpenRouter model selection for ORO

Research date: December 3, 2026. This is a recommendation, not a model change
or a measured improvement. No paid inference, practice evaluation, submission,
or archived-agent execution was performed.

Subsequent implementation: the [Ken-inspired routing update](ken-model-routing-update.md)
now implements role-based non-thinking requests in all three candidates.
The recommendation and original configuration statements below describe the
research snapshot before that update; consult the implementation note for
current behavior and validation.

## Decision

Start the next non-thinking model comparison with **Claude Haiku 5.5 as the
primary semantic/tool director and GPT-6 Luna as the independent checker and
fallback**. Keep **Claude Sonnet 5** as an optional, bounded specialist candidate
for unresolved interpretations; compare **GPT-6 Sol** as an alternative to that
specialist, not an additional reviewer on every turn. Preserve DeepSeek V3.2 as
the existing control. Do not copy REIGN's Sonnet 5.5 configuration: it cannot
fully disable thinking under the current documented contract.

This ordering is an engineering hypothesis supported by source roles, current
capabilities and cost. There is no matched ORO evaluation establishing that
Haiku with thinking off beats Luna, Sonnet 5, Sol or our current DeepSeek model.
All recommended IDs were present in the fetched [ORO OpenRouter allowlist](
model-selection-evidence/2026-12-03/oro-allowlist.json). An allowlist entry is
not a guarantee of account access, provider availability or successful calls.

## What this network requires from a model

Learned knowledge helps interpret product terminology, synonyms, compatibility
language and shopper intent. The actual generated catalog, current prices,
stock, tools and store rules must come from the current world's observations.
The upstream [miner guide](../../../public/oro/docs/miner-guide.md) says race
worlds contain unpublished situations, tools and rules. Memorized product facts
cannot certify eligibility. Anthropic's [commerce-agent guidance](
https://platform.claude.com/docs/en/about-claude/use-case-guides/commerce-agents)
likewise grounds product facts and store terms in tool results.

Prioritize these skills over math or coding benchmark rank:

| Requirement | Model responsibility | Deterministic responsibility |
|---|---|---|
| Product semantics | Bind names, synonyms and free-text qualifications to observed fields | Retain exact evidence paths and unknowns; do not invent facts |
| Hidden needs | Select useful, plain questions and interpret partial, negative or changed replies | Preserve per-property resolution and earlier hard requirements |
| Instructions and tools | Read the supplied schema and choose the next supported action | Validate arguments and enforce procedural gates |
| Multiple items and objectives | Understand coverage, preferences and comparison objectives | Check quantities, compatibility, money units and feasible ranks |
| Store adaptation | Interpret a few diverse observations and revise a provisional profile | Scope evidence and invalidate stale price/stock/approval state |
| Long conversations and languages | Preserve meaning, negation, references and revisions | Bound context and retain a versioned requirements ledger |

A stronger model cannot replace the planned Wesley fixes for evidence scope,
approval binding, catalog coverage or deterministic cart checks.

## REIGN's actual selection

The archived winner is **REIGN v2**, suite 160, race 42. Metadata records
submission on December 2 at `17:52:39.432674`, race start on December 2 at
`19:00:00.696034`, and completion on December 3 at `03:56:36.675845`.
These API timestamps have no timezone offset; no timezone has been assigned.
Thus "yesterday's winner" refers here to the race that started December 2
and completed December 3. See the [original metadata](
../winners/agents/06b105ae-7172-74b7-8000-55560959112a/metadata.json).

| Role | Actual source selection |
|---|---|
| Main action director | `anthropic/claude-haiku-5.5`, then `openai/gpt-6-luna` |
| Initial request extraction | Haiku; Sonnet/Haiku repair or ambiguity paths |
| Question/reply and specialist checks | Haiku/Sonnet chains according to the particular call; reply interpretation normally prefers Sonnet |
| Cost containment | Replace Sonnet with Haiku when the soft spending condition applies; avoid Sonnet after a specified credit failure |

Source anchors in [archived agent.py](
../winners/agents/06b105ae-7172-74b7-8000-55560959112a/agent.py):
model constants at lines 9–11, budget routing at 1697, request extraction at
1934, reply interpreter at 5325, main director call at 7339, and request builder
at 1757. The builder conditionally sends `reasoning.effort: "low"` on tool
requests after 90 seconds and can retry without that control. Low effort is
not thinking off, and omission is not proof of disabled thinking.

The released race score is `0.4111` (74 successful observations of 180).
There are 44 process failures, 44 unmet-request failures, 17 best-option
failures and one hidden-needs failure. See the [detailed source/feedback audit](
../winners/notes/2026-12-03-REIGN.md). These are whole-agent outcomes; they do
not identify how much each model contributed, or prove that hidden needs were
always detected. Ken v8 uses the same three model IDs, as documented in the
[model-usage audit](../winners/notes/miner-model-usage.md).

## Current candidates, prices and thinking controls

Prices below are USD per million uncached input/output tokens at ordinary
listed rates. Cache writes/reads, long-input tiers, service tiers, regional
premiums and endpoint differences affect actual bills. Selected model records
and endpoint responses are preserved in the [evidence directory](
model-selection-evidence/2026-12-03/README.md).

| Exact OpenRouter ID | Input / output | Context | Non-thinking contract and intended role |
|---|---|---|---|
| `anthropic/claude-haiku-5.5` | $0.10 / $0.50 | 1,000,000 | OpenRouter `reasoning.enabled: false`; primary candidate |
| `openai/gpt-6-luna` | $0.10 / $0.50 | 1,050,000 | OpenRouter `reasoning.effort: "none"`; independent checker/fallback |
| `anthropic/claude-sonnet-5` | $2.00 / $10.00 | 1,000,000 | OpenRouter `reasoning.enabled: false`; optional selective specialist |
| `openai/gpt-6-sol` | $2.00 / $10.00 | 1,050,000 | OpenRouter `reasoning.effort: "none"`; alternative specialist candidate |
| `deepseek/deepseek-v3.2` | $0.26 / $0.38 | 163,840 | Explicit `reasoning.enabled: false` on a compatible endpoint; current comparison control |
| `anthropic/claude-sonnet-5.5` | $2.00 / $10.00 | 1,000,000 | Current catalog marks reasoning mandatory; exclude from strict non-thinking selection |

Sources: [Haiku](https://openrouter.ai/anthropic/claude-haiku-5.5),
[Luna](https://openrouter.ai/openai/gpt-6-luna),
[Sonnet 5](https://openrouter.ai/anthropic/claude-sonnet-5),
[Sol endpoints](https://openrouter.ai/api/v1/models/openai/gpt-6-sol/endpoints),
and the [model catalog](https://openrouter.ai/api/v1/models).
OpenRouter documents [reasoning controls](
https://openrouter.ai/docs/guides/best-practices/reasoning-tokens), including
the mandatory flag. Native OpenAI [Luna](
https://developers.openai.com/api/docs/models/gpt-6-luna) and [Sol](
https://developers.openai.com/api/docs/models/gpt-6-sol) support `none` and
require it for Chat Completions function calling. **GPT-6 Sol is a different
version from GPT-6.1 Sol**, which does not support `none`.

Claude's [thinking reference](
https://platform.claude.com/docs/en/build-with-claude/thinking) documents
native disabled thinking for Haiku 5.5 at high effort or below, and for Sonnet
5. Sonnet 5.5's native `between_tools` option removes up-front thinking but
still returns thinking blocks between calls; it is not the fully disabled
contract required here. See its [migration guide](
https://platform.claude.com/docs/en/models/sonnet-5-5/migration-guide).

Haiku's catalog pricing override starts at 100,000 prompt tokens, raising
input/output to **$0.50/$2.50**. Luna's override starts at 272,000, raising
them to **$0.20/$0.75**; Sol's becomes **$4/$15**. Treat thresholds
conservatively and compact before reaching them. For the arithmetic example
of 120,000 uncached input and 2,000 output tokens, Haiku costs $0.065 and Luna
$0.013. This assumes those token counts under each tokenizer and excludes
cache and other charges. It is not a measured episode bill.

GLM-5.2 and Kimi-K2.6 remain comparison candidates because historical miners
use them. Their current catalog headline input/output rates are respectively
$0.007/$5.80 and $0.65/$3.41, with endpoint differences. A cheap input rate
alone does not make GLM the cheapest complete episode. No matched
non-thinking ORO evidence currently justifies promoting either over this
shortlist.

## What the public performance evidence establishes

Anthropic's [Haiku 5.5 release](
https://www.anthropic.com/claude-haiku-5-5) reports GDPval-AA v2.1 scores of
1620 for Haiku and 1437 for GPT-6 Luna, and AA-Briefcase v1.1 scores of 1578
and 1336 respectively. These knowledge-work evaluations are closer to
interpretation/extraction than math-only rankings. They support trying Haiku
first, but are vendor-published, configuration-dependent results, not matched
thinking-off results or ORO shopping success rates. The reference Sonnet 5.5
numbers do not establish the performance of Sonnet 5.

No inspected primary source measures the complete ORO combination of hidden
requirements, arbitrary catalog schemas, plain-language revisions, final cart
compliance, best-option proof and thinking disabled. The main-model ordering
must be revised if actual representative comparisons favor Luna or DeepSeek.

## Integration requirements before changing the miners

1. Use a provider/model-specific request adapter. Send the off control in the
   actual JSON body. The local raw proxy client does not flatten SDK
   `extra_body`. Never remove the off control after an error and retry with
   default thinking. Switch only to another explicitly non-thinking model.
2. Do not retain `temperature: 0` blindly. Current Haiku 5.5 and GPT-6
   Luna/Sol endpoint records do not advertise temperature. Current miners
   always send it. Remove unsupported sampling fields through the adapter;
   non-thinking does not guarantee deterministic output.
3. Keep tool selection separate from final JSON formatting. Anthropic's
   [Haiku prompting guide](
   https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-haiku-5-5)
   warns that thinking off plus JSON structured output can suppress needed
   tool calls. Preserve the off policy; omit final-answer formatting on tool
   turns and validate the returned actions locally. Current Haiku endpoints
   advertise automatic tool choice but not forced required/named tool choice,
   so forcing a tool is not a portable remedy through this route. Luna is a
   suitable bounded fallback when this prevents progress.
4. Validate every structured result locally. Haiku's fetched endpoint set
   advertises tools and `response_format`, but two AWS variants omit
   `structured_outputs`; one Sonnet 5 endpoint also omits that capability.
   Luna and Sol's fetched endpoints advertise all three. The ORO proxy strips
   `provider`, `models`, `route`, `transforms` and `preset`; an agent cannot
   enforce `provider.require_parameters` or pin a provider using those fields.
   See [proxy filtering](../../../public/oro/docker/proxy/validate_model.js).
5. Bound specialist work by uncertainty and remaining cost, not by race ID,
   calendar time or an automatic thinking escalation. Sonnet 5 and Sol have
   20 times the ordinary input/output rates of Haiku/Luna. Ask for a concise,
   evidence-linked decision, not a second full conversation analysis.
6. Preserve current family boundaries. Single precision should start with
   Haiku and fallback only as needed. Multi-constraint can use a bounded
   independent Luna requirements check. Mixed adaptive can use Haiku for
   provisional store interpretation and Luna for ambiguity/schema recovery.
   Optional specialists address unresolved semantics in any family. This
   model proposal creates **zero additional submission families**.

The three current candidates still use their existing DeepSeek V3.2 default.
This note does not implement the adapter or change their configuration.

## Decisive comparison and remaining uncertainty

Compare DeepSeek V3.2, Haiku 5.5 and Luna with **thinking explicitly off**,
identical family code, tools, requirements, budgets and paired held-out task
sets. Separately test whether bounded Sonnet 5 or Sol checks improve complete
success enough to justify their cost. Include all three families, unfamiliar
field names, negation, partial replies, requirement revisions, multilingual
requests where present, multi-item coverage, repricing and approval duties.
Use repeated paired episodes to distinguish model variability from a real
improvement; do not tune a fixed lookup to public worlds.

Record final success and failure category, missed requirements, unsupported
product claims, invalid/missing tool calls, checkout/procedure violations,
cost per successful episode, total input/output/cache/reasoning tokens,
request count, latency and deadline completion. Record the requested and
served model IDs and provider metadata when available. Missing reasoning
usage telemetry is unknown, not proof of zero thinking. Source review,
catalog metadata and offline deterministic tests cannot substitute for these
measurements. Paid/live comparisons remain unperformed.
