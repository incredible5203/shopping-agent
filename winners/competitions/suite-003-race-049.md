# Suite 3, race 49

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `5581e81c-72bf-4838-8840-0d22d4f49383`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-01T19:00:10.950086. Completed (UTC): 2026-06-02T04:06:45.043698.

[Official race endpoint](https://api.oroagents.com/v1/public/races/5581e81c-72bf-4838-8840-0d22d4f49383). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **YouKnowIt**, version `06a1c33a-18a8-748e-8000-f2cc51456165`; recorded score `0.5815`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a1c33a-18a8-748e-8000-f2cc51456165/agent.py), [version metadata and checksum](../agents/06a1c33a-18a8-748e-8000-f2cc51456165/metadata.json), [detailed source weakness notes](../agents/06a1c33a-18a8-748e-8000-f2cc51456165/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 129), /search/view_product_information (line 913).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _score_attr_overlap (line 1067), _probe_price_edges (line 2294).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 35), deepseek-ai/DeepSeek-V3-0324-TEE (line 37).
- Waits compete with the finite episode deadline. Evidence: _enforce_call_spacing (line 647), _cobalt_net_infer_respect_min_gap (line 8960).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
