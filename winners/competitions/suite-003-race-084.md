# Suite 3, race 84

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `f467ac5f-7ef8-4b31-933f-0405fcb669b9`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-06T19:00:13.687027. Completed (UTC): 2026-07-07T03:23:37.080758.

[Official race endpoint](https://api.oroagents.com/v1/public/races/f467ac5f-7ef8-4b31-933f-0405fcb669b9). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Bunny**, version `06a4b3b7-65ad-737c-8000-1e4d267b4ef9`; recorded score `0.8667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a4b3b7-65ad-737c-8000-1e4d267b4ef9/agent.py), [version metadata and checksum](../agents/06a4b3b7-65ad-737c-8000-1e4d267b4ef9/metadata.json), [detailed source weakness notes](../agents/06a4b3b7-65ad-737c-8000-1e4d267b4ef9/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 59), /search/view_product_information (line 81).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_clause (line 475).
- Literal model choices create an availability dependency. Evidence: google/gemma-4-31b-it (line 421), deepseek/deepseek-v3.2 (line 423).
- Waits compete with the finite episode deadline. Evidence: shop_OraA_P_inference (line 4274), vouch_inference (line 10431).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
