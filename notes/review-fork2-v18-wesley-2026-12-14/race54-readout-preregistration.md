# Race readout for fork_2 v18: what will be read for change D, registered before the race

**Registered.** December 14, 2026, about 13:45 UTC (the commit time says exactly), by Wesley's Claude session,
before race 54's qualifying closes (19:00 UTC) and before any race result of v18 exists. Whether v18
(`9ea1bde8…`) is submitted is the user's decision; if it first races later, this readout applies to that race.

**What this is.** The reading for the one change of v18 whose worth rests on an inference: change D, the spend
line raised to $0.0489 for the light model ([the v18 briefing](../fork2-phase1-phase2-wesley-2026-12-13/v18-briefing.md),
section 2.3). It adds to the fork's own pre-registered judge and to the measures R1 to R8 of
[the race-53 readout](../review-fork2-v17-wesley-2026-12-13/race53-readout-preregistration.md), which stay as
they are with v18 in v17's place. It replaces none of them.

**No level is predicted.** The six cells did not predict race 53. Only the readings below are fixed in advance.

## The inference under test

In race 53 v17 declined 27 of its 116 runs on tasks of three items and more with under 70% of the task's step
limit used, always with the cart short, empty or unread. Its source did so in 2 runs. The two agents' limits
differ in money only. The briefing concludes that the spend ceiling ended v17's loop on those runs, and change D
gives the loop $0.0112 more. No race body carries a cost or a time, so the conclusion was never seen.

## Measures, baselines and readings

All from `scripts/race_by_size.py` of the briefing's folder on the race's harvest (parts 2 to 4). A task's step
limit is the largest step count any harvested run reached on it. The control inside the race is `sasu_v8` if it
is carried; otherwise the five agents with the most passes stand in, and the readings are marked as weaker.

| Measure | How it is computed | Race 53 | Reading for v18 |
|---|---|---|---|
| **D1. Runs the validator ended** | `end_reason` other than `finished`, by kind | v17: none. XING v2: 25 for budget | **Any run ended for budget: the guarantee failed.** Any run ended for time: reported, with its step count |
| **D2. Early declines on tasks of three items and more** | runs declined with under 70% of the step limit used, as a share of the agent's runs on such tasks | v17 27 of 116 (23%); `sasu_v8` 2 (2%); XING v2 10 (9%); the ten agents with the fewest: 1 to 6 | **10% or under: the inference is supported and D acted.** **17% or over: it is not supported**: money was not what ended those runs, or $0.0112 is too little to show. Between: not decided by one race |
| D3. The carts of those early declines | short, empty or unread, whole | v17: 20 short, 7 empty or unread, none whole | reported. Whole carts among them would point at the cart judgment, not at money |
| D4. Passes on tasks of three items and more, against the control | passes of the agent's runs on such tasks | v17 7, `sasu_v8` 12 | reported; no threshold for one race. On the 18 tasks where v17 stopped early the source passed 5 runs of 36: that is the most D could have been worth there |
| D5. Median steps of the runs that declined on such tasks | part 2 | v17 60 and 72 on three and four items; `sasu_v8` 84 and 116 | reported. Closer to the control with D2 at 10% or under is the same finding seen twice |

The thresholds of D2 sit about three and about one and a half standard deviations from v17's race-53 share (one
share of 116 runs at 20% has a standard deviation of 3.7 points).

## What each outcome leads to

- **D1 shows a run ended for budget:** my recommendation is then to take the light line back to $0.0377 in the
  next build, whatever D2 shows, and to find the call whose estimate failed first. The decision is the author's
  and the user's.
- **D2 at 10% or under, D1 clean:** D has done what it was built for. The loop's room is then the lever, and
  what still happens when the room does run out becomes the next subject: the idle wait until the outage timer
  after a refused call (the builder's assessment, section 3), and the pass by code that does not run (the v18
  review, F3).
- **D2 at 17% or over, D1 clean:** the inference is dropped. D costs nothing measured, so by itself this is no
  reason to remove it. The next step is then not more money. It is a probe of what ends those runs: time, which
  the bodies do not carry, or the agent's own decline rules.
- **Too few tasks of three items and more** (under 40 runs on them): D2 is reported without a reading.

## How to run it

After the harvest of the race exists (bodies and index, as for race 53):

```
python3 -I -B notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/race_by_size.py HARVEST_RAW CACHE_DIR RACE
```

Part 3 prints D1, D2 and D3 for `train`, `sasu_v8` and XING v2, the early declines of every agent, and the runs
the validator ended. Part 2 prints D4 and D5. The agent name `train` is the line's on its hotkey; if v18 races
under another name, that name is given to the script's groups first.
