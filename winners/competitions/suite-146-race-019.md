# Suite 146, race 19

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `868bde0b-f388-4dd8-b0bb-54573cf4d242`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-20T19:01:37.262560. Completed (UTC): 2026-10-21T00:46:15.059364.

[Official race endpoint](https://api.oroagents.com/v1/public/races/868bde0b-f388-4dd8-b0bb-54573cf4d242). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **shaker**, version `06ad4d88-b72b-7b3b-8000-6902d1066b15`; recorded score `0.7628`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ad4d88-b72b-7b3b-8000-6902d1066b15/agent.py), [version metadata and checksum](../agents/06ad4d88-b72b-7b3b-8000-6902d1066b15/metadata.json), [detailed source weakness notes](../agents/06ad4d88-b72b-7b3b-8000-6902d1066b15/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: next_question (line 1501), closing_question (line 1932).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-sonnet-5.5 (line 22), openai/gpt-6-sol (line 22).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: explore_more (line 4876).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
