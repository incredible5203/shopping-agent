# Suite 160, race 4

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `4453dd35-e2c6-4ac4-9f90-00f48f343c7f`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-25T19:00:07.252227. Completed (UTC): 2026-10-26T00:44:04.355977.

[Official race endpoint](https://api.oroagents.com/v1/public/races/4453dd35-e2c6-4ac4-9f90-00f48f343c7f). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Touchstone**, version `06adcf26-4e80-7bf2-8000-65c6b0bb6fb2`; recorded score `0.3945`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06adcf26-4e80-7bf2-8000-65c6b0bb6fb2/agent.py), [version metadata and checksum](../agents/06adcf26-4e80-7bf2-8000-65c6b0bb6fb2/metadata.json), [detailed source weakness notes](../agents/06adcf26-4e80-7bf2-8000-65c6b0bb6fb2/analysis.md).

Priority review surfaces from this exact source:

- Bounded evidence can hide decisive details. Evidence: OBS_CHARS = 16000 (line 20).
- Fixed spending and timing policies need live calibration. Evidence: COST_SOFT = 0.06 (line 17).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 10), openai/gpt-6-luna (line 11).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
