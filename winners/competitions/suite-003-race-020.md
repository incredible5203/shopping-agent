# Suite 3, race 20

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `afc5922b-9fa1-4912-a0ff-bb616ef2ab3e`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-03T19:00:20.786613. Completed (UTC): 2026-05-04T02:43:50.389583.

[Official race endpoint](https://api.oroagents.com/v1/public/races/afc5922b-9fa1-4912-a0ff-bb616ef2ab3e). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **race**, version `069f6cd5-a613-77b0-8000-d0e91b386e76`; recorded score `0.649`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069f6cd5-a613-77b0-8000-d0e91b386e76/agent.py), [version metadata and checksum](../agents/069f6cd5-a613-77b0-8000-d0e91b386e76/metadata.json), [detailed source weakness notes](../agents/069f6cd5-a613-77b0-8000-d0e91b386e76/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 31), /search/view_product_information (line 1775).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _score_standard_attributes (line 910), _score_product_case_attributes (line 925).
- Fixed spending and timing policies need live calibration. Evidence: _PROBLEM_SOFT_DEADLINE_SECS = 250.0 (line 27).
- Literal model choices create an availability dependency. Evidence: Qwen/Qwen3-32B-TEE (line 37), openai/gpt-oss-120b-TEE (line 38).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
