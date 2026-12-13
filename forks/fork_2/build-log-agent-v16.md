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
| run74-f2v16-subject-replica | 09:56-10:12 Dec 13 | Smoke on the bytes to freeze (`18a691d7`, build `7ff2deb47`): the subject-shopper replica, 30 tasks (`replica_eval.py ... --limit-usd 0.60 --workers 1 --per-episode-calls 120 --store-variants subject_shopper`) | 785,488 | $0.4010 | **26/30**; no call refused |
| run75-f2v16-basket4-subject | 09:56-10:05 Dec 13 | The same bytes: six four-goal baskets (`fork_eval.py --replica-basket 4 --replica-variants subject_shopper --limit-usd 0.22 --workers 1 --per-episode-calls 120`) | same | $0.0932 | **19/24 goals** (+1 unjudged), 3/6 complete, none declined; no call refused |

**Spend after run74-75.** $14.8958 of $15.25, leaving $0.3542.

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

- **Note (December 13, after the v16 reviews).** `d123_replay` reads every replica run present, so its counts drift
  as runs are added. With run74 present, v15's output shows 8 gains (not 7) and v16's 178 retired (not 170). The
  row-for-row result is unchanged: D2 and D3 are identical.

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

## The smoke on the bytes to freeze, and the stop condition

| Measure | v16 (run74, run75) | v15 (run72, run73) | v14 (run68-71) |
|---|---|---|---|
| Correct of 30 | 26 | 26 (+1 unjudged) | 29 |
| Basket goals of 24 | **19** (+1 unjudged) | 18 (+1 unjudged) | 16 |
| Baskets declined | 0 | 0 | 1 |

**Against v15, task by task.**
- **Gained:** `t-6fd2a792df` and `t-fa3dff6e42` (replica), and basket 6's jam goal (v15's was unjudged).
- **Lost: two goals,** each traced below.
- **Basket 1's `t-108fbf1075`** went from needs-not-found to unjudged. That is not a loss.

| Goal v15 bought right | v16 | Cause | D1-out's part |
|---|---|---|---|
| `t-b47de9595e` (replica, cheapest pick, "colour: brown") | bought `p-a6eb681ac7a5`, not the best option | The model picked the dearer brown cardigan, and the cart review passed it (no better listing named). v15's run picked `p-10dea96f8a77` itself, with no swap. In run73's basket 6, `pick_swap` made exactly this swap (`p-a6eb681ac7a5` → `p-10dea96f8a77`) | **The predicted cost.** A cheapest-pick rescue that `pick_swap` would have made. Recorded; it does not stop the freeze |
| `t-20fcb00ff0` (replica, held-back "table base: trestle", pick any) | bought `p-173fcf1ca02c`, needs not found | v15's third question led with "table base" and heard "trestle". v16's third question listed it second ("shape, table base or table height") and drew a generic reply: the bundled-question settle, shared with the source | **None.** Not a cheapest-pick task; dialogue variance |

**The stop condition is traced.** No loss comes from a defect in D1-out. One is its predicted cost, and one is
variance.

## Frozen

The bytes are frozen as `agent_v16.py` ([record](agent_v16.json)):
- **Label:** "U17 (v16 plan: v15 with D1-out, pick_swap's executed checkout-time swap returned to the source)".
- **Build commit:** `6f586cd8bae52775413ce8bcf337c85dadfa53f3`, as the record gives it. The source bytes are
  unchanged since `7ff2deb47`, the build the smoke (run74, run75) measured.
- **Size:** 785,488 bytes.
- **SHA-256:** `18a691d7875e8d86597a021179e1ff900fa6db2fb910e02e9480e05b82d4f888`.
- **Gate report:** `dist/gate-v16.json`, rewritten by the freeze run, which passed again.

**Not reviewed.** v15 has two reviews; v16 has none.

**Submission.**
- **The decision** between v15 and v16 is the user's. Only `emerald`/`hot2`.
- **Before a v16 submission:** a dated addendum to the race-53 pre-registration, with E-1 to E-3 predictions for
  D1-out.
- **The deadline.** Race 53's qualifying closes at 19:00 UTC.

## For the reviews of v16

1. **D1-out's scope.** Is `pick_swap` gone with nothing left behind, and nothing else removed? `silent_hold` and
   `proven_basket` keep `proven_candidates`, `others_cost` and `swap_line`.
2. **The trade.** The replica loses cheapest-pick rescues (`t-b47de9595e` in run74; `t-a9bf915ffc` in
   `no_wrong_decline`). The race defect it removes was attributed to `pick_swap` by signature, at a cost of about
   0-1 run per race. Is the trade right, or is the narrower change better: keep the swap only when it leaves the
   steps a refused finish needs?
3. **The endgame measures E-1 to E-3.** What should v16 be predicted to show on them?
