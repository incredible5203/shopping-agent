# Briefing for Kevin: fork_1 handover (v8, build R7.1)

For: Kevin, who takes over fork_1's development and builds. From the fork session, December 10, 2026, at the user's
request. State at commit `f83130cf2`.

The [fork_1 README](fork_1/README.md) is the full record. This briefing covers four things:
- what you are taking over;
- what is still open;
- what must happen before the handover takes effect;
- how to run the tools.

## 1. What you take over

| | |
|---|---|
| Candidate | [`fork_1/agent_v8.py`](fork_1/agent_v8.py), version 8, build R7.1. 164,407 bytes, SHA-256 `165c112e7f58ab96d94122a522be3ee312ade9e15494df0ccb86352eb36a27a5`. Its [record](fork_1/agent_v8.json) shows a passing gate. |
| Working source | [`fork_1/agent.py`](fork_1/agent.py) and `fork_1/dist/agent.py`, identical to v8 |
| Submitted on the line | Only v0 (R4.6), agent `cruz` on `emerald`/`hot1`, version `06b193ab-a24d-7710-8000-63ad31080bf3`. It qualified at 0.70 on December 9 ([ledger](../notes/submissions/fork-venus-r4-emerald-hot1-2026-12-09/README.md)). v1-v8 were never submitted. |
| Source | VENUS v10, public. fork_1 is a re-implementation. v8's gate: structural Jaccard 0.0072 against the source, 0.0078 against fork_2, no identical function. |

**The handover is not yet in force.** AGENTS.md (roles, as you recorded in `7f3200e2a`) says it takes effect once
fork_1's completed version is submitted. v8 is that version, but it has not been submitted. Two steps remain, and the
user decides the upload:
1. **The hotkey check.**
   - Proposed form: v8 as the next version of the `cruz` line on `emerald`/`hot1`. A hotkey's own earlier versions
     are never compared.
   - The coldkey inventory must now include `hot2`, which carries fork_2 v0 (`train`).
   - The [v4 check](../notes/submissions/fork1-v4-hotkey-check-2026-12-09/README.md) is the template.
2. **Staging and upload**, with the hash and size asserted, by the user as root.

## 2. Why v8 is the version to submit

| Measure (R20 qualifying replica) | v5 | v6 | v7 | v8 |
|---|---|---|---|---|
| 30 single goals | run26: 19/30, 7 wrong orders, $0.0198 per episode | not run | run30: **23/30**, 6 wrong orders, $0.0139 | run30 replayed exactly: 23/30 |
| Six four-goal baskets: goals (complete baskets) | run27: 13/24 (0) | run28: 12/24 (0) | run29: **14/24** (0) | run29 replayed: 14/24, all within the cap |
| Highest episode cost | $0.0391 (run26), $0.0398 (run27) | $0.0359 | **$0.0405**, over the cap | $0.0360 |

Notes on the table:
- The replica scored v0 (R4.6) 22/30 against its real 0.70, so v8 is at least level with v0 on single goals.
- v8 is the first version whose pre-call check holds the $0.0377 cap even when the cache misses. v5 and v7 passed
  the cap in measured episodes. v0 predates run-cost rules 3 and 4.
- Every number above is a replica measurement, not a race score.

**What changed from v5 to v8, each from a stated root cause.**

The run27 basket analysis is in [fork_1/analysis/v7-rca-2026-12-10.md](fork_1/analysis/v7-rca-2026-12-10.md).

| Change | Invalid assumption it removes | Evidence |
|---|---|---|
| Transcript cache (C1) | A loop step costs the same at step 60 as at step 5. | 86% of loop prompt tokens read from cache. Loop spend 45-59% lower. |
| One short question per message (C2) | Example values and a don't-mind clause help the shopper. | Real race-47/48 shoppers in pacing tasks paced 1% of bare one-property questions and 47-63% of messages with two or more commas or "or"s. Basket pacing replies fell from 17/18 to 1/18. |
| Strong reading with role checks (C3) | A light model reads baskets as well; the reading's roles can be used unchecked. | The run28 light reading misread 3 of 6 baskets and used `ConcludeTask` as a read tool. |
| Prove before the finish; search on before declining; decline through a shared finishing tool (C4) | The loop stops only when money runs out; a held line is good enough unread. | 2 unread contradicting lines per run, then 0 |
| Aisle questions after the item's own listings (C5) | When an item is first checked, the shelf already shows its aisle. | 13-14 of 14-17 basket aisle questions came back empty |
| Cache-aware pre-call projection; the finish keeps its steps and time (R7.1) | A call costs the model's average paid rate. With the cache, a call whose prefix is not cached can cost six times that. | run29's $0.0405 episode. Calls above projection: 55, then 1. |

## 3. What is still open: the next update's scope

No four-goal basket is complete in any run. The run29 analysis
([output](fork_1/analysis/basket_rca_run29-v7-longbasket4.out)) leaves four causes, roughly in order of goals lost:

1. **Questions go to the wrong item and property (`needs_not_found`: 4 goals in run29).**
   - The questions are now answered, but one basket spent all three messages on the router.
   - It asked "connectivity speed" twice under two names, then "model". The cola and the table, which carry hidden
     needs, got no question.
   - Properties are ranked by how evenly their values spread, which does not find hidden needs.
   - Root-cause questions still to answer:
     - how messages should be shared across items;
     - how two names for one property are merged before asking;
     - what predicts where a hidden need lies.
2. **A requirement written under a property the store does not use (`request_not_met`: 2 goals).**
   - Even the strong reading wrote "style: formal" for occasion and "type: large serve pack" for pack type.
   - The binding step then finds no attribute, and a contradicting line passes as unproven.
3. **Silence on the listing (`request_not_met`: 1 goal, `t-a38af7fbd2` fit).** This is the shelf-silence question
   that fork_2 has as well.
4. **Budget share of the reading.** The strong reading costs about $0.02 of a basket's $0.0377: 1,338-1,652 output
   tokens, of which 700-930 are reasoning. Episodes end at $0.030-0.036. This is not proposed for change without a
   measurement, because cause 2 shows the reading's quality decides goals.

Things to keep in mind:
- **The replica's pacing counter.** The replica's pacing shopper counts commas and "or"s, a crude stand-in. C2's
  question form was decided from the real race data, not from that counter. Keep it that way.
- **Caching on the validator.** It is verified only on the replica (direct OpenRouter). Race feedback does not
  expose usage. ORO's public proxy client counts `cached_tokens`, so the cache markers likely pass, but nothing
  confirms it. If they do not pass, R7.1 keeps the cap anyway: it projects every call as uncached. Only the spending
  efficiency is lost.
- **The guarantee's cost.** About $0.003-0.005 of a basket's budget is left unspent.

## 4. Tools (all in `forks/fork_1/`, run from the repository root with `python3 -I`)

| Purpose | Command |
|---|---|
| Offline checks | `checks/<name>.py forks/fork_1/agent.py` for `budget`, `v7`, `costs`, `compat`, `interview`, `interview_deferred` and `values`. `checks/interview_multi.py AGENT "A dresser and a nightstand for the guest room."` takes a query. |
| Smoke on local R16 worlds (no cost) | `smoke.py --agent forks/fork_1/agent.py [--world shopper=pacing] [--world records=text --world shopper=confused] [--basket 2\|3]` |
| Gate; freeze the next version file | `build_fork.py` writes `dist/agent.py`. `build_fork.py --freeze --label BUILD` (after committing the source) writes `agent_vN.py` and its record. |
| Exact replay of a paid run (no cost) | `replay.py` (R16 runs), `replica_replay.py` (30-goal replica runs), `replica_basket_replay.py` (long-basket runs). The last reprices a call sent to another model than the recorded one. |
| Analysis | `analysis/tools/basket_rca.py RUN AGENT`: per goal, requirements against the reading, hidden needs, read-before-order, questions and reply kinds. `analysis/tools/cache_counterfactual.py RUN`: loop cost with and without the cache. `analysis/tools/cap_projection.py RUN`: v7's and R7.1's pre-call checks on a run's own usage. `analysis/race48/pacing_forms.py RAW_FEEDBACK_DIR`: pacing replies by message form in real race episodes. |
| Paid: six four-goal baskets | `fork_eval.py --replica-basket 4 --slots X0 --path X0=forks/fork_1/agent_vN.py --artifact X0=SHA --build COMMIT --out forks/fork_1/eval/runNN-... --workers 3 --per-episode-calls 120 --limit-usd 0.9 --key-file KEY` |
| Paid: 30-goal qualifying replica | `../fork_2/replica_eval.py` with the same arguments (`--workers 4 --limit-usd 1.2`). It wraps `fork_1/fork_eval.py` in the replica patch. |
| Spend watch for paid runs | `spend_watch.py CAP_USD DONE_FILE FLAG_FILE OUT_DIR...`. It stops only runner processes; the run script touches DONE last. Keep the runner limit at least the expected spend plus $0.6, and let the watch hold the real cap. |

Points to know about these tools:
- **Shared tools.** `fork_1/fork_eval.py` is shared: fork_2's `replica_eval.py` runs it. A change there changes both
  lines' measurements.
- **The raw race feedback.** `pacing_forms.py` read the raw feedback from another session's scratch folder
  (`/tmp/claude-1001/s/730787918976/scratchpad/replica/raw/feedback`). It can disappear. `notes/qualifying-replica/`
  holds the collector, if it has to be fetched again.
- **No copying between forks.** Fork rule: code added to one fork is never copied into another or into an X agent;
  re-implement it.

## 5. What this session leaves untouched

- **fork_2.** Not touched since your session started on it.
- **Submissions.** No submission or hotkey check was made for v8.
- **Records.** The paid runs used here are committed under `forks/fork_1/eval/`: run26-run30 and the earlier ones.
  Their costs are in the README version table:

  | Run | Cost |
  |---|---|
  | run26 | $0.595 |
  | run27 | $0.234 |
  | run28 | $0.198 |
  | run29 | $0.218 |
  | run30 | $0.416 |
