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
