# blackInsect — version 1

Version: `06a1f1bb-c928-7845-8000-cb2253d1e5f1`. SHA-256: `4cd99f67c4325f4eead87e30aec35d2cb6b7e9edbd18558c8c8f22ab6ec44429`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 6,455 lines, 286 function/method definitions and 13 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 6427](agent.py#L6427).

Class structure: [AgentSettings](agent.py#L191), [DifficultyPolicy](agent.py#L272), [PipelineClock](agent.py#L343), [HttpTransport](agent.py#L1867), [SessionState](agent.py#L2275), [CobaltIngressProbe](agent.py#L2562), [CobaltTelemetryLattice](agent.py#L2568), [CobaltStageTelemetry](agent.py#L2594), [CobaltRegexHintBuilder](agent.py#L2618), [CobaltLexicon](agent.py#L2672), [CobaltLexicalIngress](agent.py#L2717), [CobaltParseBroker](agent.py#L3089), [CobaltTaskRouter](agent.py#L3120).

Observed service route literals: `/search/view_product_information` (line 3819), `/search/find_product` (line 4655), `/inference/chat/completions` (line 1896).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 193), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 193), `google/gemma-4-31B-turbo-TEE` (line 193).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 193](agent.py#L193); [deepseek-ai/DeepSeek-V3-0324-TEE, line 193](agent.py#L193); [google/gemma-4-31B-turbo-TEE, line 193](agent.py#L193).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [netInferRespectMinGap, line 1959](agent.py#L1959); [netWaitCatalogRateSlot, line 2068](agent.py#L2068); [execute_throttled_sandbox_tool, line 2022](agent.py#L2022); [execute_throttled_sandbox_tool, line 2036](agent.py#L2036).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [pipeSessionRuntimeSecs, line 361](agent.py#L361); [pipeRemainingRuntimeSecs, line 369](agent.py#L369); [pipeHasBroadenBudget, line 378](agent.py#L378); [pipeProbeDeadlineOk, line 386](agent.py#L386); [integrityIsValidCatalogPid, line 399](agent.py#L399); [scoreStructuredEvidenceScore, line 442](agent.py#L442); [scoreNumericConstraintsSatisfied, line 462](agent.py#L462); [integrityRecordDeclaredLeader, line 511](agent.py#L511).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/view_product_information, line 3819](agent.py#L3819); [/search/find_product, line 4655](agent.py#L4655).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [pipeProbeDeadlineOk, line 383](agent.py#L383); [voucherKnapsackMeetsAttributeFloor, line 570](agent.py#L570); [scoreAttributeCoverageRatio, line 1207](agent.py#L1207); [pipePromoteAttributeTokens, line 2164](agent.py#L2164); [productSearchProbeQueries, line 2979](agent.py#L2979); [productVerificationProbe, line 3036](agent.py#L3036); [recallRunParaphraseProbe, line 4250](agent.py#L4250); [recallRunBrandModelProbe, line 4293](agent.py#L4293).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
