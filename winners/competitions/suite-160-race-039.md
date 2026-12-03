# Suite 160, race 39

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `16abe820-553c-43b0-a205-a675d91f1c6c`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-29T19:00:01.629833. Completed (UTC): 2026-11-30T03:34:31.647143.

[Official race endpoint](https://api.oroagents.com/v1/public/races/16abe820-553c-43b0-a205-a675d91f1c6c). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Ken**, version `06b09b00-4a6a-7ea4-8000-24cdb7213321`; recorded score `0.3167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/agent.py), [version metadata and checksum](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/metadata.json), [detailed source weakness notes](../agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/analysis.md).

Priority review surfaces from this exact source:

- Shared result-shape cache lets the main parser bypass the interviewer retry policy. Evidence: Cairn.read_shape (line 1728), Cairn.km_engine (line 3279).
- Category inference prefers low-cardinality metadata without a semantic threshold. Evidence: Cairn.category_key (line 1553), KmAsk.category_key (line 8195).
- Cart-review cache is populated before a typed affirmative verdict. Evidence: Cairn.check_key (line 4725), Cairn.check_cart (line 4728).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_block (line 283), _km_attr_block (line 7056).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
