# Suite 3, race 83

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `f967aaaf-9642-4511-b34f-0f4ac66c6267`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-05T19:00:16.839387. Completed (UTC): 2026-07-06T02:15:10.763674.

[Official race endpoint](https://api.oroagents.com/v1/public/races/f967aaaf-9642-4511-b34f-0f4ac66c6267). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **SOSO**, version `06a4a818-fc43-7680-8000-ca4e21a3f444`; recorded score `0.775`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a4a818-fc43-7680-8000-ca4e21a3f444/agent.py), [version metadata and checksum](../agents/06a4a818-fc43-7680-8000-ca4e21a3f444/metadata.json), [detailed source weakness notes](../agents/06a4a818-fc43-7680-8000-ca4e21a3f444/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 1282), /search/view_product_information (line 1287).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: evolve_alt_quiet_probe (line 47), climb_alt_probe_product (line 653).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 1106), deepseek-ai/DeepSeek-V3-0324-TEE (line 1108).
- Waits compete with the finite episode deadline. Evidence: evoke_invoke_registered_sandbox_tool_with_retry (line 533), genuine_call_api (line 980).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
