# Suite 160, race 34

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `ed81e559-3a92-48c7-8cd5-13f1f840797a`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-24T19:00:14.468620. Completed (UTC): 2026-11-25T02:57:18.126470.

[Official race endpoint](https://api.oroagents.com/v1/public/races/ed81e559-3a92-48c7-8cd5-13f1f840797a). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Sarabande**, version `06b048c5-a05b-7694-8000-d7696e869b7a`; recorded score `0.4612`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06b048c5-a05b-7694-8000-d7696e869b7a/agent.py), [version metadata and checksum](../agents/06b048c5-a05b-7694-8000-d7696e869b7a/metadata.json), [detailed source weakness notes](../agents/06b048c5-a05b-7694-8000-d7696e869b7a/analysis.md).

Priority review surfaces from this exact source:

- Pagination cache aliases every integer filter with the same textual query. Evidence: _G9Gap.g9_mark (line 16330), _G9Gap.g9_note (line 16334).
- Failed first shape inference is permanently cached for the tool. Evidence: Cairn.read_shape (line 12213).
- Category selection can identify a constant metadata field as product category. Evidence: Cairn.category_key (line 12115).
- Cart reviewer caches before validation and has no strict true requirement. Evidence: Cairn.check_cart (line 13977).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
