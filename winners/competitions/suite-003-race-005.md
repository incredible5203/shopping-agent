# Suite 3, race 5

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `e8fc8c09-58c0-4630-a618-e9de3ad43baf`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-18T19:00:17.439347. Completed (UTC): 2026-04-19T02:43:12.899250.

[Official race endpoint](https://api.oroagents.com/v1/public/races/e8fc8c09-58c0-4630-a618-e9de3ad43baf). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **ten**, version `069e236d-47a1-720c-8000-f5b7e4a604f2`; recorded score `0.642`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069e236d-47a1-720c-8000-f5b7e4a604f2/agent.py), [version metadata and checksum](../agents/069e236d-47a1-720c-8000-f5b7e4a604f2/metadata.json), [detailed source weakness notes](../agents/069e236d-47a1-720c-8000-f5b7e4a604f2/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 497), /search/view_product_information (line 450).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 42), openai/gpt-oss-120b-TEE (line 46).
- Waits compete with the finite episode deadline. Evidence: await_slot (line 380), call (line 390).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
