# Suite 3, race 46

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `6e01c253-c6b8-4291-a8f0-131577120ff5`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-29T19:00:18.777529. Completed (UTC): 2026-05-30T02:41:41.348710.

[Official race endpoint](https://api.oroagents.com/v1/public/races/6e01c253-c6b8-4291-a8f0-131577120ff5). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **banana**, version `06a15d71-3373-713e-8000-882acdab2b70`; recorded score `0.6834`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a15d71-3373-713e-8000-882acdab2b70/agent.py), [version metadata and checksum](../agents/06a15d71-3373-713e-8000-882acdab2b70/metadata.json), [detailed source weakness notes](../agents/06a15d71-3373-713e-8000-882acdab2b70/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/view_product_information (line 2486), /search/find_product (line 3310).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _orion_ingest_attr_values (line 1104), _orion_voucher_probe_sort_variants (line 3576).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 231), deepseek-ai/DeepSeek-V3-0324-TEE (line 232).
- Waits compete with the finite episode deadline. Evidence: respect_inference_min_gap (line 1395), wait_catalog_rate_slot (line 1425).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
