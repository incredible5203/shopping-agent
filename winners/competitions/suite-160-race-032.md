# Suite 160, race 32

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `c73f54bd-c9b2-487d-8569-7d868cd0b15d`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-22T19:00:10.859460. Completed (UTC): 2026-11-23T02:54:54.218670.

[Official race endpoint](https://api.oroagents.com/v1/public/races/c73f54bd-c9b2-487d-8569-7d868cd0b15d). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **SPIRIT**, version `06aff1af-12a1-702a-8000-fac38f841726`; recorded score `0.1722`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06aff1af-12a1-702a-8000-fac38f841726/agent.py), [version metadata and checksum](../agents/06aff1af-12a1-702a-8000-fac38f841726/metadata.json), [detailed source weakness notes](../agents/06aff1af-12a1-702a-8000-fac38f841726/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_block (line 288), interview (line 3326).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 450 (line 21), PAGE_ATTR_CHARS = 700 (line 35).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.055 (line 13), SPEND_HARD = 0.078 (line 14).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 8), anthropic/claude-sonnet-5.5 (line 9).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
