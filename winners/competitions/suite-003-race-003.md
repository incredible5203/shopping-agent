# Suite 3, race 3

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `8f512406-fc54-4eed-9ec7-ac3c3a44c0cf`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-16T19:03:07.088581. Completed (UTC): 2026-04-17T00:22:08.634593.

[Official race endpoint](https://api.oroagents.com/v1/public/races/8f512406-fc54-4eed-9ec7-ac3c3a44c0cf). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Sage**, version `069e0b11-9f0d-7bc2-8000-bbad5550ae16`; recorded score `0.55`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069e0b11-9f0d-7bc2-8000-bbad5550ae16/agent.py), [version metadata and checksum](../agents/069e0b11-9f0d-7bc2-8000-bbad5550ae16/metadata.json), [detailed source weakness notes](../agents/069e0b11-9f0d-7bc2-8000-bbad5550ae16/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 462), /search/view_product_information (line 779).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 52), openai/gpt-oss-120b-TEE (line 54).
- Waits compete with the finite episode deadline. Evidence: _wait_for_oro_request_slot (line 400), safe_tool_call (line 414).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
