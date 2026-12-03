# Suite 146, race 18

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `c27abff6-cca2-45ea-8b7d-377ed5910f6a`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-19T19:02:08.973186. Completed (UTC): 2026-10-20T00:35:00.708084.

[Official race endpoint](https://api.oroagents.com/v1/public/races/c27abff6-cca2-45ea-8b7d-377ed5910f6a). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Sorghum Field**, version `06ad37d9-0fdd-7cc1-8000-d76ef41bce29`; recorded score `0.8613`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ad37d9-0fdd-7cc1-8000-d76ef41bce29/agent.py), [version metadata and checksum](../agents/06ad37d9-0fdd-7cc1-8000-d76ef41bce29/metadata.json), [detailed source weakness notes](../agents/06ad37d9-0fdd-7cc1-8000-d76ef41bce29/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: next_question (line 1148), use_question_again (line 1191).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_CAP_USD = 0.05 (line 34).
- Literal model choices create an availability dependency. Evidence: deepseek/deepseek-v4.1-flash (line 33), z-ai/glm-5.2 (line 33).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
