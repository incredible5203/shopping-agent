# Suite 3, race 119

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `2405f841-791a-46be-a42b-ee256fa63d17`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-10T19:00:04.771095. Completed (UTC): 2026-08-11T03:21:55.917125.

[Official race endpoint](https://api.oroagents.com/v1/public/races/2405f841-791a-46be-a42b-ee256fa63d17). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Loopler**, version `06a736bb-f9e7-77ce-8000-ed265f1b2dd6`; recorded score `0.5111`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a736bb-f9e7-77ce-8000-ed265f1b2dd6/agent.py), [version metadata and checksum](../agents/06a736bb-f9e7-77ce-8000-ed265f1b2dd6/metadata.json), [detailed source weakness notes](../agents/06a736bb-f9e7-77ce-8000-ed265f1b2dd6/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 32), /search/view_product_information (line 1276).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: LIFE881_iterate_detail_attribute_pairs (line 678), LIFE881_attribute_relevance_score (line 701).
- Literal model choices create an availability dependency. Evidence: deepseek/deepseek-v3.2 (line 13), google/gemma-4-31b-it (line 13).
- Waits compete with the finite episode deadline. Evidence: LIFE881_execute_registered_tool_call (line 449), acquire (line 127).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
