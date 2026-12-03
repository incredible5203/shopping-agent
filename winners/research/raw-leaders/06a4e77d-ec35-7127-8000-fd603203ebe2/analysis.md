# NIKE — version 2

Version: `06a4e77d-ec35-7127-8000-fd603203ebe2`. SHA-256: `f66c9e4745eb6b9ea837963d2102eceecc1ea019fae06bdec60e677d44d52a11`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 4,910 lines, 344 function/method definitions and 55 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 4901](agent.py#L4901).

Class structure: [au_Prompt](agent.py#L164), [au_Challenge](agent.py#L330), [au_Vocab](agent.py#L345), [au_JsonModel](agent.py#L358), [au_SubQuery](agent.py#L415), [au_VoucherOption](agent.py#L436), [au_QueryInfo](agent.py#L445), [au_SearchOption](agent.py#L454), [au_Product](agent.py#L502), [au_Weight](agent.py#L563), [au_MiscUtil](agent.py#L602), [au_ProxyUtil](agent.py#L682), [au_EngineUtil](agent.py#L840), [au_SegTree](agent.py#L1043), [au_Debugger](agent.py#L1073), [au_Session](agent.py#L1104) (first 16 classes).

Observed service route literals: `/search/find_product` (line 151), `/search/view_product_information` (line 155), `/inference/chat/completions` (line 742).

Observed model literals: `google/gemma-4-31B-turbo-TEE` (line 686), `deepseek-ai/DeepSeek-V3.2-TEE` (line 686), `deepseek-ai/DeepSeek-V3.1-TEE` (line 686), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 686), `Qwen/Qwen3-32B-TEE` (line 686), `moonshotai/Kimi-K2.6-TEE` (line 686), `moonshotai/Kimi-K2.5-TEE` (line 686), `Qwen/Qwen3.5-397B-A17B-TEE` (line 686), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 686), `google/gemma-4-31b-it` (line 691), `deepseek/deepseek-v3.2` (line 692), `deepseek/deepseek-chat-v3.1` (line 692), `deepseek/deepseek-chat-v3-0324` (line 692), `openai/gpt-oss-120b` (line 693), `moonshotai/kimi-k2.5` (line 693), `qwen/qwen3-32b` (line 693).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [google/gemma-4-31B-turbo-TEE, line 686](agent.py#L686); [deepseek-ai/DeepSeek-V3.2-TEE, line 686](agent.py#L686); [deepseek-ai/DeepSeek-V3.1-TEE, line 686](agent.py#L686); [deepseek-ai/DeepSeek-V3-0324-TEE, line 686](agent.py#L686); [Qwen/Qwen3-32B-TEE, line 686](agent.py#L686); [moonshotai/Kimi-K2.6-TEE, line 686](agent.py#L686); [moonshotai/Kimi-K2.5-TEE, line 686](agent.py#L686); [Qwen/Qwen3.5-397B-A17B-TEE, line 686](agent.py#L686).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 784](agent.py#L784); [view_products, line 806](agent.py#L806); [find_products, line 3405](agent.py#L3405); [view_products, line 3424](agent.py#L3424); [trigger_llm, line 3364](agent.py#L3364).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 1026](agent.py#L1026); [__gen_hyde_title__, line 1920](agent.py#L1920); [promptfy_price, line 3704](agent.py#L3704).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 151](agent.py#L151); [/search/view_product_information, line 155](agent.py#L155).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [au_Agent.__identify_challenge__, line 4890](agent.py#L4890).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
