# Suite 3, race 85

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `f5371fcc-d022-4290-8b4e-427752afa948`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-07T19:00:03.456516. Completed (UTC): 2026-07-08T03:10:25.813503.

[Official race endpoint](https://api.oroagents.com/v1/public/races/f5371fcc-d022-4290-8b4e-427752afa948). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **dominate**, version `06a4c98d-d730-7fd7-8000-95be47becfd0`; recorded score `0.7167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a4c98d-d730-7fd7-8000-95be47becfd0/agent.py), [version metadata and checksum](../agents/06a4c98d-d730-7fd7-8000-95be47becfd0/metadata.json), [detailed source weakness notes](../agents/06a4c98d-d730-7fd7-8000-95be47becfd0/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 534), /search/view_product_information (line 555).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: format_verification_probe (line 361), __weigh_attr_valid__ (line 2810).
- Literal model choices create an availability dependency. Evidence: google/gemma-4-31b-it (line 741), deepseek/deepseek-v3.2 (line 744).
- Waits compete with the finite episode deadline. Evidence: P_UG18_P_inference (line 774), find_products (line 2090).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
