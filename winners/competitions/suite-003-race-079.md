# Suite 3, race 79

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `a0954460-b55b-49c9-b96a-a9b5566c4ddc`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-01T19:00:12.739001. Completed (UTC): 2026-07-02T01:26:17.073040.

[Official race endpoint](https://api.oroagents.com/v1/public/races/a0954460-b55b-49c9-b96a-a9b5566c4ddc). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **wonder**, version `06a45460-d404-7e65-8000-11c3b53c623d`; recorded score `0.5917`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a45460-d404-7e65-8000-11c3b53c623d/agent.py), [version metadata and checksum](../agents/06a45460-d404-7e65-8000-11c3b53c623d/metadata.json), [detailed source weakness notes](../agents/06a45460-d404-7e65-8000-11c3b53c623d/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 8749), /search/view_product_information (line 81).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __alt_probe_deep__ (line 2095), __probe_time_ok__ (line 2176).
- Literal model choices create an availability dependency. Evidence: moonshotai/kimi-k2.6 (line 876), moonshotai/kimi-k2.5 (line 876).
- Waits compete with the finite episode deadline. Evidence: callApi (line 8954), voucherCallApi (line 11933).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
