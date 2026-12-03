# ELON — version 6

Version: `06a60af0-e598-754a-8000-f58efc9e6766`. SHA-256: `c2804c723daf119b27c9b5955933e79a7977444f80f59f566f97854665dbaded`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 2 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 12,096 lines, 747 function/method definitions and 63 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 129](agent.py#L129).

Class structure: [junk_CatalogHttpScoringGateway](agent.py#L63), [detect_DialogueSessionContext](agent.py#L160), [canyon_QueryParsingCoordinator](agent.py#L166), [cupboard_DataUtils](agent.py#L426), [bulk_SandboxToolInvoker](agent.py#L532), [behave_TraceManager](agent.py#L677), [Prompt](agent.py#L738), [catalog_InferenceEngine](agent.py#L1725), [cruise_ModelConfig](agent.py#L1818), [Vocab](agent.py#L1843), [ExtTool](agent.py#L1976), [Challenge](agent.py#L2120), [JsonModel](agent.py#L2246), [Voucher](agent.py#L2333), [SubQuery](agent.py#L2442), [Query](agent.py#L2531) (first 16 classes).

Observed service route literals: `/inference/chat/completions` (line 617), `/search/find_product` (line 1979), `/search/view_product_information` (line 1984).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 1834), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1834), `google/gemma-4-31B-turbo-TEE` (line 1834), `deepseek/deepseek-v3.2` (line 1835), `google/gemma-4-31b-it` (line 1835), `deepseek/deepseek-chat-v3.1` (line 1835), `deepseek-ai/DeepSeek-V3.2-TEE` (line 3377), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 3377), `moonshotai/Kimi-K2.6-TEE` (line 3378), `moonshotai/Kimi-K2.5-TEE` (line 3378), `Qwen/Qwen3.5-397B-A17B-TEE` (line 3379), `Qwen/Qwen3-32B-TEE` (line 3379).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 1834](agent.py#L1834); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1834](agent.py#L1834); [google/gemma-4-31B-turbo-TEE, line 1834](agent.py#L1834); [deepseek/deepseek-v3.2, line 1835](agent.py#L1835); [google/gemma-4-31b-it, line 1835](agent.py#L1835); [deepseek/deepseek-chat-v3.1, line 1835](agent.py#L1835); [deepseek-ai/DeepSeek-V3.2-TEE, line 3377](agent.py#L3377); [deepseek-ai/DeepSeek-R1-0528-TEE, line 3377](agent.py#L3377).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [have_aware_ae5010, line 539](agent.py#L539); [hurry_dice_c1313b, line 1742](agent.py#L1742); [earth_extra_16996, line 10045](agent.py#L10045); [have_aware_ae5010, line 551](agent.py#L551); [hurry_dice_c1313b, line 1754](agent.py#L1754); [search, line 3463](agent.py#L3463); [view, line 3489](agent.py#L3489); [ability_improve_10ddda, line 11693](agent.py#L11693).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [coral_alt_quiet_probe, line 49](agent.py#L49); [custom_alt_model_choose, line 624](agent.py#L624); [awake_enrich_listings, line 1791](agent.py#L1791); [car_safe_score, line 2299](agent.py#L2299); [promptfy_price, line 3858](agent.py#L3858); [inflict_pipe_weigh_multi, line 4035](agent.py#L4035); [ensure_grab_c039fb, line 4714](agent.py#L4714); [earth_flip_89c2a8, line 5094](agent.py#L5094).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 1979](agent.py#L1979); [/search/view_product_information, line 1984](agent.py#L1984).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [coral_alt_quiet_probe, line 43](agent.py#L43); [human_alt_probe_product, line 647](agent.py#L647); [decade_attr_score, line 1995](agent.py#L1995); [bundle_case_attr_score, line 2008](agent.py#L2008); [depth_probe_edges, line 2646](agent.py#L2646); [jewel_probe_edges_base, line 2649](agent.py#L2649); [kite_probe_edges_shop, line 2667](agent.py#L2667).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
