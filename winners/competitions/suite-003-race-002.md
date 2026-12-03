# Suite 3, race 2

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `0773a856-0b65-40f9-b8f1-695e3758b797`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-15T19:07:57.473063. Completed (UTC): 2026-04-15T20:19:29.558914.

[Official race endpoint](https://api.oroagents.com/v1/public/races/0773a856-0b65-40f9-b8f1-695e3758b797). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **share**, version `069de80c-b656-7fad-8000-6a4972751f6b`; recorded score `0.533`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069de80c-b656-7fad-8000-6a4972751f6b/agent.py), [version metadata and checksum](../agents/069de80c-b656-7fad-8000-6a4972751f6b/metadata.json), [detailed source weakness notes](../agents/069de80c-b656-7fad-8000-6a4972751f6b/analysis.md).

Priority review surfaces from this exact source:

- Voucher-aware search floors fractional price bounds. Evidence: _max_total_price (line 463), _run_first_action (line 961).
- Same-shop voucher selection optimizes title overlap rather than feasible basket cost. Evidence: _shop_total_score (line 210), find_products_in_same_shop._rank_key (line 298).
- Direct service routes bind this version to the historical interface. Evidence: /search/view_product_information (line 148), /search/find_product (line 80).
- Voucher search widening overwrites independent per-product price constraints. Evidence: _run_first_action (line 970), _run_first_action (line 973).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
