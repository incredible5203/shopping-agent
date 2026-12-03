# Suite 3, race 126

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `fe0e78b3-41d5-45c1-a9c5-bbf86a9eea34`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-08-17T19:00:11.094525. Completed (UTC): 2026-08-18T02:57:08.040933.

[Official race endpoint](https://api.oroagents.com/v1/public/races/fe0e78b3-41d5-45c1-a9c5-bbf86a9eea34). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Emerge victorious VI**, version `06a80709-de2f-78fe-8000-9ee92df8ce5a`; recorded score `0.45`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a80709-de2f-78fe-8000-9ee92df8ce5a/agent.py), [version metadata and checksum](../agents/06a80709-de2f-78fe-8000-9ee92df8ce5a/metadata.json), [detailed source weakness notes](../agents/06a80709-de2f-78fe-8000-9ee92df8ce5a/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 3210), /search/view_product_information (line 3215).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: attr_key_bonus (line 10799), attr_line_ok (line 10817).
- Fixed spending and timing policies need live calibration. Evidence: HOST_SOFT_CAP_EASY = 220.0 (line 12768), HOST_SOFT_CAP_HARD = 125.0 (line 12769).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 765), Qwen/Qwen3.5-397B-A17B-TEE (line 765).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
