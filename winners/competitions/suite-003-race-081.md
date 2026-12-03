# Suite 3, race 81

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `88cce6dd-b0ad-4a34-ae1b-f728e32e3b96`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-03T19:00:06.332448. Completed (UTC): 2026-07-04T03:50:24.215300.

[Official race endpoint](https://api.oroagents.com/v1/public/races/88cce6dd-b0ad-4a34-ae1b-f728e32e3b96). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **KKK**, version `06a473b2-f4cb-770b-8000-bca4989d6915`; recorded score `0.6167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a473b2-f4cb-770b-8000-bca4989d6915/agent.py), [version metadata and checksum](../agents/06a473b2-f4cb-770b-8000-bca4989d6915/metadata.json), [detailed source weakness notes](../agents/06a473b2-f4cb-770b-8000-bca4989d6915/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 24), /search/view_product_information (line 28).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 1027), moonshotai/Kimi-K2.5-TEE (line 1027).
- Waits compete with the finite episode deadline. Evidence: find_products (line 1133), view_products (line 1159).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: promptfy_price (line 1435), promptfy_price (line 3949).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
