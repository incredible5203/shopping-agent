# Suite 160, race 16

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `c9fcfc38-5901-45e8-8e72-58531e640add`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-06T19:00:06.386422. Completed (UTC): 2026-11-07T02:47:30.490250.

[Official race endpoint](https://api.oroagents.com/v1/public/races/c9fcfc38-5901-45e8-8e72-58531e640add). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **YesYesYes**, version `06aeb4f4-690d-718b-8000-1e1794032eb6`; recorded score `0.1723`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06aeb4f4-690d-718b-8000-1e1794032eb6/agent.py), [version metadata and checksum](../agents/06aeb4f4-690d-718b-8000-1e1794032eb6/metadata.json), [detailed source weakness notes](../agents/06aeb4f4-690d-718b-8000-1e1794032eb6/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: interview (line 1395), question (line 1684).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 450 (line 40).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.052 (line 35), SPEND_HARD = 0.078 (line 36).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 29), anthropic/claude-sonnet-5.5 (line 30).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
