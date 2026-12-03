# Suite 160, race 1

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `37343bb8-7ff2-4ee8-b9ee-46839cafdec2`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-22T19:00:06.171688. Completed (UTC): 2026-10-22T20:34:04.021844.

[Official race endpoint](https://api.oroagents.com/v1/public/races/37343bb8-7ff2-4ee8-b9ee-46839cafdec2). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **enjoy**, version `06ada4c6-6560-774e-8000-a678495bbdba`; recorded score `0.6556`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ada4c6-6560-774e-8000-a678495bbdba/agent.py), [version metadata and checksum](../agents/06ada4c6-6560-774e-8000-a678495bbdba/metadata.json), [detailed source weakness notes](../agents/06ada4c6-6560-774e-8000-a678495bbdba/analysis.md).

Priority review surfaces from this exact source:

- Bounded evidence can hide decisive details. Evidence: OBS_CHARS = 16000 (line 19).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 10), openai/gpt-6-luna (line 11).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
