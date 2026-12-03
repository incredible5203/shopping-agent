# Ken model usage audit

The available Ken source uses **Claude Haiku 5.5 for the main action loop**, **Claude Sonnet 5.5 for selected interpretation/review work**, and **GPT-6 Luna as an action-loop and store-note fallback**. It does not use DeepSeek in any of its inspected request paths.

This audit reads archived source and metadata only. It does not execute/import an archived agent, issue inference calls, or claim to identify current live deployment settings. The archive snapshot is December 3, 2026.

## Available identity

Only **Ken v8** is available for Ken's agent identity/hotkey in the consolidated lineage:

- Version ID: `06b09b00-4a6a-7ea4-8000-24cdb7213321`.
- Submitted: `2026-11-27T16:29:57.450023`; released: `2026-11-30T03:34:32.473747` (metadata provides no explicit timezone).
- Source: `winners/agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py`.
- SHA-256: `e4bb720f55c10c164c911ca8100e69f5e409c9e22b4e863c5cb3be9993137994`; 621,844 bytes. The bytes match the existing manifest.

The archive does not expose Ken v1-v7, so this audit cannot reconstruct changes between those versions. Other miner names with shared functions cannot be treated as Ken versions.

## Models and roles

Line numbers below refer to the unchanged archived source above.

| Role | Normal first choice | Fallback/escalation | Evidence |
| --- | --- | --- | --- |
| Main store action loop | `anthropic/claude-haiku-5.5` | `openai/gpt-6-luna` | Constants 9-11; actual call 6687 |
| Repeated replies without a tool call | `openai/gpt-6-luna` rescue | No further model in that rescue call | 6713-6715 |
| Initial request and tool-role extraction | Haiku 5.5 | Sonnet 5.5 for missing/ambiguous extraction; then Haiku where allowed | 1274-1283 |
| Hidden-preference question planning | `anthropic/claude-sonnet-5.5` | Haiku 5.5 | KmAsk call 9422; constants 6750 |
| Shopper answer interpretation | Sonnet 5.5 by default | Haiku 5.5; suspect polarity can rotate model order for another read | 9592-9602 |
| Procedural gate before ending/purchase | Haiku 5.5 | Sonnet 5.5; nudged retries reverse the order | 4031 |
| Cart checks/audits | Budget- and outcome-dependent Haiku/Sonnet | Sonnet review can follow a negative Haiku verdict | 1101-1104, 4747-4751, 5856-5860 |
| Main store-change notes | Haiku 5.5 | GPT-6 Luna | 4120 |
| Interviewer store-change notes | Haiku 5.5 | Budget-dependent Sonnet/Haiku | 9726, 7879-7882 |
| Result schemas/reference chains | Usually Haiku 5.5 | Sonnet 5.5 if permitted | 1739, 4811, 8377, 10091 |

The full per-call listing and task output limits are in `ken-audit.json`.

## Entrypoint and later code

The entrypoint creates **Cairn**, then calls its `run` method (10568-10575). Cairn delegates interviewing to a **KmAsk** instance sharing the same instance dictionary (3279-3296). Thus the later `KM_LIGHT`/`KM_HEAVY` definitions at 6750 are active interviewer settings, not replacements of the main action loop.

The earlier Cairn `plan_lanes`, `hear`, and `check_negatives` methods are not reached in the inspected direct self-method graph from the normal entrypoint. The role table uses the KmAsk interviewer that Cairn actually delegates to. No late reassignment of main model constants, replacement entrypoint, or monkey patch changing those model IDs was found.

## Thinking and completion limits

Both actual request builders send `model`, `messages`, `max_tokens`, and `temperature: 0`, optionally adding tools and automatic tool choice (Cairn 1132-1150; KmAsk 7907-7934). **Neither explicitly enables or disables thinking/reasoning.** Therefore the source establishes neither a thinking-enabled nor a provider-guaranteed non-thinking configuration.

The method name `think` is a generic request/fallback wrapper. The prompt phrase “thinking costs nothing” (125) is not an API setting. The task `max_tokens`/`*_TOKENS` values cap completion output; they are not separate reasoning budgets. In particular, the later `KM_LOOP_TOKENS = 8000` constant at 6770 is not the main loop's actual cap: that loop passes **3000** at 6687.

No model-related environment override was found. Model identifiers are fixed in the archived source. The external proxy may determine the serving provider, so source inspection cannot prove the historical backend behind an ID.

## Cost evidence

`RATES` and `HEAVY_RATE` (16-17) feed the local usage-cost estimator (1163-1172). They are not a model router or authoritative current price list. The model findings above come from reachable request paths, not merely names inside that table. Budget limits determine whether expensive review/fallback work is attempted; they do not prove actual historical cost or the cause of Ken's wins.
