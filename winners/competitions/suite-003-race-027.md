# Suite 3, race 27

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `8919b529-2d1d-491b-b24e-2982f3958ff8`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-10T19:00:12.390142. Completed (UTC): 2026-05-10T23:25:08.980954.

[Official race endpoint](https://api.oroagents.com/v1/public/races/8919b529-2d1d-491b-b24e-2982f3958ff8). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **sandwitch**, version `06a0057e-13a3-77bf-8000-82fa383d6162`; recorded score `0.611`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a0057e-13a3-77bf-8000-82fa383d6162/agent.py), [version metadata and checksum](../agents/06a0057e-13a3-77bf-8000-82fa383d6162/metadata.json), [detailed source weakness notes](../agents/06a0057e-13a3-77bf-8000-82fa383d6162/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 2169), /search/view_product_information (line 2250).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _product_probe_step (line 906), _attribute_coverage_ratio (line 3569).
- Fixed spending and timing policies need live calibration. Evidence: PROBE_SOFT_DEADLINE = 220.0 (line 273), FINALISE_SOFT_DEADLINE = 250.0 (line 274).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 420), google/gemma-4-31B-turbo-TEE (line 423).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
