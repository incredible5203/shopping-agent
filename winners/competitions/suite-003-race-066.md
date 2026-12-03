# Suite 3, race 66

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `12a3a3ff-b28f-4f87-aad9-a178234868c0`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-18T19:00:11.254775. Completed (UTC): 2026-06-19T02:07:12.543842.

[Official race endpoint](https://api.oroagents.com/v1/public/races/12a3a3ff-b28f-4f87-aad9-a178234868c0). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **radiant**, version `06a33c7d-634f-7b9d-8000-9ab24e9f3f35`; recorded score `0.5667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a33c7d-634f-7b9d-8000-9ab24e9f3f35/agent.py), [version metadata and checksum](../agents/06a33c7d-634f-7b9d-8000-9ab24e9f3f35/metadata.json), [detailed source weakness notes](../agents/06a33c7d-634f-7b9d-8000-9ab24e9f3f35/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 211), /search/view_product_information (line 4780).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _alt_host_probe (line 844), score_listing_attribute_overlap (line 5200).
- Literal model choices create an availability dependency. Evidence: google/gemma-4-31B-turbo-TEE (line 4632), deepseek-ai/DeepSeek-V3.1-TEE (line 4634).
- Waits compete with the finite episode deadline. Evidence: _throttle (line 127), acquire (line 470).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
