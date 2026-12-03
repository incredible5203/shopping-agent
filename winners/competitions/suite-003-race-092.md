# Suite 3, race 92

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `a86aeedb-3dcd-4eb3-b9f8-661cb2139a48`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-14T19:00:07.167861. Completed (UTC): 2026-07-15T03:15:46.048151.

[Official race endpoint](https://api.oroagents.com/v1/public/races/a86aeedb-3dcd-4eb3-b9f8-661cb2139a48). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **0121**, version `06a567bf-52a0-7953-8000-dbfce2608624`; recorded score `0.6778`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a567bf-52a0-7953-8000-dbfce2608624/agent.py), [version metadata and checksum](../agents/06a567bf-52a0-7953-8000-dbfce2608624/metadata.json), [detailed source weakness notes](../agents/06a567bf-52a0-7953-8000-dbfce2608624/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 4696), /search/view_product_information (line 4701).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 824), moonshotai/Kimi-K2.5-TEE (line 824).
- Waits compete with the finite episode deadline. Evidence: find_products (line 1026), view_products (line 1054).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: promptfy_price (line 788).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
