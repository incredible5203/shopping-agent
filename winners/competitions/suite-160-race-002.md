# Suite 160, race 2

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `97a54c0c-698b-4d14-a095-882e645250ba`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-23T19:00:02.214028. Completed (UTC): 2026-10-24T00:04:01.624207.

[Official race endpoint](https://api.oroagents.com/v1/public/races/97a54c0c-698b-4d14-a095-882e645250ba). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **enjoy**, version `06ada4c6-6560-774e-8000-a678495bbdba`; recorded score `0.3612`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ada4c6-6560-774e-8000-a678495bbdba/agent.py), [version metadata and checksum](../agents/06ada4c6-6560-774e-8000-a678495bbdba/metadata.json), [detailed source weakness notes](../agents/06ada4c6-6560-774e-8000-a678495bbdba/analysis.md).

Priority review surfaces from this exact source:

- Bounded evidence can hide decisive details. Evidence: OBS_CHARS = 16000 (line 19).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 10), openai/gpt-6-luna (line 11).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
