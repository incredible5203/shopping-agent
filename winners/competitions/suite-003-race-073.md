# Suite 3, race 73

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `fcc8b591-b209-42b9-b9d2-c2e76e8ecc7f`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-25T19:00:10.278642. Completed (UTC): 2026-06-26T03:00:26.224350.

[Official race endpoint](https://api.oroagents.com/v1/public/races/fcc8b591-b209-42b9-b9d2-c2e76e8ecc7f). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **tower**, version `06a3973d-57d7-7889-8000-46c49b292553`; recorded score `0.7167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a3973d-57d7-7889-8000-46c49b292553/agent.py), [version metadata and checksum](../agents/06a3973d-57d7-7889-8000-46c49b292553/metadata.json), [detailed source weakness notes](../agents/06a3973d-57d7-7889-8000-46c49b292553/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 89), /search/view_product_information (line 728).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: p_build_inference_profile_matrix (line 22), p_iterate_flat_attribute_pairs_from_detail (line 898).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 18), google/gemma-4-31B-turbo-TEE (line 18).
- Waits compete with the finite episode deadline. Evidence: V_V_invoke_sandbox_tool_with_gap_and_retry (line 7795), _attempt_claim (line 201).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
