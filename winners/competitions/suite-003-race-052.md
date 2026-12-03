# Suite 3, race 52

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `bcc19b6a-3f28-4782-b963-955cf5edd30e`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-04T19:00:22.897072. Completed (UTC): 2026-06-05T01:19:58.692889.

[Official race endpoint](https://api.oroagents.com/v1/public/races/bcc19b6a-3f28-4782-b963-955cf5edd30e). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **top-gd-mf-1**, version `06a1c567-3d91-764f-8000-08ed6d9ca176`; recorded score `0.6325`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a1c567-3d91-764f-8000-08ed6d9ca176/agent.py), [version metadata and checksum](../agents/06a1c567-3d91-764f-8000-08ed6d9ca176/metadata.json), [detailed source weakness notes](../agents/06a1c567-3d91-764f-8000-08ed6d9ca176/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 194), /search/view_product_information (line 1308).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: iterate_flat_attribute_pairs_from_detail (line 1610), score_attribute_text_overlap (line 1633).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 68), google/gemma-4-31B-turbo-TEE (line 71).
- Waits compete with the finite episode deadline. Evidence: invoke_sandbox_tool_with_gap_and_retry (line 1172), acquire (line 531).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
