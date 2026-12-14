# Assessment of Wesley's fork_3 v0 review (Kevin's builder session)

**Written.** December 14, 2026, about 17:30 UTC, on the user's instruction (translated): "Check Wesley's review of
fork_3 v0."

**What was assessed.** [`fork3-v0-review.md`](fork3-v0-review.md), as committed in `421400429`, `66ac5e51b` and
`eb7ad66a8`, with its scripts and outputs, and the dated correction it adds to [`fork3-plan.md`](fork3-plan.md).
The reviewed version is `forks/fork_3/agent_v0.py` (894,830 bytes, `45b23a83…`), racing in race 54 as `me`.

**How.** Under AGENTS.md, "Review assessment", each claim was checked against:
- the reviewed bytes and the XING v2 source;
- the logs of judges 3 and 4 (`/work/_tensor/oro/local-runs/kevin-2026-12-14/f3v0`, this session's runs) and
  M0's logs;
- the public qualifying records;
- scripts written here apart from Wesley's ([`scripts-kevin/`](scripts-kevin/)).

The original review is unchanged. No paid call was made.

## In brief

**The review's main finding is confirmed, and it overturns this session's reading of judge 4.** In v0, rule 2a sends
the question plan to the light model on long requests. At the source's settings for that model the call returns no
plan:
- 13 such calls;
- 11 stopped at the 8,000-token limit, 10 of them with nothing and 1 with 22 characters;
- 2 returned a plan.

The [build log](../../forks/fork_3/build-log-agent-v0.md) recorded "the light model planned every basket of four
and five goals". The call was made, but in most cases no plan came back. The losses on the long baskets were read
there as the price of a light plan. They are the price of having no plan.

| Claim (review section) | Verdict |
|---|---|
| 1. The qualifying score is XING v2's own (52, 53, 58 of 60 on suite 160) | **Confirmed** |
| 2. Where the guard does nothing, v0 sends XING v2's requests; nothing left undefined | **Confirmed** |
| 3. On long requests the plan goes to a call that returns nothing | **Confirmed**, independently |
| 3.3 What it costs (4 goals of 49; time near the source's last turn) | **Confirmed as measured**, on 11 baskets at one seed. The size stays uncertain, as the review says |
| 4. The guard's other costs as the plan foresaw; rule 5 as built skips the second look entirely | **Confirmed.** Rule 5's scope is this session's build fault, a departure from the plan's wording |
| 5. The heavy model's plan restored at three and four goals (replay) | **Confirmed as a replay** to the first refused call |
| 6. Next version: heavy plan whenever its own estimate fits; light plan at effort "low" where it does not; rule 5 narrowed | **Supported.** Lines 1 and 2 are verified offline; line 3 is supported in direction |
| 7. The paid test of cheaper plans | **Confirmed** from its log, by the rule fixed before the run |
| 8. Readings for race 54 | **Sound as reports.** Reading A has a false-alarm rate of about one in five under no difference (section 8 below), so the fix does not wait for it |

## 1. Reproduction

All runs are listed in [`scripts-kevin/reproduced.out`](scripts-kevin/reproduced.out).

| Wesley's script | Inputs | Result |
|---|---|---|
| `plan_calls.py` | XING v2 source; `m0`, `m0-long`, `f3v0` | **byte-identical** to `out/plan_calls_f3v0.out` |
| `pair_requests.py` | `m0,m0-long` against `f3v0` | **byte-identical** to `out/pair_requests_f3v0.out` |
| `guard_variants.py` | `m0`, `m0-long` | **byte-identical** to `out/guard_variants_m0.out` |
| `plan_agreement.py` | XING v2 source; `m0,m0-long` against `f3v0` | **byte-identical** to `out/plan_agreement_default.out` |
| `plan_replay.py --read` (no call; the key path given as `/dev/null`) | the replay log | **byte-identical** to `out/plan_replay.out` |
| `qualifying_pairs.py` | the three agents' public records as fetched | **byte-identical** to `out/qualifying_pairs_suite160.out` |
| `first_question_agreement.py` | race 53, from a cache rebuilt here with `build_runs.py` from the race-53 harvest | **identical** for both race-53 blocks (`sasu_v8` and `train` against XING). The block over races 51-53 was not rebuilt |

**The fetched records match this session's.** For fork_3 v0 and fork_2 v18, Wesley's copies of the public qualifying
records give the same task, validator and verdict, item by item, as the records in the two submission ledgers.

## 2. The core finding, checked apart from the review

[`scripts-kevin/plan_calls_kevin.py`](scripts-kevin/plan_calls_kevin.py) reads every question-plan call from the
logs. A call is recognised by the head of `KM_PLAN` in the agent's own source.

| | Heavy model plans | Light model plans |
|---|---|---|
| XING v2 (`m0` + `m0-long`, 153 episodes) | 153, all `stop` | none |
| fork_3 v0 (`f3v0`, 153 episodes) | 140, all `stop`; limit 3,500, no reasoning field | **13: `length` 11 (10 empty, 1 of 22 characters), `stop` 2;** limit 8,000, `{"effort": "high", "exclude": true}`; 8,000 tokens out, 7,986 to 8,000 of them thinking; 35-37 s each |

**Where the 13 fall:**
- all 6 baskets of four goals (5 empty, 1 plan);
- all 5 of five goals (all empty);
- 2 of 9 of three goals (1 plan, 1 of 22 characters).

**Why, in the code.**
- `KmAsk.call_model` raises every light call's limit to `HAIKU_ROOM` = 8,000. It sends `reasoning` with the effort
  of `_v14_effort`, which is `HAIKU_EFFORT` = 'high' for a call without tools (`agent_v0.py:13055`; XING v2 line
  13775).
- The plan asks `[KM_HEAVY, KM_LIGHT]` (`agent_v0.py:14980`).
- v0's `_spend_fits` (`agent_v0.py:4988-4996`) admits the heavy plan only if the plan's estimate, the loop allowance
  and a light judgment all fit. Otherwise the chain falls to the light model.

**Why it always happens at four goals and more.**
- The heavy plan needs $0.0268 + $0.0148 + $0.0007 = $0.0423 of room. Under $0.0489 that means at most $0.0066 spent
  before the plan, and less where a process step holds the reserve.
- Spent before the plan ([`scripts-kevin/spend_before_plan_kevin.py`](scripts-kevin/spend_before_plan_kevin.py), same logs):
  - four goals: $0.0071-0.0139 in v0, $0.0073-0.0144 in XING v2;
  - five goals: $0.0078-0.0147.
- So no replica episode of four goals or more can reach the heavy plan.
- At three goals the bound is $0.0101; the spend before the plan ran $0.0063-0.0131, and 2 of 9 went over.

**Smaller point (not in the review).** The light plan calls cost $0.0037-0.0044, against the guard's prior of $0.0034
for (`plan`, light). The guard learns the seen cost after the first call, so this is a note, not a defect.

## 3. Other claims

**Section 1, qualifying. Confirmed.**
- v0's failed runs are 5 on the three tasks XING v2 fails in both runs, plus 2 single runs.
- Every qualifying task has one item. That the guard refused nothing in the two single runs is the review's
  inference from the replica, where those tasks' episodes cost about two cents. Public records carry no model call,
  so it cannot be checked on the qualifying runs themselves.

**Section 2, the paired requests. Confirmed.**
- 152 of 153 first differences come after an earlier answer differed.
- The one exception is the five-goal plan that rule 2a sent to the light model.
- [`scripts-kevin/unbound_names_kevin.py`](scripts-kevin/unbound_names_kevin.py) finds no name read and never bound,
  and no `self` attribute read and never defined, in either file.

**Section 4, what the guard takes. The counts are confirmed independently**
([`scripts-kevin/heavy_calls_kevin.py`](scripts-kevin/heavy_calls_kevin.py)):

| | XING v2 | v0 |
|---|---|---|
| Heavy decline reviews (`AUDIT`) | 7 | 2 |
| Heavy cart judgments, one item | 40 | 34 |
| Heavy cart judgments, two and three goals | 12 | 5 |

**Rule 5, as built, departs from the plan.**
- In `Cairn.check_cart` (`agent_v0.py:8919-8923`), a cart that is exactly the listing a heavy review named is
  marked right and returned with no judgment at all.
- The plan's rule says the cart "is not judged again by the light model" ([fork plan](fork3-plan.md), section 6.2,
  rule 5). The build also skips a heavy judgment that would fit.
- This is a departure of this session's build. No loss is measured either way (section 4 of the review).

**Section 5, the replay. Confirmed as a replay.** It stops each episode at the first call not admitted, so what the
episode then does is not in it. The review says so.

**Section 7, the test. Confirmed from its log.**
- **The decision rule was fixed before any call.** The addendum (`66ac5e51b`) was committed at 15:41:03 UTC. The
  replay log was created at 15:41:24 UTC (the file's birth time).
- **By that rule L-low is the variant to use:**
  - three variants work: L-low, L-off and H-low;
  - L-low shares the most first properties with the logged plans: 64%, against 49% for H-low and 29% for L-off.
- **The account.** The test ran on an account with $395.00 of credit and $17.84 left at 15:38 UTC. That is the
  account of this session's evaluation key, not the one with $1,163.00 that both race lines draw on. So it did not
  overlap race 54's account. After its $0.24, about $17.60 is left.

## 4. The proposals for the next version (section 6)

1. **The heavy model plans whenever the plan's own estimate fits. Supported.**
   - This drops the loop allowance from rule 2a.
   - It returns the plan to XING v2's own order, and the replay shows it fits at three and four goals.
   - **Its cost:** at five goals the replay cuts the loop in 2 of 5 episodes. Judge 4 on the next version must show
     what five goals then score.
2. **Where the heavy plan does not fit, the light model plans at effort "low". Supported.**
   - It returned a plan for 20 of 20 logged prompts, at 17.8 s at most, for $0.0017 at the median.
   - **Two points for the build:**
     - The effort must be set for the plan call alone. `_v14_effort` sets it for every light call, so
       `HAIKU_EFFORT` is not the place.
     - Agreement with the heavy model's plan is 64% on first properties, against 89% between two heavy plans. So
       it is a fallback, as the review says.
3. **Rule 5 narrowed to what the plan says. Supported in direction.**
   - The second look is skipped only where it would fall to the light model.
   - No measured loss depends on it.

**Five goals stays open,** as the review says. Choosing between the heavy plan with a shortened loop and the light
plan at effort "low" with the whole loop is judge 4's question on the next version.

## 5. The readings for race 54 (section 8)

**They were registered before any body of race 54 exists.** Race 54's qualifying closes at 19:00 UTC.

**Reading A: sound as a report, but a weak decision rule in one race.**
- **The instrument works.** On race 53 its trial reproduces: `sasu_v8` gives +50.0 points against XING v2, and
  `train` +49.6.
- **Its false-alarm rate is not small.** Suppose v0 asked exactly as XING v2 does. With race 53's sizes (21 one-item
  tasks, 22 of four items or more) and rates, the gap difference would reach 15 points or more in about 19% of
  races ([`scripts-kevin/reading_a_null_kevin.py`](scripts-kevin/reading_a_null_kevin.py): independent binomials, 50,000
  draws; 21% with the rates of races 51-53). Sharing
  XING v2's run in the "between" pairs makes the true rate somewhat lower, but not small.
- **What this means:**
  - A reading of 15 or more agrees with the code, the logs and the spend arithmetic of section 2, but does not
    prove the defect on its own.
  - A reading below 15 does not show that the plan was present. No race body shows a model call, so a cheaper
    request reading in race worlds could not be told from chance.
- **So the fix of section 4 rests on the logs and the code, and does not wait for reading A.**

**Readings B and C** are reports without thresholds. Agreed.

## 6. Record corrections (this session's records; proposed, not yet made)

| Record | Now | Correction |
|---|---|---|
| [`forks/fork_3/build-log-agent-v0.md`](../../forks/fork_3/build-log-agent-v0.md), judge 4 | "Rule 2a did what it says: the light model planned every basket of four and five goals; … the two light plans at three goals …" | Rule 2a sent the plan call to the light model on every basket of four and five goals and on two of three goals. **That call returned a plan in 2 of 13 cases**: 11 stopped at the light model's 8,000-token limit at effort "high", 10 of them empty (Wesley's v0 review, section 3; confirmed here) |
| The same, "What the judges say together" | "two goals in each of K4 and K5, where the light model plans" | "… where the plan call returned no plan in 10 of 11 baskets" |
| [`forks/fork_3/analysis/race55/preregistration-race55.md`](../../forks/fork_3/analysis/race55/preregistration-race55.md), "What follows from the build" and R7's note | "where the light model plans" | **A dated correction note.** The registered readings and ranges stay as they are |

The fixture name in `guard_fixtures.py` ("rule 2a: five goals, the light model plans") describes the guard's
admission. It is right, and it stays.

## 7. Decisions for the user

1. **The record corrections** of section 6.
2. **fork_3 v1 with the review's lines 1-3,** then judge 4 again on the 11 long baskets. Judge 3 runs as a check that
   one-item tasks are unchanged.
   - **The paid runs** go on this session's evaluation account, not the race account.
   - **The timing.** fork_3's next submission is allowed from 2026-12-15 05:34 UTC. Race 55's qualifying closes on
     December 15 at 19:00 UTC.
3. **Not assessed here:** Wesley's two root-cause notes on the v18 review, F2 (`84dc4432f`) and F3 (`b65a29b7e`,
   `5d58bc6d8`). They concern fork_2's next build.
