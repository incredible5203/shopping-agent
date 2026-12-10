# fork_2 v0 on emerald/hot2: accepted (December 10, 2026)

The [ledger](ledger.json) holds the receipt, the staging checks, the cost projection and the measurements.

| | |
|---|---|
| Receipt | `ACCEPTED`, version `06b1a93e-1129-7e5d-8000-8f587de472cd`, agent `train`, next submission allowed 2026-12-11 05:58:27 UTC |
| Wallet / hotkey | `emerald` / `hot2` (`5G1ZDXqu…7UfUB`, UID 188). It was the proposed hotkey, so the recommendation ("recommended with cautions", [check](../fork2-v0-hotkey-check-2026-12-10/README.md)) was followed. |
| Artifact | [`forks/fork_2/agent_v0.py`](../../../forks/fork_2/agent_v0.py), P-O2, frozen in `233149d56`, 747,005 bytes (the receipt matches), SHA-256 `7c605e8d…fdb6` |
| Staging (11:55 UTC) | The exact bytes were taken from `233149d56`, with the hash and size asserted. `sasu_v8` was `RELEASED` (code public from 01:31:23 UTC). The name `train` occurs nowhere in the artifact. |
| Server status at 11:59 UTC | Submitted 11:58:25 UTC, version 1, suite 160, `RUNNING` (qualifying, 0 of 2 successes). Code public from 2026-12-15 11:58 UTC. Race 50 qualifying closes 19:00 UTC (threshold 0.55). |
| Cost projection | With the validator's share: qualifying $0.63 of $1.60; race about $2.29 of $4.00. Ceiling $0.0377 per episode, with a pre-call check. |

**Originality at submission.**

| Compared with | Structural Jaccard | Prompt Jaccard | Identical functions | Shared prompt paragraphs |
|---|---|---|---|---|
| Source `sasu_v8` (public) | 0.890 | 0.946 | 1,004 | 177 |
| 29 team sources and submitted versions | at most 0.012 | | 0 | 0 |

**What this shows.**
- The admission passed with the source similarity recorded in the check. That similarity was the open caution, because the team's VENUS fork R3 had been rejected at 0.969 / 0.947.
- Admission is not qualification. Follow the qualifying result on the public status API, and record it here as a new observation.

No key, management key or wallet secret is recorded here.

## Qualifying result (observed 2026-12-10 12:10 UTC)

`ELIGIBLE`, final score **0.9333**, active qualifier in race 50. Both qualifying runs scored 0.9333 (28 of 30 passed
each), completed 12:01 UTC. The four failed episodes are all `request_not_met`:

| Run | Task | Ending | Steps |
|---|---|---|---|
| 0 | `t-6d9462687c` | order | 13 |
| 0 | `t-fc0b16b797` | order | 31 |
| 1 | `t-fc0b16b797` | order | 34 |
| 1 | `t-108fbf1075` | decline | 30 |

`t-fc0b16b797` failed in both runs; it is the glasses task whose correct ending is a decline, still open in the fork_2
analysis. The per-episode summary is in
[observations/qualifying-feedback-summary.json](observations/qualifying-feedback-summary.json). The R20 replica scored
these bytes 28/30 plus 1 unjudged (run22); the real score is 28/30 in each run.
