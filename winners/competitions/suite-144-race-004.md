# Suite 144, race 4

Competition type: ORO Bench 2/3: six named task families (TF4 absent in public roster). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `3d267f60-d8a7-4c97-968e-462df2d699be`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-24T19:00:19.167448. Completed (UTC): 2026-09-25T00:34:46.160844.

[Official race endpoint](https://api.oroagents.com/v1/public/races/3d267f60-d8a7-4c97-968e-462df2d699be). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **zipper**, version `06ab2ca4-c826-79e7-8000-c398dacfdac8`; recorded score `0.6838`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ab2ca4-c826-79e7-8000-c398dacfdac8/agent.py), [version metadata and checksum](../agents/06ab2ca4-c826-79e7-8000-c398dacfdac8/metadata.json), [detailed source weakness notes](../agents/06ab2ca4-c826-79e7-8000-c398dacfdac8/analysis.md).

Priority review surfaces from this exact source:

- Bounded evidence can hide decisive details. Evidence: OBSERVATION_CHARS = 5200 (line 24), STALE_OBSERVATION_CHARS = 420 (line 25).
- Literal model choices create an availability dependency. Evidence: z-ai/glm-5.2 (line 13), moonshotai/kimi-k2.6 (line 13).
- Waits compete with the finite episode deadline. Evidence: think (line 362).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: agent_main (line 1472).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
