# Suite 3, race 82

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `32e8d3e5-4491-44eb-a343-dbb2cbe44b7a`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-04T19:00:11.950778. Completed (UTC): 2026-07-05T02:16:44.504171.

[Official race endpoint](https://api.oroagents.com/v1/public/races/32e8d3e5-4491-44eb-a343-dbb2cbe44b7a). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **9hr**, version `06a420e8-9ddf-7e1f-8000-8d912a57e194`; recorded score `0.75`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a420e8-9ddf-7e1f-8000-8d912a57e194/agent.py), [version metadata and checksum](../agents/06a420e8-9ddf-7e1f-8000-8d912a57e194/metadata.json), [detailed source weakness notes](../agents/06a420e8-9ddf-7e1f-8000-8d912a57e194/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 79), /search/view_product_information (line 4213).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: iterate_flat_attribute_pairs_from_detail (line 1836), score_attribute_text_overlap (line 1842).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 40), google/gemma-4-31B-turbo-TEE (line 40).
- Waits compete with the finite episode deadline. Evidence: acquire (line 266), invoke (line 1008).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
