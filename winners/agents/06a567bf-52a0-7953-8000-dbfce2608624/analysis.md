# 0121 — version 1

Version: `06a567bf-52a0-7953-8000-dbfce2608624`. SHA-256: `cebd51d0a1d6228b5d9f37f0ec6f75a3b1a2f517d49c02ee78e652a60891becb`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 4,710 lines, 195 function/method definitions and 31 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 4667](agent.py#L4667).

Class structure: [ShoppingTaskType](agent.py#L65), [Vocab](agent.py#L97), [JsonModel](agent.py#L145), [VoucherOption](agent.py#L217), [SubQuery](agent.py#L235), [SearchOption](agent.py#L256), [Weight](agent.py#L313), [Product](agent.py#L371), [QueryInfo](agent.py#L454), [MiscUtil](agent.py#L473), [EngineUtil](agent.py#L562), [ProxyUtil](agent.py#L807), [SegTree](agent.py#L1067), [Debugger](agent.py#L1104), [SearchSession](agent.py#L1166), [Prompt](agent.py#L1497) (first 16 classes).

Observed service route literals: `/search/find_product` (line 4696), `/search/view_product_information` (line 4701), `/inference/chat/completions` (line 929).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 824), `moonshotai/Kimi-K2.5-TEE` (line 824), `Qwen/Qwen3.5-397B-A17B-TEE` (line 826), `deepseek-ai/DeepSeek-V3.2-TEE` (line 828), `deepseek-ai/DeepSeek-V3.1-TEE` (line 828), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 828), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 828), `google/gemma-4-31B-turbo-TEE` (line 829), `Qwen/Qwen3-32B-TEE` (line 829), `deepseek/deepseek-v3.2` (line 832), `deepseek/deepseek-chat-v3.1` (line 832), `deepseek/deepseek-chat-v3-0324` (line 832), `google/gemma-4-31b-it` (line 833), `openai/gpt-oss-120b` (line 833), `moonshotai/kimi-k2.5` (line 833), `qwen/qwen3-32b` (line 833).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 824](agent.py#L824); [moonshotai/Kimi-K2.5-TEE, line 824](agent.py#L824); [Qwen/Qwen3.5-397B-A17B-TEE, line 826](agent.py#L826); [deepseek-ai/DeepSeek-V3.2-TEE, line 828](agent.py#L828); [deepseek-ai/DeepSeek-V3.1-TEE, line 828](agent.py#L828); [deepseek-ai/DeepSeek-V3-0324-TEE, line 828](agent.py#L828); [deepseek-ai/DeepSeek-R1-0528-TEE, line 828](agent.py#L828); [google/gemma-4-31B-turbo-TEE, line 829](agent.py#L829).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1026](agent.py#L1026); [view_products, line 1054](agent.py#L1054); [trigger_llm, line 937](agent.py#L937).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 788](agent.py#L788).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 4696](agent.py#L4696); [/search/view_product_information, line 4701](agent.py#L4701).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
