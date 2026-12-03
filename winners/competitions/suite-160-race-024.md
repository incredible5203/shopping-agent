# Suite 160, race 24

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `125bcf90-42d4-4f0c-899e-10e9e0f775fa`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-14T19:00:03.722918. Completed (UTC): 2026-11-15T04:05:57.825423.

[Official race endpoint](https://api.oroagents.com/v1/public/races/125bcf90-42d4-4f0c-899e-10e9e0f775fa). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **PIRATE**, version `06af6030-67a0-754e-8000-beacfd741adb`; recorded score `0.3445`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06af6030-67a0-754e-8000-beacfd741adb/agent.py), [version metadata and checksum](../agents/06af6030-67a0-754e-8000-beacfd741adb/metadata.json), [detailed source weakness notes](../agents/06af6030-67a0-754e-8000-beacfd741adb/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_block (line 263), interview (line 2776).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 450 (line 21), PAGE_ATTR_CHARS = 700 (line 35).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.055 (line 13), SPEND_HARD = 0.078 (line 14).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 8), anthropic/claude-sonnet-5.5 (line 9).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
