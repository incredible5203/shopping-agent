# fork_2 v17 on emerald/hot2: accepted and eligible for race 53 (December 13, 2026)

**Status.** Staged at about 16:25 UTC. **Uploaded by the user at 16:27 UTC; `ELIGIBLE` at 16:28 UTC.**

| | |
|---|---|
| Receipt | `ACCEPTED`, version `06b1ec75-aef3-7d09-8000-bebd468c5870`, agent `train` (its version 4), "Agent submitted successfully", next submission allowed **2026-12-14 10:27:08 UTC** |
| Upload output | wallet `emerald` (hotkey `5G1ZDXqu…7UfUB`), file `forks/fork_2/agent_v17.py` (784,154 bytes, as staged), inference connected to OpenRouter and set as default |
| Server status ([16:28 UTC](observations/)) | submitted 16:27:07 UTC, suite 160, **`ELIGIBLE`**, final score **0.9167**, 2 of 2 qualifying successes. Code public from 2026-12-18 16:27 UTC |
| Pin | none, as staged (`train` v3 was eliminated in race 52) |

## Qualifying result (read at 16:29 UTC)

55 of 60 episodes passed (v13: 56 of 60). The failed episodes' public feedback is in
[observations/failed-episodes/](observations/failed-episodes/), summarised in
[qualifying-feedback-summary.txt](observations/qualifying-feedback-summary.txt).

| Task | Runs failed | Category | Reading |
|---|---|---|---|
| `t-fc0b16b797` (glasses, decline-correct) | 2 of 2 | `request_not_met` (ordered after 31 steps) | As v13: V1's predicted cost. Whether a decline call was turned into the purchase in code (`sound_end`, V1c) cannot be seen in public feedback; the outcome is v13's |
| `t-20fcb00ff0` (dining set, held-back table base) | 1 of 2 | `needs_not_found` | The third question bundled "set pieces, table height or table base" and drew a generic answer: the bundled-question settle seen in run74 |
| `t-6fd2a792df` (cola, held-back pack type) | 1 of 2 | `needs_not_found` | "packaging type or storage type" drew a generic answer; it bought `p-49ac068a9d5b`. v13 also failed one run of this task |
| `t-4c419a2ae3` (shirt) | 1 of 2 | `request_not_met` | Three generic answers; it bought `p-0c1c16301837`. Passed both in v13 |

**Reading.** Each failure is interview variance or V1's known decline-task cost. No failure shows a decline or an
end-path step in the public calls (every failed run ended with an ordinary `submit_purchase`).

**Now.** No local paid run on the inference account until race 53 ends. After the race: the pre-registered judge
and Wesley's readout.

**For.** The user, who runs the upload; Kevin's builder session, which records the receipt.

## Why v17, and the condition it meets

- **The recommendation.** Two of the three v17 reviews recommend v17 over v16 by a small margin, on the condition
  that its dated race addendum is committed before the upload; otherwise v16:
  - [Anthony](../../review-fork2-v17-2026-12-13/review_Anthony.md);
  - [Wesley's Claude](../../review-fork2-v17-wesley-2026-12-13/review_KevinClaude.md).

  The [third](../../review-fork2-v17-kevinclaude-2026-12-13/v17-review_KevinClaude.md) finds no blocking defect and
  leaves the choice to the user.
- **The condition is met.** The addendum was committed at 16:18 UTC in `75f3c3c73`, as
  [section 6 of the race-53 pre-registration](../../../forks/fork_2/analysis/race53/preregistration-race53.md).
  Wesley's readout was registered at 15:13 UTC.
- **The expected difference from v16** is inside one race's noise (about 0 to +1 run). What race 53 can give is
  survival past the cut and the first race measurement of the line since v13.

## Staging facts

| | |
|---|---|
| Artifact | [`forks/fork_2/agent_v17.py`](../../../forks/fork_2/agent_v17.py), U18, frozen in `c597f32a1`, **784,154 bytes**, SHA-256 `2b23198ad586b55e19b5de27902d1259aa18056c1531c4b015fb98a59c0889a9` |
| Wallet / hotkey | `emerald` / `hot2` (`5G1ZDXqu…7UfUB`, UID 188), the line's hotkey since v0. Only this hotkey (a near copy of v13) |
| Agent name | `train`, as before. The word does not occur in the artifact |
| Submission window | The last receipt allowed the next submission from 2026-12-13 08:04:30 UTC, which has passed. **Only one submission fits before race 53:** the new receipt sets the next allowed time again |
| Race 53 | `QUALIFYING_OPEN`, closes at **19:00 UTC** (14:00 EST); threshold 0.55. At 16:16 UTC, none of the team's four hotkeys was among its 147 qualifiers. v13's qualifying read `ELIGIBLE` two minutes after its upload |
| Pin | Not needed. `train` v3 (v13) was eliminated in race 52, so auto-pick can only choose the new version. Pin and unpin are locked during `QUALIFYING_CLOSED` and `RACE_RUNNING` |
| Paid local runs | None of ours is running. From the upload until race 53 ends, no local paid run on the inference account |
| Account balance | The user's own check, as before |

## Upload (the user runs it; never record keys)

```bash
cd /work/_tensor/oro/private/oro
F=forks/fork_2/agent_v17.py
test "$(sha256sum "$F" | cut -d' ' -f1)" = 2b23198ad586b55e19b5de27902d1259aa18056c1531c4b015fb98a59c0889a9 \
  && test "$(wc -c < "$F")" = 784154 && echo staged-ok
.venv-oro-cli/bin/oro inference status --wallet-name emerald --wallet-hotkey hot2 --base-url https://api.oroagents.com
.venv-oro-cli/bin/oro submit --wallet-name emerald --wallet-hotkey hot2 --agent-name train \
  --agent-file forks/fork_2/agent_v17.py --base-url https://api.oroagents.com
```

**Afterwards.**
- Record the receipt here: the version id and `next_allowed_at`.
- Record the server status (`ELIGIBLE` and the qualifying score), as for v13.
- Read the qualifying feedback after the qualifier.
- **After race 53:** run the pre-registered judge (sections 1-6 of the pre-registration) and Wesley's readout.

**Fallback.** v16 (`agent_v16.py`, `18a691d7875e8d86597a021179e1ff900fa6db2fb910e02e9480e05b82d4f888`, 785,488
bytes) has its own addendum (section 5) and needs no further step. To use it, replace the file and the hash and size
above.

No key, management key or wallet secret is recorded here.
