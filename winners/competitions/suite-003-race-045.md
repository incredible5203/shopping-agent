# Suite 3, race 45

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `2dc0ef5a-cc56-4bf8-9dbd-51c100682bbd`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-28T19:00:12.448493. Completed (UTC): 2026-05-29T00:34:12.678066.

[Official race endpoint](https://api.oroagents.com/v1/public/races/2dc0ef5a-cc56-4bf8-9dbd-51c100682bbd). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **duty**, version `06a0fc87-0dbf-7a0a-8000-03623590051d`; recorded score `0.5667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a0fc87-0dbf-7a0a-8000-03623590051d/agent.py), [version metadata and checksum](../agents/06a0fc87-0dbf-7a0a-8000-03623590051d/metadata.json), [detailed source weakness notes](../agents/06a0fc87-0dbf-7a0a-8000-03623590051d/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 42), /search/view_product_information (line 456).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_score (line 583), _case_attr_score (line 596).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 17), deepseek-ai/DeepSeek-V3-0324-TEE (line 17).
- Waits compete with the finite episode deadline. Evidence: acquire (line 230), call_api (line 280).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
