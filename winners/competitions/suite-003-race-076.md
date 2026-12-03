# Suite 3, race 76

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `5297a35e-c540-429f-89fd-2594298025e9`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-28T19:00:26.611532. Completed (UTC): 2026-06-29T03:09:00.849705.

[Official race endpoint](https://api.oroagents.com/v1/public/races/5297a35e-c540-429f-89fd-2594298025e9). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **pig-double-red**, version `06a3e333-7040-78b5-8000-638a8c49401a`; recorded score `0.6667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a3e333-7040-78b5-8000-638a8c49401a/agent.py), [version metadata and checksum](../agents/06a3e333-7040-78b5-8000-638a8c49401a/metadata.json), [detailed source weakness notes](../agents/06a3e333-7040-78b5-8000-638a8c49401a/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 75), /search/view_product_information (line 136).
- Literal model choices create an availability dependency. Evidence: deepseek/deepseek-v3.2 (line 3608), deepseek/deepseek-chat-v3.1 (line 3608).
- Broad exception fallbacks can erase the distinction between failure and evidence. Evidence: find_product (line 22), find_product (line 27).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
