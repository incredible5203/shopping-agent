# Suite 3, race 112

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `f4925301-8d9e-4d62-b691-527500c358d4`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-03T19:00:05.267804. Completed (UTC): 2026-08-04T03:06:01.176398.

[Official race endpoint](https://api.oroagents.com/v1/public/races/f4925301-8d9e-4d62-b691-527500c358d4). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **YSL**, version `06a6df7d-9f03-76d7-8000-517eb55eaf6c`; recorded score `0.4778`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a6df7d-9f03-76d7-8000-517eb55eaf6c/agent.py), [version metadata and checksum](../agents/06a6df7d-9f03-76d7-8000-517eb55eaf6c/metadata.json), [detailed source weakness notes](../agents/06a6df7d-9f03-76d7-8000-517eb55eaf6c/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 30), /search/view_product_information (line 35).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_key_bonus (line 6640), attr_line_ok (line 6658).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 654), Qwen/Qwen3.5-397B-A17B-TEE (line 654).
- Waits compete with the finite episode deadline. Evidence: find_products (line 766), view_products (line 790).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
