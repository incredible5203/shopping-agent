# Suite 3, race 29

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `0b21e7c5-eac8-4782-9bf8-577311a951c3`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-12T19:00:00.905078. Completed (UTC): 2026-05-13T00:23:34.641734.

[Official race endpoint](https://api.oroagents.com/v1/public/races/0b21e7c5-eac8-4782-9bf8-577311a951c3). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Acrturus**, version `069fb86e-cbcb-79bc-8000-432707c1bfdb`; recorded score `0.6823`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069fb86e-cbcb-79bc-8000-432707c1bfdb/agent.py), [version metadata and checksum](../agents/069fb86e-cbcb-79bc-8000-432707c1bfdb/metadata.json), [detailed source weakness notes](../agents/069fb86e-cbcb-79bc-8000-432707c1bfdb/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 71), /search/view_product_information (line 218).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _scan_product_attributes (line 357), __getattr__ (line 83).
- Fixed spending and timing policies need live calibration. Evidence: _PROBLEM_SOFT_DEADLINE_SECS = 250.0 (line 21), _SHOP_SOFT_DEADLINE_SECS = 230.0 (line 23).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 27), deepseek-ai/DeepSeek-V3.1-TEE (line 28).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
