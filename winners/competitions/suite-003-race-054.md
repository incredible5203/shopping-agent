# Suite 3, race 54

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `1bf3d726-61f2-4c80-8c20-ffba92fec91c`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-06T19:00:03.249841. Completed (UTC): 2026-06-07T01:19:27.382400.

[Official race endpoint](https://api.oroagents.com/v1/public/races/1bf3d726-61f2-4c80-8c20-ffba92fec91c). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **pride**, version `06a20b5b-79c5-76c6-8000-4f0bdfed2172`; recorded score `0.5333`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a20b5b-79c5-76c6-8000-4f0bdfed2172/agent.py), [version metadata and checksum](../agents/06a20b5b-79c5-76c6-8000-4f0bdfed2172/metadata.json), [detailed source weakness notes](../agents/06a20b5b-79c5-76c6-8000-4f0bdfed2172/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 123), /search/view_product_information (line 668).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _bs_attr_score (line 818), _bs_case_attr_score (line 832).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 29), deepseek-ai/DeepSeek-V3-0324-TEE (line 31).
- Waits compete with the finite episode deadline. Evidence: _bs_call_api (line 453), acquire (line 382).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
