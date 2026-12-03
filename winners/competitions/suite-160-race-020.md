# Suite 160, race 20

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `0460a1bd-7299-44c8-ba25-de7248ddfacc`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-10T19:00:00.466771. Completed (UTC): 2026-11-11T04:15:52.101851.

[Official race endpoint](https://api.oroagents.com/v1/public/races/0460a1bd-7299-44c8-ba25-de7248ddfacc). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Giyu**, version `06af0c4d-6ea3-7367-8000-bf906703c8c6`; recorded score `0.3667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06af0c4d-6ea3-7367-8000-bf906703c8c6/agent.py), [version metadata and checksum](../agents/06af0c4d-6ea3-7367-8000-bf906703c8c6/metadata.json), [detailed source weakness notes](../agents/06af0c4d-6ea3-7367-8000-bf906703c8c6/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_block (line 248), interview (line 2552).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 450 (line 21), PAGE_ATTR_CHARS = 700 (line 35).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.055 (line 13), SPEND_HARD = 0.078 (line 14).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 8), anthropic/claude-sonnet-5.5 (line 9).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
