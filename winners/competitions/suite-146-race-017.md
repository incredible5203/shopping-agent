# Suite 146, race 17

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `0f1617be-a796-4116-90aa-4dbe390bbef5`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-18T19:01:58.962232. Completed (UTC): 2026-10-19T00:25:29.797624.

[Official race endpoint](https://api.oroagents.com/v1/public/races/0f1617be-a796-4116-90aa-4dbe390bbef5). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **EarthShaker**, version `06ad251c-f91b-7b25-8000-0b225108ddc7`; recorded score `0.7226`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ad251c-f91b-7b25-8000-0b225108ddc7/agent.py), [version metadata and checksum](../agents/06ad251c-f91b-7b25-8000-0b225108ddc7/metadata.json), [detailed source weakness notes](../agents/06ad251c-f91b-7b25-8000-0b225108ddc7/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: next_question (line 1471), closing_question (line 1900).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-sonnet-5.5 (line 22), openai/gpt-6-sol (line 22).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: explore_more (line 4612).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
