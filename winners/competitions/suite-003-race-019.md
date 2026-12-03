# Suite 3, race 19

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `2f373919-145a-4c0a-baba-ab647ca1ab66`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-02T19:00:08.975334. Completed (UTC): 2026-05-02T21:39:39.111379.

[Official race endpoint](https://api.oroagents.com/v1/public/races/2f373919-145a-4c0a-baba-ab647ca1ab66). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **passion**, version `069f4d11-0b9a-713d-8000-67ce909aff15`; recorded score `0.515`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069f4d11-0b9a-713d-8000-67ce909aff15/agent.py), [version metadata and checksum](../agents/069f4d11-0b9a-713d-8000-67ce909aff15/metadata.json), [detailed source weakness notes](../agents/069f4d11-0b9a-713d-8000-67ce909aff15/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 31), /search/view_product_information (line 1602).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _score_standard_attributes (line 858), _score_product_case_attributes (line 873).
- Fixed spending and timing policies need live calibration. Evidence: _PROBLEM_SOFT_DEADLINE_SECS = 250.0 (line 27).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 215), google/gemma-4-31B-turbo-TEE (line 217).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
