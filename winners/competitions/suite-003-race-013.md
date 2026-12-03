# Suite 3, race 13

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `a616b290-bbaa-45b4-94e5-41f917482f4d`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-26T19:00:18.714538. Completed (UTC): 2026-04-27T01:12:53.345756.

[Official race endpoint](https://api.oroagents.com/v1/public/races/a616b290-bbaa-45b4-94e5-41f917482f4d). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **hmm-v2**, version `069e7aee-8dde-7cf5-8000-5dc93b83e579`; recorded score `0.605`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069e7aee-8dde-7cf5-8000-5dc93b83e579/agent.py), [version metadata and checksum](../agents/069e7aee-8dde-7cf5-8000-5dc93b83e579/metadata.json), [detailed source weakness notes](../agents/069e7aee-8dde-7cf5-8000-5dc93b83e579/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 44), /search/view_product_information (line 45).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _scan_product_attributes (line 1178).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 154), openai/gpt-oss-120b-TEE (line 157).
- Waits compete with the finite episode deadline. Evidence: wait_for_slot (line 100), execute (line 126).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
