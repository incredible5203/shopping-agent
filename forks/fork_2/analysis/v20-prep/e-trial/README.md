# Change E's trial judge (pre-registered before any replay is run)

December 15, 2026, Anthony's builder session. The v20 plan
([update-plan-agent-v20-2026-12-15.md](../../../update-plan-agent-v20-2026-12-15.md)) puts change E behind its own
judge. On the user's instruction (translated: "Start with the free items, and revise the v20 plan"), that judge is run
before the plan is revised, so that the plan can say whether E joins v20.

## What is judged

**The arm.** [`make_v19e.py`](make_v19e.py) makes `v19e.py` from `agent_v19.py` (`23d81f9c…`). The arm file is not
committed; the script remakes it.
- **Its bytes:** 789,648 bytes, SHA-256 `78eee08de36aed0d94e151745d4a4bffde286be61ceed586204c262309350062`.
- **`Ending.contradicted`** lists the held cart lines that `ruled_out(…, absent=False)` rules out for their item. That
  is the form V1c gave `cart_sound`: a record that states another value or an excluded value counts; a missing key
  does not. Unread listings and price limits are left out (a price limit is change A's).
- **`Ending.finish`.** When such a line is held, the code checkout tries `order_proven('finish')` first. If that
  orders, `finish` ends there. Otherwise it goes on as v19.

**What it reverses.** Part of v13's V1, which removed `finish`'s `swap_ruled`. E2's judge measured the veto's three
checkout actions together: v12 netted −64 on races 49-51, the narrow fix (V2) −23, V1 0
([e2-judge](../../e2-judge/README.md)). E differs from v12's `swap_ruled` in two ways:
- only positive contradictions count, as V1c reads them;
- the replacement is a proven basket. v12's `loose` path let in unproven listings.

**Offline evidence before the judge** ([`checks/end_path_cases.py`](../../../checks/end_path_cases.py)). On the held
brown line, the arm orders blue where v19 orders brown. Every judged case gives v19's outcome.

## The judge

**The replays,** on races 49, 50, 51, 52 (`raw2`) and 53. The inputs were rebuilt with
`e2-judge/replay/run_pipeline.sh` into `/work/_tensor/oro/local-runs/anthony-2026-12-15/replayNN/`. Race 53's roles
are checked in [`../out/roles_race53.out`](../out/roles_race53.out).
- `analysis/v17-build/finish_replay.py RACE ARM v19=… v19e=…`, in its default mode and with `--task-items`;
- `analysis/v17-build/decline_replay.py RACE ARM v19=… v19e=…`, because `sound_end` reaches `finish`.

**The accounting** is the scripts' own (E2's). Two step counts are read: the steps the runs had (the least that lets
the fill run, for the end-path replay), and 20 steps left.

**The bars.** E passes only if, in every race, in both end-path modes and in the decline-path replay, at both step
counts:
1. v19e's net (rescues minus harms) is at least v19's;
2. v19e's harms are not above v19's.

**The decision.**
- **E passes:** it is eligible for v20. The plan is revised to include it, in its v20 form, inside A's fault test.
- **E fails any bar:** it stays out of v20. The failing races and their harm lines are recorded, and E is not
  refitted on these races.

## The result (run after the commit above; outputs in [out/](out/))

**E fails.** ([`summarize.py`](summarize.py), [out](out/e_trial_summary.out); the runs that differ:
[`e_diffs.py`](e_diffs.py), [out](out/e_diffs.out).)

| Race | End path, cart items: harms / rescues / net, v19 → E | End path, task items | Decline path | Bars |
|---|---|---|---|---|
| 49 | 0 / 79 / +79 → 0 / 81 / +81 | 0 / 65 / +65 → 0 / 67 / +67 | unchanged (9 / 17 / +8) | pass |
| 50 | **25 / 128 / +103 → 45 / 132 / +87** | **25 / 122 / +97 → 45 / 126 / +81** | unchanged (21 / 21 / 0) | **fail** |
| 51 | 33 / 160 / +127 → 33 / 161 / +128 | 30 / 138 / +108 → 30 / 139 / +109 | unchanged (33 / 47 / +14) | pass |
| 52 | 0 / 127 / +127 → 0 / 129 / +129 | 0 / 94 / +94 → 0 / 96 / +96 | unchanged (10 / 20 / +10) | pass |
| 53 | 21 / 215 / +194 → 21 / 218 / +197 | 44 / 163 / +119 → 44 / 166 / +122 | unchanged (4 / 16 / +12) | pass |

The same figures hold with 20 steps left.

**Over the five races** the end path nets +630 for v19 and +622 for E: 12 rescues gained against 20 harms added (the
replay's counts, cart items).

**Where the harms are.** Of the 21 race-50 runs that `e_diffs.py` labels as new harms:
- 9 are on `t-7ba534058f` and 8 on `t-90248eebd2`. In each, the accepted listing `p-a79a24e34dbb` is read by
  `ruled_out(…, absent=False)` as ruled out for its item, and the proven basket replaces it with a listing that no
  passing run bought.
- Race 51's one harm is on `t-0b7b9d5f91`.

This is the misfire of `ruled_out`'s value tests on accepted listings that E2 found in the veto. Limiting E to V1c's
form and to proven replacements does not remove it.

**The decision, as pre-registered:**
- E stays out of v20, and it is not refitted on these races.
- It returns only with a fixed `ruled_out` value test, judged on races it was not fitted to.
