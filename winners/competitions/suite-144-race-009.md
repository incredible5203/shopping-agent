# Suite 144, race 9

Competition type: ORO Bench 2/3: six named task families (TF4 absent in public roster). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `5f045a7b-7a16-45b7-9530-a21d33ead1e5`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-29T19:00:12.691586. Completed (UTC): 2026-09-30T00:45:34.707720.

[Official race endpoint](https://api.oroagents.com/v1/public/races/5f045a7b-7a16-45b7-9530-a21d33ead1e5). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **MICKEY**, version `06ab94ef-18e8-73ed-8000-c5c3f08c714d`; recorded score `0.8033`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ab94ef-18e8-73ed-8000-c5c3f08c714d/agent.py), [version metadata and checksum](../agents/06ab94ef-18e8-73ed-8000-c5c3f08c714d/metadata.json), [detailed source weakness notes](../agents/06ab94ef-18e8-73ed-8000-c5c3f08c714d/analysis.md).

Priority review surfaces from this exact source:

- Fixed spending and timing policies need live calibration. Evidence: TIME_LIMIT_SECONDS = 270 (line 29).
- Literal model choices create an availability dependency. Evidence: z-ai/glm-5.2 (line 18), moonshotai/kimi-k2.6 (line 19).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: agent_main (line 2465).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
