# fork_3 v5, R4: long-task loop turns at a cheaper reasoning setting, a replay (registered before any call)

**Registered.** December 15, 2026, about 10:55 UTC, by Anthony's builder session (a worker of it), before any paid
call of this replay.
- **The approval.** The user approved the v5 plan with its paid tests (translated: "I approve the v5 plan. Proceed with
  the build. I also approve the paid tests."). The plan: [update-plan-agent-v5-2026-12-15.md](../../update-plan-agent-v5-2026-12-15.md),
  section 2, "R4".

**The question.** On a task of 60 steps or more, fork_3 sends the light model's loop turns with no reasoning field
(`_v15_effort_due`, `agent_v4.py` line 2617; the body is built at line 5359), and the provider then thinks at its
default. Does a cheaper setting choose the same tool calls?

**The prompts.**
- Every light-model call with tools and no reasoning field in the logs of v3's and v4's judges, cells K2-K5:
  **347 turns** (`/work/_tensor/oro/local-runs/kevin-2026-12-15/f3v3/K*-s0`, `.../anthony-2026-12-15/f3v4/K*-s0`).
- **A fixed sample of 100** (seed 0), stratified by run folder in proportion to its count.
- Each is sent with its recorded body (messages, tools, tool choice, `max_tokens` 8,000, temperature). Only the
  reasoning setting changes.

**The settings.**
- **low**: `{"effort": "low", "exclude": true}`.
- **off**: `{"enabled": false}`. One probe call first records what the response shows (reasoning tokens), so that the
  setting is known to be real.
- **control**: no reasoning field, as recorded, on 25 of the 100 turns: the measure of chance. Reported only.

**The measure.**
- A turn **agrees** when the set of its tool calls (name and arguments, the arguments parsed and key-sorted) equals the
  recorded set.
- Agreement on **tool names alone** is reported beside it.
- A call is **invalid** when its arguments do not parse as a JSON object or its name is not one of the request's
  tools.

**The bar (fixed here):**
- **R4 enters v5 with a setting** if that setting's turns agree with the recorded turn in **at least 90%** of the
  replayed turns, **and** it produces no invalid call that the recorded turn did not.
- If both settings pass, the cheaper one by median cost enters.
- **Otherwise R4 does not enter.** The control's agreement is reported beside the result, as the measure of how much
  of the disagreement is chance; it does not change the bar.

**The instrument.** [`long_turn_replay.py`](long_turn_replay.py). The key is read by path and never printed. Calls go
on this session's evaluation key (`/home/anthony/.oro-openrouter-key`). **Spend limit $0.50**: the script stops before
a call when the spend plus $0.008 (above the dearest recorded long-task turn, $0.0075) would pass it.

## Amendment (December 15, about 11:00 UTC, before the run; after two probe calls only)

- **The probes** (one turn, `K2-f3v3-s0:t-e0ee1dc390+t-e622afe641#9`): **off** returned 0 reasoning tokens, so the
  setting is real; **low** returned 335. Each cost about $0.0033: the input dominates, and the replay has no prompt
  cache, unlike the recorded runs (recorded median $0.0019). 225 calls would pass the $0.50 limit.
- **What changes:** the order. Every sampled turn's **low** and **off** calls go first, turn by turn, and the 25 control
  calls after them, so the limit cuts the control first. **The bar is read on the turns where both low and off
  answered**, and needs **at least 60** such turns; with fewer it is "not decided". The sample, the settings, the
  measure and the 90% bar are unchanged.
- **Cost comparison:** the replay's cost is compared with the recorded turns' cost with that caveat (no cache in the
  replay); the comparison between the settings is like for like.

## Result

(Written after the run, below this line.)

**The run** ([`out/replay_run.out`](out/replay_run.out), per-turn rows in [`out/replay.jsonl`](out/replay.jsonl),
[`out/summary.json`](out/summary.json)): 165 calls, **$0.4968** spent; the limit stopped the run after 83 low and 82 off
calls, before any control call. **82 turns** have both settings answered, above the 60 needed.

| | recorded turns (the sample) | **low** | **off** |
|---|---|---|---|
| Turns read | 100 | 82 | 82 |
| Tool calls agree with the recorded turn (name and arguments) | — | **29 (35.4%)** | **26 (31.7%)** |
| Tool names agree | — | 44 (53.7%) | 41 (50.0%) |
| Invalid calls | — | 0 | 0 |
| Thinking tokens, median | 1,144 | 778 | 0 |
| Seconds, median | 6.5 | 5.2 | **2.1** |
| Cost, median | $0.0017 (with the runs' prompt cache) | $0.0031 (no cache) | $0.00285 (no cache) |

**The reading, by the registered bar: R4 does not enter v5.** Neither setting reaches 90% agreement (35% and 32%).

**What the run says beyond the bar** (reported, not judged):
- **No control was run**, so how often the recorded setting itself repeats its own tool calls is not measured here.
  The agreement figures therefore mix the setting's effect with the model's own variation between samples.
- **Money.** Like for like (both without a cache), turning thinking off saves about $0.00025 a turn (8%): the turn's
  cost is mostly its input. The premise that the long-task turn is dear because of its thinking is not supported by
  this replay; the recorded runs' lower cost comes from their prompt cache.
- **Time.** Off answers in 2.1 seconds at the median against 6.5 recorded; low in 5.2.

