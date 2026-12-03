# Suite 146, race 13

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `4eea8d70-b0a0-4d9b-8e2b-05a8b3679375`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-14T19:02:13.364940. Completed (UTC): 2026-10-15T02:12:07.607659.

[Official race endpoint](https://api.oroagents.com/v1/public/races/4eea8d70-b0a0-4d9b-8e2b-05a8b3679375). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **tengen**, version `06ace74a-2461-7dcd-8000-6a9059f53774`; recorded score `0.7011`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06ace74a-2461-7dcd-8000-6a9059f53774/agent.py), [version metadata and checksum](../agents/06ace74a-2461-7dcd-8000-6a9059f53774/metadata.json), [detailed source weakness notes](../agents/06ace74a-2461-7dcd-8000-6a9059f53774/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: probe_calls (line 1615), question (line 1648).
- Fixed spending and timing policies need live calibration. Evidence: SPEND_CAP = 0.08 (line 13).
- Literal model choices create an availability dependency. Evidence: google/gemini-3.8-flash (line 8), moonshotai/kimi-k2.6 (line 8).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: order (line 2304).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
