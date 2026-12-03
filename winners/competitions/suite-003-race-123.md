# Suite 3, race 123

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `cb7c1223-0d8a-405f-8fd0-ac410aacfd18`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-14T19:00:10.946948. Completed (UTC): 2026-08-15T02:54:34.447133.

[Official race endpoint](https://api.oroagents.com/v1/public/races/cb7c1223-0d8a-405f-8fd0-ac410aacfd18). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Bno8**, version `06a76dac-74eb-74d6-8000-c871e4c55d49`; recorded score `0.4778`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a76dac-74eb-74d6-8000-c871e4c55d49/agent.py), [version metadata and checksum](../agents/06a76dac-74eb-74d6-8000-c871e4c55d49/metadata.json), [detailed source weakness notes](../agents/06a76dac-74eb-74d6-8000-c871e4c55d49/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 1842), /search/view_product_information (line 2227).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: essence_alt_quiet_probe (line 45), dial_alt_probe_product (line 693).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 3592), moonshotai/Kimi-K2.5-TEE (line 3592).
- Waits compete with the finite episode deadline. Evidence: charge_during_96f182 (line 577), cruise_core_a07b86 (line 2120).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
