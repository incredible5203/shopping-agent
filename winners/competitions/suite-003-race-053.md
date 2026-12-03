# Suite 3, race 53

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `96f67f34-0f09-4f61-9da9-aa4752be47ed`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-05T19:00:13.422151. Completed (UTC): 2026-06-06T00:54:00.792705.

[Official race endpoint](https://api.oroagents.com/v1/public/races/96f67f34-0f09-4f61-9da9-aa4752be47ed). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **DirtyHabibi**, version `06a225a6-65df-75b0-8000-46be30bf3b6c`; recorded score `0.6167`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a225a6-65df-75b0-8000-46be30bf3b6c/agent.py), [version metadata and checksum](../agents/06a225a6-65df-75b0-8000-46be30bf3b6c/metadata.json), [detailed source weakness notes](../agents/06a225a6-65df-75b0-8000-46be30bf3b6c/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 777), /search/view_product_information (line 1799).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: probe_open (line 391), probe_window_open (line 422).
- Literal model choices create an availability dependency. Evidence: deepseek/deepseek-v3.2 (line 769), google/gemma-4-31b-it (line 769).
- Waits compete with the finite episode deadline. Evidence: acquire (line 871), bx_enforce_tool_call_spacing (line 1507).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
