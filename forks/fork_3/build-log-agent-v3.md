# fork_3 `agent_v3.py`: build log

Kept by Kevin's builder session.

**The instruction** (December 15, about 00:40 UTC, translated): "I approve the exception. Proceed with the v3 build."

**Why v3.** v2's judges ([v2 build log](build-log-agent-v2.md)) showed that L2 works.
- **The light plan.** At effort "low" it returned a plan 12 of 12 times.
- **The light decline review.** It failed the same way the plan had. On both baskets that reached it, at effort
  "high", it spent its 8,000 tokens thinking and returned nothing. Both baskets were then declined with an empty
  cart.
- **The replay of every logged light decline review at "low"** ([v3-prep](analysis/v3-prep/README.md)):
  - 45 of 45 came back, the two basket prompts in 13-20 seconds.
  - On one-item prompts the decision matched "high" on 33 of 39.
  - One basket call took 20.27 seconds, over the registered 20-second line. The user approved that as an exception
    once told that the line is the test's own; the validator's limit is 300 seconds a task.

## The build

[`make_v3.py`](analysis/v3-build/make_v3.py) ([out](analysis/v3-build/out/make_v3.out)) reads v2's bytes
(`03120746…`, built in `d1eb55918`) and writes `forks/fork_3/agent.py`.

| | Change | Where |
|---|---|---|
| **L4** | A light call whose kind is the decline review (`AUDIT`, read by `_spend_kind` as `review`) sends effort `REVIEW_EFFORT` = "low". Every other light call of this engine keeps the source's effort; the token floor stays at 8,000; a heavy review, where it fits, is sent as in the source | `Cairn.call_model`, constant `REVIEW_EFFORT` |

v3 is therefore v0 with L2, L3 and L4.

**The result.** **895,013 bytes, SHA-256 `58bf45d20fe4239af129956cb902f4f2ea54ed7846aea414fae63ce99bea037d`.**
- One unit changed and none added or removed.
- At module level, `REVIEW_EFFORT` is added.

## Offline gates

| Gate | Result |
|---|---|
| Build gate ([`dist/gate-v3-build.json`](dist/gate-v3-build.json), all public agents) | **pass**; the worst unpublished values are 0.080 structural and 0.381 prompt |
| Originality ([source_similarity.out](analysis/v3-build/out/source_similarity.out)) | 32 substantive reachable changes, none unreached |
| Binding check 2 ([team_overlap_public.out](analysis/v3-build/out/team_overlap_public.out)) | **pass.** Every function and paragraph shared with fork_2 also occurs in a public agent |
| Fixtures ([guard_fixtures_v3.py](analysis/v3-build/guard_fixtures_v3.py), [out](analysis/v3-build/out/guard_fixtures_v3.out)) | **42 of 42**: v2's 39 and three for L4. They cover the light review at "low" within 8,000 tokens, the light cart judgment kept at the source's "high", and the heavy review where it fits. On v0's bytes exactly the fixtures of L2, L3 and L4 fail ([out](analysis/v3-build/out/guard_fixtures_v3_on_v0.out)) |
| Judge 2 on M0's logs ([out](analysis/v3-build/out/judge2_guard_replay_v3.out)) | **pass**, identical to v0's after the header line. v3 does not change what the guard admits |

## Judges 3 and 4: registered before the runs (not run: the evaluation account is nearly empty)

**The runs.** v2's cells, store variants, seed 0 and run limits ($6.40 in all), with the runner
`analysis/v3-build/run_f3v3_cell.sh`. That is v2's runner with v3's file, commit, SHA-256 and arm name.
- **They wait for credit.** The evaluation account showed $1.34 at 00:08 UTC on December 15. The judges cost about
  $3.7.
- **The account is checked by `key_headroom.py`** (numbers only) before the runs. They start only with $7.40 or more
  left: the run limits plus $1.

**The paid ledger.** D-F3-v3: at most $6, under the user's approval of December 14.

**Bars (fixed here, before any paid call):**

| Judge | Bar | Kind |
|---|---|---|
| 3 | No one-item cell below XING v2 (M0) or v0 at z ≤ −2, and not lower over the four cells at z ≤ −2, **on the pairs whose orders are both judged**. The count with `unjudged` orders taken as failures is reported beside it | binding |
| 3, 4 | No episode above the ceiling by more than its last call's estimate; no error, hang or call refused by a run limit | binding |
| 3, 4 | **Every question-plan call and every decline review returns an answer** (finish `stop`); none stops at its token limit with nothing | binding |
| 3, 4 | Every light plan and every light decline review is sent at effort "low". Their seconds are reported | binding |
| 3, 4 | No episode longer than 300 seconds (the validator's limit a task) | binding |
| 4 | No basket declined with an empty cart after a loop turn was refused for money (v1: 2; v2: 2; v0 and XING v2: 0) | binding |
| 4 | Goals of K4 + K5 against v0 (33 of 49), v2 (32), v1 (28) and XING v2 (37); baskets complete; seconds, longest and over 200 | report |

**Why the judge-3 bar is read on judged pairs, unlike v2's.**
- **What happened in v2.** v2 failed cell B at z −2.00. Three of its four losses there were `unjudged` orders: the
  replica holds no recorded episode or rule that judges the listing bought.
- **Why that is not the agent's.** It is a gap of the instrument.
- **The change is fixed before any run of v3.** The count with `unjudged` orders taken as failures stays in the
  report.

**What each outcome leads to.**
- **Every binding bar passed and K4 + K5 at or above v0's 33:** v3 is proposed for freezing, with its race readout
  to be registered before any submission. Freezing and submitting are the user's decisions.
- **A decline review or plan call that returns nothing:** effort "low" does not hold in runs for that kind of call.
  The next step is that call's token limit.
- **K4 + K5 below v0 with every binding bar passed:** reported with the per-basket read before any further arm.
