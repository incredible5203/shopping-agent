# RDH-1 — version 1

Version: `06a0c856-159c-71e3-8000-7c91b789a1f6`. SHA-256: `7967a475af59225e7036173941a6708cdb5f07af4dddfc403498c9f212ba3ed0`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,403 lines, 459 function/method definitions and 28 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6392](agent.py#L6392).

Class structure: [StopWords](agent.py#L31), [Config](agent.py#L35), [Deadlines](agent.py#L58), [Models](agent.py#L64), [Prompts](agent.py#L76), [TokenHunter](agent.py#L94), [RuntimeConfigs](agent.py#L305), [CommercePipeline](agent.py#L816), [QueryParser](agent.py#L939), [Llmengine](agent.py#L1141), [Scoring](agent.py#L1269), [SearchApi](agent.py#L1467), [Caps](agent.py#L1869), [Policy](agent.py#L1918), [ShopClock](agent.py#L1995), [JsonLoose](agent.py#L2026) (first 16 classes).

Observed service route literals: `/search/find_product` (line 551), `/search/view_product_information` (line 3546), `/inference/chat/completions` (line 659).

Observed model literals: `deepseek/deepseek-chat-v3.2` (line 65), `google/gemma-4-31b-it` (line 66), `deepseek/deepseek-chat-v3.1` (line 307), `deepseek/deepseek-chat-v3-0324` (line 307), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1871), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1871), `google/gemma-4-31B-turbo-TEE` (line 1871).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-chat-v3.2, line 65](agent.py#L65); [google/gemma-4-31b-it, line 66](agent.py#L66); [deepseek/deepseek-chat-v3.1, line 307](agent.py#L307); [deepseek/deepseek-chat-v3-0324, line 307](agent.py#L307); [deepseek-ai/DeepSeek-V3.1-TEE, line 1871](agent.py#L1871); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1871](agent.py#L1871); [google/gemma-4-31B-turbo-TEE, line 1871](agent.py#L1871).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [productWaitCatalogRateSlot, line 513](agent.py#L513); [productInferRespectMinGap, line 523](agent.py#L523); [inferRespectMinGap, line 4216](agent.py#L4216); [waitCatalogRateSlot, line 4283](agent.py#L4283); [wait, line 120](agent.py#L120); [productInvokeSandboxTool, line 598](agent.py#L598); [wait_catalog_rate_slot, line 2344](agent.py#L2344); [_infer_respect_min_gap, line 2364](agent.py#L2364).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [productChatCompletion, line 660](agent.py#L660); [productNarrate, line 881](agent.py#L881); [oaiChatCall, line 2539](agent.py#L2539); [llmStepNarrative, line 3024](agent.py#L3024); [hydrateRowsForNarr, line 3084](agent.py#L3084); [scoreSafe, line 3124](agent.py#L3124); [chatCompletion, line 4184](agent.py#L4184); [narrate, line 4495](agent.py#L4495).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 551](agent.py#L551); [/search/view_product_information, line 3546](agent.py#L3546).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [productRunVerificationProbe, line 1567](agent.py#L1567); [voucherProbeSortVariants, line 5336](agent.py#L5336); [_attribute_coverage_ratio, line 1356](agent.py#L1356).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
