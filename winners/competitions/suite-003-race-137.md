# Suite 3, race 137

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `79963e32-f9f8-4fdf-9207-21fe92540cbe`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-28T19:00:10.038918. Completed (UTC): 2026-08-29T04:46:31.751204.

[Official race endpoint](https://api.oroagents.com/v1/public/races/79963e32-f9f8-4fdf-9207-21fe92540cbe). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Nimbus-A**, version `06a8d135-bf15-74bb-8000-105757b90b87`; recorded score `0.4222`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a8d135-bf15-74bb-8000-105757b90b87/agent.py), [version metadata and checksum](../agents/06a8d135-bf15-74bb-8000-105757b90b87/metadata.json), [detailed source weakness notes](../agents/06a8d135-bf15-74bb-8000-105757b90b87/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 4202), /search/view_product_information (line 4207).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __cross_attribute_pool__ (line 3512).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 1821), deepseek-ai/DeepSeek-V3.2-TEE (line 1822).
- Waits compete with the finite episode deadline. Evidence: search (line 1907), view (line 1933).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
