# prejudice — version 12

Version: `06a09c21-ae0f-797d-8000-5665c918dacc`. SHA-256: `c3f8b4358dfe2bf32ea76479991967b3f1f190c6485f24db457f7dbdf6a7e0eb`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 7,241 lines, 233 function/method definitions and 19 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 7239](agent.py#L7239).

Class structure: [JasperWorkbenchConfig](agent.py#L124), [JasperRateLimiter](agent.py#L368), [JasperTracedProxy](agent.py#L410), [JasperLexicon](agent.py#L505), [JasperRubric](agent.py#L608), [JasperPricecraft](agent.py#L732), [JasperListingTidy](agent.py#L851), [JasperRuntimeBoard](agent.py#L986), [JasperTaskLabel](agent.py#L1018), [JasperTraceLedger](agent.py#L1046), [JasperPromptCabinet](agent.py#L1066), [JasperVoucherProfile](agent.py#L1085), [JasperSpecLens](agent.py#L1107), [JasperPickJournal](agent.py#L1124), [JasperCatalogPipe](agent.py#L1140), [JasperShopResult](agent.py#L3859) (first 16 classes).

Observed service route literals: `/search/find_product` (line 128), `/search/view_product_information` (line 1283), `/inference/chat/completions` (line 3708).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 31), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 33), `google/gemma-4-31B-turbo-TEE` (line 34), `deepseek/deepseek-v3.2` (line 42), `google/gemma-4-31b-it` (line 44), `deepseek/deepseek-chat-v3.1` (line 46).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 31](agent.py#L31); [deepseek-ai/DeepSeek-V3-0324-TEE, line 33](agent.py#L33); [google/gemma-4-31B-turbo-TEE, line 34](agent.py#L34); [deepseek/deepseek-v3.2, line 42](agent.py#L42); [google/gemma-4-31b-it, line 44](agent.py#L44); [deepseek/deepseek-chat-v3.1, line 46](agent.py#L46).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [_jasper_call_api, line 478](agent.py#L478); [acquire, line 399](agent.py#L399); [_jasper_call_api, line 494](agent.py#L494).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_jasper_m_top_alternatives_for_narration, line 1966](agent.py#L1966); [_jasper_pipe_weigh_single, line 4051](agent.py#L4051); [safe_score, line 721](agent.py#L721); [_jasper_pipe_weigh_multi, line 4121](agent.py#L4121).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 128](agent.py#L128); [/search/view_product_information, line 1283](agent.py#L1283).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_jasper_probe_edges, line 2343](agent.py#L2343); [_jasper_attr_coverage, line 3754](agent.py#L3754); [_jasper_product_probe_time_ok, line 3787](agent.py#L3787); [_jasper_product_verification_probe, line 5021](agent.py#L5021); [__getattr__, line 417](agent.py#L417); [attr_score, line 636](agent.py#L636); [case_attr_score, line 651](agent.py#L651); [probe_edges, line 1156](agent.py#L1156).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
