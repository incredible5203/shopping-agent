# Suite 3, race 14

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `b7e0d835-ca98-44c4-988d-b9cd5a62ea40`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-27T19:00:29.388302. Completed (UTC): 2026-04-28T01:40:52.383796.

[Official race endpoint](https://api.oroagents.com/v1/public/races/b7e0d835-ca98-44c4-988d-b9cd5a62ea40). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **growing**, version `069efaca-d26f-7c79-8000-778c99602009`; recorded score `0.6`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069efaca-d26f-7c79-8000-778c99602009/agent.py), [version metadata and checksum](../agents/069efaca-d26f-7c79-8000-778c99602009/metadata.json), [detailed source weakness notes](../agents/069efaca-d26f-7c79-8000-778c99602009/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 47), /search/view_product_information (line 1259).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __getattr__ (line 154).
- Fixed spending and timing policies need live calibration. Evidence: _PROBLEM_SOFT_DEADLINE_SECS = 250.0 (line 216).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 243), openai/gpt-oss-120b-TEE (line 245).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
