# Suite 3, race 142

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `b543bde1-60fe-44da-b02d-1cbddebc260f`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-02T19:00:28.141921. Completed (UTC): 2026-09-03T04:12:39.396974.

[Official race endpoint](https://api.oroagents.com/v1/public/races/b543bde1-60fe-44da-b02d-1cbddebc260f). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **ProductCompass**, version `06a92008-9b1b-7477-8000-4bac24436e25`; recorded score `0.45`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a92008-9b1b-7477-8000-4bac24436e25/agent.py), [version metadata and checksum](../agents/06a92008-9b1b-7477-8000-4bac24436e25/metadata.json), [detailed source weakness notes](../agents/06a92008-9b1b-7477-8000-4bac24436e25/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 37), /search/view_product_information (line 41).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _cross_attribute_pool (line 7615), _probe_shop_slot (line 7718).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 691), Qwen/Qwen3.5-397B-A17B-TEE (line 691).
- Waits compete with the finite episode deadline. Evidence: find_products (line 808), find_products (line 848).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
