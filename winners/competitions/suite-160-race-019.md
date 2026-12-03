# Suite 160, race 19

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `3d72ed59-7fa3-4b02-9d80-338d392969cb`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-09T19:00:05.825961. Completed (UTC): 2026-11-10T02:58:32.060999.

[Official race endpoint](https://api.oroagents.com/v1/public/races/3d72ed59-7fa3-4b02-9d80-338d392969cb). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Cairn**, version `06aef3d7-bf0f-779c-8000-ee9b2a46ce76`; recorded score `0.3889`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06aef3d7-bf0f-779c-8000-ee9b2a46ce76/agent.py), [version metadata and checksum](../agents/06aef3d7-bf0f-779c-8000-ee9b2a46ce76/metadata.json), [detailed source weakness notes](../agents/06aef3d7-bf0f-779c-8000-ee9b2a46ce76/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_block (line 262), interview (line 2631).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 450 (line 33), PAGE_ATTR_CHARS = 700 (line 41).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.055 (line 25), SPEND_HARD = 0.078 (line 26).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 20), anthropic/claude-sonnet-5.5 (line 21).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
