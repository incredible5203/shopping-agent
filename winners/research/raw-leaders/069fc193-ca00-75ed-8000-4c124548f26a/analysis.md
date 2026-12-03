# wonder — version 8

Version: `069fc193-ca00-75ed-8000-4c124548f26a`. SHA-256: `14e6c21f76bb184a8518462412a845c9a09ffb39acbcc05fb21e082ee887bb87`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 4,085 lines, 130 function/method definitions and 11 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 4084](agent.py#L4084).

Class structure: [Knobs](agent.py#L32), [PromptBuilder](agent.py#L156), [Utils](agent.py#L352), [Wire](agent.py#L637), [RunCtx](agent.py#L739), [LLMEngine](agent.py#L824), [Scoring](agent.py#L1141), [VoucherEngine](agent.py#L1663), [VoucherPolicy](agent.py#L1984), [ShopEngine](agent.py#L2136), [PipelineV2](agent.py#L2280).

Observed service route literals: `/search/find_product` (line 3960), `/inference/chat/completions` (line 852), `/search/view_product_information` (line 758).

Observed model literals: `deepseek-ai/DeepSeek-V3.1-TEE` (line 79), `Qwen/Qwen3-32B-TEE` (line 80), `Qwen/Qwen3.5-397B-A17B-TEE` (line 82), `deepseek-ai/DeepSeek-V3.2-TEE` (line 84).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek-ai/DeepSeek-V3.1-TEE, line 79](agent.py#L79); [Qwen/Qwen3-32B-TEE, line 80](agent.py#L80); [Qwen/Qwen3.5-397B-A17B-TEE, line 82](agent.py#L82); [deepseek-ai/DeepSeek-V3.2-TEE, line 84](agent.py#L84).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [wait_rpm, line 666](agent.py#L666); [post_inference, line 672](agent.py#L672); [run_tool, line 689](agent.py#L689); [run_tool, line 698](agent.py#L698).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [enrich_for_narration, line 1605](agent.py#L1605).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 3960](agent.py#L3960); [/search/view_product_information, line 758](agent.py#L758).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
