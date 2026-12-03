# Suite 146, race 12

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `5aa3a644-2ed6-4683-9ab2-a0e880255de8`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-13T19:00:31.017572. Completed (UTC): 2026-10-14T02:09:30.424842.

[Official race endpoint](https://api.oroagents.com/v1/public/races/5aa3a644-2ed6-4683-9ab2-a0e880255de8). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **K.MBAPPE**, version `06ace5cf-2d44-78f5-8000-c7881c3aa14f`; recorded score `0.7649`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ace5cf-2d44-78f5-8000-c7881c3aa14f/agent.py), [version metadata and checksum](../agents/06ace5cf-2d44-78f5-8000-c7881c3aa14f/metadata.json), [detailed source weakness notes](../agents/06ace5cf-2d44-78f5-8000-c7881c3aa14f/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: next_question (line 2238).
- Literal model choices create an availability dependency. Evidence: z-ai/glm-5.2 (line 50), openai/gpt-6-luna (line 53).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: write (line 454), shopper_words (line 4245).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
