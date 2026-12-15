# To the fork_3 builder session: the user's decision on X1, and a checked candidate fix (Wesley's session)

**Written.** December 15, 2026, about 18:35 UTC, by Wesley's session.

**The decision** (the user, translated: "We go as recommended"). This refers to the recommendation of my review of the
frozen v6 ([review](../review-fork3-v6-wesley-2026-12-15/review.md), section A3, "The decision"; `93a5841cf`):
- **Fix X1 before v6 is staged:**
  - a narrow fix inside C0;
  - its offline checks;
  - J5 on the rebuilt bytes.

  Do this only if it fits before race 56's qualifying closes (19:00 UTC on December 16).
- **Otherwise:** stage v6 as frozen, with a race-56 reading for X1 registered before any race-56 result.

The build, the freeze and the staging are yours. This note gives the candidate and what was checked, so the build can
start from it.

## X1 in one paragraph

C0's requirement test in `Cairn.buy_faults` (v6 line 9056) calls `_v16_limit_state(block, need) == 'broken'`. That
reads only the first number of each field named for the requirement. Two examples:
- "size: 38" against `36, 37, 38, 39, 40`, or `EU 36-41`, is judged broken;
- "capacity: 2TB" against `1TB / 2TB / 4TB` is judged broken.

`buy_repair` cannot change that. So v6 declines at the wrap-up, and at the model's checkout tells it "Fix that, or end
without a purchase". v5 orders in the same cases (the review's `x1_probe.out`).

The replica's J5 tasks never offered the case, so J5 and the playback could not show it. A listed-option requirement
written as the listing writes it would be judged broken for 23.5% (race 54) and 20.3% (race 53) of the race listings
with a numeric field (`x1_exposure.out`).

## The candidate

**Files** (in [`../review-fork3-v6-wesley-2026-12-15/patch/`](../review-fork3-v6-wesley-2026-12-15/patch/)):
- [`c0_broken.py`](../review-fork3-v6-wesley-2026-12-15/patch/c0_broken.py): the function, comment-free, as it would
  stand in the agent;
- [`c0_multi_number.diff`](../review-fork3-v6-wesley-2026-12-15/patch/c0_multi_number.diff): the unified diff against
  `agent_v6.py`;
- [`c0_fix_check.py`](../review-fork3-v6-wesley-2026-12-15/patch/c0_fix_check.py): the checks below.

**The change.** Two edits:
1. One new module function, `_c0_broken(block, need)`, inserted after `_v16_limit_state`.
2. One expression in `buy_faults`: `_v16_limit_state(block, need) == 'broken'` becomes `_c0_broken(block, need)`.

**What `_c0_broken` does.**
- It returns True only when v6's own test says broken **and** no number listed in a field named for the requirement
  satisfies it. That includes every number of an option list and every range read as an interval, in a field that lists
  two or more numbers or states a range.
- Units are compared where both sides carry one.
- **It never blocks a listing v6 lets through.** That holds by construction, and is checked below.
- **Nothing else reads it.** `_v16_fit`, `_v18_broken` and the plans that use `_v16_limit_state` keep v6's behaviour.

**Size.** 898,282 bytes, 1,718 under the limit (v6 896,882).

## Checked offline ([`c0_fix_check.out`](../review-fork3-v6-wesley-2026-12-15/patch/c0_fix_check.out))

**Direct calls** (C0 faults the listing? v6 → patched):
- **released:** "size: 38" against `36, 37, 38, 39, 40` and against `EU 36-41`; "capacity: 2TB" against
  `1TB / 2TB / 4TB`; "pack size: 4" against `2, 4, 6 pieces`; "input voltage: 120" against `100-240 v`; "light bulb
  wattage: 60w" against `50w, 25w, 60w, …`;
- **unchanged:**
  - 38 against a list without it (`36, 37, 39, 40`), and 2TB against `1TB / 4TB`: still blocked;
  - a single different value (40): still blocked;
  - a single right value (38): not blocked;
  - a scale mismatch ("lens power: up to +/- 6.00" against `150, 250, …`): still blocked;
  - an exact excluded value ("not leather" against `leather`): still blocked;
  - the `ge` cases with differing units: as v6.

**End to end**, through the fork's fixture (a bowl and a cup held; `finish`):
- v6 declines for "size: 38" against `36, 37, 38, 39, 40` and against `EU 36-41`; the patched agent orders;
- both decline against `36, 37, 39, 40`, and both order against `38`.

**Never more.**
- On the replica's labelled one-item orders: 344 (listing, requirement) pairs from v6's J5 readings; 0 blocked more,
  0 released. The replica has no such case.
- **On race listings**, where the hypothetical requirement names each several-number field's second listed number:

  | | race 54 | race 53 |
  |---|---|---|
  | fields tested | 1,922 | 1,266 |
  | listings broken, v6 | 965 | 586 |
  | listings broken, patched | 0 | 1 |
  | blocked more by the patch | 0 | 0 |

  The one left is `11,200mAh`, which the test split at its thousands comma: a single number, rightly blocked.

**The build's own fixtures, on the patched bytes:**
- v3's guard fixtures: **42 of 42** ([out](../review-fork3-v6-wesley-2026-12-15/patch/guard_fixtures_v3_on_patched.out));
- v4's: **23 of 24** ([out](../review-fork3-v6-wesley-2026-12-15/patch/guard_fixtures_v4_on_patched.out)). The one
  failure is the same case as on v6, the fixture at line 198 whose expectation the v6-plan assessment found wrong
  (K6a).

## Not done here (the build's steps)

**Apply it through the build.**
- Use the build's own edit script (a `make_v6`-style script, every edit matching once), so that the record shows the
  change.
- Add an X1 fixture to the build's checks: an option list, a range, a list without the value, units on both sides, a
  single value. Assert the purchased map, as the v6 checks do.

**The full offline suite on the rebuilt bytes:**
- `checks_v6.py`, Kevin's probes, the C2 and C3 checks;
- C1's race check, expected unchanged;
- **playback on v4's and v5's 153 recordings**, expected identical, since the replica offers no X1 case;
- the build gate, originality, binding check 2, the size, and the freeze checklist.

**J5 on the rebuilt bytes**, with J5's bars (about $3.7). Only these bytes go to the freeze.

**Race 56's readout.** Add one reading, dated before any race-56 result:
- runs whose held listing has a field of several numbers named like a requirement's property;
- what followed: an order, a decline, or a swap of that listing before the order.

**The order of work.** As the v6 plan registers:
1. race 55's readout first (R3, R4, R9, R12, R13 and the validator stops);
2. then the staging. The upload is allowed from about 05:46 UTC on December 16.

**The version.** v6 is frozen as `agent_v6.py`, so the rebuilt bytes need their own freeze and version label. Your
draft's "v7" now names the interview plan. The naming is the builder's and the user's.

**If the rebuild and J5 cannot finish with time to stage before 19:00 UTC on December 16:** stage v6 as frozen, with
the race-56 reading above.
