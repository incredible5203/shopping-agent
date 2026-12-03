# Suite 3, race 147

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `8235a942-3389-439e-96ae-b74d94521622`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-07T19:00:05.720143. Completed (UTC): 2026-09-08T04:15:06.966902.

[Official race endpoint](https://api.oroagents.com/v1/public/races/8235a942-3389-439e-96ae-b74d94521622). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **VALID**, version `06a9b0a9-3b07-7f8c-8000-a76e9af99510`; recorded score `0.45`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a9b0a9-3b07-7f8c-8000-a76e9af99510/agent.py), [version metadata and checksum](../agents/06a9b0a9-3b07-7f8c-8000-a76e9af99510/metadata.json), [detailed source weakness notes](../agents/06a9b0a9-3b07-7f8c-8000-a76e9af99510/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 251), /search/view_product_information (line 255).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 631), deepseek-ai/DeepSeek-V3.1-TEE (line 631).
- Waits compete with the finite episode deadline. Evidence: search (line 682), view (line 701).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: promptfy_price (line 788), add_tool_result (line 859).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
