# pig-double-red — version 1

Version: `06a3e333-7040-78b5-8000-638a8c49401a`. SHA-256: `08adb63ac869c14dbc0cc1d41293154c50cdd52034af307ca56cf05a185a1396`.

Competition scope: suite 3: Legacy ShoppingBench: Product / Shop / Voucher.

The public records associate this source with 3 API-recorded winner associations (which can differ from raw-score first place) and 1 top-status events. See [metadata](metadata.json) for exact dates and scores; these measure different things.

## Source architecture

Parsed 12,853 lines, 768 function/method definitions and 22 classes without importing or executing the file. Counts include overwritten or unreachable definitions.

Public entry point: [agent_main, line 12785](agent.py#L12785).

Class structure: [Prompt](agent.py#L245), [Challenge](agent.py#L980), [Vocab](agent.py#L1086), [JsonModel](agent.py#L1132), [SubQuery](agent.py#L1434), [VoucherOption](agent.py#L1671), [QueryInfo](agent.py#L1714), [SearchOption](agent.py#L1756), [Product](agent.py#L2251), [Weight](agent.py#L2633), [MiscUtil](agent.py#L2977), [ProxyUtil](agent.py#L3571), [EngineUtil](agent.py#L4072), [SegTree](agent.py#L5039), [Debugger](agent.py#L5217), [Session](agent.py#L5690) (first 16 classes).

Observed service route literals: `/search/find_product` (line 75), `/search/view_product_information` (line 136), `/inference/chat/completions` (line 3704).

Observed model literals: `deepseek/deepseek-v3.2` (line 3608), `deepseek/deepseek-chat-v3.1` (line 3608), `google/gemma-4-31b-it` (line 3608).

## Weakness review

Each item separates an observed source fact from a conditional failure mode and a concrete improvement. Each finding identifies whether it comes from manual static review or automated static triage. Neither proves a runtime failure or an exhaustive audit. Methods can be overridden and literals can be unused; follow the effective entry path before reusing a triage finding as a confirmed defect.

### 1. Literal model choices create an availability dependency (medium)

Review method: automated_static_triage.

Evidence: [deepseek/deepseek-v3.2, line 3608](agent.py#L3608); [deepseek/deepseek-chat-v3.1, line 3608](agent.py#L3608); [google/gemma-4-31b-it, line 3608](agent.py#L3608).

Model names are embedded in the source. Provider renaming, allowlist changes, unavailable structured/tool output, or outage can invalidate the configured route. A name appearing here does not prove it is active or currently unsupported; fallback and provider mapping must be checked along the selected entry path.

Development response: Choose only currently permitted models through explicit provider mapping, bound retry time, and exercise an unavailable primary model with an independently working fallback.

### 2. Broad exception fallbacks can erase the distinction between failure and evidence (medium)

Review method: automated_static_triage.

Evidence: [find_product, line 22](agent.py#L22); [find_product, line 27](agent.py#L27); [find_product, line 32](agent.py#L32); [find_product, line 72](agent.py#L72); [view_product_information, line 83](agent.py#L83); [view_product_information, line 88](agent.py#L88); [view_product_information, line 93](agent.py#L93); [view_product_information, line 133](agent.py#L133).

These handlers catch broad failures and include pass or a simple return. This is a concrete review surface for parse, retrieval and model errors being turned into missing data or success-shaped defaults. Some may intentionally be optional telemetry; each must be traced before calling it a functional bug.

Development response: Represent unknown, invalid and empty-valid responses separately. Preserve typed errors in the decision ledger, retry transient failures within budget, and test malformed observations before allowing purchase or decline.

### 3. Direct service routes bind this version to the historical interface (high)

Review method: automated_static_triage.

Evidence: [/search/find_product, line 75](agent.py#L75); [/search/view_product_information, line 136](agent.py#L136).

The source references shopping/search service endpoints outside the current environment-call route. This can be correct for its original legacy competition, but those paths are not a portable strategy for generated worlds that publish their own tools. Merely containing the route does not establish that the current entry point calls it.

Development response: Retain this winner as an era-specific baseline. New development must read policy_view.tools and send only schema-valid actions through the current binding.

## Validation still required

Do not infer a benchmark improvement from these notes. A fair comparison needs the same public practice worlds, fixed run settings, failure-category analysis and trials on new permitted worlds. The archived agent was never executed in this investigation. Historical race scores are results of the original environment, not a prediction for current races.
