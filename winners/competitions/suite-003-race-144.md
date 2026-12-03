# Suite 3, race 144

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `8276e799-b85c-499a-929d-8ace0825453c`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-09-04T19:00:22.638171. Completed (UTC): 2026-09-05T04:56:27.810640.

[Official race endpoint](https://api.oroagents.com/v1/public/races/8276e799-b85c-499a-929d-8ace0825453c). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **0828**, version `06a9428a-b1d0-7bd0-8000-694db27d6432`; recorded score `0.5667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a9428a-b1d0-7bd0-8000-694db27d6432/agent.py), [version metadata and checksum](../agents/06a9428a-b1d0-7bd0-8000-694db27d6432/metadata.json), [detailed source weakness notes](../agents/06a9428a-b1d0-7bd0-8000-694db27d6432/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 4508), /search/view_product_information (line 4513).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __probe_shop_slot__ (line 3405), __cross_attribute_pool__ (line 3810).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 1842), deepseek-ai/DeepSeek-V3.2-TEE (line 1843).
- Waits compete with the finite episode deadline. Evidence: search (line 1938), view (line 1967).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
