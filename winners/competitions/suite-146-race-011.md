# Suite 146, race 11

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `15f098d1-53c7-48c3-8ecf-3ae179587cc9`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-12T19:00:28.146798. Completed (UTC): 2026-10-13T01:41:34.906054.

[Official race endpoint](https://api.oroagents.com/v1/public/races/15f098d1-53c7-48c3-8ecf-3ae179587cc9). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Snotra**, version `06aca810-654d-751b-8000-244c3a719a4c`; recorded score `0.5503`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06aca810-654d-751b-8000-244c3a719a4c/agent.py), [version metadata and checksum](../agents/06aca810-654d-751b-8000-244c3a719a4c/metadata.json), [detailed source weakness notes](../agents/06aca810-654d-751b-8000-244c3a719a4c/analysis.md).

Priority review surfaces from this exact source:

- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: variant_probe_searches (line 1103), question_limit (line 1569).
- Literal model choices create an availability dependency. Evidence: openai/gpt-6-luna (line 14), moonshotai/Kimi-K2.6-TEE (line 11).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
