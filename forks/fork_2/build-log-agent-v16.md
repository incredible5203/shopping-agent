# fork_2 `agent_v16.py`: build log

Kept by Kevin's session under the [agent_v16 plan](update-plan-agent-v16-2026-12-13.md).

**The instruction** (translated): "Keep v15 as a submission candidate, build v16, then run the paid check."

**The starting point.**
- **v15.** `agent.py` starts from v15's bytes (`55c7c4ab…`).
- **The submission candidate.** v15 is frozen, reviewed by two reviews, and remains a submission candidate.

**Spend.**
- **The ledger.** D-F2-1 is at $14.4016 of $14.75.
- **The raise.** The smoke uses v13's caps, $0.60 and $0.22, so D-F2-1 is raised to $15.25 under the user's
  instruction for the paid check.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| (running) | from 09:56 Dec 13 | The smoke on the bytes to freeze | 785,488 | | |

## The build

`agent.py` is v15 plus D1-out, applied by [`make_d1.py`](analysis/v16-build/make_d1.py). That script refuses any
source but v15.

**What D1-out removes.**
- **The checkout path** calls `silent_hold()` alone, where it called `pick_swap() or silent_hold()`.
- **`pick_swap` is removed** with its `@_soft('')` decorator.
  - **A first pass would have left the decorator.** It would then have decorated the next function, `silent_on`.
    This was caught before the script ran on the source.
- **The `pick_swaps` state** is removed, since nothing else reads it.

**What stays.** `proven_candidates`, `others_cost` and `swap_line`, because `silent_hold` and `proven_basket` use them.

**The result.**
- **Size and hash.** 785,488 bytes, SHA-256 `18a691d7875e8d86597a021179e1ff900fa6db2fb910e02e9480e05b82d4f888`.
- **The build commit.** `7ff2deb47`.

## The offline gates

**The build gate** (`dist/gate-v16.json`) passes:
- no security fault, identity finding or team identity;
- structural Jaccard **0.820** against `sasu_v8` (v15: 0.818).

**Team originality** passes: at most 0.0125, no identical function, no shared prompt paragraph.

**The originality check** ([out](analysis/v16-build/out/source_similarity.out)):
- 158 substantive reachable changes (v15: 159);
- none added or changed that never runs;
- 2 unreachable functions, the source's 2.

**Every offline check against v15, line by line** ([suite_v15_v16.txt](analysis/v16-build/out/suite_v15_v16.txt),
diffs in `out/diff_*.txt`).
- **41 of 46 give identical output.**
- **The other five are all `pick_swap` decisions:**

| Check | v15 → v16 | What changed |
|---|---|---|
| `pick_code` | 9/9 → "this agent has no code pick (D1 not built)" | The check tests `pick_swap` itself: it **changes role** |
| `review_v4_cases` | 63/63 → 61/62 | Its `f2` group (C5, C6) calls `pick_swap`. It **changes role** |
| `review_v5_cases` | 14/14 → 12/14 | B1 and B6 are D1 cases ("D1 keeps the correct halal jam", "D1 does not swap to a listing that sold out"). They **change role** |
| `no_wrong_decline` | 2/3 → 1/3 | `t-a9bf915ffc` run29: v15's `pick_swap` swapped to the correct 3199 listing; v16 buys the dearer `p-b015bb8aa16a`. This is **D1-out's predicted cost** (a cheapest-pick rescue lost) |
| `d123_replay` | stopped on v16 | It called `ep.pick_swap()`. **The check is changed** (`checks/d123_replay.py`): a D1 case on an agent without `pick_swap` is counted "D1 retired". Re-run, v15's output is byte-identical to before. v16 differs only in the D1 rows: 170 retired, and the 4 D1 rescues gone, 7 → 3 turned into a correct order. **The D2 and D3 rows are identical** ([v15](analysis/v16-build/out/d123_replay_v15.out), [v16](analysis/v16-build/out/d123_replay_v16.out)) |

**The cross-replay of v15's smoke** ([`cross_replay_v16.py`](analysis/v16-build/cross_replay_v16.py),
[out](analysis/v16-build/out/cross_replay.out)).
- **Native replay.** v15 reproduces all 36 recorded episodes exactly.

| Recording | Equal under v16 | Diverging |
|---|---|---|
| run72 (replica) | 28 of 30 | `t-32cbbe307e`, `t-a38af7fbd2` |
| run73 (baskets) | 4 of 6 | basket 4, basket 6 |

- **Every divergence starts at v15's `pick_swap` event.** These are the four episodes with a recorded swap; each was
  listed before the replay.
- **Two of those swaps were rescues:**
  - `t-32cbbe307e`: `p-b015bb8aa16a` (`not_the_best_option`) → `p-f1dd99609db5` (correct);
  - basket 6's `t-b47de9595e`: `p-a6eb681ac7a5` → `p-10dea96f8a77`, the same kind.
- **The smoke may lose them.** That is the plan's predicted cost.

(The smoke follows.)
