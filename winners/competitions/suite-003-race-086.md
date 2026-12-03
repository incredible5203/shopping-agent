# Suite 3, race 86

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `8bb552ae-cc1d-441a-87a1-f8c28103c94f`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-08T19:00:04.014533. Completed (UTC): 2026-07-09T04:47:42.643667.

[Official race endpoint](https://api.oroagents.com/v1/public/races/8bb552ae-cc1d-441a-87a1-f8c28103c94f). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **my wife**, version `06a49d49-12bf-7f86-8000-377bdceb86c5`; recorded score `0.6556`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a49d49-12bf-7f86-8000-377bdceb86c5/agent.py), [version metadata and checksum](../agents/06a49d49-12bf-7f86-8000-377bdceb86c5/metadata.json), [detailed source weakness notes](../agents/06a49d49-12bf-7f86-8000-377bdceb86c5/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 30), /search/view_product_information (line 36).
- Literal model choices create an availability dependency. Evidence: Qwen/Qwen3.5-397B-A17B-TEE (line 1051), deepseek-ai/DeepSeek-V3.2-TEE (line 1053).
- Waits compete with the finite episode deadline. Evidence: T__respect_tool_gap (line 3653), acquire (line 3701).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: T__log_pipeline_event (line 3647), promptfy_price (line 1498).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
