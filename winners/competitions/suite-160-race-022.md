# Suite 160, race 22

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `50c9c9e5-335e-4964-bd6d-98af7178d3dd`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-12T19:00:02.817816. Completed (UTC): 2026-11-13T03:59:17.583741.

[Official race endpoint](https://api.oroagents.com/v1/public/races/50c9c9e5-335e-4964-bd6d-98af7178d3dd). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Pooh**, version `06af354f-5c57-794a-8000-8b0c8413c3ae`; recorded score `0.2222`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06af354f-5c57-794a-8000-8b0c8413c3ae/agent.py), [version metadata and checksum](../agents/06af354f-5c57-794a-8000-8b0c8413c3ae/metadata.json), [detailed source weakness notes](../agents/06af354f-5c57-794a-8000-8b0c8413c3ae/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_block (line 790), ch_interview (line 2276).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 450 (line 35), PAGE_ATTR_CHARS = 700 (line 43).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.055 (line 27), SPEND_HARD = 0.078 (line 28).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 22), anthropic/claude-sonnet-5.5 (line 23).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
