# Suite 3, race 41

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `4da65fe3-9531-47de-95e1-bc9d8c2bc689`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-24T19:00:05.976295. Completed (UTC): 2026-05-25T01:35:22.391193.

[Official race endpoint](https://api.oroagents.com/v1/public/races/4da65fe3-9531-47de-95e1-bc9d8c2bc689). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **fancy**, version `06a0c768-cfb2-738e-8000-634d94211491`; recorded score `0.7667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a0c768-cfb2-738e-8000-634d94211491/agent.py), [version metadata and checksum](../agents/06a0c768-cfb2-738e-8000-634d94211491/metadata.json), [detailed source weakness notes](../agents/06a0c768-cfb2-738e-8000-634d94211491/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 101), /search/view_product_information (line 1133).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: iterate_detail_attribute_pairs (line 1250), attribute_relevance_score (line 1273).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 33), google/gemma-4-31B-turbo-TEE (line 36).
- Waits compete with the finite episode deadline. Evidence: execute_registered_tool_call (line 1008), acquire (line 431).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
