# Suite 3, race 7

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `3d3dfec5-88d2-4700-9820-388e16d65fd5`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-20T19:00:26.308574. Completed (UTC): 2026-04-21T03:03:50.070517.

[Official race endpoint](https://api.oroagents.com/v1/public/races/3d3dfec5-88d2-4700-9820-388e16d65fd5). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **approving**, version `069e5ce0-cd20-7c5f-8000-e66d5ce95547`; recorded score `0.588`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069e5ce0-cd20-7c5f-8000-e66d5ce95547/agent.py), [version metadata and checksum](../agents/069e5ce0-cd20-7c5f-8000-e66d5ce95547/metadata.json), [detailed source weakness notes](../agents/069e5ce0-cd20-7c5f-8000-e66d5ce95547/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 324), /search/view_product_information (line 957).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 48), openai/gpt-oss-120b-TEE (line 50).
- Waits compete with the finite episode deadline. Evidence: _wait_for_oro_request_slot (line 268), safe_tool_call (line 280).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
