# Suite 3, race 16

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `5e185181-9636-412a-8226-2790233b82d1`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-29T19:00:22.638567. Completed (UTC): 2026-04-30T04:37:34.639748.

[Official race endpoint](https://api.oroagents.com/v1/public/races/5e185181-9636-412a-8226-2790233b82d1). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **twin**, version `069e1ea9-b0ec-7bc6-8000-42793d655466`; recorded score `0.635`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069e1ea9-b0ec-7bc6-8000-42793d655466/agent.py), [version metadata and checksum](../agents/069e1ea9-b0ec-7bc6-8000-42793d655466/metadata.json), [detailed source weakness notes](../agents/069e1ea9-b0ec-7bc6-8000-42793d655466/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 827), /search/view_product_information (line 136).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 180), openai/gpt-oss-120b-TEE (line 183).
- Waits compete with the finite episode deadline. Evidence: wait (line 69), call (line 89).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
