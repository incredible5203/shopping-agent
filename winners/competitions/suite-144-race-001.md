# Suite 144, race 1

Competition type: ORO Bench 2/3: six named task families (TF4 absent in public roster). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `da1ce768-441f-4e1b-95a2-1f74839819b5`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-21T19:00:23.092617. Completed (UTC): 2026-09-21T22:38:34.790923.

[Official race endpoint](https://api.oroagents.com/v1/public/races/da1ce768-441f-4e1b-95a2-1f74839819b5). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **DarkCoffee**, version `06aad88b-ac54-7f7e-8000-20df4989edc4`; recorded score `0.6663`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06aad88b-ac54-7f7e-8000-20df4989edc4/agent.py), [version metadata and checksum](../agents/06aad88b-ac54-7f7e-8000-20df4989edc4/metadata.json), [detailed source weakness notes](../agents/06aad88b-ac54-7f7e-8000-20df4989edc4/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _hold_for_question (line 803).
- Bounded evidence can hide decisive details. Evidence: _OBSERVATION_CHARS = 6000 (line 55), _OLD_OBSERVATION_CHARS = 700 (line 56).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 40), deepseek-ai/DeepSeek-V3.2-TEE (line 40).
- Waits compete with the finite episode deadline. Evidence: _post (line 376).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
