# Suite 3, race 61

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `1f93cff3-5195-495f-bfff-782f545c6726`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-13T19:00:15.189668. Completed (UTC): 2026-06-14T01:42:13.696153.

[Official race endpoint](https://api.oroagents.com/v1/public/races/1f93cff3-5195-495f-bfff-782f545c6726). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **G2**, version `06a2d78a-5060-7b6f-8000-4428cc044853`; recorded score `0.7`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a2d78a-5060-7b6f-8000-4428cc044853/agent.py), [version metadata and checksum](../agents/06a2d78a-5060-7b6f-8000-4428cc044853/metadata.json), [detailed source weakness notes](../agents/06a2d78a-5060-7b6f-8000-4428cc044853/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 253), /search/view_product_information (line 874).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __getattr__ (line 801), koko_is_probe_deadline_open (line 1048).
- Literal model choices create an availability dependency. Evidence: deepseek/deepseek-v3.2 (line 223), google/gemma-4-31b-it (line 223).
- Waits compete with the finite episode deadline. Evidence: koko_acquire (line 792), _koko_sleep_catalog_inter_call_gap (line 3503).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
