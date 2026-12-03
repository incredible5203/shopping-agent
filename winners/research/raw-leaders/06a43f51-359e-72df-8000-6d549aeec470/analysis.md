# consensus — version 1

Version: `06a43f51-359e-72df-8000-6d549aeec470`. SHA-256: `9a30f312e4e4125e73131d51c991ea0017632310bcf981b3a1b2d7d63d2c337b`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 2,369 lines, 182 function/method definitions and 22 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 2359](agent.py#L2359).

Class structure: [Prompt](agent.py#L28), [Challenge](agent.py#L181), [Vocab](agent.py#L194), [JsonModel](agent.py#L205), [SubQuery](agent.py#L257), [VoucherOption](agent.py#L275), [QueryInfo](agent.py#L283), [SearchOption](agent.py#L290), [Product](agent.py#L330), [Weight](agent.py#L395), [MiscUtil](agent.py#L429), [ProxyUtil](agent.py#L479), [EngineUtil](agent.py#L570), [SegTree](agent.py#L809), [Debugger](agent.py#L830), [Session](agent.py#L846) (first 16 classes).

Observed service route literals: `/search/find_product` (line 16), `/search/view_product_information` (line 20), `/inference/chat/completions` (line 493).

Observed model literals: `deepseek/deepseek-v3.2` (line 482), `deepseek/deepseek-chat-v3.1` (line 482), `google/gemma-4-31b-it` (line 482).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 482](agent.py#L482); [deepseek/deepseek-chat-v3.1, line 482](agent.py#L482); [google/gemma-4-31b-it, line 482](agent.py#L482).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 534](agent.py#L534); [view_products, line 555](agent.py#L555); [trigger_llm, line 500](agent.py#L500).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 790](agent.py#L790); [__verify_shortlist__, line 1421](agent.py#L1421); [__build_targeted_sos_llm__, line 1534](agent.py#L1534).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 16](agent.py#L16); [/search/view_product_information, line 20](agent.py#L20).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__weigh_attr_valid__, line 1224](agent.py#L1224).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
