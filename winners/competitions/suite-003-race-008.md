# Suite 3, race 8

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `08de574f-210b-45dc-a19b-fb453aebf303`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-21T19:00:28.386909. Completed (UTC): 2026-04-22T01:39:39.478440.

[Official race endpoint](https://api.oroagents.com/v1/public/races/08de574f-210b-45dc-a19b-fb453aebf303). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **favourite**, version `069e6519-bc0f-70e2-8000-1f164f5c1954`; recorded score `0.492`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069e6519-bc0f-70e2-8000-1f164f5c1954/agent.py), [version metadata and checksum](../agents/069e6519-bc0f-70e2-8000-1f164f5c1954/metadata.json), [detailed source weakness notes](../agents/069e6519-bc0f-70e2-8000-1f164f5c1954/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 420), /search/view_product_information (line 766).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 72), openai/gpt-oss-120b-TEE (line 75).
- Waits compete with the finite episode deadline. Evidence: _wait_for_oro_request_slot (line 317), safe_tool_call (line 374).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
