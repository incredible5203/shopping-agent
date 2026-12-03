# Suite 3, race 130

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `d8e5dabf-55d5-453e-8959-c445339b90ec`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-21T19:00:13.367767. Completed (UTC): 2026-08-22T02:13:15.682466.

[Official race endpoint](https://api.oroagents.com/v1/public/races/d8e5dabf-55d5-453e-8959-c445339b90ec). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **champion**, version `06a87402-c5cc-7141-8000-9bb8c1d64cef`; recorded score `0.6167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a87402-c5cc-7141-8000-9bb8c1d64cef/agent.py), [version metadata and checksum](../agents/06a87402-c5cc-7141-8000-9bb8c1d64cef/metadata.json), [detailed source weakness notes](../agents/06a87402-c5cc-7141-8000-9bb8c1d64cef/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 7460), /search/view_product_information (line 7465).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _cross_attribute_pool (line 6187), _probe_shop_slot (line 6351).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 925), deepseek/deepseek-v3.2 (line 929).
- Waits compete with the finite episode deadline. Evidence: find_products (line 1197), view_products (line 1232).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
