# Suite 3, race 70

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `01b0a5cf-d78a-417a-a419-018cf4a52351`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-22T19:00:02.768874. Completed (UTC): 2026-06-23T01:36:16.826560.

[Official race endpoint](https://api.oroagents.com/v1/public/races/01b0a5cf-d78a-417a-a419-018cf4a52351). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **beam**, version `06a37e0f-b64f-7503-8000-9297e9b6221d`; recorded score `0.7167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a37e0f-b64f-7503-8000-9297e9b6221d/agent.py), [version metadata and checksum](../agents/06a37e0f-b64f-7503-8000-9297e9b6221d/metadata.json), [detailed source weakness notes](../agents/06a37e0f-b64f-7503-8000-9297e9b6221d/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 12143), /search/view_product_information (line 622).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _alt_quiet_probe (line 52), _alt_probe_product (line 111).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 183), deepseek-ai/DeepSeek-V3-0324-TEE (line 183).
- Waits compete with the finite episode deadline. Evidence: _wnd_call_api (line 12325), acquire (line 396).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
