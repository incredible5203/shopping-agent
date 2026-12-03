# Suite 3, race 10

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `ecfef001-6301-470a-8b52-61b94de82101`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-23T19:30:12.801660. Completed (UTC): 2026-04-24T03:13:17.731683.

[Official race endpoint](https://api.oroagents.com/v1/public/races/ecfef001-6301-470a-8b52-61b94de82101). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **v42-retry-1**, version `069ea676-5c3d-7b8a-8000-73054feb4ba6`; recorded score `0.7`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069ea676-5c3d-7b8a-8000-73054feb4ba6/agent.py), [version metadata and checksum](../agents/069ea676-5c3d-7b8a-8000-73054feb4ba6/metadata.json), [detailed source weakness notes](../agents/069ea676-5c3d-7b8a-8000-73054feb4ba6/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 597), /search/view_product_information (line 610).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: probe_max_prices (line 2827).
- Literal model choices create an availability dependency. Evidence: openai/gpt-oss-120b-TEE (line 57), Qwen/Qwen3-235B-A22B-Instruct-2507-TEE (line 61).
- Waits compete with the finite episode deadline. Evidence: safe_tool_call (line 542), acquire (line 512).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
