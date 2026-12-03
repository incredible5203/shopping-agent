# Suite 3, race 23

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `b1bebe6e-bd74-48a2-b5a4-b7e4568d7d9a`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-06T19:00:19.372590. Completed (UTC): 2026-05-07T03:44:56.538794.

[Official race endpoint](https://api.oroagents.com/v1/public/races/b1bebe6e-bd74-48a2-b5a4-b7e4568d7d9a). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **bot**, version `069fac7e-ac6f-7830-8000-895168e68fa2`; recorded score `0.783`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069fac7e-ac6f-7830-8000-895168e68fa2/agent.py), [version metadata and checksum](../agents/069fac7e-ac6f-7830-8000-895168e68fa2/metadata.json), [detailed source weakness notes](../agents/069fac7e-ac6f-7830-8000-895168e68fa2/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 1718), /search/view_product_information (line 761).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __getattr__ (line 197), attribute_coverage_ratio (line 946).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 255), deepseek-ai/DeepSeek-V3.1-TEE (line 256).
- Waits compete with the finite episode deadline. Evidence: wait_for_api_window (line 657), dispatch_tool_with_backoff (line 666).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
