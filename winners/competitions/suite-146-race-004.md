# Suite 146, race 4

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `7710b964-efc9-4551-83bc-14308c5ef1b4`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-05T19:01:30.513247. Completed (UTC): 2026-10-06T00:24:19.347128.

[Official race endpoint](https://api.oroagents.com/v1/public/races/7710b964-efc9-4551-83bc-14308c5ef1b4). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Touchstone**, version `06ac13fe-4420-71b0-8000-ee66d077ba10`; recorded score `0.0612`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ac13fe-4420-71b0-8000-ee66d077ba10/agent.py), [version metadata and checksum](../agents/06ac13fe-4420-71b0-8000-ee66d077ba10/metadata.json), [detailed source weakness notes](../agents/06ac13fe-4420-71b0-8000-ee66d077ba10/analysis.md).

Priority review surfaces from this exact source:

- Fixed spending and timing policies need live calibration. Evidence: SPEND_CAP_USD = 0.05 (line 28).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 25), z-ai/glm-5.2 (line 26).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
