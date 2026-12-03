# Suite 144, race 3

Competition type: ORO Bench 2/3: six named task families (TF4 absent in public roster). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `3f4c0aa4-78ef-44bf-aa6c-170d04f55077`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-23T19:00:28.496456. Completed (UTC): 2026-09-23T23:12:32.306829.

[Official race endpoint](https://api.oroagents.com/v1/public/races/3f4c0aa4-78ef-44bf-aa6c-170d04f55077). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **zipper**, version `06ab2ca4-c826-79e7-8000-c398dacfdac8`; recorded score `0.6784`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ab2ca4-c826-79e7-8000-c398dacfdac8/agent.py), [version metadata and checksum](../agents/06ab2ca4-c826-79e7-8000-c398dacfdac8/metadata.json), [detailed source weakness notes](../agents/06ab2ca4-c826-79e7-8000-c398dacfdac8/analysis.md).

Priority review surfaces from this exact source:

- Bounded evidence can hide decisive details. Evidence: OBSERVATION_CHARS = 5200 (line 24), STALE_OBSERVATION_CHARS = 420 (line 25).
- Literal model choices create an availability dependency. Evidence: z-ai/glm-5.2 (line 13), moonshotai/kimi-k2.6 (line 13).
- Waits compete with the finite episode deadline. Evidence: think (line 362).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: agent_main (line 1472).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
