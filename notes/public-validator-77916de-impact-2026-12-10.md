# Public validator update 77916de: impact on the X family and the forks

Analysis of December 10, 2026 (03:40 UTC), from Kevin's session, at the
user's request.

- **Scope:** the public `ORO-AI/oro` commit `77916de` (#426, December 9,
  13:18 -08:00), which follows `6b1342b`.
- **Lines checked:**
  - X0, through the v33 version file and the current source;
  - X2 v5;
  - fork_1 v2-v4;
  - fork_2's working source.
- **Briefing:** the actions for Wesley are in
  [wesley-cost-cutoff-briefing-2026-12-10.md](wesley-cost-cutoff-briefing-2026-12-10.md).

## 1. What changed

Files: `docker/proxy/validate_model.js` and `nginx.conf.template`,
`docker-compose.yml`, and in `subnet/validator/`: `config.py`, `main.py`,
`session_registry.py`, `session_service.py` and `token_validator.py`, plus
tests. Nothing under `src/agent/` changed. The agent interface, tools,
scoring, model allowlist, sandbox and runtime contract are unchanged.

- **Per-call usage report.**
  - The proxy posts each model call's status, plus its `usage` or the first
    800 characters of the error, to the validator's new
    `/v1/inference/usage` endpoint.
  - It does so before the caller gets the reply, with a 200 ms timeout and a
    single attempt. A failed report still returns the reply unchanged.
- **Run budget.** The run's budget is the key's `limit_remaining` at the
  start (`GET /key` on OpenRouter).
  - `SessionRegistry.record_inference` adds each call's `usage.cost`, plus the
    upstream inference cost for BYOK calls. It counts "the agent's and the
    validator's alike".
  - Every 10 s, `reconcile_key_spend` re-reads the key and adds any settled
    spend beyond the reports.
- **`COST_CUTOFF_MODE`,** set by each validator through its environment:
  - **`on`:** the run stops when counted spend reaches the budget, or when
    any call on the key is refused as key-exhausted. The sandbox stops, new
    environment calls are refused, and only episodes finished before that
    point are scored.
  - **`shadow`, the default:** nothing in the run changes. One `cost_cutoff`
    log line per run records when the cutoff would have fired and how many
    episodes finished after that.
  - **`off`:** behaves as before.
- **"Can only afford".** A 402 whose text contains "can only afford" ends
  nothing. It refuses one call's `max_tokens`, and smaller calls still run.
  Only "key limit exceeded" (403) and "insufficient credits" or "requires
  more credits" (402) without "can only afford" count as a spent key.

Related facts:
- **Per-run caps.** The official
  [inference providers](https://oroagents.com/docs/miners/inference-providers)
  page, re-read December 10, gives $2 for qualifying and $5 for the race.
  The run key is scoped and expires after 1 hour. At the cap, new calls fail
  and running tasks score zero.
- **Validator calls share the key.** The environment runtime's model client
  is `ProxyModelClient`, "on the miner-funded run key", so the simulated
  shopper's calls are billed to the same key and count toward the same cap.

## 2. Evidence

| Line | Run | Tasks | Cost | Calls per episode | Notes |
|---|---|---:|---:|---:|---|
| X0 v33 | Live qualifying, run 1 (key total) | 30 | **$1.905** | - | `notes/submissions/x0-v33-hot3-2026-12-09/raw/runs.json`; all 30 completed, score 0.0 |
| X0 v33 | Live qualifying, run 2 (key total) | 30 | **$1.926** | - | same |
| X0 v33 | Qualifying replica, agent calls only | 30 | $1.787 | 31.0 (max 37) | `notes/qualifying-replica/paid/run2-x0v33/`; max call $0.0039, `max_tokens` up to 5,000, model time up to 135 s per episode |
| X0 v32 | R16 LiveWorld, agent calls only | 30 | $0.929 | 21.4 (max 36) | `notes/submissions/r19-paid-eval-2026-12-08/run7-x0v32-30/`; model time up to 161 s |
| X2 v4 | R16 LiveWorld | 30 | $0.038 | - | `run9-x2v4-30` |
| fork_1 v2 (R5.1) | Default world | 30 | $0.326 | 8.8 (max 15) | `forks/fork_1/eval/run20-r51-default/` |
| fork_1 v4 | Default world | 30 | $0.339 | 8.7 | `run25-v4-default` |
| fork_1 v4 | Basket 3, race 48 | 10 | $0.203 | 14.8 | `run24-v4-basket3-race48` |
| fork_2 | Qualifying replica | 30 | $0.558 | - | `forks/fork_2/eval/run06-f2-replica/` |
| fork_2 | Long basket 4 | 6 | $0.337 | - | `run07-v8-vs-f2-longbasket4`; about $0.056 per episode |

**The validator's share.** X0 v33's live key totals exceed its replica
agent-only cost by about $0.12-0.14 per 30 tasks. That gap is the best
available estimate of the simulated shopper's calls. The task draws differ,
so it is approximate. A miner that asks more questions causes more shopper
calls.

**Spend guards in the code.**

| Line | Guard | Worst case over 30 tasks |
|---|---|---|
| X0 | `RUN_SHARE_USD = min(2.0/30, 5.0/90)` = $0.0556 per episode, checked before each call against measured estimates | About $1.67 of agent spend, with no allowance for the validator's share. The replica run shows that the guard can be exceeded: $1.787. |
| fork_1 v4 | `SPEND_CAP = 0.05` per episode, plus `LLM_CALL_CAP = 58` | $1.50 |
| fork_2 | `spend_soft = 0.055` and `spend_hard = 0.078` per episode (strong model only while under the soft limit), plus `all_calls = 60` | $2.34, above the $2 qualifying cap in theory; measured $0.56 |

**Handling of key refusals.**

| Line | Rule | Scope |
|---|---|---|
| X0 (`_definitive_key_exhaustion`) | Treats 403 "key limit exceeded" and **any 402 containing "requires more credits"** as definitive, so a "can only afford" refusal stops inference | Per episode (`key_state` inside `run_episode`) |
| X2 (`Interpreter.DEFINITIVE`) | Same three phrases, same effect | Per episode |
| fork_1 v4 (`chat`) | **Any 402** sets `no_credit` and stops inference | Per episode |
| fork_2 | **Any 402** sets `no_credit` or `broke` | Per episode |

## 3. Assessment

- **Contract and scoring.** No impact on any line.
- **Latency.** Each model call can wait up to 200 ms longer, usually far
  less on the local network. At worst that is about 6 s per X0 episode (31
  calls) and about 3 s for the forks, against a 300 s task limit. X0's model
  time peaks at 161 s. **Negligible.**
- **Cost cutoff.**
  - With the default `shadow` there is **no change today**.
  - ORO is now collecting the data to switch to `on`. The cap itself already
    bound before this update: at the key limit, new calls fail.
  - With `on`, the stop is immediate and counted. It can fire a little before
    the provider refuses, and every episode still running scores zero.
- **X0: high risk.**
  - Its live key totals reach 95-96% of the qualifying cap ($1.905 and
    $1.926 of $2), with every episode stopping before any order.
  - The R20 version is built to order (D13). That adds cart, checkout and
    approval calls, and more dialogue means more shopper calls. It is likely
    to pass $2, and then the last episodes score zero.
  - The guard does not reserve the validator's share.
  - The run-cost strength in the R19 proposal ("X0 $1.14 per projected run")
    is out of date.
- **X2: no practical risk.** About $0.04 per 30 tasks, and stopped (D15).
- **fork_1: low risk.** About $0.34 per 30, about $0.47 with the
  validator's share. Basket tasks cost about $0.02 per episode.
- **fork_2: low risk in qualifying.** About $0.56 per 30, about $0.69 with
  the validator's share. In the race, check long baskets: about $0.056 per
  episode is the same as X0's assumed race share ($5 over 90 tasks).
- **"Can only afford" misread as exhaustion.** This affects every line, per
  episode. The refusal only appears when the key's remaining limit is below
  one call's reservation, a few cents, so only the last episodes of a run near
  its cap are affected. Only X0 runs near its cap today.
  - Both forks also stop on any 402, including the in-flight reservation 402,
    which the validator says clears as other calls finish. That risk is
    remote at their spend.

## 4. Recommendations

The rules are unchanged; these are recommendations.

1. **X0 R20: a run-cost target that includes the validator's share.**
   - The key total should stay at or below about 80% of the cap. Measure it on
     the qualifying replica, adding about $0.13 per 30 tasks for the shopper,
     more if the dialogue grows.
   - Rebase `RUN_SHARE_USD` on the cap minus the validator's share.
   - Treat the cost as an acceptance criterion of the R20 paid judgement, next
     to the score.
2. **Align the refusal handling with the validator, in every line.**
   - "Can only afford" is not exhaustion. On that refusal, retry once with a
     smaller `max_tokens`, or skip optional calls.
   - The forks should stop only on the definitive phrases, not on every 402.
3. **Cost projections include the validator's share.** Paid evaluations run
   on our harness bill only the agent's calls.
4. **Watch for `on`.** If ORO announces it or the docs change, re-check the
   margins at once.
