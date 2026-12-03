# samurai — version 1

Version: `06a36db4-ffc6-7f74-8000-1ed1815f20ae`. SHA-256: `d5a04cc90a6421f587bd23e106d5a98373e56b69b385d6c0633e048047163b12`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,871 lines, 643 function/method definitions and 44 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 8864](agent.py#L8864).

Class structure: [P_P_ProxyCallAuditTrail](agent.py#L229), [P_P_ProxyClientWithAuditLogging](agent.py#L280), [P_P_ApiCallPacingController](agent.py#L322), [P_P_Pl2LlmCycleEngine](agent.py#L400), [P_P_Pl2CatalogDetailFetcher](agent.py#L488), [P_P_Pl2JsonRecoveryKit](agent.py#L585), [P_P_Pl2NumericParseKit](agent.py#L667), [P_P_Pl2QuerySignalExtractor](agent.py#L706), [P_P_Pl2HeuristicScoringHub](agent.py#L802), [P_P_Pl2CandidatePayloadKit](agent.py#L982), [P_P_Pl2ScoringResponseDecoder](agent.py#L1065), [P_P_Pl2ReasonGroundingHub](agent.py#L1119), [P_P_Pl2JudgeResponseDecoder](agent.py#L1168), [P_P_Pl2ElectBestOrchestrator](agent.py#L1208), [P_P_Pl2VerifyPickKit](agent.py#L1301), [P_P_Pl2PreferClauseFormatter](agent.py#L1352) (first 16 classes).

Observed service route literals: `/search/find_product` (line 5603), `/inference/chat/completions` (line 5801), `/search/view_product_information` (line 502).

Observed model literals: `deepseek-ai/DeepSeek-V3.2-TEE` (line 1812), `deepseek/deepseek-v3.2` (line 1813), `google/gemma-4-31B-turbo-TEE` (line 5565), `deepseek-ai/DeepSeek-V3.1-TEE` (line 5565), `google/gemma-4-31b-it` (line 5566), `deepseek/deepseek-chat-v3.1` (line 5566), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1812), `deepseek/deepseek-chat-v3-0324` (line 1813).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.2-TEE, line 1812](agent.py#L1812); [deepseek/deepseek-v3.2, line 1813](agent.py#L1813); [google/gemma-4-31B-turbo-TEE, line 5565](agent.py#L5565); [deepseek-ai/DeepSeek-V3.1-TEE, line 5565](agent.py#L5565); [google/gemma-4-31b-it, line 5566](agent.py#L5566); [deepseek/deepseek-chat-v3.1, line 5566](agent.py#L5566); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1812](agent.py#L1812); [deepseek/deepseek-chat-v3-0324, line 1813](agent.py#L1813).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [V_V_wait_before_next_attempt, line 5595](agent.py#L5595); [V_V_enforce_tool_call_spacing, line 5822](agent.py#L5822); [block_until_slot, line 346](agent.py#L346); [_sleep_for_tool_gap, line 351](agent.py#L351); [S__enforce_inter_tool_invocation_gap, line 2321](agent.py#L2321); [acquire, line 5748](agent.py#L5748); [S__drive_round_robin_inference, line 1861](agent.py#L1861); [acquire, line 2159](agent.py#L2159).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_ij_state, line 26](agent.py#L26); [_ij_row_key, line 35](agent.py#L35); [_ij_record_search, line 49](agent.py#L49); [_ij_begin_problem, line 60](agent.py#L60); [_ij_probe_unrecorded, line 70](agent.py#L70); [_ij_have_seconds, line 80](agent.py#L80); [_ij_delegate_pick_to_model, line 112](agent.py#L112); [_ij_outside_alternate, line 127](agent.py#L127).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 5603](agent.py#L5603); [/search/view_product_information, line 502](agent.py#L502).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_ij_probe_unrecorded, line 64](agent.py#L64); [P_P__pl2_attr_coverage, line 1278](agent.py#L1278); [P_P__pl2_product_probe_time_ok, line 1433](agent.py#L1433); [P_P__pl2_product_verification_probe, line 1508](agent.py#L1508); [S__flatten_attribute_blob_into_accumulator, line 2870](agent.py#L2870); [S__compute_attribute_overlap_score, line 2926](agent.py#L2926); [S__compute_case_sensitive_attribute_score, line 2942](agent.py#L2942); [S__construct_bounded_attribute_blob, line 3228](agent.py#L3228).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
