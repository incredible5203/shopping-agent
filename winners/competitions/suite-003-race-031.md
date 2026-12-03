# Suite 3, race 31

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `982e97ce-6c26-499f-be13-109cb8c9fb84`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-14T19:00:21.852868. Completed (UTC): 2026-05-15T01:00:49.105570.

[Official race endpoint](https://api.oroagents.com/v1/public/races/982e97ce-6c26-499f-be13-109cb8c9fb84). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Kan**, version `069faf1a-fe22-7f9c-8000-9499da048d42`; recorded score `0.7`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069faf1a-fe22-7f9c-8000-9499da048d42/agent.py), [version metadata and checksum](../agents/069faf1a-fe22-7f9c-8000-9499da048d42/metadata.json), [detailed source weakness notes](../agents/069faf1a-fe22-7f9c-8000-9499da048d42/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 354), /search/view_product_information (line 415).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _voucher_probe_sort_variants (line 1034), _attribute_coverage_ratio (line 1364).
- Fixed spending and timing policies need live calibration. Evidence: PROBE_SOFT_DEADLINE = 220.0 (line 169), FINALISE_SOFT_DEADLINE = 250.0 (line 170).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 246), deepseek-ai/DeepSeek-V3.1-TEE (line 247).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
