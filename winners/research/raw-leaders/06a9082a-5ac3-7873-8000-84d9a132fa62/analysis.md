# silver dragon — version 1

Version: `06a9082a-5ac3-7873-8000-84d9a132fa62`. SHA-256: `943878878fdb815f002d3eb02cf75061e1b34f8ca2d83b6e19f03a398c077eee`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 8,802 lines, 329 function/method definitions and 36 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 8676](agent.py#L8676).

Class structure: [AgThink](agent.py#L57), [AgKind](agent.py#L96), [AgStackSpec](agent.py#L114), [AgLex](agent.py#L210), [AgCodec](agent.py#L267), [AgCoupon](agent.py#L339), [AgSlot](agent.py#L368), [AgProbe](agent.py#L391), [AgScore](agent.py#L458), [AgItem](agent.py#L519), [AgBrief](agent.py#L610), [AgText](agent.py#L626), [AgMath](agent.py#L712), [AgGate](agent.py#L1221), [AgRange](agent.py#L1774), [AgTrace](agent.py#L1842) (first 16 classes).

Observed service route literals: `/search/find_product` (line 8613), `/search/view_product_information` (line 8618), `/inference/chat/completions` (line 1484).

Observed model literals: `google/gemma-4-31b-it` (line 128), `z-ai/glm-5.2` (line 128), `deepseek/deepseek-v3.2` (line 128), `moonshotai/kimi-k2.6` (line 130), `openai/gpt-oss-120b` (line 130).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [google/gemma-4-31b-it, line 128](agent.py#L128); [z-ai/glm-5.2, line 128](agent.py#L128); [deepseek/deepseek-v3.2, line 128](agent.py#L128); [moonshotai/kimi-k2.6, line 130](agent.py#L130); [openai/gpt-oss-120b, line 130](agent.py#L130).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [find_products, line 1548](agent.py#L1548); [view_products, line 1583](agent.py#L1583); [_trigger_llm, line 1390](agent.py#L1390).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [_ag_bind_tool, line 8604](agent.py#L8604); [_ag_bind_tool, line 8608](agent.py#L8608); [_ag_safe_lane, line 8625](agent.py#L8625); [promptfy_price, line 1012](agent.py#L1012); [emit_coupon_check, line 1622](agent.py#L1622); [register_tool, line 39](agent.py#L39); [_last_resort, line 8299](agent.py#L8299).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 8613](agent.py#L8613); [/search/view_product_information, line 8618](agent.py#L8618).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [_cross_attribute_pool, line 6684](agent.py#L6684); [_probe_shop_slot, line 6853](agent.py#L6853).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
