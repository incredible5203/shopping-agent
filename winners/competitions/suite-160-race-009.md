# Suite 160, race 9

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `cbad1c6f-f434-4fd4-a1c7-645b6874a16d`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-30T19:00:15.384908. Completed (UTC): 2026-10-31T01:41:58.858257.

[Official race endpoint](https://api.oroagents.com/v1/public/races/cbad1c6f-f434-4fd4-a1c7-645b6874a16d). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Hawthorn**, version `06ae2427-3663-7993-8000-20526c6d7cf8`; recorded score `0.2445`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ae2427-3663-7993-8000-20526c6d7cf8/agent.py), [version metadata and checksum](../agents/06ae2427-3663-7993-8000-20526c6d7cf8/metadata.json), [detailed source weakness notes](../agents/06ae2427-3663-7993-8000-20526c6d7cf8/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: product_question (line 3591), _menu_question (line 5262).
- Bounded evidence can hide decisive details. Evidence: ASK_CHARS = 70 (line 24), VIEW_CHARS = 16000 (line 33).
- Fixed spending and timing policies need live calibration. Evidence: DEADLINE = 265.0 (line 27), SOFT_SPEND = 0.03 (line 37).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 11), openai/gpt-6-luna (line 11).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
