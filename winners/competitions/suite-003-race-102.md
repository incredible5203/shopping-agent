# Suite 3, race 102

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `dca3dd1f-c991-44ee-bfb7-29847b1c8efc`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-24T19:00:03.104230. Completed (UTC): 2026-07-25T03:56:39.585604.

[Official race endpoint](https://api.oroagents.com/v1/public/races/dca3dd1f-c991-44ee-bfb7-29847b1c8efc). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **MUSK**, version `06a60b52-9217-7970-8000-1c34ca5f9201`; recorded score `0.7834`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a60b52-9217-7970-8000-1c34ca5f9201/agent.py), [version metadata and checksum](../agents/06a60b52-9217-7970-8000-1c34ca5f9201/metadata.json), [detailed source weakness notes](../agents/06a60b52-9217-7970-8000-1c34ca5f9201/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 1756), /search/view_product_information (line 2115).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: essence_alt_quiet_probe (line 41), dial_alt_probe_product (line 625).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 2127), deepseek-ai/DeepSeek-V3-0324-TEE (line 2127).
- Waits compete with the finite episode deadline. Evidence: charge_during_96f182 (line 517), bounce_cram_b147b9 (line 1887).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
