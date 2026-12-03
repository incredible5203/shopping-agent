# Glow — version 1

Version: `06a22c6f-f127-7122-8000-eac9e7c61bff`. SHA-256: `8272c2d569ff5e172731358b46e0ba39c5a96d2bc3af741e7b3820de732426a0`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,078 lines, 305 function/method definitions and 30 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1028](agent.py#L1028).

Class structure: [LlmModelRouter](agent.py#L73), [ModelChainBuilder](agent.py#L96), [TraceJournal](agent.py#L424), [_RateLimiter](agent.py#L462), [RateGate](agent.py#L498), [_TracedProxy](agent.py#L517), [HttpProxyOrchestrator](agent.py#L565), [ToolBackoffStrategy](agent.py#L589), [PriceTextResolver](agent.py#L615), [ServiceTagAdapter](agent.py#L647), [KeywordSanitizer](agent.py#L669), [IdMatrixCleaner](agent.py#L692), [ToolFacadeKit](agent.py#L762), [DetailLedger](agent.py#L806), [RankRubric](agent.py#L837), [JsonExtractionToolkit](agent.py#L879) (first 16 classes).

Observed service route literals: `/search/find_product` (line 342), `/search/view_product_information` (line 6192), `/inference/chat/completions` (line 6814).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 22), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 24), `google/gemma-4-31B-turbo-TEE` (line 25), `deepseek/deepseek-v3.2` (line 40), `google/gemma-4-31b-it` (line 42), `deepseek/deepseek-chat-v3.1` (line 44).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 22](agent.py#L22); [deepseek-ai/DeepSeek-V3-0324-TEE, line 24](agent.py#L24); [google/gemma-4-31B-turbo-TEE, line 25](agent.py#L25); [deepseek/deepseek-v3.2, line 40](agent.py#L40); [google/gemma-4-31b-it, line 42](agent.py#L42); [deepseek/deepseek-chat-v3.1, line 44](agent.py#L44).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [acquire, line 492](agent.py#L492); [_enforce_inter_tool_gap, line 6111](agent.py#L6111); [_execute_tool_with_exponential_backoff, line 6134](agent.py#L6134).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_safe_score, line 1671](agent.py#L1671); [_m_top_alternatives_for_narration, line 6473](agent.py#L6473); [_pipe_weigh_single, line 6967](agent.py#L6967); [_pipe_weigh_multi, line 7033](agent.py#L7033).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 342](agent.py#L342); [/search/view_product_information, line 6192](agent.py#L6192).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__getattr__, line 523](agent.py#L523); [attribute_hit, line 848](agent.py#L848); [case_attribute_hit, line 852](agent.py#L852); [_flatten_attribute_blob_into, line 1174](agent.py#L1174); [_attr_score, line 1361](agent.py#L1361); [_case_attr_score, line 1375](agent.py#L1375); [_probe_edges, line 1978](agent.py#L1978); [_probe_edges_base, line 1984](agent.py#L1984).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
