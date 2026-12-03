# Suite 3, race 111

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `4d8396dc-b014-481c-9c2f-3087d124a16b`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-02T19:00:11.725248. Completed (UTC): 2026-08-03T02:20:18.146411.

[Official race endpoint](https://api.oroagents.com/v1/public/races/4d8396dc-b014-481c-9c2f-3087d124a16b). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **King Boy**, version `06a6c694-f3c1-7d68-8000-9ecb89b52df6`; recorded score `0.5056`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a6c694-f3c1-7d68-8000-9ecb89b52df6/agent.py), [version metadata and checksum](../agents/06a6c694-f3c1-7d68-8000-9ecb89b52df6/metadata.json), [detailed source weakness notes](../agents/06a6c694-f3c1-7d68-8000-9ecb89b52df6/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/view_product_information (line 57), /search/find_product (line 6792).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_key_bonus (line 1974), attr_line_ok (line 1989).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 782), moonshotai/Kimi-K2.5-TEE (line 782).
- Waits compete with the finite episode deadline. Evidence: view_products (line 986), find_products (line 4316).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
