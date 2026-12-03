# Suite 3, race 60

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `6c4c083b-211e-4d09-9705-9f14c59bab64`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-12T19:00:06.504470. Completed (UTC): 2026-06-13T01:34:33.818831.

[Official race endpoint](https://api.oroagents.com/v1/public/races/6c4c083b-211e-4d09-9705-9f14c59bab64). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **fly**, version `06a269ce-983b-7cb9-8000-bb33d91c567c`; recorded score `0.6667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a269ce-983b-7cb9-8000-bb33d91c567c/agent.py), [version metadata and checksum](../agents/06a269ce-983b-7cb9-8000-bb33d91c567c/metadata.json), [detailed source weakness notes](../agents/06a269ce-983b-7cb9-8000-bb33d91c567c/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 166), /search/view_product_information (line 1255).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: p_iterate_flat_attribute_pairs_from_detail (line 1394), p_score_attribute_text_overlap (line 1417).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 40), google/gemma-4-31B-turbo-TEE (line 43).
- Waits compete with the finite episode deadline. Evidence: p_invoke_sandbox_tool_with_gap_and_retry (line 1136), acquire (line 503).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
