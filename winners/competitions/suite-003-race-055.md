# Suite 3, race 55

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `2dfff865-6fda-466a-a626-f0c89646a604`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-06-07T19:00:23.444674. Completed (UTC): 2026-06-08T06:05:46.433937.

[Official race endpoint](https://api.oroagents.com/v1/public/races/2dfff865-6fda-466a-a626-f0c89646a604). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **black**, version `06a25246-7450-7672-8000-610d4d52c6f7`; recorded score `0.7`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a25246-7450-7672-8000-610d4d52c6f7/agent.py), [version metadata and checksum](../agents/06a25246-7450-7672-8000-610d4d52c6f7/metadata.json), [detailed source weakness notes](../agents/06a25246-7450-7672-8000-610d4d52c6f7/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 240), /search/view_product_information (line 3368).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __getattr__ (line 744), koko_is_probe_deadline_open (line 986).
- Literal model choices create an availability dependency. Evidence: deepseek/deepseek-v3.2 (line 210), google/gemma-4-31b-it (line 210).
- Waits compete with the finite episode deadline. Evidence: koko_acquire (line 735), _koko_sleep_catalog_inter_call_gap (line 3356).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
