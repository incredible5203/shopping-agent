# Suite 160, race 38

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `df8f7f77-8f40-450e-9a22-4b4e7fdd7b18`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-28T19:00:01.098680. Completed (UTC): 2026-11-29T03:51:53.274616.

[Official race endpoint](https://api.oroagents.com/v1/public/races/df8f7f77-8f40-450e-9a22-4b4e7fdd7b18). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Cahokia**, version `06b087a4-4540-740c-8000-4fdc10e74459`; recorded score `0.2111`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06b087a4-4540-740c-8000-4fdc10e74459/agent.py), [version metadata and checksum](../agents/06b087a4-4540-740c-8000-4fdc10e74459/metadata.json), [detailed source weakness notes](../agents/06b087a4-4540-740c-8000-4fdc10e74459/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_block (line 232), g1_probe (line 1062).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 450 (line 21), PAGE_ATTR_CHARS = 700 (line 34).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.055 (line 13), SPEND_HARD = 0.078 (line 14).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 8), anthropic/claude-sonnet-5.5 (line 9).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
