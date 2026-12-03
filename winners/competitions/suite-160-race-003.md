# Suite 160, race 3

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `9f63db15-1221-4ac6-9c94-f477619a0577`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-24T19:00:01.791142. Completed (UTC): 2026-10-24T23:26:05.964188.

[Official race endpoint](https://api.oroagents.com/v1/public/races/9f63db15-1221-4ac6-9c94-f477619a0577). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Cloud**, version `06adb7ae-1f0b-7a04-8000-2637a933387d`; recorded score `0.4444`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06adb7ae-1f0b-7a04-8000-2637a933387d/agent.py), [version metadata and checksum](../agents/06adb7ae-1f0b-7a04-8000-2637a933387d/metadata.json), [detailed source weakness notes](../agents/06adb7ae-1f0b-7a04-8000-2637a933387d/analysis.md).

Priority review surfaces from this exact source:

- Bounded evidence can hide decisive details. Evidence: OBS_CHARS = 16000 (line 19).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 10), openai/gpt-6-luna (line 11).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
