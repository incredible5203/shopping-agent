# Suite 3, race 90

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `260a5bf6-391d-4762-b79f-1600aae33a9c`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-12T19:00:26.110178. Completed (UTC): 2026-07-13T02:56:20.205704.

[Official race endpoint](https://api.oroagents.com/v1/public/races/260a5bf6-391d-4762-b79f-1600aae33a9c). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **I am angry**, version `06a52901-0bb5-7d9b-8000-0508eb60e88b`; recorded score `0.7222`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a52901-0bb5-7d9b-8000-0508eb60e88b/agent.py), [version metadata and checksum](../agents/06a52901-0bb5-7d9b-8000-0508eb60e88b/metadata.json), [detailed source weakness notes](../agents/06a52901-0bb5-7d9b-8000-0508eb60e88b/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 35), /search/view_product_information (line 58).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __weigh_attr_valid__ (line 1483), __verify_probe__ (line 2443).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 5372), deepseek-ai/DeepSeek-V3-0324-TEE (line 5372).
- Waits compete with the finite episode deadline. Evidence: acquire (line 5431), acquire (line 5438).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
