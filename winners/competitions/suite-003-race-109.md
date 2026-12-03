# Suite 3, race 109

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `0563d4fb-ca21-4983-9221-dbae7945df6f`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-31T19:00:10.900616. Completed (UTC): 2026-08-01T03:26:51.685234.

[Official race endpoint](https://api.oroagents.com/v1/public/races/0563d4fb-ca21-4983-9221-dbae7945df6f). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **KAK_Boby**, version `06a6a080-e681-79d6-8000-271931bd8622`; recorded score `0.5945`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a6a080-e681-79d6-8000-271931bd8622/agent.py), [version metadata and checksum](../agents/06a6a080-e681-79d6-8000-271931bd8622/metadata.json), [detailed source weakness notes](../agents/06a6a080-e681-79d6-8000-271931bd8622/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 33), /search/view_product_information (line 36).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __probe_price_edges__ (line 7519), __probe_price_edges__ (line 12429).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 109), moonshotai/Kimi-K2.5-TEE (line 109).
- Waits compete with the finite episode deadline. Evidence: find_products (line 1089), view_products (line 1117).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
