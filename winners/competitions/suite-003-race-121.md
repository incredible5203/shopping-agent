# Suite 3, race 121

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `aaf3691d-c540-481a-a0eb-9f9235829039`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-12T19:00:05.523592. Completed (UTC): 2026-08-13T03:36:37.162427.

[Official race endpoint](https://api.oroagents.com/v1/public/races/aaf3691d-c540-481a-a0eb-9f9235829039). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Emerge victorious**, version `06a71c10-a6e3-795f-8000-3f877cb0988d`; recorded score `0.5056`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a71c10-a6e3-795f-8000-3f877cb0988d/agent.py), [version metadata and checksum](../agents/06a71c10-a6e3-795f-8000-3f877cb0988d/metadata.json), [detailed source weakness notes](../agents/06a71c10-a6e3-795f-8000-3f877cb0988d/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 3238), /search/view_product_information (line 3242).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_key_bonus (line 12377), attr_line_ok (line 12395).
- Fixed spending and timing policies need live calibration. Evidence: _HOST_SOFT_CAP_EASY = 220.0 (line 14410), _HOST_SOFT_CAP_HARD = 125.0 (line 14411).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 609), Qwen/Qwen3.5-397B-A17B-TEE (line 609).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
