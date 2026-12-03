# Suite 3, race 62

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `1f7fbb95-4b3b-45b3-8393-58b27c3dd8e3`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-14T19:00:28.075044. Completed (UTC): 2026-06-15T04:24:24.497839.

[Official race endpoint](https://api.oroagents.com/v1/public/races/1f7fbb95-4b3b-45b3-8393-58b27c3dd8e3). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **puma**, version `06a2d8fb-04a5-7a7e-8000-e760b16aa6b5`; recorded score `0.7667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a2d8fb-04a5-7a7e-8000-e760b16aa6b5/agent.py), [version metadata and checksum](../agents/06a2d8fb-04a5-7a7e-8000-e760b16aa6b5/metadata.json), [detailed source weakness notes](../agents/06a2d8fb-04a5-7a7e-8000-e760b16aa6b5/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 64), /search/view_product_information (line 5599).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: P_p_iterate_flat_attribute_pairs_from_detail (line 703), P_p_score_attribute_text_overlap (line 726).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 22), google/gemma-4-31B-turbo-TEE (line 22).
- Waits compete with the finite episode deadline. Evidence: V_agent_main (line 8835), P_p_invoke_sandbox_tool_with_gap_and_retry (line 410).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
