# Suite 3, race 35

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `6f8ca9be-10d9-4da9-a61d-3e0bb51e9202`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-18T19:00:11.075803. Completed (UTC): 2026-05-18T21:22:36.143611.

[Official race endpoint](https://api.oroagents.com/v1/public/races/6f8ca9be-10d9-4da9-a61d-3e0bb51e9202). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **pug**, version `06a0b3f5-1436-7c10-8000-20533b0a0c9a`; recorded score `0.8167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a0b3f5-1436-7c10-8000-20533b0a0c9a/agent.py), [version metadata and checksum](../agents/06a0b3f5-1436-7c10-8000-20533b0a0c9a/metadata.json), [detailed source weakness notes](../agents/06a0b3f5-1436-7c10-8000-20533b0a0c9a/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 1315), /search/view_product_information (line 2276).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _orion_ingest_attr_values (line 887), _orion_voucher_probe_sort_variants (line 3366).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 231), deepseek-ai/DeepSeek-V3-0324-TEE (line 232).
- Waits compete with the finite episode deadline. Evidence: _orion_infer_respect_min_gap (line 1311), _orion_wait_catalog_rate_slot (line 1411).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
