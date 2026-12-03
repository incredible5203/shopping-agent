# Suite 142, race 3

Competition type: ORO Bench 2/3: six named task families (TF4 absent in public roster). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `d85a103c-5db7-4ebe-bd5d-200968f14c54`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-18T20:00:13.902037. Completed (UTC): 2026-09-18T22:35:35.106204.

[Official race endpoint](https://api.oroagents.com/v1/public/races/d85a103c-5db7-4ebe-bd5d-200968f14c54). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **hopeoro**, version `06aad8a2-d1d5-7f28-8000-d529289db216`; recorded score `0.8667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06aad8a2-d1d5-7f28-8000-d529289db216/agent.py), [version metadata and checksum](../agents/06aad8a2-d1d5-7f28-8000-d529289db216/metadata.json), [detailed source weakness notes](../agents/06aad8a2-d1d5-7f28-8000-d529289db216/analysis.md).

Priority review surfaces from this exact source:

- Literal model choices create an availability dependency. Evidence: z-ai/glm-5.2 (line 38), openai/gpt-oss-120b (line 38).
- Waits compete with the finite episode deadline. Evidence: send (line 510).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: last_resort (line 856).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
