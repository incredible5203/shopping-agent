# Suite 3, race 104

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `75132446-8b6e-463e-a554-41b7ffa3e1a8`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-26T19:00:09.119221. Completed (UTC): 2026-07-27T05:11:30.534691.

[Official race endpoint](https://api.oroagents.com/v1/public/races/75132446-8b6e-463e-a554-41b7ffa3e1a8). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **toporo**, version `06a63b16-bf9e-7f05-8000-e4e57df14e4c`; recorded score `0.7667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a63b16-bf9e-7f05-8000-e4e57df14e4c/agent.py), [version metadata and checksum](../agents/06a63b16-bf9e-7f05-8000-e4e57df14e4c/metadata.json), [detailed source weakness notes](../agents/06a63b16-bf9e-7f05-8000-e4e57df14e4c/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 4000), /search/view_product_information (line 4005).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 834), moonshotai/Kimi-K2.5-TEE (line 834).
- Waits compete with the finite episode deadline. Evidence: find_products (line 1037), view_products (line 1065).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: module configuration (line 11358), _ens_cap_proxy (line 20522).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
