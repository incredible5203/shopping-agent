# Suite 3, race 139

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `4bead02b-c136-438c-89a0-dc96ea4ad593`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-30T19:00:15.162980. Completed (UTC): 2026-08-31T06:06:34.925768.

[Official race endpoint](https://api.oroagents.com/v1/public/races/4bead02b-c136-438c-89a0-dc96ea4ad593). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **power**, version `06a81dcd-2ce8-7259-8000-2b8a1478efa3`; recorded score `0.6945`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a81dcd-2ce8-7259-8000-2b8a1478efa3/agent.py), [version metadata and checksum](../agents/06a81dcd-2ce8-7259-8000-2b8a1478efa3/metadata.json), [detailed source weakness notes](../agents/06a81dcd-2ce8-7259-8000-2b8a1478efa3/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 46), /search/view_product_information (line 50).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_key_bonus (line 8389), attr_line_ok (line 8407).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 165), Qwen/Qwen3.5-397B-A17B-TEE (line 165).
- Waits compete with the finite episode deadline. Evidence: find_products (line 1251), view_products (line 1280).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
