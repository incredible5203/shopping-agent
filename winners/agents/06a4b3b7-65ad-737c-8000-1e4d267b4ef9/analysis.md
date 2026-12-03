# Bunny — version 2

Version: `06a4b3b7-65ad-737c-8000-1e4d267b4ef9`. SHA-256: `3acc561f2c69607ff84ff4048260bd0b8d320b25f270b2e5464c81b6c0a76700`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 13,997 lines, 850 function/method definitions and 204 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 13991](agent.py#L13991).

Class structure: [prod__InferenceRelay](agent.py#L426), [prod__CandidateRowFormatter](agent.py#L459), [prod__JsonFenceStripper](agent.py#L516), [prod__LlmTypeCheckPipeline](agent.py#L526), [prod__LlmShopSelectPipeline](agent.py#L553), [prod__LlmShopFallbackPipeline](agent.py#L599), [prod__CompoundKeywordExpander](agent.py#L627), [prod__VariantScorer](agent.py#L662), [prod__ComparisonComposer](agent.py#L710), [prod__JsonRepairKit](agent.py#L745), [prod__QueryKindProbe](agent.py#L752), [prod__ProductParseGateway](agent.py#L762), [prod__PriceRangeAdjuster](agent.py#L780), [prod__ProductSelectPipeline](agent.py#L792), [prod_Prompt](agent.py#L1003), [prod_Challenge](agent.py#L1400) (first 16 classes).

Observed service route literals: `/search/find_product` (line 59), `/search/view_product_information` (line 81), `/inference/chat/completions` (line 4256).

Observed model literals: `google/gemma-4-31b-it` (line 421), `deepseek/deepseek-v3.2` (line 423), `moonshotai/kimi-k2.5` (line 424), `deepseek/deepseek-chat-v3.1` (line 4148), `moonshotai/Kimi-K2.6-TEE` (line 1813), `moonshotai/Kimi-K2.5-TEE` (line 1813), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1815), `deepseek-ai/DeepSeek-V3.2-TEE` (line 1817), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1817), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1818), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1818), `google/gemma-4-31B-turbo-TEE` (line 1819), `Qwen/Qwen3-32B-TEE` (line 1819), `deepseek/deepseek-chat-v3-0324` (line 1824), `openai/gpt-oss-120b` (line 1825), `qwen/qwen3-32b` (line 1825).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [google/gemma-4-31b-it, line 421](agent.py#L421); [deepseek/deepseek-v3.2, line 423](agent.py#L423); [moonshotai/kimi-k2.5, line 424](agent.py#L424); [deepseek/deepseek-chat-v3.1, line 4148](agent.py#L4148); [moonshotai/Kimi-K2.6-TEE, line 1813](agent.py#L1813); [moonshotai/Kimi-K2.5-TEE, line 1813](agent.py#L1813); [Qwen/Qwen3.5-397B-A17B-TEE, line 1815](agent.py#L1815); [deepseek-ai/DeepSeek-V3.2-TEE, line 1817](agent.py#L1817).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [shop_OraA_P_inference, line 4274](agent.py#L4274); [vouch_inference, line 10431](agent.py#L10431); [call, line 454](agent.py#L454); [find_products, line 1965](agent.py#L1965); [view_products, line 1988](agent.py#L1988); [find_products, line 5571](agent.py#L5571); [view_products, line 5624](agent.py#L5624); [find_products, line 8360](agent.py#L8360).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [shop_OraA_P_agent_main, line 4657](agent.py#L4657); [shop_OraA_record_http_trace_event, line 4179](agent.py#L4179); [promptfy_price, line 5816](agent.py#L5816); [promptfy_price, line 8605](agent.py#L8605); [to_prompt, line 2223](agent.py#L2223); [to_prompt, line 12123](agent.py#L12123); [find_products, line 5513](agent.py#L5513); [view_products, line 5585](agent.py#L5585).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 59](agent.py#L59); [/search/view_product_information, line 81](agent.py#L81).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_attr_clause, line 475](agent.py#L475).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
