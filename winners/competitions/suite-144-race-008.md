# Suite 144, race 8

Competition type: ORO Bench 2/3: six named task families (TF4 absent in public roster). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `ffba944e-f6a5-4c0b-a95e-a820b33ed14e`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-28T19:00:27.758943. Completed (UTC): 2026-09-29T00:35:31.493267.

[Official race endpoint](https://api.oroagents.com/v1/public/races/ffba944e-f6a5-4c0b-a95e-a820b33ed14e). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **C.RONALDO**, version `06ab8109-0710-7746-8000-ecd14be745d1`; recorded score `0.7859`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ab8109-0710-7746-8000-ecd14be745d1/agent.py), [version metadata and checksum](../agents/06ab8109-0710-7746-8000-ecd14be745d1/metadata.json), [detailed source weakness notes](../agents/06ab8109-0710-7746-8000-ecd14be745d1/analysis.md).

Priority review surfaces from this exact source:

- Fixed spending and timing policies need live calibration. Evidence: TIME_LIMIT_SECONDS = 270 (line 29).
- Literal model choices create an availability dependency. Evidence: z-ai/glm-5.2 (line 18), moonshotai/kimi-k2.6 (line 19).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: agent_main (line 2226).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
