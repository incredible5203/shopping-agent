# astral — version 2

Version: `06a30448-95a3-7e3b-8000-dcde6508d5db`. SHA-256: `709c6dc25106ed68fdba44ad0e0c7f9bc85206e1cdbc32e07777ec31338f841f`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 10,295 lines, 718 function/method definitions and 43 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 10288](agent.py#L10288).

Class structure: [P_SnipCallThrottler](agent.py#L202), [P_SnipInstrumentedProxy](agent.py#L264), [P_CobaltConfig](agent.py#L558), [P_CobaltDifficultyPolicy](agent.py#L636), [P_CobaltClock](agent.py#L689), [P_CobaltTransport](agent.py#L2034), [P_CobaltDialog](agent.py#L2483), [S_InferenceProfileMatrix](agent.py#L3961), [S_DialogueRunState](agent.py#L4041), [S_RequestsPerMinuteGate](agent.py#L4053), [S_JournalingProxyHttpClient](agent.py#L4085), [S_SameShopMultiSpecBundle](agent.py#L4112), [S_DialogueRunContext](agent.py#L4120), [S_OutboundHttpJournal](agent.py#L4126), [S_CatalogTextNormalizer](agent.py#L4186), [S_ProductIdCollector](agent.py#L4248) (first 16 classes).

Observed service route literals: `/search/find_product` (line 68), `/inference/chat/completions` (line 6727), `/search/view_product_information` (line 6731).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 6597), `deepseek/deepseek-v3.2` (line 6601), `deepseek/deepseek-chat-v3.1` (line 6603), `google/gemma-4-31B-turbo-TEE` (line 22), `Qwen/Qwen3.5-397B-A17B-TEE` (line 22), `deepseek/deepseek-chat-v3-0324` (line 28), `google/gemma-4-31b-it` (line 28), `qwen/qwen3.5-397b-a17b` (line 28).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 6597](agent.py#L6597); [deepseek/deepseek-v3.2, line 6601](agent.py#L6601); [deepseek/deepseek-chat-v3.1, line 6603](agent.py#L6603); [google/gemma-4-31B-turbo-TEE, line 22](agent.py#L22); [Qwen/Qwen3.5-397B-A17B-TEE, line 22](agent.py#L22); [deepseek/deepseek-chat-v3-0324, line 28](agent.py#L28); [google/gemma-4-31b-it, line 28](agent.py#L28); [qwen/qwen3.5-397b-a17b, line 28](agent.py#L28).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [P_snip_cobalt_net_infer_respect_min_gap, line 2156](agent.py#L2156); [P_snip_cobalt_net_wait_catalog_rate_slot, line 2308](agent.py#L2308); [S_invoke_sandbox_tool_with_gap_and_retry, line 4701](agent.py#L4701); [V__enforce_api_gap, line 6944](agent.py#L6944); [acquire, line 239](agent.py#L239); [P_snip_execute_throttled_sandbox_tool, line 2262](agent.py#L2262); [acquire, line 4083](agent.py#L4083); [S_iterate_llm_attempts, line 4923](agent.py#L4923).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [P_snip_cobalt_llm_chat_completion, line 2064](agent.py#L2064); [P_snip_cobalt_pipe_narrate, line 2846](agent.py#L2846); [P_snip_cobalt_pipe_emit_single_comparison_step, line 3299](agent.py#L3299); [P_snip_cobalt_score_safe_score, line 3563](agent.py#L3563); [S_attach_cached_details_to_listing_summaries, line 4797](agent.py#L4797); [S_pick_named_alternative, line 6457](agent.py#L6457); [V__enriched_entry, line 7292](agent.py#L7292); [V__safe_score, line 7915](agent.py#L7915).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 68](agent.py#L68); [/search/view_product_information, line 6731](agent.py#L6731).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [P_snip_cobalt_score_detail_attr_values, line 1306](agent.py#L1306); [P_snip_cobalt_score_query_attr_tokens, line 1393](agent.py#L1393); [P_snip_cobalt_score_attribute_coverage_ratio, line 1416](agent.py#L1416); [P_snip_cobalt_score_borderline_attr_verify, line 1534](agent.py#L1534); [P_snip_cobalt_util_ingest_attr_values, line 1697](agent.py#L1697); [P_snip_cobalt_pipe_promote_attribute_tokens, line 2398](agent.py#L2398); [P_snip_cobalt_recall_run_paraphrase_probe, line 3371](agent.py#L3371); [V__attr_score, line 7417](agent.py#L7417).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
