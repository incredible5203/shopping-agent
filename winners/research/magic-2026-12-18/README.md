# MAGIC v3 public release · 2026-12-18

The [public status](https://api.oroagents.com/v1/public/agent-versions/06b1ecfd-1371-786f-8000-5b873eb45357/status) returned `RELEASED` for MAGIC version 3 before retrieval. [Saved status](sources/06b1ecfd-1371-786f-8000-5b873eb45357/status.json) and [metadata](sources/06b1ecfd-1371-786f-8000-5b873eb45357/metadata.json) agree on availability at 2026-12-17 01:14:17.560739 UTC. The public artifact was retrieved on December 18 at 02:07:51 UTC. The expiring download URL was discarded.

[Original agent.py](sources/06b1ecfd-1371-786f-8000-5b873eb45357/agent.py) is stored unmodified and unexecuted. Its 822,023 bytes hash to SHA-256 `ef21166ac98cdd9c8e69317156940a14f0170ae1789848bb7cdfb3f1b8fafa49`.

[Race observations](sources/06b1ecfd-1371-786f-8000-5b873eb45357/races.json) retain the race header, this version's qualifier and the two public run identities and item counts for each race. The inputs were the public `/v1/public/races/{race_id}` and `/v1/public/agent-versions/{version}/problems?race_id={race_id}` responses. [Race 56](https://api.oroagents.com/v1/public/races/83fbbddd-0cb1-4db2-99e8-d311ca5b5351) names MAGIC v3 as winner. Its race rank was 1, weighted score 0.2904 and raw score 0.2778. The rolling status window lists raw rank 18 for that race. The qualifying score was 0.9167. At capture, the next race had an aggregate in the status window but no released episode details.

[The fork record](../../../forks/fork_5/README.md) links the frozen reference and [analysis of 720 public evaluations](../../../forks/fork_5/analysis/v0/README.md). Only the fork copy was used for offline behavior checks.
