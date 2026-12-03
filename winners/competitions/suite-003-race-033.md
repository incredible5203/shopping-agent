# Suite 3, race 33

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `31378717-efd6-4c9e-8578-7c84b0c6e40c`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-16T19:00:16.426679. Completed (UTC): 2026-05-17T00:56:21.822980.

[Official race endpoint](https://api.oroagents.com/v1/public/races/31378717-efd6-4c9e-8578-7c84b0c6e40c). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **23175**, version `06a0747c-a978-72bf-8000-883713771006`; recorded score `0.7167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a0747c-a978-72bf-8000-883713771006/agent.py), [version metadata and checksum](../agents/06a0747c-a978-72bf-8000-883713771006/metadata.json), [detailed source weakness notes](../agents/06a0747c-a978-72bf-8000-883713771006/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 128), /search/view_product_information (line 709).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_score (line 873), _case_attr_score (line 888).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 31), deepseek-ai/DeepSeek-V3-0324-TEE (line 33).
- Waits compete with the finite episode deadline. Evidence: _call_api (line 478), acquire (line 399).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
