# Suite 3, race 58

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `e0bbe717-0cb0-4851-89ce-1ca0236d74e2`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-10T19:00:02.544496. Completed (UTC): 2026-06-11T01:18:44.955344.

[Official race endpoint](https://api.oroagents.com/v1/public/races/e0bbe717-0cb0-4851-89ce-1ca0236d74e2). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Golden**, version `06a29092-cca1-7151-8000-1bcfa2bbc760`; recorded score `0.5667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a29092-cca1-7151-8000-1bcfa2bbc760/agent.py), [version metadata and checksum](../agents/06a29092-cca1-7151-8000-1bcfa2bbc760/metadata.json), [detailed source weakness notes](../agents/06a29092-cca1-7151-8000-1bcfa2bbc760/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 54), /search/view_product_information (line 570).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: P__attr_score (line 701), P__case_attr_score (line 715).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 24), deepseek-ai/DeepSeek-V3-0324-TEE (line 24).
- Waits compete with the finite episode deadline. Evidence: V_execute_registered_tool_call (line 8323), acquire (line 248).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
