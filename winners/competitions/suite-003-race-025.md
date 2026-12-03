# Suite 3, race 25

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `6344338e-80bf-41af-bce0-a94326d7db32`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-08T19:00:07.533681. Completed (UTC): 2026-05-09T04:25:29.583310.

[Official race endpoint](https://api.oroagents.com/v1/public/races/6344338e-80bf-41af-bce0-a94326d7db32). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **earth**, version `069f9a58-8fd6-77d0-8000-081919bf0464`; recorded score `0.564`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069f9a58-8fd6-77d0-8000-081919bf0464/agent.py), [version metadata and checksum](../agents/069f9a58-8fd6-77d0-8000-081919bf0464/metadata.json), [detailed source weakness notes](../agents/069f9a58-8fd6-77d0-8000-081919bf0464/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 368), /search/view_product_information (line 1367).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _product_run_verification_probe (line 2273), _attribute_coverage_ratio (line 1140).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 95), google/gemma-4-31B-turbo-TEE (line 96).
- Waits compete with the finite episode deadline. Evidence: wait (line 213), dispatch (line 229).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
