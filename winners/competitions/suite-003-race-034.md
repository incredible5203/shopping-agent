# Suite 3, race 34

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `8b6fdf80-5ca6-442a-bd28-bada8035e1ad`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-17T19:00:14.726370. Completed (UTC): 2026-05-17T21:49:39.884893.

[Official race endpoint](https://api.oroagents.com/v1/public/races/8b6fdf80-5ca6-442a-bd28-bada8035e1ad). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **prejudice**, version `06a09c21-ae0f-797d-8000-5665c918dacc`; recorded score `0.7645`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a09c21-ae0f-797d-8000-5665c918dacc/agent.py), [version metadata and checksum](../agents/06a09c21-ae0f-797d-8000-5665c918dacc/metadata.json), [detailed source weakness notes](../agents/06a09c21-ae0f-797d-8000-5665c918dacc/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 128), /search/view_product_information (line 1283).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _jasper_probe_edges (line 2343), _jasper_attr_coverage (line 3754).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 31), deepseek-ai/DeepSeek-V3-0324-TEE (line 33).
- Waits compete with the finite episode deadline. Evidence: _jasper_call_api (line 478), acquire (line 399).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
