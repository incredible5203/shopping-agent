# Suite 3, race 132

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `dd86443d-979e-448a-ab94-a2b4374dd027`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-23T19:00:15.328413. Completed (UTC): 2026-08-24T03:03:03.934484.

[Official race endpoint](https://api.oroagents.com/v1/public/races/dd86443d-979e-448a-ab94-a2b4374dd027). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Uak**, version `06a895a5-3d9f-737a-8000-239d40bfb677`; recorded score `0.5`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a895a5-3d9f-737a-8000-239d40bfb677/agent.py), [version metadata and checksum](../agents/06a895a5-3d9f-737a-8000-239d40bfb677/metadata.json), [detailed source weakness notes](../agents/06a895a5-3d9f-737a-8000-239d40bfb677/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 50), /search/view_product_information (line 51).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _cross_attribute_pool (line 7547), _probe_shop_slot (line 7674).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 144), Qwen/Qwen3.5-397B-A17B-TEE (line 144).
- Waits compete with the finite episode deadline. Evidence: find_products (line 930), view_products (line 954).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
