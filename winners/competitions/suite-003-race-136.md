# Suite 3, race 136

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `fe3e23c2-2ff2-483b-b137-b290af5aea69`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-27T19:00:36.888118. Completed (UTC): 2026-08-28T03:18:54.615880.

[Official race endpoint](https://api.oroagents.com/v1/public/races/fe3e23c2-2ff2-483b-b137-b290af5aea69). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **GOD**, version `06a8da6a-c469-7c73-8000-5a2a0715a1cd`; recorded score `0.4612`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a8da6a-c469-7c73-8000-5a2a0715a1cd/agent.py), [version metadata and checksum](../agents/06a8da6a-c469-7c73-8000-5a2a0715a1cd/metadata.json), [detailed source weakness notes](../agents/06a8da6a-c469-7c73-8000-5a2a0715a1cd/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 9163), /search/view_product_information (line 9167).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _cross_attribute_pool (line 8150), _probe_shop_slot (line 8277).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 1449), moonshotai/Kimi-K2.5-TEE (line 1449).
- Waits compete with the finite episode deadline. Evidence: search (line 1522), view (line 1541).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
