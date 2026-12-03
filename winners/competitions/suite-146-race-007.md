# Suite 146, race 7

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `176987a4-164c-4939-a994-a7a55882ca50`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-08T19:00:46.106132. Completed (UTC): 2026-10-09T03:56:24.245143.

[Official race endpoint](https://api.oroagents.com/v1/public/races/176987a4-164c-4939-a994-a7a55882ca50). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Knight Sven**, version `06ac541d-9fc2-7656-8000-c194b4e54f43`; recorded score `0.3401`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ac541d-9fc2-7656-8000-c194b4e54f43/agent.py), [version metadata and checksum](../agents/06ac541d-9fc2-7656-8000-c194b4e54f43/metadata.json), [detailed source weakness notes](../agents/06ac541d-9fc2-7656-8000-c194b4e54f43/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: need_question (line 787).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_CAP_USD = 0.05 (line 28).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 25), z-ai/glm-5.2 (line 26).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
