# Suite 3, race 96

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `df7f11e2-7611-4a06-9275-e0831388e5a4`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-18T19:00:05.795310. Completed (UTC): 2026-07-19T02:32:31.544678.

[Official race endpoint](https://api.oroagents.com/v1/public/races/df7f11e2-7611-4a06-9275-e0831388e5a4). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **green_oro**, version `06a5b0f2-b93a-7e15-8000-d50b3232beee`; recorded score `0.8`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a5b0f2-b93a-7e15-8000-d50b3232beee/agent.py), [version metadata and checksum](../agents/06a5b0f2-b93a-7e15-8000-d50b3232beee/metadata.json), [detailed source weakness notes](../agents/06a5b0f2-b93a-7e15-8000-d50b3232beee/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 32), /search/view_product_information (line 36).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_key_bonus (line 2391), attr_line_ok (line 2403).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 682), moonshotai/Kimi-K2.5-TEE (line 682).
- Waits compete with the finite episode deadline. Evidence: find_products (line 806), view_products (line 826).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
