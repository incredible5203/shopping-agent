# Suite 3, race 120

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `83caaa08-28a7-49ed-8bed-f98c8c388ce5`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-11T19:00:13.325196. Completed (UTC): 2026-08-12T04:24:19.836807.

[Official race endpoint](https://api.oroagents.com/v1/public/races/83caaa08-28a7-49ed-8bed-f98c8c388ce5). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **why not toptoptop**, version `06a79f1b-04d0-74f8-8000-17d5d957b8f0`; recorded score `0.4834`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a79f1b-04d0-74f8-8000-17d5d957b8f0/agent.py), [version metadata and checksum](../agents/06a79f1b-04d0-74f8-8000-17d5d957b8f0/metadata.json), [detailed source weakness notes](../agents/06a79f1b-04d0-74f8-8000-17d5d957b8f0/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 65), /search/view_product_information (line 69).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_key_bonus (line 1781), attr_line_ok (line 1796).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 719), moonshotai/Kimi-K2.5-TEE (line 719).
- Waits compete with the finite episode deadline. Evidence: view_products (line 872), find_products (line 912).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
