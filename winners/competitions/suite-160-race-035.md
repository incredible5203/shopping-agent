# Suite 160, race 35

Competition type: ORO Bench 6: generated store worlds (world contract 8). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `7ca62eda-a5be-4412-82fa-0ff545a00fa2`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-11-25T19:00:02.039695. Completed (UTC): 2026-11-26T04:03:26.447529.

[Official race endpoint](https://api.oroagents.com/v1/public/races/7ca62eda-a5be-4412-82fa-0ff545a00fa2). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Markkefir**, version `06b003b8-9713-7480-8000-584b2b1785cd`; recorded score `0.1945`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06b003b8-9713-7480-8000-584b2b1785cd/agent.py), [version metadata and checksum](../agents/06b003b8-9713-7480-8000-584b2b1785cd/metadata.json), [detailed source weakness notes](../agents/06b003b8-9713-7480-8000-584b2b1785cd/analysis.md).

Priority review surfaces from this exact source:

- Category selection can mistake constant metadata for product type. Evidence: WILLOW_E2.birch_key_cat (line 2862), MapleEpisode (line 11664).
- Active shape parser caches first model failure permanently. Evidence: JUNIPER_G3A.umber_shape_read (line 8026), MapleEpisode (line 11664).
- Active cart-review override accepts missing ok and caches before inference. Evidence: ZEPHYR_G5A.onyx_check_cart (line 9945), MapleEpisode (line 11664).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: w30_world (line 2307), birch_key_cat (line 2862).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
