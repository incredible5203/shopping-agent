# VoucherScout — version 4

Version: `06a64987-79a1-7ae7-8000-318b6cae9f37`. SHA-256: `93995ff8b5e4012ca193afe922f87d5f5bf7acf8e1a88035375c18ec30fb7d7f`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 15,500 lines, 826 function/method definitions and 92 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 15477](agent.py#L15477).

Class structure: [el_Prompt](agent.py#L88), [el_Vocab](agent.py#L1063), [el_ExtTool](agent.py#L1145), [el_Challenge](agent.py#L1163), [el_JsonModel](agent.py#L1179), [el_Voucher](agent.py#L1229), [el_SubQuery](agent.py#L1282), [el_Query](agent.py#L1302), [el_Filter](agent.py#L1314), [el_Product](agent.py#L1347), [el_Weight](agent.py#L1402), [el_MiscUtil](agent.py#L1465), [el_ProxyUtil](agent.py#L1692), [el_EngineUtil](agent.py#L1859), [el_Debugger](agent.py#L1971), [el_Debuggable](agent.py#L1986) (first 16 classes).

Observed service route literals: `/search/find_product` (line 8468), `/search/view_product_information` (line 3298), `/inference/chat/completions` (line 7319).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 1697), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1697), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1697), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1697), `moonshotai/Kimi-K2.6-TEE` (line 1698), `moonshotai/Kimi-K2.5-TEE` (line 1698), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1699), `Qwen/Qwen3-32B-TEE` (line 1699), `google/gemma-4-31B-turbo-TEE` (line 1699), `google/gemma-4-31b-it` (line 4021), `deepseek/deepseek-v3.2` (line 4021), `deepseek/deepseek-chat-v3.1` (line 4021), `deepseek/deepseek-chat-v3-0324` (line 4021), `openai/gpt-oss-120b` (line 4022), `moonshotai/kimi-k2.5` (line 4022), `qwen/qwen3-32b` (line 4022).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 1697](agent.py#L1697); [deepseek-ai/DeepSeek-V3.1-TEE, line 1697](agent.py#L1697); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1697](agent.py#L1697); [deepseek-ai/DeepSeek-R1-0528-TEE, line 1697](agent.py#L1697); [moonshotai/Kimi-K2.6-TEE, line 1698](agent.py#L1698); [moonshotai/Kimi-K2.5-TEE, line 1698](agent.py#L1698); [Qwen/Qwen3.5-397B-A17B-TEE, line 1699](agent.py#L1699); [Qwen/Qwen3-32B-TEE, line 1699](agent.py#L1699).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [charge_during_96f182, line 7241](agent.py#L7241); [bounce_cram_b147b9, line 8599](agent.py#L8599); [cruise_core_a07b86, line 8728](agent.py#L8728); [search, line 1783](agent.py#L1783); [view, line 1809](agent.py#L1809); [find_products, line 4137](agent.py#L4137); [view_products, line 4157](agent.py#L4157); [charge_during_96f182, line 7253](agent.py#L7253).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [essence_alt_quiet_probe, line 6771](agent.py#L6771); [captain_alt_model_choose, line 7326](agent.py#L7326); [flat_enrich_listings, line 8777](agent.py#L8777); [cruel_safe_score, line 9279](agent.py#L9279); [_rebind_na_tools, line 15456](agent.py#L15456); [promptfy_price, line 1955](agent.py#L1955); [promptfy_price, line 3998](agent.py#L3998); [culture_wnd_pipe_weigh_multi, line 8427](agent.py#L8427).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 8468](agent.py#L8468); [/search/view_product_information, line 3298](agent.py#L3298).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [na_QueryPipeline._identify_task_type, line 6728](agent.py#L6728).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [essence_alt_quiet_probe, line 6765](agent.py#L6765); [dial_alt_probe_product, line 7349](agent.py#L7349); [fame_alt_probe_shop, line 7368](agent.py#L7368); [example_alt_probe_voucher, line 8400](agent.py#L8400); [blast_attr_score, line 8914](agent.py#L8914); [elder_case_attr_score, line 8927](agent.py#L8927); [curtain_probe_edges, line 9694](agent.py#L9694); [because_probe_edges_base, line 9697](agent.py#L9697).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
