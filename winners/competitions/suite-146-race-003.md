# Suite 146, race 3

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `bbc4735b-b5c3-41ca-a87a-28e756c4daeb`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-04T19:00:26.732277. Completed (UTC): 2026-10-05T00:25:31.320464.

[Official race endpoint](https://api.oroagents.com/v1/public/races/bbc4735b-b5c3-41ca-a87a-28e756c4daeb). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **raikou**, version `06ac13bc-6364-780b-8000-fe7ee5eb2330`; recorded score `0.5066`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ac13bc-6364-780b-8000-fe7ee5eb2330/agent.py), [version metadata and checksum](../agents/06ac13bc-6364-780b-8000-fe7ee5eb2330/metadata.json), [detailed source weakness notes](../agents/06ac13bc-6364-780b-8000-fe7ee5eb2330/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: next_question (line 683).
- Literal model choices create an availability dependency. Evidence: z-ai/glm-5.2 (line 6), openai/gpt-6-luna (line 7).
- Waits compete with the finite episode deadline. Evidence: send (line 314), post (line 217).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: agent_main (line 1453).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
