# Suite 3, race 51

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `f2b78c28-6d28-454d-9e63-49cbca7e8096`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-03T19:00:05.336848. Completed (UTC): 2026-06-04T01:17:37.006277.

[Official race endpoint](https://api.oroagents.com/v1/public/races/f2b78c28-6d28-454d-9e63-49cbca7e8096). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **blackInsect**, version `06a1f1bb-c928-7845-8000-cb2253d1e5f1`; recorded score `0.6334`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a1f1bb-c928-7845-8000-cb2253d1e5f1/agent.py), [version metadata and checksum](../agents/06a1f1bb-c928-7845-8000-cb2253d1e5f1/metadata.json), [detailed source weakness notes](../agents/06a1f1bb-c928-7845-8000-cb2253d1e5f1/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/view_product_information (line 3819), /search/find_product (line 4655).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: pipeProbeDeadlineOk (line 383), voucherKnapsackMeetsAttributeFloor (line 570).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 193), deepseek-ai/DeepSeek-V3-0324-TEE (line 193).
- Waits compete with the finite episode deadline. Evidence: netInferRespectMinGap (line 1959), netWaitCatalogRateSlot (line 2068).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
