# Suite 3, race 115

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `b19ab15f-8849-479f-8130-0a54abc3112e`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-06T19:00:18.391388. Completed (UTC): 2026-08-07T03:10:21.014141.

[Official race endpoint](https://api.oroagents.com/v1/public/races/b19ab15f-8849-479f-8130-0a54abc3112e). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Bno8**, version `06a70820-fcd6-7e61-8000-8d4fe11e6e3a`; recorded score `0.4445`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a70820-fcd6-7e61-8000-8d4fe11e6e3a/agent.py), [version metadata and checksum](../agents/06a70820-fcd6-7e61-8000-8d4fe11e6e3a/metadata.json), [detailed source weakness notes](../agents/06a70820-fcd6-7e61-8000-8d4fe11e6e3a/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 1842), /search/view_product_information (line 2227).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: essence_alt_quiet_probe (line 45), dial_alt_probe_product (line 693).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 3592), moonshotai/Kimi-K2.5-TEE (line 3592).
- Waits compete with the finite episode deadline. Evidence: charge_during_96f182 (line 577), cruise_core_a07b86 (line 2120).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
