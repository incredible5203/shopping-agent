# haaland — version 5

Version: `06a8933e-d5a4-7c4f-8000-ad37cad7f410`. SHA-256: `6e83f4e5a78d2c587f7e3527ef898c57ff0e1844357f002a4cef2890a31c64b5`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 1 tied raw-score first places and 0 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 3,873 lines, 188 function/method definitions and 27 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 118](agent.py#L118).

Class structure: [Prompt](agent.py#L185), [Vocab](agent.py#L372), [ExtTool](agent.py#L455), [Challenge](agent.py#L474), [JsonModel](agent.py#L491), [Voucher](agent.py#L542), [SubQuery](agent.py#L596), [Query](agent.py#L617), [Keywords](agent.py#L627), [Filter](agent.py#L648), [Product](agent.py#L674), [Weight](agent.py#L724), [BundleScore](agent.py#L787), [Misc](agent.py#L819), [Deadline](agent.py#L985), [Proxy](agent.py#L998) (first 16 classes).

Observed service route literals: `/search/find_product` (line 458), `/search/view_product_information` (line 463), `/inference/chat/completions` (line 1050).

Observed model literals: `moonshotai/Kimi-K2.6-TEE` (line 1022), `deepseek-ai/DeepSeek-V3.2-TEE` (line 1022), `deepseek-ai/DeepSeek-V3.1-TEE` (line 1022), `Qwen/Qwen3.5-397B-A17B-TEE` (line 1022), `deepseek-ai/DeepSeek-V3-0324-TEE` (line 1023), `deepseek-ai/DeepSeek-R1-0528-TEE` (line 1023), `Qwen/Qwen3-32B-TEE` (line 1024), `google/gemma-4-31B-turbo-TEE` (line 1024).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [moonshotai/Kimi-K2.6-TEE, line 1022](agent.py#L1022); [deepseek-ai/DeepSeek-V3.2-TEE, line 1022](agent.py#L1022); [deepseek-ai/DeepSeek-V3.1-TEE, line 1022](agent.py#L1022); [Qwen/Qwen3.5-397B-A17B-TEE, line 1022](agent.py#L1022); [deepseek-ai/DeepSeek-V3-0324-TEE, line 1023](agent.py#L1023); [deepseek-ai/DeepSeek-R1-0528-TEE, line 1023](agent.py#L1023); [Qwen/Qwen3-32B-TEE, line 1024](agent.py#L1024); [google/gemma-4-31B-turbo-TEE, line 1024](agent.py#L1024).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Waits compete with the finite episode deadline (medium)

Review method: automated_static_triage.

Evidence: [search, line 1118](agent.py#L1118); [view, line 1145](agent.py#L1145).

The implementation contains explicit sleeping calls. Repeated retries or throttling can spend the remaining wall-clock budget while leaving the environment step counter unchanged. Whether this happens depends on the surrounding timeout/deadline checks, so verify the active wrapper rather than adding up all sleep sites.

Development response: Cap every wait and request timeout by the remaining episode time minus a finish reserve; simulate repeated 429/timeouts and check an eventual valid finish.

### 3. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [promptfy_price, line 1437](agent.py#L1437); [__select_ambiguous__, line 2090](agent.py#L2090); [__parse_voucher_llm__, line 3832](agent.py#L3832).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 4. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 458](agent.py#L458); [/search/view_product_information, line 463](agent.py#L463).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

### 5. Store adaptation must be tied to the sampled products and its uncertainty (high)

Review method: automated_static_triage.

Evidence: [__probe_price_edges__, line 3070](agent.py#L3070).

The cited functions expose product/schema/question adaptation surfaces. Function names locate candidate logic, not proof of an explicit domain classifier. Verify which opened products contribute, whether common metadata such as currency is excluded, and whether a homogeneous first page can suppress a rare but mandatory compatibility or safety field.

Development response: Collect a small, diverse set of opened products; maintain per-category attribute prevalence with source IDs, an unknown/mixed state and confidence. Re-profile on conflicting evidence. Let the profile prioritize search and questions without overriding explicit shopper requirements.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
