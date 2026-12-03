# Suite 3, race 125

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `47f98577-4c83-46de-ad7a-946b5703a875`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-16T19:00:06.344242. Completed (UTC): 2026-08-17T03:21:11.584328.

[Official race endpoint](https://api.oroagents.com/v1/public/races/47f98577-4c83-46de-ad7a-946b5703a875). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Victory for oro**, version `06a7db6f-d535-7545-8000-e915540dc080`; recorded score `0.6333`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a7db6f-d535-7545-8000-e915540dc080/agent.py), [version metadata and checksum](../agents/06a7db6f-d535-7545-8000-e915540dc080/metadata.json), [detailed source weakness notes](../agents/06a7db6f-d535-7545-8000-e915540dc080/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 60), /search/view_product_information (line 68).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_key_bonus (line 2184), attr_line_ok (line 2202).
- Fixed spending and timing policies need live calibration. Evidence: _HOST_SOFT_CAP_EASY = 220.0 (line 14690), _HOST_SOFT_CAP_HARD = 125.0 (line 14691).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 901), Qwen/Qwen3.5-397B-A17B-TEE (line 901).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
