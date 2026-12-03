# Bolt-1 — version 1

Version: `06a7d8d8-7a61-7bc6-8000-89a31a74e55b`. SHA-256: `567281a494622c094694abf9585610ba30440c5b6855aa5a15dbbad3382b9677`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 11,760 lines, 675 function/method definitions and 72 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 11731](agent.py#L11731).

Class structure: [burger_CatalogHttpScoringGateway](agent.py#L96), [asthma_DialogueSessionContext](agent.py#L157), [curious_QueryParsingCoordinator](agent.py#L163), [almost_DataUtils](agent.py#L409), [impact_SandboxToolInvoker](agent.py#L515), [Prompt](agent.py#L706), [fashion_WorkbenchConfig](agent.py#L1757), [direct_TraceManager](agent.py#L1801), [action_RateLimiter](agent.py#L1862), [Vocab](agent.py#L1894), [circle_TracedProxy](agent.py#L1977), [economy_InferenceEngine](agent.py#L2004), [income_ModelConfig](agent.py#L2097), [ExtTool](agent.py#L2112), [Challenge](agent.py#L2220), [JsonModel](agent.py#L2369) (first 16 classes).

Observed service route literals: `/search/find_product` (line 1761), `/search/view_product_information` (line 8880), `/inference/chat/completions` (line 600), `/inference/chat/c` (line 9619).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 2177), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 2177), `google/gemma-4-31B-turbo-TEE` (line 2177), `deepseek/deepseek-v3.2` (line 2178), `google/gemma-4-31b-it` (line 2178), `deepseek/deepseek-chat-v3.1` (line 2178), `moonshotai/Kimi-K2.6-TEE` (line 3412), `moonshotai/Kimi-K2.5-TEE` (line 3412), `deepseek-ai/DeepSeek-V3.2-TEE` (line 3413), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 3413), `Qwen/Qwen3.5-397B-A17B-TEE` (line 3414), `Qwen/Qwen3-32B-TEE` (line 3414), `Qwen/Qwen3.6-27B-TEE` (line 9549), `z-ai/glm-5.2` (line 9550), `qwen/qwen3.6-27b` (line 9550), `moonshotai/kimi-k2.6` (line 9550), `z-ai/glm-5.1` (line 9550), `qwen/qwen3.5-397b-a17b` (line 9550), `qwen/qwen3-32b` (line 9550), `deepseek/deepseek-chat-v3-0324` (line 9550), `deepseek/deepseek-r1-0528` (line 9550), `openai/gpt-oss-120b` (line 9550).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 2177](agent.py#L2177); [deepseek-ai/DeepSeek-V3-0324-TEE, line 2177](agent.py#L2177); [google/gemma-4-31B-turbo-TEE, line 2177](agent.py#L2177); [deepseek/deepseek-v3.2, line 2178](agent.py#L2178); [google/gemma-4-31b-it, line 2178](agent.py#L2178); [deepseek/deepseek-chat-v3.1, line 2178](agent.py#L2178); [moonshotai/Kimi-K2.6-TEE, line 3412](agent.py#L3412); [moonshotai/Kimi-K2.5-TEE, line 3412](agent.py#L3412).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [charge_during_96f182, line 522](agent.py#L522); [bounce_cram_b147b9, line 1892](agent.py#L1892); [cruise_core_a07b86, line 2021](agent.py#L2021); [charge_during_96f182, line 534](agent.py#L534); [cruise_core_a07b86, line 2033](agent.py#L2033); [search, line 3498](agent.py#L3498); [view, line 3524](agent.py#L3524); [find_products, line 9678](agent.py#L9678).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [essence_alt_quiet_probe, line 82](agent.py#L82); [captain_alt_model_choose, line 607](agent.py#L607); [flat_enrich_listings, line 2070](agent.py#L2070); [cruel_safe_score, line 2617](agent.py#L2617); [_bind_tool, line 11624](agent.py#L11624); [_bind_tool, line 11632](agent.py#L11632); [culture_wnd_pipe_weigh_multi, line 1720](agent.py#L1720); [promptfy_price, line 3715](agent.py#L3715).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1761](agent.py#L1761); [/search/view_product_information, line 8880](agent.py#L8880).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [AT_QueryPipeline._identify_task_type, line 11685](agent.py#L11685).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [essence_alt_quiet_probe, line 76](agent.py#L76); [dial_alt_probe_product, line 630](agent.py#L630); [fame_alt_probe_shop, line 649](agent.py#L649); [example_alt_probe_voucher, line 1693](agent.py#L1693); [blast_attr_score, line 2252](agent.py#L2252); [elder_case_attr_score, line 2265](agent.py#L2265); [curtain_probe_edges, line 3031](agent.py#L3031); [because_probe_edges_base, line 3034](agent.py#L3034).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
