# Suite 3, race 140

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `5fb6bc8a-d251-4e56-b24b-9a3ca8a78496`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-31T19:00:07.375994. Completed (UTC): 2026-09-01T04:49:55.691046.

[Official race endpoint](https://api.oroagents.com/v1/public/races/5fb6bc8a-d251-4e56-b24b-9a3ca8a78496). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **CanCanCan**, version `06a921b2-a343-7d7e-8000-02fb615690fa`; recorded score `0.65`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a921b2-a343-7d7e-8000-02fb615690fa/agent.py), [version metadata and checksum](../agents/06a921b2-a343-7d7e-8000-02fb615690fa/metadata.json), [detailed source weakness notes](../agents/06a921b2-a343-7d7e-8000-02fb615690fa/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 8942), /search/view_product_information (line 8946).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __probe_price_edges__ (line 3712), _cross_attribute_pool (line 8336).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 148), Qwen/Qwen3.5-397B-A17B-TEE (line 148).
- Waits compete with the finite episode deadline. Evidence: find_products (line 1604), view_products (line 1633).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
