# Suite 3, race 148

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `457613cb-91e4-4a36-8bd6-d30ce0bf987e`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-08T19:00:18.900619. Completed (UTC): 2026-09-09T04:17:18.504087.

[Official race endpoint](https://api.oroagents.com/v1/public/races/457613cb-91e4-4a36-8bd6-d30ce0bf987e). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **iWillBeOroKing**, version `06a9cb8a-64be-7775-8000-79ed2d7c437b`; recorded score `0.5834`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a9cb8a-64be-7775-8000-79ed2d7c437b/agent.py), [version metadata and checksum](../agents/06a9cb8a-64be-7775-8000-79ed2d7c437b/metadata.json), [detailed source weakness notes](../agents/06a9cb8a-64be-7775-8000-79ed2d7c437b/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 3998), /search/view_product_information (line 4002).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _cross_attribute_pool (line 11749), _probe_shop_slot (line 11845).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 575), Qwen/Qwen3.5-397B-A17B-TEE (line 575).
- Waits compete with the finite episode deadline. Evidence: find_products (line 680), find_products (line 714).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
