# Suite 3, race 47

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `d12da390-478a-4968-875e-b737ff031934`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-30T19:00:07.228330. Completed (UTC): 2026-05-31T00:39:13.309805.

[Official race endpoint](https://api.oroagents.com/v1/public/races/d12da390-478a-4968-875e-b737ff031934). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **golden**, version `06a0effc-483f-7200-8000-e8e4ca2ec1b9`; recorded score `0.65`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a0effc-483f-7200-8000-e8e4ca2ec1b9/agent.py), [version metadata and checksum](../agents/06a0effc-483f-7200-8000-e8e4ca2ec1b9/metadata.json), [detailed source weakness notes](../agents/06a0effc-483f-7200-8000-e8e4ca2ec1b9/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 187), /search/view_product_information (line 869).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _flatten_attribute_blob_into (line 1030), _attr_score (line 1055).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 72), deepseek-ai/DeepSeek-V3-0324-TEE (line 74).
- Waits compete with the finite episode deadline. Evidence: _enforce_inter_tool_gap (line 569), acquire (line 490).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
