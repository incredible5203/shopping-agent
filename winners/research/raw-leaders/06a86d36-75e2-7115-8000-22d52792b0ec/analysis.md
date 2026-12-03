# yamada — version 1

Version: `06a86d36-75e2-7115-8000-22d52792b0ec`. SHA-256: `cb7fa2b76decfe079c1828b3d95f4585b9343ad33323235bc45d64159efc2ced`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 12,836 lines, 713 function/method definitions and 101 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 12826](agent.py#L12826).

Class structure: [EK_KitUtil](agent.py#L61), [EK_OPatchConfig](agent.py#L168), [EK_BPatchConfig](agent.py#L191), [EK_DualSolveConfig](agent.py#L210), [EK_PhaseBudget](agent.py#L224), [EK_GateKit](agent.py#L255), [EK_VariantFitKit](agent.py#L360), [EK_JudgePolicy](agent.py#L515), [EK_RescuePlanner](agent.py#L603), [EK_VoucherMatrix](agent.py#L628), [EK_EnhancementBenchSettings](agent.py#L670), [EK_EdgeCaseProcessor](agent.py#L685), [EK_TemperatureController](agent.py#L833), [EK_FuzzyBoundaryLogic](agent.py#L870), [EK_MultiModelVotingSystem](agent.py#L1016), [EK_OChampionKit](agent.py#L1117) (first 16 classes).

Observed service route literals: `/search/find_product` (line 1311), `/search/view_product_information` (line 1316), `/inference/chat/completions` (line 2104).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 2025), `Qwen/Qwen3.5-397B-A17B-TEE` (line 2025), `deepseek-ai/DeepSeek-V3.2-TEE` (line 2025), `deepseek-ai/DeepSeek-V3.1-TEE` (line 2025), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 2025), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 2025), `google/gemma-4-31B-turbo-TEE` (line 2025), `Qwen/Qwen3-32B-TEE` (line 2025), `google/gemma-4-31b-it` (line 2026), `deepseek/deepseek-v3.2` (line 2026), `deepseek/deepseek-chat-v3.1` (line 2026), `deepseek/deepseek-chat-v3-0324` (line 2026), `openai/gpt-oss-120b` (line 2026), `qwen/qwen3-32b` (line 2026).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 2025](agent.py#L2025); [Qwen/Qwen3.5-397B-A17B-TEE, line 2025](agent.py#L2025); [deepseek-ai/DeepSeek-V3.2-TEE, line 2025](agent.py#L2025); [deepseek-ai/DeepSeek-V3.1-TEE, line 2025](agent.py#L2025); [deepseek-ai/DeepSeek-V3-0324-TEE, line 2025](agent.py#L2025); [deepseek-ai/DeepSeek-R1-0528-TEE, line 2025](agent.py#L2025); [google/gemma-4-31B-turbo-TEE, line 2025](agent.py#L2025); [Qwen/Qwen3-32B-TEE, line 2025](agent.py#L2025).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 2136](agent.py#L2136); [view_products, line 2156](agent.py#L2156); [find_products, line 6745](agent.py#L6745); [view_products, line 6769](agent.py#L6769); [search, line 10544](agent.py#L10544); [view, line 10570](agent.py#L10570); [trigger_llm, line 2106](agent.py#L2106); [trigger_llm, line 6703](agent.py#L6703).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_product_lane_main, line 5969](agent.py#L5969); [_bind_harness_tool, line 12604](agent.py#L12604); [_bind_harness_tool, line 12608](agent.py#L12608); [_bind_harness_tool, line 12616](agent.py#L12616); [_oro_fallback_dialog, line 12760](agent.py#L12760); [_router_fallback_dialog, line 12775](agent.py#L12775); [promptfy_price, line 2010](agent.py#L2010); [_product_lane_main, line 5982](agent.py#L5982).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1311](agent.py#L1311); [/search/view_product_information, line 1316](agent.py#L1316).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Late method replacement complicates the effective strategy (medium)

Review method: automated_static_triage.

Evidence: [P_QueryPipeline._identify_task_type, line 5965](agent.py#L5965).

The file assigns functions onto named objects after their definition. Earlier versions of a method may no longer control behavior. Reading the first definition can miss changed schema parsing, cart checks or fallback logic, and shared caches may outlive the assumptions under which they were filled.

Development response: Resolve the final class hierarchy and all replacement assignments before porting a method. Exercise the effective entry point; consolidate replacements into explicit implementations when developing our miner.

### 6. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 3767](agent.py#L3767); [attr_line_ok, line 3779](agent.py#L3779); [prep_attr_combs, line 3809](agent.py#L3809); [__probe_price_edges__, line 4937](agent.py#L4937).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
