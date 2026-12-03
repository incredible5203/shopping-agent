# Suite 160, race 14

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `da78680d-5458-4c7d-881f-f9520888e4bf`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-04T19:00:07.410500. Completed (UTC): 2026-11-05T01:51:27.507192.

[Official race endpoint](https://api.oroagents.com/v1/public/races/da78680d-5458-4c7d-881f-f9520888e4bf). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **love**, version `06ae7117-da3e-790e-8000-b5a6bd34251d`; recorded score `0.2222`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ae7117-da3e-790e-8000-b5a6bd34251d/agent.py), [version metadata and checksum](../agents/06ae7117-da3e-790e-8000-b5a6bd34251d/metadata.json), [detailed source weakness notes](../agents/06ae7117-da3e-790e-8000-b5a6bd34251d/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: interview (line 1382), question (line 1526).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 450 (line 36).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.055 (line 24), SPEND_HARD = 0.078 (line 25).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 18), anthropic/claude-sonnet-5.5 (line 19).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
