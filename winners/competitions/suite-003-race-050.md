# Suite 3, race 50

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `41d3e49f-cedb-43f4-890c-94454d1eba5f`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-02T19:00:15.087169. Completed (UTC): 2026-06-03T01:26:54.000484.

[Official race endpoint](https://api.oroagents.com/v1/public/races/41d3e49f-cedb-43f4-890c-94454d1eba5f). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **K**, version `06a1d609-62ac-7093-8000-f6ee1f487cdb`; recorded score `0.6167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a1d609-62ac-7093-8000-f6ee1f487cdb/agent.py), [version metadata and checksum](../agents/06a1d609-62ac-7093-8000-f6ee1f487cdb/metadata.json), [detailed source weakness notes](../agents/06a1d609-62ac-7093-8000-f6ee1f487cdb/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 98), /search/view_product_information (line 952).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: iterate_flat_attribute_pairs_from_detail (line 1440), score_attribute_text_overlap (line 1479).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 19), google/gemma-4-31B-turbo-TEE (line 19).
- Waits compete with the finite episode deadline. Evidence: invoke_sandbox_tool_with_gap_and_retry (line 737), acquire (line 244).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
