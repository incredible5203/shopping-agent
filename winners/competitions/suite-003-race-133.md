# Suite 3, race 133

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `026bef75-3aed-448b-bf72-056ebe5472af`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-24T19:00:04.438882. Completed (UTC): 2026-08-25T03:13:43.162650.

[Official race endpoint](https://api.oroagents.com/v1/public/races/026bef75-3aed-448b-bf72-056ebe5472af). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Former TOP**, version `06a89d0f-7dc6-7296-8000-a70fb965a858`; recorded score `0.5945`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a89d0f-7dc6-7296-8000-a70fb965a858/agent.py), [version metadata and checksum](../agents/06a89d0f-7dc6-7296-8000-a70fb965a858/metadata.json), [detailed source weakness notes](../agents/06a89d0f-7dc6-7296-8000-a70fb965a858/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 2293), /search/view_product_information (line 2678).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: sample_wall_ns (line 345), essence_alt_quiet_probe (line 382).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 4034), moonshotai/Kimi-K2.5-TEE (line 4034).
- Waits compete with the finite episode deadline. Evidence: charge_during_96f182 (line 1028), cruise_core_a07b86 (line 2571).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
