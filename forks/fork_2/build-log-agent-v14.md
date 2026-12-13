# fork_2 `agent_v14.py`: build log

Kept by Kevin's session under the [agent_v14 plan](update-plan-agent-v14-2026-12-12.md).

**The approval** (translated): "I approve the v14 plan draft. Start the build."
- The build follows the approval directly.
- The three reviews come after the freeze.

**The starting point.** `agent.py` starts from v13's bytes (`e40decee…`).
- **v13 is submitted.** It is `train` v3 on emerald/hot2: eligible at 0.9334, and racing in race 52.

**Spend.**
- **D-F2-1** is at $13.3270 of $13.50, so $0.1730 is left.
- **The raise.** The plan's approval raises it by $0.50, to $14.00, for the smoke.
- **When.** The smoke runs after race 52 completes, about 01:30 UTC on December 13. There is no local paid run
  while a race runs.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run68-f2v14-subject-replica | 02:22-02:39 Dec 13 | Smoke on the bytes to freeze (`b20147dc`, build `12584a090`): the subject-shopper replica, 30 tasks (`replica_eval.py ... --limit-usd 0.50 --workers 1 --per-episode-calls 120 --store-variants subject_shopper`) | 790,153 | $0.3955 | **28/30**; 8 calls refused by the cap, in the last 4 tasks |
| run69-f2v14-basket4-subject | 02:22-02:32 Dec 13 | The same bytes: six four-goal baskets (`fork_eval.py --replica-basket 4 --replica-variants subject_shopper --limit-usd 0.17 --workers 1 --per-episode-calls 120`) | same | $0.0844 | 3/6 complete, **16/24 goals**; 14 calls refused by the cap, all in basket 6 |

| run70-f2v14-subject-replica-rerun | 02:47-02:49 Dec 13 | The same bytes: the 4 replica tasks the caps confounded (`--tasks t-e0ee1dc390 t-e622afe641 t-fa3dff6e42 t-fc0b16b797 --limit-usd 0.27`, otherwise as run68) | same | $0.0595 | **3/4**; no call refused |
| run71-f2v14-basket4-rerun | 02:47-02:50 Dec 13 | The same bytes: basket 6 (`--tasks t-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48 --limit-usd 0.22`, otherwise as run69) | same | $0.0308 | **4/4 goals**; no call refused |

**Spend after run68-69.** $13.8069 of $14.00, leaving $0.1931.

**The raise for the reruns.**
- **The user's instruction** (translated): "Raise D-F2-1 to $14.30 and rerun the five episodes."
- **The caps.** The rerun caps ($0.27 and $0.22, $0.49 together) leave room for the worst-case estimate of a Sonnet
  call and stay inside the $0.4931 left under $14.30.
- **Spend after run70-71.** $13.8971 of $14.30, leaving $0.4029.
- **When the smoke ran.** It ran after race 52 completed (01:22 UTC).
- **No race overlap.** None of our agents was in race 53's qualifier list (`train` v3 was eliminated in race 52;
  `cruz` in race 50), so no race used the inference account.

## The build

`agent.py` is v13 plus F1, applied by [`make_f1.py`](analysis/v14-candidates/make_f1.py). That script refuses to run
on any source but v13 and needs its target exactly once.

```diff
         record = self.full.get(line) or self.rows.get(line) or {}
         text = ' '.join((str(v) for k, v in record.items() if isinstance(v, str)))
-        return not _near_holds(value, text)
+        if _near_holds(value, text):
+            return False
+        return not any((_near_holds(value, str(v)) for v in (_fact_block(record) or {}).values()))
```

- **The result.** 790,153 bytes, SHA-256 `b20147dc48a6cab276de201d58d1d5517a5aaf4833c4ea1ded07a233bda79994`.
- **The same bytes as prototype B** (`cmp`). The plan's evidence was measured on these bytes.
- **The build commit.** `12584a090`.

## The offline gates

**The build gate** (`build_fork.py --line fork_2 --all-public`, `dist/gate-v14.json`) passes:
- no security fault, identity finding or team identity;
- 790,153 bytes, with `agent_main`;
- structural Jaccard 0.810 against `sasu_v8` (v13: 0.811).

**Team originality** (`team_check.py`) passes: at most 0.0124, no identical function, no shared prompt paragraph.

**The originality check** (`source_similarity.py`) against `sasu_v8`, v13 and v14 side by side:
- 166 functions changed in logic or added, all reachable, for both. `silent_on` was already a fork function.
- None is added or changed that never runs.
- 2 unreachable functions, the same 2 that are unreachable in the source.
- Structural Jaccard is 0.8103 (v13: 0.8105). Identical functions are 953 of 1,118 for both.

**Every offline check against v13, line by line.**
- **The suite.** [`full_suite.sh`](analysis/v14-candidates/full_suite.sh) runs 46 checks, on both builds at once:
  - the 40 of `run_checks.sh`;
  - `brief_conflicts`, `cost_replay`, `lead_allocation` and `race_shopper` (40 seeds each);
  - `settle_replay` and `decline_other_aisle`.
- **The table.** [out/build/suite_v13_v14.txt](analysis/v14-candidates/out/build/suite_v13_v14.txt).
- **45 give identical output.** The other is `d123_replay`, and only its D3 rows change, as with prototype B:

| `d123_replay`, D3 | v13 | v14 |
|---|---|---|
| Searches on ordered lines labelled correct (note below) | 19 | **6** |
| Searches on ordered lines labelled wrong (needs not found, request not met) | 4 + 6 | 4 + 6 |
| Searches on unjudged lines | 1 | 0 |
| D1 and D2 rows; correct orders turned into something else | unchanged; 0 | unchanged; 0 |

- **The counts depend on the replica runs present** (noted December 13, after the v14 reviews). `d123_replay`
  replays every `eval/run*-replica` folder. With run68 (v14's smoke) added, v13's correct-line searches read 20 and
  its not-fire rows 537, as Wesley's review reports. The row changes are the same.
- **Unchanged results that look like failures.** These are the same on v13 and v14:
  - `review_v9_cases`, `step_wordings` and `twin_pair` stop with an `AttributeError`. They are fixtures of functions
    removed before v13.
  - `lead_allocation` prints "FAILED" because its old comparison arms call removed functions. The agent's own arm is
    at 23/32 (practice and qualifying), as in v12.
  - The pass counts below the maximum (`evidence` 9/13, `late_buy` 2/4 and others) are v13's. They come from the
    veto cases E2 removed.
- **Not run.** Three checks are left out:
  - `subject_shopper` and `held_back_reveals` read no agent;
  - `hidden_needs` and `value_match` need plan-call files never recorded for fork_2. They were not in v13's suite.

**The cross-replay of v13's smoke recordings** ([`cross_replay_v14.py`](analysis/v14-candidates/cross_replay_v14.py),
adapted from Codex's `trace_cross.py`; [out/build/cross_replay.out](analysis/v14-candidates/out/build/cross_replay.out)).
- **Native replay.** v13 reproduces every recorded episode exactly: 30 replica tasks and 6 baskets.

| Recording | Episodes | Equal under v14 | Diverging |
|---|---|---|---|
| run66 (replica) | 30 | 28 | 2 |
| run67 (baskets) | 6 | **6** | 0 |

- **Where both run66 divergences start.** Both start at v13's `silent_hold` search (`value_search`, then
  `silent_search` with no move). v14 does not make that search, because the record states the value in its facts.
  Both episodes were correct under v13:
  - task 19, `t-9bcd8e8a37`: "fabric: polyester" on `p-e28019b54cf9`;
  - task 29, `t-fa3dff6e42`: "fastening: slip-on" on `p-ee497ff6a7cc`.
- **The plan's condition holds.** Every divergence starts at a `silent_hold` decision.
- **What the replay cannot show.** It stops before the first changed model request, so v14's continuation of these
  two episodes is for the smoke.

**The race replay** (`field_silent.py` on races 49-51, the build bytes;
[out/build/](analysis/v14-candidates/out/build/)).
- **Prototype B reproduced.** Each race's output is identical to prototype B's, apart from the version name.

| | v13 | v14 |
|---|---|---|
| 20 steps left: passing orders moved off accepted listings (races 49 / 50 / 51) | 0 / 16 / 1 | **0 / 0 / 0** |
| 20 steps left: failing orders moved onto accepted listings | 1 / 1 / 0 | 1 / 1 / 0 |
| Steps the runs had: fires on passing orders | 0 / 0 / 0 | 0 / 0 / 0 |

## The smoke on the bytes to freeze, and the stop condition

**A departure: the caps were lowered, and they refused calls.**
- **Why lowered.** The caps were set to $0.50 and $0.17, against v13's $0.60 and $0.22, so that both caps together
  stay inside the approved $14.00 ($13.3270 + $0.67 = $13.997).
- **What happened.** The runner refuses a call when the spend so far plus the call's worst-case estimate passes the
  cap, so calls were refused near the end of each run, although the actual spend stayed well under the caps. v13's
  smoke had no refusal.
  - **run68:** the 8 refused calls were Sonnet calls, whose estimate is above $0.12.
  - **run69:** the 14 were Haiku loop calls, refused as the spend neared the lower $0.17 cap.
  - **Corrected December 13** after the v14 reviews: this first named only the Sonnet case.
- **Where.**
  - 2 calls each in the replica tasks `t-e0ee1dc390`, `t-e622afe641`, `t-fa3dff6e42` and `t-fc0b16b797`;
  - 14 calls in basket 6.
- **What it means.** These five episodes are confounded and do not count as evidence either way. Three of them
  ended correct despite the refusals: `t-e0ee1dc390`, `t-fa3dff6e42` and basket 6.

| Measure | v14 as run (run68, run69) | **v14, the five confounded episodes rerun (run70, run71)** | v13 (run66, run67) | v12 (run64, run65) |
|---|---|---|---|---|
| Correct of 30 | 28 (4 tasks confounded) | **29** | 26 | 30 |
| Basket goals of 24 | 16 (basket 6 confounded) | **16** | 15 | 20 |
| Baskets declined | 1 (basket 2) | 1 (basket 2) | 1 (basket 6) | 0 |
| `silent_search` events, replica / baskets | 2 / 2 | | 5 / 3 | |

**The rerun** ran with no refused call.
- **The four replica tasks.** `t-e0ee1dc390`, `t-e622afe641` and `t-fa3dff6e42` are correct. `t-e622afe641` asked
  "neckline or sleeve type" and heard "boat neck". `t-fc0b16b797` is request-not-met, as in v13: it is V1's recorded
  cost, the glasses decline task.
- **Basket 6.** All four goals are correct. v13 declined it, and v12 completed it.
- **The combined figures.** These replace each confounded episode with its rerun: replica 29/30, baskets 16/24. The
  26 unconfounded replica tasks were all correct in run68.

**Against v13, task by task.**
- **Gained** (none confounded): `t-3254025544`, `t-4c419a2ae3` and `t-6fd2a792df`. These are the capture-path and
  interview cases, so dialogue variance, not F1.
- **Lost: two cases, so the stop condition applies.** Both are traced below.

| Goal(s) v13 bought right | v14 | Cause | F1's part |
|---|---|---|---|
| `t-e622afe641` (replica) | bought `p-0ceb7b672714`, request not met; **correct in the rerun** (run70) | The cap refused both Sonnet `plan_lanes` calls. The Haiku fallback plan asked style, collar, sleeves, pack size, fit, size and type, and never neckline. The hidden need ("neckline: boat neck") was never heard. v13's Sonnet plan asked "pattern or neckline" and heard it, and so did v14's in the rerun | **None.** No `silent_hold` action in the episode; the loss was the cap's |
| Basket 2: `t-2f74bb051d`, `t-32cbbe307e`, `t-3553587b35` | the whole basket declined at the step limit | The cart review called the Waffle Lounge Jogger (`p-f1dd99609db5`) "not a sweatshirt or hoodie". The model swapped in the 4818 pullover (`p-b015bb8aa16a`); `pick_swap` swapped the cheaper jogger back under the cheapest pick; the model, still trusting the review, declined with no steps left. The replica labels the jogger **correct** for `t-32cbbe307e` and the pullover `not_the_best_option`: the review was wrong, and `pick_swap` was right | **None.** F1's only action here was the cola's `silent_search` (no move), which v13 makes too (v14's searches are a subset of v13's). The path is v13's code; v13's run took another path |

**The stop condition is traced.** Neither loss is caused by F1.

**The `silent_hold` actions match the offline prediction.**
- **Gone.** v13's searches on correct lines are gone: "fabric: polyester" (`t-9bcd8e8a37`) and "fastening: slip-on"
  (`t-fa3dff6e42`). These are the two cross-replay divergences.
- **Kept.** The `t-a9bf915ffc` rescue (swap to `p-6a8a72d6e843`) happened in both the replica and basket 4, and the
  cola's search remains.

**A watch item, not F1.** Basket 2 adds a path to candidate 1's record. A wrong negative review was followed by the
model reversing a correct `pick_swap` and declining. This is evidence against reviews kept in force, and a case where
the model's trust in the review cost a basket.

## Gate 3: F1 on race 52 (pre-registered in the plan)

**The harvest.** Race 52's details were released between 03:23 and 03:43 UTC. The harvest ran 03:43-04:46 UTC: 23
agents and 4,140 episodes.

**The result passes.** `field_silent.py 52` gives identical output for v13 and v14 (details in
[the race-52 judgement](analysis/race52-judgement-2026-12-13.md), section 4).

> **Note (December 13, after the v16 reviews).** The race-52 replay inputs had been built before the engine read race
> 52's tools. Rebuilt with the extended engine, v13 and v14 are still identical, so the gate's result is unchanged.
> The absolute counts and the race-52 E2-2 figures change (the race-52 judgement, section 2).
- **No moves added.** v14 adds no move off accepted listings.
- **No gains lost.** It keeps both of v13's moves onto accepted listings with 20 steps left.
- **No holds removed.** Race 52 has no key-name mismatch on a placed order with a heard requirement.

**A departure, recorded.** The replay engine's role table had no race-52 tool names.
- **The extension.** It adds names only:
  - two worlds finish through one tool with a mode argument (`MODE_ROLE`);
  - two new success keys;
  - `line_count` is preferred when a cart row has several count candidates.
- **The regression check.** Races 49-51, rerun with the extended engine, give the same v12 (`field_own.py`) and v13
  (`field_silent.py`) output as before, compared after sorting.
- **A first attempt was corrected.** It read `item_amount` as a price everywhere, which broke race 49, where it is
  the count. See [the race-52 judgement](analysis/race52-judgement-2026-12-13.md), section 2.
- **The gate's result is unaffected.** Gate 3's numbers are the same under both versions of the extension.

## Frozen

The bytes are frozen as `agent_v14.py` ([record](agent_v14.json)):
- **Label:** "U15 (v14 plan: v13 with F1, silent_on reads the facts block value by value)".
- **Build commit:** `b1b0d90211720da012b361734a06c5da8dbd3a07`, as the record gives it. The source bytes are
  unchanged since `12584a090`, the build that the smoke (run68-71) measured.
- **Size:** 790,153 bytes.
- **SHA-256:** `b20147dc48a6cab276de201d58d1d5517a5aaf4833c4ea1ded07a233bda79994`.
- **Gate report:** `dist/gate-v14.json`, rewritten by the freeze run, which passed again.

**Not yet reviewed.** The three reviews have not seen v14.

**Submission.**
- **The decision** is the user's, after the reviews.
- **Where.** Only `emerald`/`hot2`: v14 is a near copy of v13 (`train` v3, eliminated in race 52), whose code
  becomes public on 2026-12-17 at 14:04 UTC.
- **When.** The next hot2 submission is allowed from 2026-12-13 08:04:30 UTC.
- **First.** The operational checks: the account balance, and no paid run during a race of ours.

## For the reviews of v14

**What to review.**
- **The diff.** `agent_v14.py` (`b20147dc…`) against `agent_v13.py` (`e40decee…`): one function, `silent_on`, 3
  lines added and 1 removed. Applied by [`make_f1.py`](analysis/v14-candidates/make_f1.py).
- **The evidence.** [analysis/v14-candidates/](analysis/v14-candidates/README.md), this log, and
  [the race-52 judgement](analysis/race52-judgement-2026-12-13.md).

**The questions this session most wants checked.**
1. **F1's scope.** Is it right that F1 can only make `silent_hold` fire less? The new `silent_on` returns False
   wherever v13's does. Is any rescue lost that the replays cannot see? (Answered by the reviews: per
   (line, requirement) pair only; see the plan's correction of December 13.)
   - The replays have blind spots: the race replay's store returns empty search pages, and the replica replay
     loads every listing an episode named as fully read.
   - Is a per-value match too loose for any requirement form? For example, a negated value ("not short"), a range,
     or a value that is also a common word in an unrelated fact.
2. **The smoke.**
   - The caps refused calls in five episodes. The rerun replaced them. Are the combined figures (29/30, 16/24) a fair
     reading?
   - Basket 2 is traced to a wrong cart review followed by the model reverting a correct `pick_swap` and declining
     at the step limit. Do you agree that F1 is not involved?
3. **The replay engine's race-52 extension** (`MODE_ROLE`, success keys, `line_count`). Is the regression check on
   races 49-51 enough? Does any race-52 tool shape still escape it?
4. **Race 52.** v13's one-item hearing gap widened (E3-4: −11.0 points), and `w-8e8aeb` (pacing replies; statement
   messages spending the last question) holds the whole gap to `sasu_v8`. v14 does not address it. Is submitting
   v14, which changes nothing there, worth a submission slot, or should the next version wait for a dialogue
   change?
