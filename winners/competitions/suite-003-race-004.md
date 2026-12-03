# Suite 3, race 4

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `9021bbcd-d857-4f46-acf2-7b8d501730d5`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-17T19:00:19.943461. Completed (UTC): 2026-04-18T02:15:13.249049.

[Official race endpoint](https://api.oroagents.com/v1/public/races/9021bbcd-d857-4f46-acf2-7b8d501730d5). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **tear**, version `069e2502-bf40-7dca-8000-6c5dc699e8cb`; recorded score `0.616`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069e2502-bf40-7dca-8000-6c5dc699e8cb/agent.py), [version metadata and checksum](../agents/069e2502-bf40-7dca-8000-6c5dc699e8cb/metadata.json), [detailed source weakness notes](../agents/069e2502-bf40-7dca-8000-6c5dc699e8cb/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 322), /search/view_product_information (line 1039).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 50), openai/gpt-oss-120b-TEE (line 53).
- Waits compete with the finite episode deadline. Evidence: _wait_for_oro_request_slot (line 260), safe_tool_call (line 274).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
