# Suite 3, race 124

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `7b643307-e3e1-45f6-be1a-e241be0f15ad`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-15T19:00:24.599941. Completed (UTC): 2026-08-16T03:17:23.343319.

[Official race endpoint](https://api.oroagents.com/v1/public/races/7b643307-e3e1-45f6-be1a-e241be0f15ad). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **ICAN**, version `06a79f5e-3839-765d-8000-db67095c3ff3`; recorded score `0.5667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a79f5e-3839-765d-8000-db67095c3ff3/agent.py), [version metadata and checksum](../agents/06a79f5e-3839-765d-8000-db67095c3ff3/metadata.json), [detailed source weakness notes](../agents/06a79f5e-3839-765d-8000-db67095c3ff3/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 31), /search/view_product_information (line 36).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_key_bonus (line 5559), attr_line_ok (line 5571).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 635), Qwen/Qwen3.5-397B-A17B-TEE (line 635).
- Waits compete with the finite episode deadline. Evidence: find_products (line 747), find_products (line 781).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
