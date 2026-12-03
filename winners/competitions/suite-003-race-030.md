# Suite 3, race 30

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `0e059b95-7f41-45e7-9964-3d3812fc4dfa`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-13T19:00:08.966206. Completed (UTC): 2026-05-13T22:30:28.648808.

[Official race endpoint](https://api.oroagents.com/v1/public/races/0e059b95-7f41-45e7-9964-3d3812fc4dfa). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Saturn**, version `069ff634-0daf-7b15-8000-3aa6174af635`; recorded score `0.6333`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069ff634-0daf-7b15-8000-3aa6174af635/agent.py), [version metadata and checksum](../agents/069ff634-0daf-7b15-8000-3aa6174af635/metadata.json), [detailed source weakness notes](../agents/069ff634-0daf-7b15-8000-3aa6174af635/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 71), /search/view_product_information (line 324).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __getattr__ (line 105), attribute_coverage_ratio (line 481).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 161), deepseek-ai/DeepSeek-V3-0324-TEE (line 162).
- Waits compete with the finite episode deadline. Evidence: _spin_until_rpm_ok (line 228), call_tool_throttled (line 242).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
