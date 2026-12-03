# Suite 3, race 89

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `cb74392e-efd7-40d0-9bff-98300ed284e4`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-11T19:00:11.658604. Completed (UTC): 2026-07-12T02:33:06.280608.

[Official race endpoint](https://api.oroagents.com/v1/public/races/cb74392e-efd7-40d0-9bff-98300ed284e4). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **whatIamWith**, version `06a52853-5c49-7ef7-8000-03cc534c4a0b`; recorded score `0.5889`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a52853-5c49-7ef7-8000-03cc534c4a0b/agent.py), [version metadata and checksum](../agents/06a52853-5c49-7ef7-8000-03cc534c4a0b/metadata.json), [detailed source weakness notes](../agents/06a52853-5c49-7ef7-8000-03cc534c4a0b/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 57), /search/view_product_information (line 62).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 814), moonshotai/Kimi-K2.5-TEE (line 814).
- Waits compete with the finite episode deadline. Evidence: find_products (line 982), view_products (line 1010).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: promptfy_price (line 779), promptfy_price (line 4870).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
