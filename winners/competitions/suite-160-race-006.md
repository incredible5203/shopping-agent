# Suite 160, race 6

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `476aae8d-3087-46f9-8756-77d0473d809b`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-27T19:00:00.314525. Completed (UTC): 2026-10-28T00:37:53.562159.

[Official race endpoint](https://api.oroagents.com/v1/public/races/476aae8d-3087-46f9-8756-77d0473d809b). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Hello World**, version `06ade49f-f2a9-7fb4-8000-f8ef46b3d0ac`; recorded score `0.0222`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ade49f-f2a9-7fb4-8000-f8ef46b3d0ac/agent.py), [version metadata and checksum](../agents/06ade49f-f2a9-7fb4-8000-f8ef46b3d0ac/metadata.json), [detailed source weakness notes](../agents/06ade49f-f2a9-7fb4-8000-f8ef46b3d0ac/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: product_question (line 3894), value_probe (line 7526).
- Bounded evidence can hide decisive details. Evidence: VIEW_CHARS = 16000 (line 24).
- Fixed spending and timing policies need live calibration. Evidence: DEADLINE = 265.0 (line 19), SOFT_SPEND = 0.03 (line 27).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 11), openai/gpt-6-luna (line 11).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
