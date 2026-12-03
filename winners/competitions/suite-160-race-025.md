# Suite 160, race 25

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `c6a0a7fd-94c1-4490-9c83-304ca7109747`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-15T19:00:04.956755. Completed (UTC): 2026-11-16T04:31:17.924850.

[Official race endpoint](https://api.oroagents.com/v1/public/races/c6a0a7fd-94c1-4490-9c83-304ca7109747). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **PIRATE**, version `06af6030-67a0-754e-8000-beacfd741adb`; recorded score `0.0444`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06af6030-67a0-754e-8000-beacfd741adb/agent.py), [version metadata and checksum](../agents/06af6030-67a0-754e-8000-beacfd741adb/metadata.json), [detailed source weakness notes](../agents/06af6030-67a0-754e-8000-beacfd741adb/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_block (line 263), interview (line 2776).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 450 (line 21), PAGE_ATTR_CHARS = 700 (line 35).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.055 (line 13), SPEND_HARD = 0.078 (line 14).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 8), anthropic/claude-sonnet-5.5 (line 9).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
