# Suite 3, race 94

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `6c576cf3-4ece-431c-b64f-956f77e88c88`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-16T19:00:13.971719. Completed (UTC): 2026-07-17T04:16:49.958145.

[Official race endpoint](https://api.oroagents.com/v1/public/races/6c576cf3-4ece-431c-b64f-956f77e88c88). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **awesome3-1**, version `06a58718-69cd-78d3-8000-e9a54bbc1721`; recorded score `0.6445`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a58718-69cd-78d3-8000-e9a54bbc1721/agent.py), [version metadata and checksum](../agents/06a58718-69cd-78d3-8000-e9a54bbc1721/metadata.json), [detailed source weakness notes](../agents/06a58718-69cd-78d3-8000-e9a54bbc1721/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 65), /search/view_product_information (line 70).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __probe_price_edges__ (line 7021), crimson_merge_attributes (line 323).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 2819), moonshotai/Kimi-K2.5-TEE (line 2819).
- Waits compete with the finite episode deadline. Evidence: find_products (line 3293), view_products (line 3321).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
