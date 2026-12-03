# Suite 160, race 29

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `df6ddecf-9a9d-4916-9af9-15dcea708e2b`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-19T19:00:18.628609. Completed (UTC): 2026-11-20T03:21:50.248390.

[Official race endpoint](https://api.oroagents.com/v1/public/races/df6ddecf-9a9d-4916-9af9-15dcea708e2b). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **ABC**, version `06aff44a-3b27-704d-8000-faf667b35775`; recorded score `0.3667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06aff44a-3b27-704d-8000-faf667b35775/agent.py), [version metadata and checksum](../agents/06aff44a-3b27-704d-8000-faf667b35775/metadata.json), [detailed source weakness notes](../agents/06aff44a-3b27-704d-8000-faf667b35775/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: probe_search (line 1663), interview (line 2887).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 450 (line 96).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.055 (line 25), SPEND_HARD = 0.07 (line 26).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 19), anthropic/claude-sonnet-5.5 (line 20).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
