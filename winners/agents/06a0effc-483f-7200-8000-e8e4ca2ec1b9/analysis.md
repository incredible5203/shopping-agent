# golden — version 1

Version: `06a0effc-483f-7200-8000-e8e4ca2ec1b9`. SHA-256: `49de301dd0e6df30fd4f5ba6fcf64fa92885d04290994d2afbab8ec7f747db76`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,448 lines, 277 function/method definitions and 18 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 7446](agent.py#L7446).

Class structure: [InferenceProfileMatrix](agent.py#L99), [_WorkbenchConfig](agent.py#L183), [ProxyInteractionLedger](agent.py#L424), [_RateLimiter](agent.py#L459), [_TracedProxy](agent.py#L501), [BudgetBandParser](agent.py#L649), [CatalogToolFacade](agent.py#L812), [ListingsHydrationService](agent.py#L941), [LexicalIngressScanner](agent.py#L3593), [UniqueListingBuffer](agent.py#L3769), [RunwayClockMarks](agent.py#L3850), [_ShopResult](agent.py#L3932), [SessionTape](agent.py#L3943), [_PipeCtx](agent.py#L3950), [BenchRunController](agent.py#L3973), [ProductStageLedger](agent.py#L5332) (first 16 classes).

Observed service route literals: `/search/find_product` (line 187), `/search/view_product_information` (line 869), `/inference/chat/completions` (line 3742).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 72), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 74), `google/gemma-4-31B-turbo-TEE` (line 75), `deepseek/deepseek-v3.2` (line 83), `google/gemma-4-31b-it` (line 85), `deepseek/deepseek-chat-v3.1` (line 87).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 72](agent.py#L72); [deepseek-ai/DeepSeek-V3-0324-TEE, line 74](agent.py#L74); [google/gemma-4-31B-turbo-TEE, line 75](agent.py#L75); [deepseek/deepseek-v3.2, line 83](agent.py#L83); [google/gemma-4-31b-it, line 85](agent.py#L85); [deepseek/deepseek-chat-v3.1, line 87](agent.py#L87).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_enforce_inter_tool_gap, line 569](agent.py#L569); [acquire, line 490](agent.py#L490); [_execute_tool_with_exponential_backoff, line 589](agent.py#L589).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_safe_score, line 1704](agent.py#L1704); [_m_top_alternatives_for_narration, line 1866](agent.py#L1866); [_pipe_weigh_single, line 4204](agent.py#L4204); [_pipe_weigh_multi, line 4274](agent.py#L4274).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 187](agent.py#L187); [/search/view_product_information, line 869](agent.py#L869).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_flatten_attribute_blob_into, line 1030](agent.py#L1030); [_attr_score, line 1055](agent.py#L1055); [_case_attr_score, line 1070](agent.py#L1070); [_bounded_attribute_blob, line 1254](agent.py#L1254); [_probe_edges, line 2323](agent.py#L2323); [_probe_edges_base, line 2330](agent.py#L2330); [_probe_edges_shop, line 2358](agent.py#L2358); [_attr_coverage, line 3809](agent.py#L3809).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
