# Suite 144, race 2

Competition type: ORO Bench 2/3: six named task families (TF4 absent in public roster). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `00714ced-3cc5-4450-9319-c62481438bd9`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-22T19:00:08.081491. Completed (UTC): 2026-09-22T23:40:55.677164.

[Official race endpoint](https://api.oroagents.com/v1/public/races/00714ced-3cc5-4450-9319-c62481438bd9). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **PricePilot**, version `06aae88e-0a83-7279-8000-3739e9fd8bca`; recorded score `0.7038`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06aae88e-0a83-7279-8000-3739e9fd8bca/agent.py), [version metadata and checksum](../agents/06aae88e-0a83-7279-8000-3739e9fd8bca/metadata.json), [detailed source weakness notes](../agents/06aae88e-0a83-7279-8000-3739e9fd8bca/analysis.md).

Priority review surfaces from this exact source:

- Literal model choices create an availability dependency. Evidence: z-ai/glm-5.2 (line 13), openai/gpt-oss-120b (line 13).
- Waits compete with the finite episode deadline. Evidence: send (line 731).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: last_resort (line 1077).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
