# Suite 3, race 105

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `68d7947e-834e-46cd-9eb7-8ffb1e569e87`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-27T19:00:11.290405. Completed (UTC): 2026-07-28T04:24:16.948997.

[Official race endpoint](https://api.oroagents.com/v1/public/races/68d7947e-834e-46cd-9eb7-8ffb1e569e87). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **MUSK**, version `06a6636c-72fc-7478-8000-a1715309c9be`; recorded score `0.7834`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a6636c-72fc-7478-8000-a1715309c9be/agent.py), [version metadata and checksum](../agents/06a6636c-72fc-7478-8000-a1715309c9be/metadata.json), [detailed source weakness notes](../agents/06a6636c-72fc-7478-8000-a1715309c9be/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 1759), /search/view_product_information (line 2118).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: essence_alt_quiet_probe (line 41), dial_alt_probe_product (line 625).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 2130), deepseek-ai/DeepSeek-V3-0324-TEE (line 2130).
- Waits compete with the finite episode deadline. Evidence: charge_during_96f182 (line 517), bounce_cram_b147b9 (line 1890).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
