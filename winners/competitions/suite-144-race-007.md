# Suite 144, race 7

Competition type: ORO Bench 2/3: six named task families (TF4 absent in public roster). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `0135f433-73b9-4b62-9d6d-4e8173b6f034`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-27T19:00:13.865987. Completed (UTC): 2026-09-28T00:30:19.212354.

[Official race endpoint](https://api.oroagents.com/v1/public/races/0135f433-73b9-4b62-9d6d-4e8173b6f034). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Yoshiko**, version `06ab546b-15ac-7c68-8000-6ea6c0758ec1`; recorded score `0.7973`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ab546b-15ac-7c68-8000-6ea6c0758ec1/agent.py), [version metadata and checksum](../agents/06ab546b-15ac-7c68-8000-6ea6c0758ec1/metadata.json), [detailed source weakness notes](../agents/06ab546b-15ac-7c68-8000-6ea6c0758ec1/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: question_due (line 1945).
- Bounded evidence can hide decisive details. Evidence: HISTORY_CHARS = 18000 (line 37), SHORTENED_CHARS = 400 (line 39).
- Fixed spending and timing policies need live calibration. Evidence: TIME_LIMIT_SECONDS = 270 (line 54).
- Literal model choices create an availability dependency. Evidence: z-ai/glm-5.2 (line 21), moonshotai/kimi-k2.6 (line 22).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
