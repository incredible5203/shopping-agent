# Suite 3, race 43

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `51c099ac-221b-46df-ab2c-0e8933c8de30`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-26T19:00:18.436362. Completed (UTC): 2026-05-27T02:37:46.364154.

[Official race endpoint](https://api.oroagents.com/v1/public/races/51c099ac-221b-46df-ab2c-0e8933c8de30). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **222**, version `06a151f0-8dc2-7928-8000-a29b76881f3a`; recorded score `0.6333`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a151f0-8dc2-7928-8000-a29b76881f3a/agent.py), [version metadata and checksum](../agents/06a151f0-8dc2-7928-8000-a29b76881f3a/metadata.json), [detailed source weakness notes](../agents/06a151f0-8dc2-7928-8000-a29b76881f3a/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 371), /search/view_product_information (line 437).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _pl2_attr_score (line 947), _pl2_case_attr_score (line 961).
- Literal model choices create an availability dependency. Evidence: google/gemma-4-31B-turbo-TEE (line 226), deepseek-ai/DeepSeek-V3.1-TEE (line 227).
- Waits compete with the finite episode deadline. Evidence: block_until_slot (line 197), run_tool (line 202).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
