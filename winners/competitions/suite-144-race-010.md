# Suite 144, race 10

Competition type: ORO Bench 2/3: six named task families (TF4 absent in public roster). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `6078f096-781e-4c8f-8b5d-b9046ebe0d19`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-30T19:00:18.472393. Completed (UTC): 2026-10-01T00:03:46.167586.

[Official race endpoint](https://api.oroagents.com/v1/public/races/6078f096-781e-4c8f-8b5d-b9046ebe0d19). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **J.BELLINGHAM**, version `06abaa95-e1ba-7eda-8000-899bcc7670d6`; recorded score `0.8913`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06abaa95-e1ba-7eda-8000-899bcc7670d6/agent.py), [version metadata and checksum](../agents/06abaa95-e1ba-7eda-8000-899bcc7670d6/metadata.json), [detailed source weakness notes](../agents/06abaa95-e1ba-7eda-8000-899bcc7670d6/analysis.md).

Priority review surfaces from this exact source:

- Fixed spending and timing policies need live calibration. Evidence: TIME_LIMIT_SECONDS = 270 (line 29).
- Literal model choices create an availability dependency. Evidence: z-ai/glm-5.2 (line 18), moonshotai/kimi-k2.6 (line 19).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: agent_main (line 2559).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
