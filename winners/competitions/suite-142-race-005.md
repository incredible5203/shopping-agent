# Suite 142, race 5

Competition type: ORO Bench 2/3: six named task families (TF4 absent in public roster). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `8442ef19-3f97-4908-96ff-0f80730e53f0`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-20T19:00:11.760132. Completed (UTC): 2026-09-20T22:16:49.347193.

[Official race endpoint](https://api.oroagents.com/v1/public/races/8442ef19-3f97-4908-96ff-0f80730e53f0). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **DarkCoffee**, version `06aaeb8f-cb74-72b0-8000-f5756653c558`; recorded score `0.8931`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06aaeb8f-cb74-72b0-8000-f5756653c558/agent.py), [version metadata and checksum](../agents/06aaeb8f-cb74-72b0-8000-f5756653c558/metadata.json), [detailed source weakness notes](../agents/06aaeb8f-cb74-72b0-8000-f5756653c558/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attribute_value (line 917).
- Bounded evidence can hide decisive details. Evidence: _OBSERVATION_CHARS = 6000 (line 61), _OLD_OBSERVATION_CHARS = 500 (line 62).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 45), deepseek-ai/DeepSeek-V3.2-TEE (line 45).
- Waits compete with the finite episode deadline. Evidence: _post (line 563).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
