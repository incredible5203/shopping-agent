# fork_2 Phase 1 progress (December 10, 2026, 16:30 UTC)

Phase 1 of the [confirmed plan](../update-plan-train-v2-2026-12-10.md) began
before race 50 on the data already held:
- race 49: 13 agents, `sasu_v8` and `cruz` included; raw data outside the
  repository;
- `train` v1's qualifying traces;
- `train` v1's code (`agent_v0.py`).

No paid call and no code change has been made.

## H1. Process requirements: mechanism still open, one code-level lead

**Candidate mechanisms tested on race 49's placed orders and rejected.**
Process misses are 64% of all placed orders.

| Candidate | Result |
|---|---|
| Compliance with pacing replies | Complied: 73% process-missed |
| A confirmation message after the last cart change | 66% with it, 61% without |
| Procedural shopper replies | 87 of 1,796 orders; mostly pacing |
| Number of questions | 1-2 questions: 60%; 3 or more: 66% |
| Message budget exceeded | No refused message in any episode; at most 4 messages |
| Action features within the same task (26 tasks with at least 2 passed and 2 missed) | No feature separates them consistently; the best separates 2 tasks |
| A step threshold within the same task | 0 of 26 tasks |
| Message content: totals, purchase confirmation | No separation. Confirmation requests: 24 orders, 92% missed (too few to read). |

**Facts established.**
- **The public runtime has no procedure definitions.** `oro-env-runtime`
  4.1.0 (the validator's dependency, read without executing it) has none.
  - The world pack's grader returns `{score, category}`.
  - The world can refuse a finish through `can_finish`, with a refusal text.
- **Refused finishes carry mid-task events.** At finish calls the worlds
  return refusals that announce events: stock gone, a price moved, a
  requirement dropped. 149 of 2,340 episodes had at least one refused finish.
- **The documentation gives one procedure example: "confirming before
  ordering."** In the 24 orders that asked for confirmation, the shopper's
  reply was an acknowledgement or a request to say it more simply, and the
  agent ordered anyway.
- **The procedures are stated in the request text,** which the public feedback
  does not include (`query` is null). The traces alone therefore cannot name
  the mechanism.

**Code-level lead in `train` v1.**
- **How procedures are read.** The brief reads stated procedures into
  `process` entries timed `choose`, `order` or `end` (`read_process`).
- **Only two timings are enforced in code.**
  - The code gate runs at `order` and `end`: `gate('order')` and `gate('end')`
    at five call sites.
  - **`gate('choose')` is never called.** A procedure due before choosing is
    only written into the planner's prompt ("step the request asks for, before
    choosing: …"), with nothing in code to ensure it.
  - This is the W4 finding of the original plan, still present in `train` v1.
- **No timing for events.** A procedure tied to a change ("if the price moves,
  check with me first") has no timing of its own.
- **Untested reply handling.** Whether an acknowledgement such as "taken on
  board" counts as the approval a procedure needs is untested.

**Next steps for H1:**
1. **Offline probes of the process path, at no cost.** Use scripted brief
   entries for each procedure form: confirm before ordering, ask before
   choosing, a step at the end without a purchase, and an event-conditional
   step. Record what the code does at each stage.
2. **`train` v1's own race-50 episodes,** from about 01:30 UTC on December 11.
3. **A decision for the user** (below) on reading request texts from ORO's
   practice world.

## H2. A model decline accepted unverified: confirmed on race traces

On race 49, a decline on a task where some agent's order passed is wrong. The
test asks whether the declining agent had already seen, in its own
observations, every line of some passing order.

| Agent | Declines on tasks with a known correct order | Every line of a correct order already seen |
|---|---|---|
| `sasu_v8` (the source of `train`) | 6 (4 multi-item) | **3** |
| `cruz` (fork_1 v0) | 21 (13 multi-item) | **10** |

With the qualifying cola trace, this confirms H2 on race traces. Building H2
can start.

## H4. Questions and hidden needs: demoted

- **Re-asking.** It is rare in the race: `sasu_v8` re-asked a property in 2 of
  180 race-49 episodes and never re-asked a settled one. `cruz` did neither.
- **Hidden needs.** `needs_not_found` is 5 of 2,160 race-49 episodes for the
  whole field, so hidden needs are not a race-49 failure class.
- **Rank.** H4 moves below H5 and H6. Its qualifying effect stands, as in
  fork_1 v8's real qualifying.

## H5 and H6: race confirmation not possible from public traces

Both depend on the requirement text, which race feedback does not include.
They remain confirmed on real qualifying traces only. Phase 2 builds them as
general reading fixes, judged on store variants. Their race weight is unknown.

## Ranking after this step

| Rank | Cause | Status |
|---|---|---|
| 1 | H1 process requirements | Mechanism open; code lead found (`choose` never gated; no event timing) |
| 2 | H2 unverified model decline | **Confirmed on race traces, ready to build** |
| 3 | H5 title contradiction as a ranking signal | Confirmed on qualifying; race weight unknown |
| 4 | H6 capability "up to" | Confirmed on qualifying; race weight unknown |
| 5 | H4 questions and hidden needs | Demoted for the race |
| 6 | H3 not the best option | Demoted |

## Decision needed from the user

**Reading request texts from ORO's practice world.**
- **What it would give.** The practice world, fetched from ORO's public LFS,
  holds real request texts with stated procedures. Reading them would show
  which procedure forms exist and how they are worded. That is what H1
  lacks.
- **The cost.** The practice world is the X lines' sealed acceptance set (D23,
  D30). Opening its requests for fork development ends its sealed status for
  the forks. If the same data stay in use for X acceptance, it weakens that
  too.
- **The alternative.** Without it, H1 proceeds by the offline probes and
  `train` v1's race-50 traces. Its mechanism may stay unconfirmed for this
  version.
