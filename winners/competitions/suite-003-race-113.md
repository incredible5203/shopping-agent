# Suite 3, race 113

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `d45ac300-a740-40ae-b455-fcc0a57ce61d`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-04T19:00:03.551498. Completed (UTC): 2026-08-05T04:13:04.766366.

[Official race endpoint](https://api.oroagents.com/v1/public/races/d45ac300-a740-40ae-b455-fcc0a57ce61d). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **my wife**, version `06a6c28a-f814-77b6-8000-06431b25e9e7`; recorded score `0.4667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a6c28a-f814-77b6-8000-06431b25e9e7/agent.py), [version metadata and checksum](../agents/06a6c28a-f814-77b6-8000-06431b25e9e7/metadata.json), [detailed source weakness notes](../agents/06a6c28a-f814-77b6-8000-06431b25e9e7/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 3571), /search/view_product_information (line 3592).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_key_bonus (line 1912), attr_line_ok (line 1927).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 733), Qwen/Qwen3.5-397B-A17B-TEE (line 733).
- Waits compete with the finite episode deadline. Evidence: view_products (line 938), find_products (line 4609).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
