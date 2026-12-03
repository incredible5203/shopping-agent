# Suite 3, race 6

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `aa30e247-de6a-4c48-a41b-ef02acc3104f`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-19T19:00:25.310151. Completed (UTC): 2026-04-20T03:28:59.488287.

[Official race endpoint](https://api.oroagents.com/v1/public/races/aa30e247-de6a-4c48-a41b-ef02acc3104f). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **klor**, version `069e485f-f8fe-769c-8000-945c4e8ba887`; recorded score `0.633`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069e485f-f8fe-769c-8000-945c4e8ba887/agent.py), [version metadata and checksum](../agents/069e485f-f8fe-769c-8000-945c4e8ba887/metadata.json), [detailed source weakness notes](../agents/069e485f-f8fe-769c-8000-945c4e8ba887/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 360), /search/view_product_information (line 428).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 62), deepseek-ai/DeepSeek-V3.1-TEE (line 63).
- Waits compete with the finite episode deadline. Evidence: _wait_for_oro_request_slot (line 294), safe_tool_call (line 307).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: _verify_shop_voucher_budget (line 2179).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
