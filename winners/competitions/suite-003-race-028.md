# Suite 3, race 28

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `9d40ffc5-6a2c-4ff8-a198-f6737b7fc2ad`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-11T19:00:12.356076. Completed (UTC): 2026-05-12T01:45:40.398317.

[Official race endpoint](https://api.oroagents.com/v1/public/races/9d40ffc5-6a2c-4ff8-a198-f6737b7fc2ad). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Apex_19**, version `069f6e68-965f-7636-8000-c45235bf3080`; recorded score `0.6512`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069f6e68-965f-7636-8000-c45235bf3080/agent.py), [version metadata and checksum](../agents/069f6e68-965f-7636-8000-c45235bf3080/metadata.json), [detailed source weakness notes](../agents/069f6e68-965f-7636-8000-c45235bf3080/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 1199), /search/view_product_information (line 4238).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _ingest_attr_values (line 798).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 141), deepseek-ai/DeepSeek-V3-0324-TEE (line 142).
- Waits compete with the finite episode deadline. Evidence: aurora_wait_rpm (line 1188), aurora_post_inference (line 1208).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
