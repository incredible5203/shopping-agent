# Suite 3, race 128

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `f5fea193-256b-49c9-a136-e2cef2e3e77e`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-19T19:00:11.524390. Completed (UTC): 2026-08-20T04:24:51.250065.

[Official race endpoint](https://api.oroagents.com/v1/public/races/f5fea193-256b-49c9-a136-e2cef2e3e77e). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **0727-VII**, version `06a7f697-edd7-7aa8-8000-1970c7309383`; recorded score `0.4722`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a7f697-edd7-7aa8-8000-1970c7309383/agent.py), [version metadata and checksum](../agents/06a7f697-edd7-7aa8-8000-1970c7309383/metadata.json), [detailed source weakness notes](../agents/06a7f697-edd7-7aa8-8000-1970c7309383/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 3235), /search/view_product_information (line 3238).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 607), Qwen/Qwen3.5-397B-A17B-TEE (line 607).
- Waits compete with the finite episode deadline. Evidence: find_products (line 717), find_products (line 751).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: promptfy_price (line 593), __verify_shortlist__ (line 2476).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
