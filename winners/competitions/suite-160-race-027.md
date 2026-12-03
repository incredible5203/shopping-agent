# Suite 160, race 27

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `c685a583-b3fa-4ca0-96c3-dc5475ea8287`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-17T19:00:02.675674. Completed (UTC): 2026-11-18T04:00:56.663822.

[Official race endpoint](https://api.oroagents.com/v1/public/races/c685a583-b3fa-4ca0-96c3-dc5475ea8287). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Gannet**, version `06af9d1f-a21e-7951-8000-6caad5947325`; recorded score `0.2612`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06af9d1f-a21e-7951-8000-6caad5947325/agent.py), [version metadata and checksum](../agents/06af9d1f-a21e-7951-8000-6caad5947325/metadata.json), [detailed source weakness notes](../agents/06af9d1f-a21e-7951-8000-6caad5947325/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_list (line 624), attr_block (line 1131).
- Bounded evidence can hide decisive details. Evidence: ROW_CLIP = 450 (line 38), TEXT_CLIP = 3000 (line 39).
- Fixed spending and timing policies need live calibration. Evidence: SOFT = 0.05 (line 15), HARD = 0.072 (line 16).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 9), anthropic/claude-sonnet-5.5 (line 10).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
