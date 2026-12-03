# Suite 3, race 15

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `cd9bce64-3f3c-4364-85b9-b5b6d47a48c6`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-04-28T19:00:30.769458. Completed (UTC): 2026-04-29T00:55:33.828433.

[Official race endpoint](https://api.oroagents.com/v1/public/races/cd9bce64-3f3c-4364-85b9-b5b6d47a48c6). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **tot**, version `069eec7a-3471-727a-8000-e2df7af040f2`; recorded score `0.5`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/069eec7a-3471-727a-8000-e2df7af040f2/agent.py), [version metadata and checksum](../agents/069eec7a-3471-727a-8000-e2df7af040f2/metadata.json), [detailed source weakness notes](../agents/069eec7a-3471-727a-8000-e2df7af040f2/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 44), /search/view_product_information (line 45).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _scan_product_attributes (line 1426).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 154), openai/gpt-oss-120b-TEE (line 157).
- Waits compete with the finite episode deadline. Evidence: wait_for_slot (line 100), execute (line 126).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
