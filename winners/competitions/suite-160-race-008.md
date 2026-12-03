# Suite 160, race 8

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `5e46a483-2761-47ea-b1fd-e9644e6e5694`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-29T19:00:02.990766. Completed (UTC): 2026-10-30T02:02:25.057525.

[Official race endpoint](https://api.oroagents.com/v1/public/races/5e46a483-2761-47ea-b1fd-e9644e6e5694). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **KISAME**, version `06ae23f7-e893-766a-8000-3496b385170c`; recorded score `0.2889`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ae23f7-e893-766a-8000-3496b385170c/agent.py), [version metadata and checksum](../agents/06ae23f7-e893-766a-8000-3496b385170c/metadata.json), [detailed source weakness notes](../agents/06ae23f7-e893-766a-8000-3496b385170c/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: product_question (line 4078), value_probe (line 7770).
- Bounded evidence can hide decisive details. Evidence: VIEW_CHARS = 20000 (line 25).
- Fixed spending and timing policies need live calibration. Evidence: DEADLINE = 265.0 (line 20), SOFT_SPEND = 0.03 (line 28).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 11), openai/gpt-6-luna (line 11).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
