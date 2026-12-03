# Suite 3, race 1

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `7cf78666-d094-4797-adf9-8e98c632335f`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-14T19:00:11.750437. Completed (UTC): 2026-04-15T02:26:41.322865.

[Official race endpoint](https://api.oroagents.com/v1/public/races/7cf78666-d094-4797-adf9-8e98c632335f). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Key**, version `069de7e9-5022-7c49-8000-01324237f12d`; recorded score `0.55`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069de7e9-5022-7c49-8000-01324237f12d/agent.py), [version metadata and checksum](../agents/069de7e9-5022-7c49-8000-01324237f12d/metadata.json), [detailed source weakness notes](../agents/069de7e9-5022-7c49-8000-01324237f12d/analysis.md).

Priority review surfaces from this exact source:

- Product matching can erase an explicit attribute conflict. Evidence: check_product_match (line 188), check_product_match (line 202).
- Same-shop discovery silently relaxes mandatory filters. Evidence: _find_product_rows_for_same_shop_spec (line 247), _find_product_rows_for_same_shop_spec (line 257).
- Emergency finalization confuses observed candidates with a verified solution. Evidence: _note_pids (line 660), _dispatch_tools (line 860).
- Direct service routes bind this version to the historical interface. Evidence: /search/view_product_information (line 171), /search/find_product (line 103).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
