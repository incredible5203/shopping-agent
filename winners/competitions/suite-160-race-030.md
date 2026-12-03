# Suite 160, race 30

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `74b39124-e1a5-4623-9542-b4e9190311c8`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-20T19:00:03.124068. Completed (UTC): 2026-11-21T04:18:43.710442.

[Official race endpoint](https://api.oroagents.com/v1/public/races/74b39124-e1a5-4623-9542-b4e9190311c8). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **SPIRIT**, version `06aff1af-12a1-702a-8000-fac38f841726`; recorded score `0.2611`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06aff1af-12a1-702a-8000-fac38f841726/agent.py), [version metadata and checksum](../agents/06aff1af-12a1-702a-8000-fac38f841726/metadata.json), [detailed source weakness notes](../agents/06aff1af-12a1-702a-8000-fac38f841726/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_block (line 288), interview (line 3326).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 450 (line 21), PAGE_ATTR_CHARS = 700 (line 35).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.055 (line 13), SPEND_HARD = 0.078 (line 14).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 8), anthropic/claude-sonnet-5.5 (line 9).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
