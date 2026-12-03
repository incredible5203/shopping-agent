# Suite 3, race 63

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `4b4d4431-01b4-4dbe-aabd-d30255b9967e`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-15T19:00:14.892104. Completed (UTC): 2026-06-16T03:30:12.361968.

[Official race endpoint](https://api.oroagents.com/v1/public/races/4b4d4431-01b4-4dbe-aabd-d30255b9967e). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **astral**, version `06a30448-95a3-7e3b-8000-dcde6508d5db`; recorded score `0.6167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a30448-95a3-7e3b-8000-dcde6508d5db/agent.py), [version metadata and checksum](../agents/06a30448-95a3-7e3b-8000-dcde6508d5db/metadata.json), [detailed source weakness notes](../agents/06a30448-95a3-7e3b-8000-dcde6508d5db/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 68), /search/view_product_information (line 6731).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: P_snip_cobalt_score_detail_attr_values (line 1306), P_snip_cobalt_score_query_attr_tokens (line 1393).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 6597), deepseek/deepseek-v3.2 (line 6601).
- Waits compete with the finite episode deadline. Evidence: P_snip_cobalt_net_infer_respect_min_gap (line 2156), P_snip_cobalt_net_wait_catalog_rate_slot (line 2308).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
