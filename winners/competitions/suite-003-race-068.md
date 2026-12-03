# Suite 3, race 68

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `bb421d8d-de8d-45a9-b60f-270f010f5ff3`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-20T19:00:09.524947. Completed (UTC): 2026-06-21T01:58:35.547857.

[Official race endpoint](https://api.oroagents.com/v1/public/races/bb421d8d-de8d-45a9-b60f-270f010f5ff3). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **samurai**, version `06a36db4-ffc6-7f74-8000-1ed1815f20ae`; recorded score `0.7334`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a36db4-ffc6-7f74-8000-1ed1815f20ae/agent.py), [version metadata and checksum](../agents/06a36db4-ffc6-7f74-8000-1ed1815f20ae/metadata.json), [detailed source weakness notes](../agents/06a36db4-ffc6-7f74-8000-1ed1815f20ae/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 5603), /search/view_product_information (line 502).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _ij_probe_unrecorded (line 64), P_P__pl2_attr_coverage (line 1278).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.2-TEE (line 1812), deepseek/deepseek-v3.2 (line 1813).
- Waits compete with the finite episode deadline. Evidence: V_V_wait_before_next_attempt (line 5595), V_V_enforce_tool_call_spacing (line 5822).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
