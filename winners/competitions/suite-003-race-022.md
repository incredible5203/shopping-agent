# Suite 3, race 22

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `8cc98aed-6de7-493f-9e99-3e15d03d74b2`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-05T19:00:20.175862. Completed (UTC): 2026-05-06T01:44:25.204946.

[Official race endpoint](https://api.oroagents.com/v1/public/races/8cc98aed-6de7-493f-9e99-3e15d03d74b2). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **SAgent**, version `069fa2f7-2573-7863-8000-39da5eb5731f`; recorded score `0.5`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069fa2f7-2573-7863-8000-39da5eb5731f/agent.py), [version metadata and checksum](../agents/069fa2f7-2573-7863-8000-39da5eb5731f/metadata.json), [detailed source weakness notes](../agents/069fa2f7-2573-7863-8000-39da5eb5731f/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 244), /search/view_product_information (line 293).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _hyde_probe_tokens (line 1162), __getattr__ (line 69).
- Fixed spending and timing policies need live calibration. Evidence: _RATE_HARD_CAP = 90 (line 119).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 126), deepseek-ai/DeepSeek-V3.1-TEE (line 127).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
