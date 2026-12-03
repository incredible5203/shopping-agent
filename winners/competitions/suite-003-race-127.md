# Suite 3, race 127

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `3debdec3-b282-486c-84ca-1dccc3c84235`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-18T19:00:19.849454. Completed (UTC): 2026-08-19T04:01:52.152478.

[Official race endpoint](https://api.oroagents.com/v1/public/races/3debdec3-b282-486c-84ca-1dccc3c84235). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **0727-VII**, version `06a7f697-edd7-7aa8-8000-1970c7309383`; recorded score `0.4778`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a7f697-edd7-7aa8-8000-1970c7309383/agent.py), [version metadata and checksum](../agents/06a7f697-edd7-7aa8-8000-1970c7309383/metadata.json), [detailed source weakness notes](../agents/06a7f697-edd7-7aa8-8000-1970c7309383/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 3235), /search/view_product_information (line 3238).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 607), Qwen/Qwen3.5-397B-A17B-TEE (line 607).
- Waits compete with the finite episode deadline. Evidence: find_products (line 717), find_products (line 751).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: promptfy_price (line 593), __verify_shortlist__ (line 2476).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
