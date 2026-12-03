# my wife — version 16

Version: `06a49d49-12bf-7f86-8000-377bdceb86c5`. SHA-256: `4011d839603484aa010c81a2d594effc0ce5fda809754d306fa85eb272a10d4d`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,954 lines, 296 function/method definitions and 48 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6918](agent.py#L6918).

Class structure: [M_Prompt](agent.py#L70), [M_Challenge](agent.py#L619), [M_Vocab](agent.py#L633), [M_JsonModel](agent.py#L672), [M_SubQuery](agent.py#L743), [M_VoucherOption](agent.py#L763), [M_QueryInfo](agent.py#L771), [M_SearchOption](agent.py#L780), [M_Product](agent.py#L826), [M_Weight](agent.py#L904), [M_MiscUtil](agent.py#L960), [M_ProxyUtil](agent.py#L1044), [M_EngineUtil](agent.py#L1270), [M_SegTree](agent.py#L1514), [M_Debugger](agent.py#L1550), [M_Session](agent.py#L1606) (first 16 classes).

Observed service route literals: `/search/find_product` (line 30), `/search/view_product_information` (line 36), `/inference/chat/completions` (line 1125).

Observed model literals: `Qwen/Qwen3.5-397B-A17B-TEE` (line 1051), `deepseek-ai/DeepSeek-V3.2-TEE` (line 1053), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1053), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1053), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1053), `google/gemma-4-31B-turbo-TEE` (line 1054), `Qwen/Qwen3-32B-TEE` (line 1054), `deepseek/deepseek-v3.2` (line 1057), `deepseek/deepseek-chat-v3.1` (line 1057), `deepseek/deepseek-chat-v3-0324` (line 1057), `google/gemma-4-31b-it` (line 1058), `openai/gpt-oss-120b` (line 1058), `moonshotai/kimi-k2.5` (line 1058), `qwen/qwen3-32b` (line 1058).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [Qwen/Qwen3.5-397B-A17B-TEE, line 1051](agent.py#L1051); [deepseek-ai/DeepSeek-V3.2-TEE, line 1053](agent.py#L1053); [deepseek-ai/DeepSeek-V3.1-TEE, line 1053](agent.py#L1053); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1053](agent.py#L1053); [deepseek-ai/DeepSeek-R1-0528-TEE, line 1053](agent.py#L1053); [google/gemma-4-31B-turbo-TEE, line 1054](agent.py#L1054); [Qwen/Qwen3-32B-TEE, line 1054](agent.py#L1054); [deepseek/deepseek-v3.2, line 1057](agent.py#L1057).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [T__respect_tool_gap, line 3653](agent.py#L3653); [acquire, line 3701](agent.py#L3701); [find_products, line 1221](agent.py#L1221); [view_products, line 1250](agent.py#L1250); [find_products, line 4942](agent.py#L4942); [view_products, line 4968](agent.py#L4968); [trigger_llm, line 1133](agent.py#L1133).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [T__log_pipeline_event, line 3647](agent.py#L3647); [promptfy_price, line 1498](agent.py#L1498); [promptfy_price, line 5243](agent.py#L5243).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 30](agent.py#L30); [/search/view_product_information, line 36](agent.py#L36).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
