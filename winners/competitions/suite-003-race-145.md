# Suite 3, race 145

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `2a90d3fe-b4c3-4ca2-9526-d1eb383728be`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-05T19:00:04.777136. Completed (UTC): 2026-09-06T04:18:53.737377.

[Official race endpoint](https://api.oroagents.com/v1/public/races/2a90d3fe-b4c3-4ca2-9526-d1eb383728be). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **iWillbeSUPER**, version `06a99c24-0a16-7081-8000-b5c193904b0f`; recorded score `0.45`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a99c24-0a16-7081-8000-b5c193904b0f/agent.py), [version metadata and checksum](../agents/06a99c24-0a16-7081-8000-b5c193904b0f/metadata.json), [detailed source weakness notes](../agents/06a99c24-0a16-7081-8000-b5c193904b0f/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 109), /search/view_product_information (line 117).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: PF_S_probe_token_stats (line 3920), _cross_attribute_pool (line 9992).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 944), Qwen/Qwen3.5-397B-A17B-TEE (line 944).
- Waits compete with the finite episode deadline. Evidence: find_products (line 1071), find_products (line 1111).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
