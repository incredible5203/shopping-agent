# Suite 3, race 75

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `699d5142-9f75-49ba-9fe9-a7cd9eb50f02`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-27T19:00:16.896727. Completed (UTC): 2026-06-28T03:17:44.828314.

[Official race endpoint](https://api.oroagents.com/v1/public/races/699d5142-9f75-49ba-9fe9-a7cd9eb50f02). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **genial**, version `06a4019c-b7bc-7cbd-8000-518e55e122c6`; recorded score `0.7301`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a4019c-b7bc-7cbd-8000-518e55e122c6/agent.py), [version metadata and checksum](../agents/06a4019c-b7bc-7cbd-8000-518e55e122c6/metadata.json), [detailed source weakness notes](../agents/06a4019c-b7bc-7cbd-8000-518e55e122c6/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 12155), /search/view_product_information (line 636).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _alt_quiet_probe (line 52), _alt_probe_product (line 125).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 197), deepseek-ai/DeepSeek-V3-0324-TEE (line 197).
- Waits compete with the finite episode deadline. Evidence: _wnd_call_api (line 12337), acquire (line 410).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
