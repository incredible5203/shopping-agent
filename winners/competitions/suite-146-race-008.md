# Suite 146, race 8

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `cac9c195-eacf-4702-b355-cfb2bb03f1e5`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-09T19:00:43.440989. Completed (UTC): 2026-10-10T01:04:50.422005.

[Official race endpoint](https://api.oroagents.com/v1/public/races/cac9c195-eacf-4702-b355-cfb2bb03f1e5). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Nezha**, version `06ac932c-d695-7314-8000-a09572a12d9f`; recorded score `0.7373`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ac932c-d695-7314-8000-a09572a12d9f/agent.py), [version metadata and checksum](../agents/06ac932c-d695-7314-8000-a09572a12d9f/metadata.json), [detailed source weakness notes](../agents/06ac932c-d695-7314-8000-a09572a12d9f/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: next_question (line 872), use_question_left (line 885).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_CAP_USD = 0.05 (line 34).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 31), z-ai/glm-5.2 (line 32).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
