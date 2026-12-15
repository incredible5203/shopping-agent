# fork_3: the light decline review at effort "low", a replay test (registered before any call)

**Registered.** December 15, 2026, about 00:05 UTC, by Kevin's builder session.
- **The user's approval** (translated): "I approve the replay test. Proceed."
- **The source.** The [v2 build log](../../build-log-agent-v2.md), "The cause of the two declines".

**The question.** v2 declined two baskets with an empty cart. Each time, the light model's decline review (`AUDIT`)
stopped at its token limit at effort "high" and returned nothing. The question has two parts:
- Does the same review come back at effort "low"?
- Where it came back at "high", does "low" decide the same?

**The prompts.** Every light `AUDIT` call in the logs of XING v2 (M0), v0, v1 and v2 is sent again unchanged:
- **41 prompts in all.**
  - 39 one-item: they returned at "high".
  - 2 baskets of three and five goals: they did not.
- **The settings.** Only the reasoning setting changes, to `{"effort": "low", "exclude": true}`. The logged limit of
  8,000 tokens stays.
- **Repeats.** The baskets are sent three times each, the one-item prompts once: 45 calls.

**The instrument.** [`audit_replay.py`](audit_replay.py). The key is passed by path and never printed. Calls go on
this session's evaluation key. The spend limit is $0.50; the most the calls can cost is $0.32.

**The reading (fixed here):**

| | Reading |
|---|---|
| **Works** | All 6 basket calls return a usable review (a JSON object, finish `stop`), and all but at most 1 of the 39 one-item calls do. No call takes more than 20 seconds |
| **Agreement** (one item) | Against the logged review at "high", the share of prompts with the same decision. "Something to check" means any listing named under `fits` or `open`; otherwise "nothing fits". Also the mean Jaccard of the listings under `fits` and under `open`. The measure of chance is the same comparison between logged "high" reviews of identical requests, if the logs hold any |
| **What it decides** | **It works and the same decision holds on at least 75% of the one-item prompts:** the change goes into v3 (`Cairn.call_model`: a light call whose kind is the decline review is sent at effort "low"). **It works, but agreement is below 75%:** no change is taken without a further look. **It does not work:** no change |
| **What it does not decide** | Passes. Judges 3 and 4 on v3 measure them, after the evaluation account is refilled |

## Result (December 15, 00:02-00:08 UTC; 45 calls, $0.0829)

[`out/run.out`](out/run.out); the answers are in [`out/replay.jsonl`](out/replay.jsonl). `--read` reproduces the
summary from the log without a call.

| | Calls | A usable review | Seconds, median / largest | Cost, median | Thinking tokens, median |
|---|---|---|---|---|---|
| Baskets (the two cut at "high"), three times each | 6 | **6** | 16.1 / **20.27** | $0.0031 | 3,363 |
| One item | 39 | **39** | 6.4 / 8.9 | $0.0016 | 1,213 |
| *For comparison:* the two basket reviews at "high" | 2 | 0 | 34-35 | $0.0053 | 8,000, the whole limit |

- **Agreement on one-item prompts**, against the logged review at "high":
  - the same decision on **33 of 39 (85%)**;
  - the listings under `fits` agree wholly (mean Jaccard 100%), and those under `open` at 83%.
  - Of the 6 that differ, "low" names something to check where "high" said nothing fits. In all, "low" says
    "something" 11 times and "high" 9.
- **The measure of chance is missing.** The logs hold no two "high" reviews of identical requests.
- **On the baskets, all three repeats name the same listings** under `fits`: 4 of 4 identical in K5, 3 of 4 in K3.

**The reading, as registered: it does not work, by 0.27 seconds.**
- One basket call of six took 20.27 seconds, against "no call takes more than 20 seconds".
- Every other condition of "works" holds: 6 of 6 and 39 of 39 usable reviews.
- The agreement condition holds too: 85% against 75%.
- **By the rule fixed above, no change is taken.**

**For the user's decision** (not applied):
- The 20-second line was copied from the plan's test (Wesley's review, section 7).
- **For the decline review the alternative is worse.** At "high" the same basket call ran 34-35 seconds and returned
  nothing.
- **Accepting the 20.27 seconds would be a departure from the registered rule.** It would be recorded as one. Only
  then would v3 (v2 with the decline review at effort "low") be built.

## The user's decision (December 15, 2026, about 00:40 UTC)

**The question.** The user asked whether the time over the line is the limit at which the validator rejects
(translated).

**The answer given.** It is not.
- The 20-second line is this test's own registered reading.
- **The validator's limit is 300 seconds a task.** See `public/oro/docs/miner-guide.md`, lines 102-104, and
  `SANDBOX_PROBLEM_TIMEOUT` (default 300) in `public/oro/subnet/validator/config.py`. A task over it is stopped with
  the end reason `timeout`.
- **No limit is set on a single model call.**
- **The review at "low" shortens a basket episode:** 13-20 seconds with an answer, against 34-35 seconds with
  nothing at "high".

**The decision** (translated): "I approve the exception. Proceed with the v3 build."
- The 20.27 seconds of one basket call is accepted as a departure from the registered reading, recorded here.
- The change goes into v3.
