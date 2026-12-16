# fork_2 v18 on emerald/hot2: accepted for race 54 (December 14, 2026)

**December 16, 2026.** [train v5 scored 0.2334 in race 55](../../../forks/fork_3/analysis/race55/results-race55.md)
and was eliminated. The [race 55 readout](../../../forks/fork_3/analysis/race55/readout-race55-v5.md)
records 42/180 passes, zero validator stops and zero orders after failed cart writes in 143 orders.
Five of ten runs with explicit checkout refusals passed.

The submission and qualifying history follows.

**Status.** Staged at 14:12 UTC ([hotkey check](../fork2-v18-hotkey-check-2026-12-14/README.md), `581b850d0`).
**Uploaded by the user at 14:28 UTC.**

| | |
|---|---|
| Receipt | `ACCEPTED`, version **`06b1ffcf-5e69-7ed8-8000-3a258824ea4f`**, agent `train` (its version 5), "Agent submitted successfully", next submission allowed **2026-12-15 08:28:07 UTC** |
| Upload output | wallet `emerald` (hotkey `5G1ZDXqu…7UfUB`), file `forks/fork_2/agent_v18.py` (788,651 bytes; `staged-ok` by hash and size, `name-ok`), inference connected to OpenRouter and set as default |
| The API key | **Set again by the user before the upload**, with the staging note's block. The headroom check read the account, from the key (numbers only), as: $981.80 used of $1,163.00 of credit, **$181.20 left**; the key itself has no limit. `inference status`: `openrouter yes yes 2026-12-14T14:27:52`. No key is recorded here |
| Pin | none, as staged (`train` v4 was eliminated in race 53) |

**The account is the one behind `ridge`/`hot1`.** The credit total ($1,163.00) is the same, and its use rose by $1.39
since 11:28 UTC ($980.41).
- **Inferred:** the $1.39 is mostly fork_3's qualifying, which ran at 11:34-11:38 UTC.
- **So in race 54 both of the team's lines draw on one account.** Both worst cases together come to $11.67:
  - fork_3's race, at most $5;
  - v18's qualifying, at most $1.67;
  - v18's race, at most $5.

  $181.20 covers that.
- **This session's evaluation key** (`/root/.oro-openrouter-key`, replaced at 12:02 UTC) is on another account. This
  session plans no paid run on either account while race 54 runs.

## Server status and qualifying (read at 14:30 UTC)

| | |
|---|---|
| Status ([observation](observations/)) | submitted 14:28:06 UTC, suite 160, **`ELIGIBLE`**, final score **0.9667**, 2 of 2 qualifying successes, active qualifier. Code public from 2026-12-19 14:28 UTC |
| Race 54 | `train` version 5 is among race 54's 143 qualifiers (`SCORED`, 0.9667), beside `me` (fork_3 v0, 0.8833). Qualifying closes 2026-12-14 19:00 UTC |
| Episodes | **58 of 60 passed** (v17 55 of 60, v13 56 of 60). All 60 `completed`; at most 34 steps |

The failed episodes' public feedback is in [observations/failed-episodes/](observations/failed-episodes/), summarised
in [qualifying-feedback-summary.txt](observations/qualifying-feedback-summary.txt). It was read with
[`fetch_qualifying.py`](fetch_qualifying.py).

| Task | Runs failed | Category | Reading |
|---|---|---|---|
| `t-fc0b16b797` (glasses, decline-correct) | 2 of 2 | `request_not_met`; ordered after 31 steps, `end_reason` `finished` | As v13 and v17: V1's known cost on a decline-correct task. v18 does not change the decline path |

- **The three tasks v17 lost once each were passed twice:**
  - `t-20fcb00ff0`, the dining set with the held-back table base;
  - `t-6fd2a792df`, the cola with the held-back pack type;
  - `t-4c419a2ae3`, the shirt.
- **This is one sample of two runs a task.** v17's losses on them were read as interview variance. The gain is not
  evidence for B, C or D.
- **No run was stopped by the validator.** Each failed run ended with its own order.

## Now

- **No local paid run on the account behind both hotkeys** while race 54 runs. This session plans none.
  - Race 54 starts after its qualifying closes at 19:00 UTC (14:00 EST).
  - Race 53 completed about 01:18 UTC the next day.
- **After race 54:**
  - the pre-registered judge ([section 7](../../../forks/fork_2/analysis/race53/preregistration-race53.md) and the
    sections it carries over);
  - Wesley's readout D1-D5 and R1-R8;
  - fork_3's readout.

No key, management key or wallet secret is recorded here.
