# Suite 3, race 17

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `b5ea8b7a-423e-42cf-bb95-7e9321a7ac69`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-30T19:00:04.158312. Completed (UTC): 2026-05-01T03:16:11.732991.

[Official race endpoint](https://api.oroagents.com/v1/public/races/b5ea8b7a-423e-42cf-bb95-7e9321a7ac69). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Deep**, version `069ef7ea-8c4c-7d85-8000-bd13e7f1be85`; recorded score `0.653`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069ef7ea-8c4c-7d85-8000-bd13e7f1be85/agent.py), [version metadata and checksum](../agents/069ef7ea-8c4c-7d85-8000-bd13e7f1be85/metadata.json), [detailed source weakness notes](../agents/069ef7ea-8c4c-7d85-8000-bd13e7f1be85/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 368), /search/view_product_information (line 1133).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _score_standard_attributes (line 688), _score_product_case_attributes (line 703).
- Fixed spending and timing policies need live calibration. Evidence: _PROBLEM_SOFT_DEADLINE_SECS = 250.0 (line 27).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 64), openai/gpt-oss-120b-TEE (line 66).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
