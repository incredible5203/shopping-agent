# Suite 146, race 5

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `b6177c73-af08-44ff-a33c-f7c79098eed9`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-06T19:00:38.162158. Completed (UTC): 2026-10-07T00:33:20.065078.

[Official race endpoint](https://api.oroagents.com/v1/public/races/b6177c73-af08-44ff-a33c-f7c79098eed9). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **SPACE**, version `06ac5353-2c04-711e-8000-ea520df4eed9`; recorded score `0.4214`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ac5353-2c04-711e-8000-ea520df4eed9/agent.py), [version metadata and checksum](../agents/06ac5353-2c04-711e-8000-ea520df4eed9/metadata.json), [detailed source weakness notes](../agents/06ac5353-2c04-711e-8000-ea520df4eed9/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: use_question (line 1020), attribute_question (line 1056).
- Bounded evidence can hide decisive details. Evidence: USE_QUESTION_CHARS = 200 (line 116), VALUE_CHARS = 48 (line 125).
- Literal model choices create an availability dependency. Evidence: Qwen/Qwen3.5-397B-A17B-TEE (line 89), moonshotai/Kimi-K2.6-TEE (line 91).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
