# Suite 146, race 20

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `f3f4a1e4-f9ac-4e2b-acad-9bf7d2b3ff19`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-21T19:01:27.070333. Completed (UTC): 2026-10-22T01:14:07.742165.

[Official race endpoint](https://api.oroagents.com/v1/public/races/f3f4a1e4-f9ac-4e2b-acad-9bf7d2b3ff19). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **CURSOR**, version `06ad662b-ce85-7d10-8000-d32f9a812c6c`; recorded score `0.8331`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ad662b-ce85-7d10-8000-d32f9a812c6c/agent.py), [version metadata and checksum](../agents/06ad662b-ce85-7d10-8000-d32f9a812c6c/metadata.json), [detailed source weakness notes](../agents/06ad662b-ce85-7d10-8000-d32f9a812c6c/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: next_question (line 1502), closing_question (line 1971).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_CAP = 0.08 (line 62).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-sonnet-5.5 (line 22), openai/gpt-6-sol (line 22).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: explore_more (line 4774).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
