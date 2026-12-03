# Suite 160, race 11

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `3b35b8bc-083c-418c-a735-9922ad618bbe`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-01T19:00:12.438354. Completed (UTC): 2026-11-02T03:06:00.642630.

[Official race endpoint](https://api.oroagents.com/v1/public/races/3b35b8bc-083c-418c-a735-9922ad618bbe). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **KYO**, version `06ae3865-3cdc-7ce7-8000-220bd4158d7c`; recorded score `0.3834`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ae3865-3cdc-7ce7-8000-220bd4158d7c/agent.py), [version metadata and checksum](../agents/06ae3865-3cdc-7ce7-8000-220bd4158d7c/metadata.json), [detailed source weakness notes](../agents/06ae3865-3cdc-7ce7-8000-220bd4158d7c/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: interview (line 1265), question (line 1345).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 450 (line 29).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.055 (line 24), SPEND_HARD = 0.078 (line 25).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 18), anthropic/claude-sonnet-5.5 (line 19).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
