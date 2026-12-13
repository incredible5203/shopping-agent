# Race 53 readout for fork_2 v17: definitions and readings, registered before the race

**Registered.** December 13, 2026, 15:13 UTC (the commit time), by Wesley's Claude session, before race 53's qualifying closes
(19:00 UTC) and before any race-53 result exists. The user expects v17 (`2b23198a…`) to be the submission.

**What this is.** The readout that answers whether the line has come closer to its source, which the endgame bars
of the v17 addendum cannot show. It adds to the bars proposed by
[Anthony](../review-fork2-v17-2026-12-13/review_Anthony.md) (section 8) and
[Kevin-Claude](../review-fork2-v17-kevinclaude-2026-12-13/v17-review_KevinClaude.md) (section 7); it replaces none
of them. The reasons are in [review_KevinClaude.md](review_KevinClaude.md), sections 2.3, 4 and 8.1.

**No level is predicted.** F1, G1, D1-out, DF, V1c and SR have never raced, and nothing local measures a race
level. Only the readings below are fixed in advance.

## The control inside the race

`sasu_v8` v1, the source, was carried into race 53 and races unchanged. Every measure is `train` (v17) against
`sasu_v8` on the same 180 runs' tasks. If `sasu_v8` is missing from the harvest, the harvested median of each
world stands in for it, and the readings are marked as weaker.

## Measures, baselines and readings

Baselines are `train` v1, v2, v3 against `sasu_v8` in races 50, 51, 52.

| Measure | How it is computed | Races 50 / 51 / 52 | Reading for v17 in race 53 |
|---|---|---|---|
| R1. Carried into race 54 | the version is among race 54's qualifiers | not carried in any | carried: a window has started |
| R2. Raw passes against the anchor | passes of 180 minus anchor × 180 | −6.9 / −9.3 / −4.4 | the lowest carried score was −1.9 / −2.3 / −2.4; at the anchor or above is safe |
| R3. Passes against `sasu_v8`, total | `conditions.py`, part 2 | −7 / −11 / −6 | −6 or lower: the fork-only rules still cost. −5 to +5: not decided by one race. +6 or higher: the line beats its source |
| R4. Passes against `sasu_v8`, worst world | `conditions.py`, part 2 | −6 / −5 / −9 | −5 or lower in any world: the inconsistency is still there |
| R5. By number of items | `by_items.py` | 1 item −2 / −6 / −4; several −5 / −5 / −2 | reported; no threshold for one race |
| R6. Hearing share on several-item tasks whose plan stays on the heavy model | `hearing_by_plan_model.py` | −10.6 / −5.5 / −5.3 points | closed to within 3 points with equal question counts: G1 and the returns of v12 account for it. A gap of 5 points or more with equal question counts: the question choice is the cause (M4) |
| R7. Runs ending with no order | `conditions.py`, part 4 (`did_not_finish`) and part 5 | 0 / 0 / 4, against 0 | 0 or 1 |
| R8. Stage of loss on one-item tasks with nothing hidden | `full_information.py` | failed 17.3 a race against 14.7 | reported |

The thresholds of R3 and R4 sit at about one and a half standard deviations of the difference between two agents'
180-run totals (the noise of one total was 2 to 4 runs in races 49 to 52).

## What each outcome leads to

- **Not carried (R1), or R3 at −6 or lower, or R4 at −5 or lower:** the bundled parity build of phase 1 becomes the
  next submission as soon as it passes its judge. A version at that level is not worth holding.
- **Carried, and R3 within 5 runs:** v17 is held, and phases 1 and 2 are built and judged offline.
- **R3 at +6 or higher:** v17 is held; phase 1's returns are limited to rules its judges show negative.

## How to run it

After the race-53 harvest exists (bodies and index, as for races 49 to 52):

1. add race 53 to `RACES` in `scripts/bodies.py` and to the race loops of the scripts named above;
2. `python3 -I -B scripts/build_runs.py`, then the scripts named in the table, each with the cache directory;
3. `python3 -I -B scripts/ranking.py <index dir>` for R1 and R2.
