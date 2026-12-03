# why not toptoptop — version 1

Version: `06a79f1b-04d0-74f8-8000-17d5d957b8f0`. SHA-256: `11c87cb3b660de285664ccf51d27e2c15ec8c93e02aa639eb346019eb5f050be`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 12,127 lines, 627 function/method definitions and 73 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 12117](agent.py#L12117).

Class structure: [pa_ShoppingTaskType](agent.py#L78), [pa_Vocab](agent.py#L96), [pa_JsonModel](agent.py#L108), [pa_SubQuery](agent.py#L165), [pa_VoucherOption](agent.py#L186), [pa_QueryInfo](agent.py#L195), [pa_SearchOption](agent.py#L203), [pa_Product](agent.py#L252), [pa_Weight](agent.py#L317), [pa_TextCodec](agent.py#L358), [pa_MiscUtil](agent.py#L431), [pa_EngineUtil](agent.py#L461), [pa_ProxyUtil](agent.py#L717), [pa_Debugger](agent.py#L916), [pa_Prompt](agent.py#L969), [pa_SearchSession](agent.py#L1136) (first 16 classes).

Observed service route literals: `/search/find_product` (line 65), `/search/view_product_information` (line 69), `/inference/chat/completions` (line 806).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 719), `moonshotai/Kimi-K2.5-TEE` (line 719), `Qwen/Qwen3.5-397B-A17B-TEE` (line 719), `deepseek-ai/DeepSeek-V3.2-TEE` (line 719), `deepseek-ai/DeepSeek-V3.1-TEE` (line 719), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 719), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 719), `google/gemma-4-31B-turbo-TEE` (line 719), `Qwen/Qwen3-32B-TEE` (line 719), `google/gemma-4-31b-it` (line 720), `deepseek/deepseek-v3.2` (line 720), `deepseek/deepseek-chat-v3.1` (line 720), `deepseek/deepseek-chat-v3-0324` (line 720), `openai/gpt-oss-120b` (line 720), `moonshotai/kimi-k2.5` (line 720), `qwen/qwen3-32b` (line 720).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 719](agent.py#L719); [moonshotai/Kimi-K2.5-TEE, line 719](agent.py#L719); [Qwen/Qwen3.5-397B-A17B-TEE, line 719](agent.py#L719); [deepseek-ai/DeepSeek-V3.2-TEE, line 719](agent.py#L719); [deepseek-ai/DeepSeek-V3.1-TEE, line 719](agent.py#L719); [deepseek-ai/DeepSeek-V3-0324-TEE, line 719](agent.py#L719); [deepseek-ai/DeepSeek-R1-0528-TEE, line 719](agent.py#L719); [google/gemma-4-31B-turbo-TEE, line 719](agent.py#L719).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [view_products, line 872](agent.py#L872); [find_products, line 912](agent.py#L912); [find_products, line 3869](agent.py#L3869); [view_products, line 3905](agent.py#L3905); [find_products, line 9911](agent.py#L9911); [view_products, line 9940](agent.py#L9940); [trigger_llm, line 810](agent.py#L810); [trigger_llm, line 3780](agent.py#L3780).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 611](agent.py#L611); [promptfy_price, line 3631](agent.py#L3631); [promptfy_price, line 9389](agent.py#L9389); [__arm_stopwatch__, line 1944](agent.py#L1944); [__consult_watch__, line 1952](agent.py#L1952); [__consult_watch__, line 1957](agent.py#L1957); [__enact_filter__, line 1972](agent.py#L1972); [__enact_filter__, line 1977](agent.py#L1977).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 65](agent.py#L65); [/search/view_product_information, line 69](agent.py#L69).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [attr_key_bonus, line 1781](agent.py#L1781); [attr_line_ok, line 1796](agent.py#L1796); [prep_attr_combs, line 1845](agent.py#L1845); [__probe_filtered_combo__, line 2536](agent.py#L2536); [_probe_price_edges, line 7638](agent.py#L7638); [__probe_price_edges__, line 11598](agent.py#L11598).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
