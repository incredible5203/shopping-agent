# Suite 3, race 72

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `c7840461-ee68-4fd3-b19d-a932cd6acb21`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-24T19:00:08.734036. Completed (UTC): 2026-06-25T01:40:10.399668.

[Official race endpoint](https://api.oroagents.com/v1/public/races/c7840461-ee68-4fd3-b19d-a932cd6acb21). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **titan**, version `06a39724-b1c3-74b6-8000-5537191736ab`; recorded score `0.7167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a39724-b1c3-74b6-8000-5537191736ab/agent.py), [version metadata and checksum](../agents/06a39724-b1c3-74b6-8000-5537191736ab/metadata.json), [detailed source weakness notes](../agents/06a39724-b1c3-74b6-8000-5537191736ab/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 7039), /search/view_product_information (line 854).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_score (line 1027), _case_attr_score (line 1042).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 30), deepseek-ai/DeepSeek-V3-0324-TEE (line 32).
- Waits compete with the finite episode deadline. Evidence: _tool_retry_backoff_sleep (line 641), _respect_registered_tool_gap (line 628).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
