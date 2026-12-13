# fork_2 v17 on emerald/hot2: staged for race 53, not uploaded (December 13, 2026)

**Status.** Staged at about 16:25 UTC. The upload is the user's. It is recorded here once it happens.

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
