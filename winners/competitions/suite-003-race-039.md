# Suite 3, race 39

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `f96a71ac-c696-42b0-93a0-3e05ef04e394`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-22T19:00:21.157464. Completed (UTC): 2026-05-23T03:01:27.727201.

[Official race endpoint](https://api.oroagents.com/v1/public/races/f96a71ac-c696-42b0-93a0-3e05ef04e394). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **722**, version `06a0916d-891c-75f8-8000-c607ddb01d23`; recorded score `0.7167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a0916d-891c-75f8-8000-c607ddb01d23/agent.py), [version metadata and checksum](../agents/06a0916d-891c-75f8-8000-c607ddb01d23/metadata.json), [detailed source weakness notes](../agents/06a0916d-891c-75f8-8000-c607ddb01d23/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 126), /search/view_product_information (line 832).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_score (line 996), _case_attr_score (line 1011).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 31), deepseek-ai/DeepSeek-V3-0324-TEE (line 33).
- Waits compete with the finite episode deadline. Evidence: _tool_api_enforce_spacing (line 557), acquire (line 419).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
