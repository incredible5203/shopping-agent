# Suite 160, race 15

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `2f5d6563-aa85-49f4-8a5e-01f2ed480548`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-05T19:00:14.747178. Completed (UTC): 2026-11-06T03:52:16.296545.

[Official race endpoint](https://api.oroagents.com/v1/public/races/2f5d6563-aa85-49f4-8a5e-01f2ed480548). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Halo**, version `06aeca7f-6345-71ed-8000-108dfc636797`; recorded score `0.2723`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06aeca7f-6345-71ed-8000-108dfc636797/agent.py), [version metadata and checksum](../agents/06aeca7f-6345-71ed-8000-108dfc636797/metadata.json), [detailed source weakness notes](../agents/06aeca7f-6345-71ed-8000-108dfc636797/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: interview (line 1390), late_question (line 1426).
- Bounded evidence can hide decisive details. Evidence: SHOW_CHARS = 450 (line 30).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_SOFT = 0.055 (line 25), SPEND_HARD = 0.078 (line 26).
- Literal model choices create an availability dependency. Evidence: anthropic/claude-haiku-5.5 (line 20), anthropic/claude-sonnet-5.5 (line 21).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
