# Suite 3, race 64

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `ee685194-5fd5-44f1-a7ea-ab1c52f30757`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-16T19:00:17.537582. Completed (UTC): 2026-06-17T03:36:58.719602.

[Official race endpoint](https://api.oroagents.com/v1/public/races/ee685194-5fd5-44f1-a7ea-ab1c52f30757). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **deep_blue**, version `06a3191e-16dc-72f4-8000-edd29bcc0347`; recorded score `0.7167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a3191e-16dc-72f4-8000-edd29bcc0347/agent.py), [version metadata and checksum](../agents/06a3191e-16dc-72f4-8000-edd29bcc0347/metadata.json), [detailed source weakness notes](../agents/06a3191e-16dc-72f4-8000-edd29bcc0347/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 28), /search/view_product_information (line 546).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _alt_deep_probe (line 113), productProbeTimeOk (line 1481).
- Literal model choices create an availability dependency. Evidence: google/gemma-4-31B-turbo-TEE (line 7184), deepseek-ai/DeepSeek-V3.1-TEE (line 7185).
- Waits compete with the finite episode deadline. Evidence: callApi (line 385), voucherCallApi (line 4312).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
