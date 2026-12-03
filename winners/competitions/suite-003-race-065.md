# Suite 3, race 65

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `55aeb103-5626-479d-a273-d371b00d8207`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-17T19:00:23.575009. Completed (UTC): 2026-06-18T02:37:08.723570.

[Official race endpoint](https://api.oroagents.com/v1/public/races/55aeb103-5626-479d-a273-d371b00d8207). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **sharp**, version `06a32a3b-32d8-7aa7-8000-0126ace3bfb7`; recorded score `0.6`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a32a3b-32d8-7aa7-8000-0126ace3bfb7/agent.py), [version metadata and checksum](../agents/06a32a3b-32d8-7aa7-8000-0126ace3bfb7/metadata.json), [detailed source weakness notes](../agents/06a32a3b-32d8-7aa7-8000-0126ace3bfb7/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 59), /search/view_product_information (line 518).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: p_iterate_flat_attribute_pairs_from_detail (line 633), p_score_attribute_text_overlap (line 656).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 20), google/gemma-4-31B-turbo-TEE (line 20).
- Waits compete with the finite episode deadline. Evidence: p_invoke_sandbox_tool_with_gap_and_retry (line 421), acquire (line 158).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
