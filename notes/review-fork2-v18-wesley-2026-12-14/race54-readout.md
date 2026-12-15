# Race 54 readout for fork_2 v18: change D, read as registered

**Read.** December 15, 2026, by Wesley's Claude session, during the review of fork_2 v20
([the review](../review-fork2-v20-wesley-2026-12-15/review_AnthonyClaude.md), section 6).
**Registered in** [race54-readout-preregistration.md](race54-readout-preregistration.md) (December 14, 13:01 UTC,
before the race).

**The data.** The harvest of race 54 that another session saved
(`/work/_tensor/oro/local-runs/wesley-2026-12-15/race54/raw`): 4,140 runs of 23 agents on 90 tasks, among them
`train` (fork_2 v18), `sasu_v8` (its source) and XING. It is a part of the field, not all of it. I made no request to
the ORO service.

**Statements are marked MEASURED or INFERRED.**

## The result

| Measure | Race 53 (v17) | Race 54 (v18) | Reading as registered |
|---|---|---|---|
| **D1.** Runs the validator ended | none | **none** of `train`'s 180. Others, all for budget: XING 49, Turnstone44 44, KING1 39, peanut 39, StaffOnly 2, KISAME 1, Thunder 1 | **clean:** the raised line ended no run of ours at the validator (MEASURED) |
| **D2.** Early declines on tasks of three items and more | 27 of 116 (23%) | **29 of 122 (24%)**; `sasu_v8` 8 (7%); XING 14 (11%) | **"17% or over: the inference is not supported"** (MEASURED) |
| D3. The carts of those early declines | 20 short, 7 empty, none whole | 22 short, 7 empty, none whole | reported |
| D4. Passes on tasks of three items and more | v17 7, `sasu_v8` 12 | v18 **12 of 122**, `sasu_v8` 10 | reported |
| D5. Median steps of the declines, by size | 59 and 71 on three and four items; `sasu_v8` 83 and 116 | 75 and 66 (70 and 89 on five and six); `sasu_v8` 76 and 91 (113 and 124) | reported |

All tasks: `train` 36 passes of 180 (20%), `sasu_v8` 34, XING 30.

**On the 19 tasks where `train` declined early** nobody passed 15, and the whole harvested field passed 23 runs of
874. `train` passed 1 of 38 there, `sasu_v8` and XING none (MEASURED).

## What it means

1. **The raised line did what it promised on the validator's side** (D1): no run of `train` was ended for budget.
2. **The inference behind change D is dropped, as registered.** v18 gave the loop $0.0112 more than v17 had. The
   share of early declines on tasks of three items and more did not move: 23% in race 53, 24% in race 54, and the
   source stands at 2% and 7%. Money was not what ended those runs, or $0.0112 is too little to show (INFERRED from
   D2; one race each).
3. **The registered consequence:** "The next step is then not more money. It is a probe of what ends those runs:
   time, which the bodies do not carry, or the agent's own decline rules." Change D costs nothing measured, so this
   is no reason to remove it.
4. **What the most could be.** On the tasks where `train` stopped early the whole field passed 2.6% of its runs.
   Ending those runs later can win little there, whatever ends them (INFERRED).
5. **This bears on v20's change F,** which again gives the loop more room under the same line. The v20 review reads
   it there (finding V2).

## A correction to my own instrument

The readout was first run with `race_by_size.py` of December 13, the script the registration names. Its cart
reader takes a page of search results for a cart in one of race 54's three worlds (`w-08976aa5bd58`: a search row
holds one id and one number named `amount`, which is its price). The sizes of that world's 30 tasks came out wrong
(up to eleven items where the largest task has five), and with them the set of tasks D2 to D5 are read on.

- **The first, wrong figures:** D2 29 of 130 (22%), D3 5 empty or unread, 21 short and 3 whole, on 65 tasks
  ([out](../review-fork2-v20-wesley-2026-12-15/out/race54_by_size.out), kept as it was run).
- **The figures above** come from [`race_readout.py`](../review-fork2-v20-wesley-2026-12-15/scripts/race_readout.py)
  ([out](../review-fork2-v20-wesley-2026-12-15/out/race_readout_53_54.out)), which reads carts with
  [`replay_roles.py`](../review-fork2-v20-wesley-2026-12-15/scripts/replay_roles.py). That reader rebuilds a cart
  from the cart tool's arguments, and its rebuilt carts equal every recorded cart view of races 53 and 54 (1,011 of
  1,011, 1,358 of 1,358 and 1,075 of 1,075; MEASURED).
- **The same script on race 53 gives the registered baselines of D2, D3 and D4 exactly** (27 of 116; 20 short and
  7 empty; passes 7 and 12; the source's 5 of 36 on the 18 tasks) and D5 within one step (59 and 71 against the
  registered 60 and 72), so the two races are read alike (MEASURED).
- **The reading did not change:** D1 is the same in both scripts, and D2 is over 17% in both.
- **Use `race_readout.py` for a race from 54 on.** `race_by_size.py` stays as it is, because the outputs recorded
  for races 49 to 53 were made with it.

## Limits

- One race, and a part of its field (23 agents). A task's step limit is the largest step count among the harvested
  runs, so it can be read too low.
- The bodies carry no cost and no time. What ended a run is not seen, only how many steps it had used.
- v17 and v18 differ in more than the line (the cart judge's category, a planner rule), so the two races are not a
  clean pair for change D alone.
