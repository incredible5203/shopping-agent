# Suite 3, race 74

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `78fa0d52-958f-47dc-9561-b3232f5a45b7`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-26T19:00:22.201177. Completed (UTC): 2026-06-27T03:44:30.759342.

[Official race endpoint](https://api.oroagents.com/v1/public/races/78fa0d52-958f-47dc-9561-b3232f5a45b7). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **coastline**, version `06a3d38f-6e69-7173-8000-07dddeeb0a9b`; recorded score `0.675`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a3d38f-6e69-7173-8000-07dddeeb0a9b/agent.py), [version metadata and checksum](../agents/06a3d38f-6e69-7173-8000-07dddeeb0a9b/metadata.json), [detailed source weakness notes](../agents/06a3d38f-6e69-7173-8000-07dddeeb0a9b/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 3363), /search/view_product_information (line 300).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _may_run_product_probe (line 188), _build_hyde_probe_query (line 191).
- Literal model choices create an availability dependency. Evidence: deepseek/deepseek-chat-v3.1 (line 65), deepseek/deepseek-chat-v3-0324 (line 65).
- Waits compete with the finite episode deadline. Evidence: _tool_retry_sleep (line 263), _respect_tool_gap (line 256).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
