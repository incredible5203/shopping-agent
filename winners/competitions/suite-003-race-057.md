# Suite 3, race 57

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `313cf4ba-411f-4dda-be61-7a48c0338bea`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-09T19:00:27.213067. Completed (UTC): 2026-06-10T00:39:57.195304.

[Official race endpoint](https://api.oroagents.com/v1/public/races/313cf4ba-411f-4dda-be61-7a48c0338bea). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **creating**, version `06a27fdc-7ec1-78bd-8000-750e05d065a9`; recorded score `0.6`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a27fdc-7ec1-78bd-8000-750e05d065a9/agent.py), [version metadata and checksum](../agents/06a27fdc-7ec1-78bd-8000-750e05d065a9/metadata.json), [detailed source weakness notes](../agents/06a27fdc-7ec1-78bd-8000-750e05d065a9/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 76), /search/view_product_information (line 4492).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: P_iterate_flat_attribute_pairs_from_detail (line 853), P_score_attribute_text_overlap (line 876).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 36), google/gemma-4-31B-turbo-TEE (line 36).
- Waits compete with the finite episode deadline. Evidence: P_invoke_sandbox_tool_with_gap_and_retry (line 490), S__facker_invoke_tool (line 3871).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
