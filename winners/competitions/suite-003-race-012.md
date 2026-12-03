# Suite 3, race 12

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `426d7d24-f8a2-476b-a5a8-8f57b6c8ceca`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-25T19:00:06.084991. Completed (UTC): 2026-04-26T00:34:25.335436.

[Official race endpoint](https://api.oroagents.com/v1/public/races/426d7d24-f8a2-476b-a5a8-8f57b6c8ceca). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **promising**, version `069eba98-cacb-7936-8000-481b5437b2b8`; recorded score `0.516`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069eba98-cacb-7936-8000-481b5437b2b8/agent.py), [version metadata and checksum](../agents/069eba98-cacb-7936-8000-481b5437b2b8/metadata.json), [detailed source weakness notes](../agents/069eba98-cacb-7936-8000-481b5437b2b8/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 534), /search/view_product_information (line 3771).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __getattr__ (line 149), probe_max_prices (line 6194).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 237), openai/gpt-oss-120b-TEE (line 240).
- Waits compete with the finite episode deadline. Evidence: _P__wait_for_oro_request_slot (line 473), _P_safe_tool_call (line 487).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
