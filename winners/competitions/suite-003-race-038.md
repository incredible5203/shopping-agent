# Suite 3, race 38

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `42b1a102-b17e-4e89-bd7f-5471244f0baa`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-05-21T19:00:09.538369. Completed (UTC): 2026-05-22T02:11:30.393173.

[Official race endpoint](https://api.oroagents.com/v1/public/races/42b1a102-b17e-4e89-bd7f-5471244f0baa). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Adrien**, version `06a07aab-e3cd-73e8-8000-390b8dffbdf5`; recorded score `0.7334`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a07aab-e3cd-73e8-8000-390b8dffbdf5/agent.py), [version metadata and checksum](../agents/06a07aab-e3cd-73e8-8000-390b8dffbdf5/metadata.json), [detailed source weakness notes](../agents/06a07aab-e3cd-73e8-8000-390b8dffbdf5/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 149), /search/view_product_information (line 885).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _attr_score (line 1049), _case_attr_score (line 1064).
- Literal model choices create an availability dependency. Evidence: deepseek/deepseek-v3.2 (line 35), google/gemma-4-31b-it (line 37).
- Waits compete with the finite episode deadline. Evidence: acquire (line 460), _sleep_backoff (line 574).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
