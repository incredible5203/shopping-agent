# 9hr — version 1

Version: `06a420e8-9ddf-7e1f-8000-8d912a57e194`. SHA-256: `64804c4c44ea88a982d2681fcca32f30b1cbf60d6d92aa5e415d86d4a9f5e16f`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 9,561 lines, 671 function/method definitions and 82 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 9545](agent.py#L9545).

Class structure: [InferenceProfileMatrix](agent.py#L44), [RuntimeTunablesRegistry](agent.py#L137), [ShopRankSkipReason](agent.py#L186), [ParsePromptDirectory](agent.py#L202), [DialogueRunState](agent.py#L225), [RequestsPerMinuteGate](agent.py#L236), [JournalingProxyHttpClient](agent.py#L268), [SameShopMultiSpecBundle](agent.py#L295), [DialogueRunContext](agent.py#L303), [OutboundHttpJournal](agent.py#L309), [CatalogValueParser](agent.py#L466), [SearchKeywordNormalizer](agent.py#L514), [ProductIdCollector](agent.py#L540), [QuerySpecExtractor](agent.py#L610), [ListingRelevanceScorer](agent.py#L703), [LlmJsonParser](agent.py#L911) (first 16 classes).

Observed service route literals: `/search/find_product` (line 79), `/search/view_product_information` (line 4213), `/inference/chat/completions` (line 418).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 40), `google/gemma-4-31B-turbo-TEE` (line 40), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 40), `deepseek/deepseek-v3.2` (line 41), `google/gemma-4-31b-it` (line 41), `deepseek/deepseek-chat-v3.1` (line 41), `z-ai/glm-5.1` (line 70), `moonshotai/Kimi-K2.6-TEE` (line 4772), `moonshotai/Kimi-K2.5-TEE` (line 4772), `Qwen/Qwen3.5-397B-A17B-TEE` (line 4772), `deepseek-ai/DeepSeek-V3.2-TEE` (line 4772), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 4772), `Qwen/Qwen3-32B-TEE` (line 4772), `deepseek/deepseek-chat-v3-0324` (line 4773), `openai/gpt-oss-120b` (line 4773), `moonshotai/kimi-k2.5` (line 4773), `qwen/qwen3-32b` (line 4773).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 40](agent.py#L40); [google/gemma-4-31B-turbo-TEE, line 40](agent.py#L40); [deepseek-ai/DeepSeek-V3-0324-TEE, line 40](agent.py#L40); [deepseek/deepseek-v3.2, line 41](agent.py#L41); [google/gemma-4-31b-it, line 41](agent.py#L41); [deepseek/deepseek-chat-v3.1, line 41](agent.py#L41); [z-ai/glm-5.1, line 70](agent.py#L70); [moonshotai/Kimi-K2.6-TEE, line 4772](agent.py#L4772).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [acquire, line 266](agent.py#L266); [invoke, line 1008](agent.py#L1008); [invoke, line 1020](agent.py#L1020); [find_products, line 4837](agent.py#L4837); [view_products, line 4859](agent.py#L4859); [find_products, line 7504](agent.py#L7504); [view_products, line 7526](agent.py#L7526); [trigger_llm, line 4802](agent.py#L4802).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_model_elect_alt_id, line 425](agent.py#L425); [append_single_product_alternatives_step, line 4040](agent.py#L4040); [S_marz_shop_agent_main, line 6834](agent.py#L6834); [V_marz_voucher_agent_main, line 9501](agent.py#L9501); [agent_main, line 9558](agent.py#L9558); [safe_rounded_or_none, line 908](agent.py#L908); [attach_details_to_summaries, line 1073](agent.py#L1073); [top_alternates, line 1448](agent.py#L1448).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 79](agent.py#L79); [/search/view_product_information, line 4213](agent.py#L4213).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [iterate_flat_attribute_pairs_from_detail, line 1836](agent.py#L1836); [score_attribute_text_overlap, line 1842](agent.py#L1842); [score_case_sensitive_attribute_overlap, line 1845](agent.py#L1845); [case_sensitive_attribute_score, line 1848](agent.py#L1848); [probe_sorted_price_edges_for_specs, line 2600](agent.py#L2600); [probe_price_edges_without_shop_filter, line 2603](agent.py#L2603); [probe_price_edges_within_shop, line 2621](agent.py#L2621); [build_seller_vocabulary_hyde_probe_query, line 2781](agent.py#L2781).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
