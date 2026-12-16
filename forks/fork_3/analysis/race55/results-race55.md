# Race 55 results for fork_3 v5 and fork_2 v18

The [public race record](https://api.oroagents.com/v1/public/races/743d92b6-7b21-471a-83db-e42f9459ab1e)
shows 149 scored entries and completion on December 16, 2026 at 01:26:39 UTC. The table uses the race-55
window in each linked status response. The final column is membership in the
[race 56 list](https://api.oroagents.com/v1/public/races/83fbbddd-0cb1-4db2-99e8-d311ca5b5351) at 01:40 UTC.

| Version | Rank | Raw score | Anchor | Difference | Weighted score | Eliminated in 55 | In 56 |
|---|---:|---:|---:|---:|---:|---|---|
| [fork_3 v5 (me v2)](https://api.oroagents.com/v1/public/agent-versions/06b21289-8008-77b2-8000-49da91954453/status) | 81 | 0.2389 | 0.2624 | -0.0235 | 0.2412 | Yes | No |
| [fork_2 v18 (train v5)](https://api.oroagents.com/v1/public/agent-versions/06b1ffcf-5e69-7ed8-8000-3a258824ea4f/status) | 87 | 0.2334 | 0.2624 | -0.0290 | 0.2460 | Yes | No |
| [sasu_v8](https://api.oroagents.com/v1/public/agent-versions/06b18422-cab0-7988-8000-c61201e76116/status) | 49 | 0.2500 | 0.2624 | -0.0124 | 0.2560 | No | Yes |

**R1 and R2.** Both team entries fell below the anchor and neither carried. The API still reports
qualifying state `ELIGIBLE`. The elimination field and the next race list determine carry here.
XING v2 was on the early qualifier list but absent from the final roster. Use the weaker substitute
comparison in the [registration](preregistration-race55-v5.md), with `sasu_v8` and the harvested median.

At 01:40 UTC both validator records for `me` reported `detail_released: false`. The later
[full readout](readout-race55-v5.md) covers 540 public results. No race 55 stop rule fired.
The [scope B overpurchase](../../build-log-agent-v7.md#kl-and-a-known-overpurchase) remains open.
