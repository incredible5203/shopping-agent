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

## Judges 3 and 4: the result (paid, December 15)

**The key.** The user replaced `/root/.oro-openrouter-key` at 02:02 UTC ("I have replaced the key. Start the v3
paid judgment", translated).
- **Its account** is the one behind the race hotkeys: $1,163.00 of credit, $167.03 left.
- **No overlap.** No race was running: race 54 had ended and race 55 was in qualifying until 19:00 UTC. No other
  paid run was in flight.

**The runs** (runner at `9aa799835`, bytes `58bf45d2…` from build commit `9b48e488a`):

| Run | When (UTC) | What | Cost | Result |
|---|---|---|---|---|
| smoke | 02:03-02:04 | cell A, v0's two smoke tasks, limit $0.20 | $0.0524 | 1 of 2 correct, as before; no error |
| judges 3 and 4 | 02:04-02:27 | A-D ($1.00 each), K2 ($0.80), K3 ($0.60), K4, K5 ($0.50 each) | $3.6684 | 153 episodes; no error or hang; no call refused by a run limit |
| **all** | | | **$3.7208** | ledger D-F3-v3: $3.72 of $6. The account showed $162.49 left at 02:27 UTC |

**The read** ([`judge34_read_v3.py`](analysis/v3-build/judge34_read_v3.py),
[out](analysis/v3-build/out/judge34_read_v3.out); verdicts and summaries in [`eval/j34-f3v3-s0/`](eval/j34-f3v3-s0/)):

| | XING v2 | v0 | v1 | v2 | **v3** |
|---|---|---|---|---|---|
| One-item, of 120 | 95 | 97 | 94 | 94 | **92** |
| One-item `unjudged` | 3 | 3 | 3 | 7 | **6** |
| K2 goals of 26 (complete) | 19 (7) | 20 (7) | 19 (6) | 20 (8) | **21 (8)** |
| K3 goals of 27 (complete) | 22 (5) | 21 (5) | 20 (4) | 19 (5) | **23 (6)** |
| K4 goals of 24 (complete) | 18 (1) | 16 (1) | 14 (0) | 19 (3) | **13 (0); 1 basket declined** |
| K5 goals of 25 (complete) | 19 (2) | 17 (0) | 14 (1) | 13 (1) | **17 (1)** |
| **K4 + K5, of 49** | **37** | **33** | **28** | **32** | **30** |

**The bars, as registered.**

| Bar | Result |
|---|---|
| No one-item cell below XING v2 or v0 at z ≤ −2, and not lower over the four cells at z ≤ −2, on judged pairs | **pass.** Over the four cells on judged pairs: +0.28 against XING v2, −0.30 against v0. The lowest cell is B against v0: −1.00 on judged pairs (−1.73 with `unjudged` orders taken as failures) |
| No episode above the ceiling by more than its last call's estimate | **pass.** One went above, by $0.00045 (K4 `t-9bcd8e8a37+…`): a heavy cart judgment admitted at $0.0258 with an estimate of $0.0188, which cost $0.0235 |
| No error, hang or call refused by a run limit | **pass** |
| Every question-plan call and every decline review returns an answer; none stops at its token limit with nothing | **The second clause passes:** no plan call or decline review stopped at its limit ([truncated_calls_v3.out](analysis/v3-build/out/truncated_calls_v3.out)). One light loop turn did, outside this bar: K5 `t-6fd2a792df+…`, 8,000 tokens of which 7,801 thinking, 38 seconds, $0.0075 (the loop's own setting, no reasoning field). It still returned its three tool calls. No loop turn of XING v2, v0, v1 or v2 stopped at its limit. **The first fails as written, once.** A heavy plan call (D `t-3254025544`) got no response at all (status none, 3 seconds: a transport failure). The chain then gave the plan to the light model at "low", which returned one. That is the defect class of v0 absent, and the source's fallback working |
| Every light plan and light decline review at effort "low" | **pass.** 13 light plans (8.5-20.6 seconds) and 13 light reviews (4.7-10.5 seconds), every one answered |
| No episode longer than 300 seconds | **pass** |
| No basket declined with an empty cart after a loop turn was refused for money | **fails: 1** (K4 `t-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48`) |

### The basket that keeps failing

**What happened in v3's K4 decline.**
- The light plan came back.
- The loop ran 17 turns. A light cart judgment ran halfway, at $0.0412.
- At $0.0454 the next turn no longer fitted, and no line was in the cart, so the wrap-up declined.
- No decline review was asked for this time.

**The same request in every arm:**

| | XING v2 | v0 | v1 | v2 | v3 |
|---|---|---|---|---|---|
| K4 (four goals) | 4 of 4, $0.0607 | 4 of 4, $0.0407 | declined, $0.0458 | 4 of 4, $0.0426 | **declined, $0.0454** |
| K5 (five goals) | 5 of 5, $0.0724 | 4 of 5, $0.0403 | declined, $0.0467 | declined, $0.0442 | 4 of 5, $0.0469 |

- **This basket swings** between whole or nearly whole and nothing.
- **It is nothing whenever the money runs out with an empty cart.** XING v2 spends $0.061-0.072 on it, above any fork
  ceiling.
- **Four of the six empty-cart declines in v1-v3 are this request** (all of them, counting v2's K3 decline apart).
- **So the loss sits in what an episode does when its money ends with nothing carted, not in the plan or the
  review.** v0 met 8 of 9 goals here without a plan.

**By the outcomes registered above, v3 is not proposed for freezing.**
- One binding bar fails: the empty-cart decline.
- K4 + K5 is 30, below v0's 33.

**Across v0-v3 on this replica** (one seed, 11 long baskets):
- Four and five goals move between 28 and 33 of 49. Every version is below XING v2's 37.
- One-item tasks move between 92 and 97 of 120.
- **None of L1-L4 shows a gain on this replica beyond chance.** L2 and L4 remove two defects that are certain in
  the logs (calls that return nothing).

**The next step is the race, not another arm** (for the user's decision):
- **Race 54 has ended.** fork_3 v0 (`me`) was eliminated with a race score of 0.1775, against XING v2's 0.2286.
- **Its registered readout** ([race-55 readout](analysis/race55/preregistration-race55.md) and its addendum for
  race 54, and Wesley's readings A-C) can show where v0 lost to its source in race worlds:
  - by number of items;
  - runs the validator stopped;
  - the first question.
- **The candidate change suggested here is untested:** what an episode does when its money ends with nothing carted.
