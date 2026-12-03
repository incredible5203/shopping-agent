# Suite 160, race 26

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `a2d30b4b-5e67-4f77-ba1b-2e6eefdb4a50`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-16T19:00:06.603219. Completed (UTC): 2026-11-17T03:39:46.878244.

[Official race endpoint](https://api.oroagents.com/v1/public/races/a2d30b4b-5e67-4f77-ba1b-2e6eefdb4a50). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Miyagi**, version `06af7499-f202-7cf9-8000-3c856a5cf41f`; recorded score `0.4834`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06af7499-f202-7cf9-8000-3c856a5cf41f/agent.py), [version metadata and checksum](../agents/06af7499-f202-7cf9-8000-3c856a5cf41f/metadata.json), [detailed source weakness notes](../agents/06af7499-f202-7cf9-8000-3c856a5cf41f/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_block (line 234), interview (line 3471).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 300 (line 21), PAGE_CHARS = 200 (line 22).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.055 (line 13), SPEND_HARD = 0.078 (line 14).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 8), anthropic/claude-sonnet-5.5 (line 9).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
