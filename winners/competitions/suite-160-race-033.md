# Suite 160, race 33

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `2d4b88b2-e324-4f00-b12f-d39c4612c6c1`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-23T19:00:04.676181. Completed (UTC): 2026-11-24T02:35:24.263068.

[Official race endpoint](https://api.oroagents.com/v1/public/races/2d4b88b2-e324-4f00-b12f-d39c4612c6c1). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **K.MBAPPE**, version `06b01de0-23cf-7a79-8000-6d6e432ae174`; recorded score `0.0889`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06b01de0-23cf-7a79-8000-6d6e432ae174/agent.py), [version metadata and checksum](../agents/06b01de0-23cf-7a79-8000-6d6e432ae174/metadata.json), [detailed source weakness notes](../agents/06b01de0-23cf-7a79-8000-6d6e432ae174/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_block (line 555), interview (line 3599).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 8), anthropic/claude-sonnet-5.5 (line 8).
- Waits compete with the finite episode deadline. Evidence: act (line 1599), read_request (line 1699).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: agent_main (line 8337).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
