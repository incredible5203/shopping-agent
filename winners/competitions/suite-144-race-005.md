# Suite 144, race 5

Competition type: ORO Bench 2/3: six named task families (TF4 absent in public roster). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `19862be2-31f0-4e7d-acc4-cc1ca23faaf6`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-25T19:00:15.491648. Completed (UTC): 2026-09-26T00:27:10.509552.

[Official race endpoint](https://api.oroagents.com/v1/public/races/19862be2-31f0-4e7d-acc4-cc1ca23faaf6). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Justin**, version `06ab56e2-d4ed-76bf-8000-c91db979eff2`; recorded score `0.8477`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ab56e2-d4ed-76bf-8000-c91db979eff2/agent.py), [version metadata and checksum](../agents/06ab56e2-d4ed-76bf-8000-c91db979eff2/metadata.json), [detailed source weakness notes](../agents/06ab56e2-d4ed-76bf-8000-c91db979eff2/analysis.md).

Priority review surfaces from this exact source:

- Fixed spending and timing policies need live calibration. Evidence: TIME_LIMIT_SECONDS = 270 (line 28).
- Literal model choices create an availability dependency. Evidence: z-ai/glm-5.2 (line 18), moonshotai/kimi-k2.6 (line 19).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: agent_main (line 1593).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
