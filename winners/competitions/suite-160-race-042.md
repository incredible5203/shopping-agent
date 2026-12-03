# Suite 160, race 42

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `39da7c12-ca80-48b6-a568-b171288f3f25`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-12-02T19:00:00.696034. Completed (UTC): 2026-12-03T03:56:36.675845.

[Official race endpoint](https://api.oroagents.com/v1/public/races/39da7c12-ca80-48b6-a568-b171288f3f25). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **REIGN**, version `06b105ae-7172-74b7-8000-55560959112a`; recorded score `0.4111`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06b105ae-7172-74b7-8000-55560959112a/agent.py), [version metadata and checksum](../agents/06b105ae-7172-74b7-8000-55560959112a/metadata.json), [detailed source weakness notes](../agents/06b105ae-7172-74b7-8000-55560959112a/analysis.md).

Priority review surfaces from this exact source:

- Category inference can select constant metadata instead of product category. Evidence: WILLOW_E2.amber_labels_enum (line 2895), WILLOW_E2.birch_key_cat (line 2914).
- Failed first result-shape inference is permanently cached. Evidence: JUNIPER_G3A.umber_shape_read (line 7955).
- Search planners give contradictory advice after ANY-word discovery. Evidence: PEBBLE_PROMPT_CHAIN (line 361), BIRCH_E1.w30_world (line 2326).
- Integer price-floor caps skip cheaper fractional-price candidates. Evidence: FloorSweep.floor_sweep (line 13117), FloorSweep.floor_offer (line 13162).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
