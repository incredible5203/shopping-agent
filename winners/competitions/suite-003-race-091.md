# Suite 3, race 91

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `5cd6ef03-0d15-4871-ae21-2ad6ac12ec45`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-13T19:00:14.033315. Completed (UTC): 2026-07-14T03:29:44.080109.

[Official race endpoint](https://api.oroagents.com/v1/public/races/5cd6ef03-0d15-4871-ae21-2ad6ac12ec45). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **YouKnowIt**, version `06a552d7-3920-79f0-8000-60f3c46758e7`; recorded score `0.7389`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a552d7-3920-79f0-8000-60f3c46758e7/agent.py), [version metadata and checksum](../agents/06a552d7-3920-79f0-8000-60f3c46758e7/metadata.json), [detailed source weakness notes](../agents/06a552d7-3920-79f0-8000-60f3c46758e7/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 63), /search/view_product_information (line 68).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __probe_price_edges__ (line 4402).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 902), moonshotai/Kimi-K2.5-TEE (line 902).
- Waits compete with the finite episode deadline. Evidence: find_products (line 1120), view_products (line 1148).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
