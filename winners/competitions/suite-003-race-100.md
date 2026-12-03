# Suite 3, race 100

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `50a3a1a8-e747-4eff-a422-494ce18ce2ed`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-22T19:00:13.584107. Completed (UTC): 2026-07-23T03:24:22.407665.

[Official race endpoint](https://api.oroagents.com/v1/public/races/50a3a1a8-e747-4eff-a422-494ce18ce2ed). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **ELON**, version `06a60af0-e598-754a-8000-f58efc9e6766`; recorded score `0.85`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a60af0-e598-754a-8000-f58efc9e6766/agent.py), [version metadata and checksum](../agents/06a60af0-e598-754a-8000-f58efc9e6766/metadata.json), [detailed source weakness notes](../agents/06a60af0-e598-754a-8000-f58efc9e6766/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 1979), /search/view_product_information (line 1984).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: coral_alt_quiet_probe (line 43), human_alt_probe_product (line 647).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 1834), deepseek-ai/DeepSeek-V3-0324-TEE (line 1834).
- Waits compete with the finite episode deadline. Evidence: have_aware_ae5010 (line 539), hurry_dice_c1313b (line 1742).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
