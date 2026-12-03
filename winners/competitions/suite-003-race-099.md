# Suite 3, race 99

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `130f66f6-73e1-4b97-81cd-9862f083a4ef`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-21T19:00:11.884394. Completed (UTC): 2026-07-22T02:40:17.296606.

[Official race endpoint](https://api.oroagents.com/v1/public/races/130f66f6-73e1-4b97-81cd-9862f083a4ef). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **NoAgainNoTop3**, version `06a5e428-3010-7637-8000-07c880d88fcb`; recorded score `0.9056`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a5e428-3010-7637-8000-07c880d88fcb/agent.py), [version metadata and checksum](../agents/06a5e428-3010-7637-8000-07c880d88fcb/metadata.json), [detailed source weakness notes](../agents/06a5e428-3010-7637-8000-07c880d88fcb/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 32), /search/view_product_information (line 36).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_key_bonus (line 2497), attr_line_ok (line 2509).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 765), moonshotai/Kimi-K2.5-TEE (line 765).
- Waits compete with the finite episode deadline. Evidence: find_products (line 889), view_products (line 909).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
