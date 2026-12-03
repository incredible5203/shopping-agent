# Suite 3, race 93

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `d94c9c09-d1da-4b86-a7bc-b8866a1cee40`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-15T19:00:20.941374. Completed (UTC): 2026-07-16T03:24:14.424714.

[Official race endpoint](https://api.oroagents.com/v1/public/races/d94c9c09-d1da-4b86-a7bc-b8866a1cee40). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **So-Astra**, version `06a5753f-79ae-710c-8000-8e5ab995eaf1`; recorded score `0.7111`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a5753f-79ae-710c-8000-8e5ab995eaf1/agent.py), [version metadata and checksum](../agents/06a5753f-79ae-710c-8000-8e5ab995eaf1/metadata.json), [detailed source weakness notes](../agents/06a5753f-79ae-710c-8000-8e5ab995eaf1/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 76), /search/view_product_information (line 81).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __probe_price_edges__ (line 4829).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 1110), moonshotai/Kimi-K2.5-TEE (line 1110).
- Waits compete with the finite episode deadline. Evidence: find_products (line 1346), view_products (line 1374).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
