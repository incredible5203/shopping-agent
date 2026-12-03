# Suite 142, race 1

Competition type: ORO Bench 2/3: six named task families (TF4 absent in public roster). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `1b701b35-3ef5-4e99-989d-fd48663c229d`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-16T19:00:26.125792. Completed (UTC): 2026-09-17T04:56:21.068253.

[Official race endpoint](https://api.oroagents.com/v1/public/races/1b701b35-3ef5-4e99-989d-fd48663c229d). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **giyu**, version `06aaad47-43f6-7bc0-8000-f1d3c5659719`; recorded score `0.6807`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06aaad47-43f6-7bc0-8000-f1d3c5659719/agent.py), [version metadata and checksum](../agents/06aaad47-43f6-7bc0-8000-f1d3c5659719/metadata.json), [detailed source weakness notes](../agents/06aaad47-43f6-7bc0-8000-f1d3c5659719/analysis.md).

Priority review surfaces from this exact source:

- Known out-of-stock orders are blocked only once per variant. Evidence: _Episode.run (line 667), _Episode.run (line 669).
- Justification evidence validates substrings without binding fields or variants. Evidence: _Episode._unsupported_claims (line 533), _Episode._unsupported_claims (line 540).
- First clarification after discovery is suppressed even when essential. Evidence: _Episode.run (line 650), _Episode.run (line 659).
- Bounded evidence can hide decisive details. Evidence: _MAX_OBSERVATION_CHARS = 7000 (line 37), _OLD_OBSERVATION_CHARS = 1200 (line 330).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
