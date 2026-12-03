# Suite 3, race 42

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `e6e0e5be-bd0c-41b6-964c-0b0330468584`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-25T19:00:16.275775. Completed (UTC): 2026-05-26T01:33:09.983328.

[Official race endpoint](https://api.oroagents.com/v1/public/races/e6e0e5be-bd0c-41b6-964c-0b0330468584). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Admin**, version `06a11df8-f9a5-75ee-8000-fa3271e7bb16`; recorded score `0.7834`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a11df8-f9a5-75ee-8000-fa3271e7bb16/agent.py), [version metadata and checksum](../agents/06a11df8-f9a5-75ee-8000-fa3271e7bb16/metadata.json), [detailed source weakness notes](../agents/06a11df8-f9a5-75ee-8000-fa3271e7bb16/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 138), /search/view_product_information (line 946).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_score (line 1162), _case_attr_score (line 1177).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 31), deepseek-ai/DeepSeek-V3-0324-TEE (line 33).
- Waits compete with the finite episode deadline. Evidence: _enforce_min_gap (line 480), acquire (line 396).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
