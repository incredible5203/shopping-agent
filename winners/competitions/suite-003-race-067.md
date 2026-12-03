# Suite 3, race 67

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `031bada0-3c72-4d9a-814a-8266ae1e93fe`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-19T19:00:03.774791. Completed (UTC): 2026-06-20T01:46:57.667573.

[Official race endpoint](https://api.oroagents.com/v1/public/races/031bada0-3c72-4d9a-814a-8266ae1e93fe). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **pesto**, version `06a335c3-c412-72c8-8000-7c0570f08c1f`; recorded score `0.7667`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a335c3-c412-72c8-8000-7c0570f08c1f/agent.py), [version metadata and checksum](../agents/06a335c3-c412-72c8-8000-7c0570f08c1f/metadata.json), [detailed source weakness notes](../agents/06a335c3-c412-72c8-8000-7c0570f08c1f/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 4190), /search/view_product_information (line 618).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: _alt_probe_recording_muted (line 7893), _alt_probe_reset (line 7896).
- Literal model choices create an availability dependency. Evidence: deepseek-ai/DeepSeek-V3.1-TEE (line 60), deepseek-ai/DeepSeek-V3-0324-TEE (line 60).
- Waits compete with the finite episode deadline. Evidence: acquire (line 305), invoke (line 364).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
