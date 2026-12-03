# Suite 146, race 14

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `d2a6463c-97a3-4a5b-8d68-80f3a5ce9468`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-15T19:03:29.814814. Completed (UTC): 2026-10-16T01:40:53.615095.

[Official race endpoint](https://api.oroagents.com/v1/public/races/d2a6463c-97a3-4a5b-8d68-80f3a5ce9468). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **TERA**, version `06acfca1-5fbc-718f-8000-c4ebeab1c59f`; recorded score `0.8205`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06acfca1-5fbc-718f-8000-c4ebeab1c59f/agent.py), [version metadata and checksum](../agents/06acfca1-5fbc-718f-8000-c4ebeab1c59f/metadata.json), [detailed source weakness notes](../agents/06acfca1-5fbc-718f-8000-c4ebeab1c59f/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: next_question (line 1063), use_question_again (line 1106).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_CAP_USD = 0.05 (line 33).
- Literal model choices create an availability dependency. Evidence: deepseek/deepseek-v4.1-flash (line 32), z-ai/glm-5.2 (line 32).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
