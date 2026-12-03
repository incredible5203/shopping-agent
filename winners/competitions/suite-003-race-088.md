# Suite 3, race 88

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `09b69a45-9c1b-4925-ab98-efe860276096`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-10T19:00:11.432811. Completed (UTC): 2026-07-11T03:25:11.092121.

[Official race endpoint](https://api.oroagents.com/v1/public/races/09b69a45-9c1b-4925-ab98-efe860276096). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **SOSO**, version `06a50db5-ab1c-7ee5-8000-7e818765d5ef`; recorded score `0.6834`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a50db5-ab1c-7ee5-8000-7e818765d5ef/agent.py), [version metadata and checksum](../agents/06a50db5-ab1c-7ee5-8000-7e818765d5ef/metadata.json), [detailed source weakness notes](../agents/06a50db5-ab1c-7ee5-8000-7e818765d5ef/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 1145), /search/view_product_information (line 1544).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: define_alt_quiet_probe (line 41), dream_alt_probe_product (line 775).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 1558), deepseek-ai/DeepSeek-V3-0324-TEE (line 1560).
- Waits compete with the finite episode deadline. Evidence: dwarf_invoke_registered_sandbox_tool_with_retry (line 655), alpha_acquire (line 1284).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
