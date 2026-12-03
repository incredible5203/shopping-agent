# Real TOP — version 1

Version: `06a888a6-22d0-7aa7-8000-d84fa15f9607`. SHA-256: `04eb4ec33b4fb4bd2738b887a04ca378bc41049b2ca5993ae28f5158cb1d92f2`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 17,640 lines, 1134 function/method definitions and 129 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 1506](agent.py#L1506).

Class structure: [AdvisorPhase](agent.py#L61), [Pointcut](agent.py#L75), [PrefixPointcut](agent.py#L92), [RegexPointcut](agent.py#L114), [WildcardPointcut](agent.py#L134), [TypePointcut](agent.py#L155), [CountThresholdPointcut](agent.py#L175), [AnnotationPointcut](agent.py#L195), [AndPointcut](agent.py#L219), [OrPointcut](agent.py#L230), [NotPointcut](agent.py#L241), [TruePointcut](agent.py#L252), [JoinPoint](agent.py#L270), [Advice](agent.py#L291), [BeforeAdvice](agent.py#L296), [AfterAdvice](agent.py#L312) (first 16 classes).

Observed service route literals: `/search/find_product` (line 3223), `/search/view_product_information` (line 3611), `/inference/chat/completions` (line 2041).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 4967), `moonshotai/Kimi-K2.5-TEE` (line 4967), `deepseek-ai/DeepSeek-V3.2-TEE` (line 4968), `deepseek-ai/DeepSeek-V3.1-TEE` (line 4968), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 4968), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 4968), `Qwen/Qwen3.5-397B-A17B-TEE` (line 4969), `Qwen/Qwen3-32B-TEE` (line 4969), `google/gemma-4-31B-turbo-TEE` (line 4969), `deepseek/deepseek-v3.2` (line 11644), `google/gemma-4-31b-it` (line 11644), `deepseek/deepseek-chat-v3.1` (line 3625).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 4967](agent.py#L4967); [moonshotai/Kimi-K2.5-TEE, line 4967](agent.py#L4967); [deepseek-ai/DeepSeek-V3.2-TEE, line 4968](agent.py#L4968); [deepseek-ai/DeepSeek-V3.1-TEE, line 4968](agent.py#L4968); [deepseek-ai/DeepSeek-V3-0324-TEE, line 4968](agent.py#L4968); [deepseek-ai/DeepSeek-R1-0528-TEE, line 4968](agent.py#L4968); [Qwen/Qwen3.5-397B-A17B-TEE, line 4969](agent.py#L4969); [Qwen/Qwen3-32B-TEE, line 4969](agent.py#L4969).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [charge_during_96f182, line 1957](agent.py#L1957); [cruise_core_a07b86, line 3503](agent.py#L3503); [_lane_wrap_1883, line 3367](agent.py#L3367); [charge_during_96f182, line 1970](agent.py#L1970); [cruise_core_a07b86, line 3516](agent.py#L3516); [search, line 5053](agent.py#L5053); [view, line 5079](agent.py#L5079); [find_products, line 11889](agent.py#L11889).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [module configuration, line 1349](agent.py#L1349); [module configuration, line 1367](agent.py#L1367); [module configuration, line 1302](agent.py#L1302); [aop_health_check, line 17630](agent.py#L17630); [matches, line 148](agent.py#L148); [matches, line 171](agent.py#L171); [matches, line 215](agent.py#L215); [apply, line 377](agent.py#L377).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 3223](agent.py#L3223); [/search/view_product_information, line 3611](agent.py#L3611).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [Agent.__run_newstart_shop__, line 17608](agent.py#L17608).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [essence_alt_quiet_probe, line 1406](agent.py#L1406); [dial_alt_probe_product, line 2074](agent.py#L2074); [fame_alt_probe_shop, line 2093](agent.py#L2093); [example_alt_probe_voucher, line 3151](agent.py#L3151); [blast_attr_score, line 3710](agent.py#L3710); [elder_case_attr_score, line 3725](agent.py#L3725); [curtain_probe_edges, line 4571](agent.py#L4571); [because_probe_edges_base, line 4574](agent.py#L4574).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
