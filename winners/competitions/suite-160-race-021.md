# Suite 160, race 21

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `b69b9d24-40c3-4ff7-ac89-dda283dbd9bd`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-11T19:00:08.675960. Completed (UTC): 2026-11-12T03:19:45.569038.

[Official race endpoint](https://api.oroagents.com/v1/public/races/b69b9d24-40c3-4ff7-ac89-dda283dbd9bd). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **CHIDORI**, version `06af2157-d650-7d40-8000-519949f07ca0`; recorded score `0.2723`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06af2157-d650-7d40-8000-519949f07ca0/agent.py), [version metadata and checksum](../agents/06af2157-d650-7d40-8000-519949f07ca0/metadata.json), [detailed source weakness notes](../agents/06af2157-d650-7d40-8000-519949f07ca0/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_list (line 624), attr_block (line 1131).
- Bounded evidence can hide decisive details. Evidence: ROW_CLIP = 450 (line 38), TEXT_CLIP = 3000 (line 39).
- Fixed spending and timing policies need live calibration. Evidence: SOFT = 0.055 (line 15), HARD = 0.078 (line 16).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 9), anthropic/claude-sonnet-5.5 (line 10).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
