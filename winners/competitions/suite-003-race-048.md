# Suite 3, race 48

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `7ed49bfd-4a46-445b-8e11-e28325bdddd4`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-31T19:00:01.546246. Completed (UTC): 2026-06-01T01:47:45.425794.

[Official race endpoint](https://api.oroagents.com/v1/public/races/7ed49bfd-4a46-445b-8e11-e28325bdddd4). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **WWAR**, version `06a1c647-f458-7b32-8000-2cb9791f18c1`; recorded score `0.5`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a1c647-f458-7b32-8000-2cb9791f18c1/agent.py), [version metadata and checksum](../agents/06a1c647-f458-7b32-8000-2cb9791f18c1/metadata.json), [detailed source weakness notes](../agents/06a1c647-f458-7b32-8000-2cb9791f18c1/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 1137), /search/view_product_information (line 1862).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _cobalt_score_detail_attr_values (line 590), _cobalt_score_query_attr_tokens (line 627).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 114), deepseek-ai/DeepSeek-V3-0324-TEE (line 114).
- Waits compete with the finite episode deadline. Evidence: _cobalt_net_infer_respect_min_gap (line 1134), _cobalt_net_wait_catalog_rate_slot (line 1197).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
