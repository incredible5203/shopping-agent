# Suite 3, race 106

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `6eb347d9-56b1-4507-bb3a-7f7d619c962a`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-28T19:00:28.460749. Completed (UTC): 2026-07-29T03:22:25.872665.

[Official race endpoint](https://api.oroagents.com/v1/public/races/6eb347d9-56b1-4507-bb3a-7f7d619c962a). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Lovelystar**, version `06a65fc6-9d95-754b-8000-60829d7bba27`; recorded score `0.7222`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a65fc6-9d95-754b-8000-60829d7bba27/agent.py), [version metadata and checksum](../agents/06a65fc6-9d95-754b-8000-60829d7bba27/metadata.json), [detailed source weakness notes](../agents/06a65fc6-9d95-754b-8000-60829d7bba27/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 3353), /search/view_product_information (line 3359).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_key_bonus (line 10436), attr_line_ok (line 10451).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 155), moonshotai/Kimi-K2.5-TEE (line 155).
- Waits compete with the finite episode deadline. Evidence: find_products (line 1155), view_products (line 1183).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
