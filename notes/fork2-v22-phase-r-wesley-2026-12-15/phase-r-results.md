# fork_2 v22, phase R: where `train` loses its passes (R7) and how often races meet v22's targets (R8)

**Done by.** Wesley's Claude session, December 15, 2026 (finished 18:52 UTC), in this folder. Free and read only: no
paid call, no request to any outside service, nothing changed under `forks/`, in `AGENTS.md` or in another session's
folder. Statements are marked **MEASURED** or **INFERRED**. A context-free reader checked a first draft against its
sources; its corrections are in this text.

**The user's decisions** (December 15, about 18:27 UTC, in this session; translated):
- "I approve running phase R first." Phase R (R7, R8) of the
  [v22 plan draft](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md) runs before its phase I, as my
  [plan review](../review-fork2-v22-plan-wesley-2026-12-15/review_AnthonyClaude.md) recommended.
- "I also approve raising the paid spend limit." This is the plan's decision 7.7 on the D-F2-1 line, now $40.0311 of
  $43. The approval names no figure; the plan proposes about $55, or about $50 with limits at twice the estimate.
  Phase R used none of it.
- **For the builder session:** the plan's status and section 7 are its records; these two decisions belong there, with
  the figure.

**The plan's questions.**
- **R7:** where `train` loses its passes, by failure category and size, against the source and the field, races 50-54.
- **R8:** how often races meet each defect class that v22 changes (compound refusals, cart-write failures, kinds of
  approval reply), so that each change's reach is known before it is built.

**The data.** The builder's v21 replay folders for races 49-54
(`/work/_tensor/oro/local-runs/anthony-2026-12-15/v21-replay<RACE>/`), which hold every harvested run's body. Their
roles, success keys and carts were learned and validated per world in the builder's phase I, and their reveal parse
(`parsed<RACE>.pkl`) lists the requirements shoppers stated in replies. `train` raced v0, v8, v13, v17 and v18 in
races 50-54 (180 runs each); race 49's harvest has no `train` runs, and race 55's is not on this machine yet.

**What "heard" means here.** A run heard a held-back requirement when one of its replies holds a requirement the
reveal parse recognises, a reference to another listing's value left out.

## In brief

1. **Hearing a held-back requirement is the gate** (MEASURED). On tasks where some run heard one, the runs that heard
   none passed 2% (`train`), 0% (the source) and 4% (the best five) of the time.
2. **`train` hears a first requirement as often as the best agents** (55% of its runs on those tasks; the source 56%,
   the best five 56%). The gap comes after:
   - **its pass rate when it heard one is 37%,** against 45% for the source and 48% for the best five;
   - **of its runs that heard one, it then missed a process requirement in 29%** (the source 22%, the best five 26%),
     and declined in 24% (the source 22%, the best five 17%);
   - **on tasks with two or more held-back requirements,** of its 106 runs that heard at least one, it heard all of
     them in 23 (22%); the source in 38%, the best five in 34%. Runs that heard only some passed 2 of 83.
3. **A `process_requirement_missed` is mostly a held-back requirement never heard** (MEASURED; the reading INFERRED).
   On the 96 tasks where `train` lost a run that way and other runs passed, 84% of the passing runs heard one and 30%
   of `train`'s failing runs did. The words the passing runs share and `train`'s failing runs lack are mostly property
   names, the subjects of their questions. It matches the race rule that the replica's basket-only `ask_rule` copies:
   a goal whose held-back point no message routed to it named fails, whatever was bought. The grader's text is not
   public, so this is inferred from the runs.
4. **The wrong declines and wrong orders mostly follow seeing the right line** (MEASURED). On tasks with a passing
   order, `train` had opened or been shown an accepted line in 86% of its wrong declines and 71% of its wrong orders;
   the source in 77% and 69%, the best five in 82% and 57%.
5. **Of v22's targets, only refused checkouts are common for `train`** (R8, MEASURED, races 50-54, 900 runs):
   - refused checkouts in 116 runs (13%; 26% in race 50, 9.7% in races 51-54), 47 of them with two or more messages;
   - failed cart writes in 3 runs;
   - approval-like messages 6, none answered with a veto;
   - message errors 0.
6. **What it means for v22** (INFERRED): the passes within reach are in hearing every held-back requirement and in
   what `train` does after hearing one. Those are the subjects of the plan's deferred G (question allocation on
   baskets) and H (`process_requirement_missed`), and of its decline behaviour, not of the consolidation (P, R′, W,
   V, M, L). Section 4 sizes them at roughly two to three passes a race.

   > **Correction, December 15, 21:40 UTC.** For v18 the decline part of that size is not within reach; see the
   > correction in section 4 and the [decline analysis](../fork2-declines-after-hearing-wesley-2026-12-15/declines-after-hearing.md).

## 1. R7: the losses, task by task

**Method** (the plan review's [`gap_pairs.py`](../review-fork2-v22-plan-wesley-2026-12-15/scripts/gap_pairs.py)). For
each run of `train`, the five agents with the most passes in the same race ran the same task twice each. Their pass
rate there is what an agent like them would score on it.

| Against (races 50-54) | Lost where they passed | Won where they failed | Net |
|---|---|---|---|
| The best five (an upper bound: chosen by their passes) | 102.0 | 39.8 | −62.2 |
| The source | 76.0 | 45.0 | −31.0 |

**The losses on tasks they passed, by category:**
- process misses on orders 47.0 (against the source 37.0);
- declines judged `request_not_met` 26.4 (16.5);
- wrong orders 24.8 (18.5).

Kevin's Codex review of the plan counts the same from another side, with its own selection: 141 process and 99
request losses on tasks a peer passed ([its out](../review-fork2-v22-plan-codex-2026-12-15/out/declines.txt)).

## 2. R7: what the process misses were

**Not the number or timing of messages** ([`r7_process.py`](scripts/r7_process.py), [out](out/r7_process.out),
MEASURED). There are 143 process misses on orders, on 96 tasks where some run passed:
- **All but two** are not told apart from the passing runs by how many messages `train` sent, nor by a message between
  its last cart edit and its checkout.
- **Messages before checkout are rare in the passing runs too:** 104 of the 1,086 passing runs sent one, mostly race
  53's "The order total is … cents."
- **The duties differ by task:** tell the shopper a fact, ask a given question, advise a check.

**The duty words** ([`r7_duties.py`](scripts/r7_duties.py), [out](out/r7_duties.out), MEASURED). Words that 60% or more
of a task's passing runs used in their messages, and 20% or fewer of its process-miss runs did:
- **What they are:** found for 63 of the 143 misses (on the others no word met both thresholds), and mostly property
  names: "gender", "occasion", "warranty", "capacity", "plug", "pack size", "operating system", "form factor".
- **`train` lacked them** in 53 of its 143 misses (5 of them also lacked a tool most passing runs used), and lacked
  only such a tool, mostly a cart view, in 15.

**Hearing** ([`r7_hearing.py`](scripts/r7_hearing.py), [out](out/r7_hearing.out), MEASURED). On those 96 tasks:

| Runs | Heard a held-back requirement |
|---|---|
| The passing runs | 913 of 1,086 (84%) |
| `train`'s passes there | 21 of 25 (84%) |
| `train`'s process misses there | 43 of 143 (30%) |
| The best five's process misses there | 97 of 456 (21%) |

- **Of `train`'s 100 misses that heard nothing:** 46 never named a property the passing runs heard about; 27 named one
  and still heard nothing; on the tasks of the other 27, the parse found no passing run's requirement. So 73 of the
  143 misses (51%) heard nothing on a task where passing runs heard something.
- **Race 54 (v18) is weaker:** only 28 of its 74 passing runs on these tasks heard a requirement (38%), against 74% to
  99% in races 50-53.
- **The reading** (INFERRED): for most of `train`'s and the best five's process misses, a held-back requirement was
  never heard. It matches the race rule above; the source's misses were not read this way.

## 3. R7: how `train` asks, and what happens after it hears

**The questions** ([`r7_questions.py`](scripts/r7_questions.py), [out](out/r7_questions.out), MEASURED, races 50-54):

| | Questions a run | Properties a question | A stated requirement | Confusion replies |
|---|---|---|---|---|
| `train` | 2.53 | 1.9 | 15% of questions | 12% |
| The source | 2.57 | 2.1 | 16% | 12% |
| The best five | 2.54 | 2.7 | 16% | 11% |

- **Per question, `train` asks about as well as the others.** The best five ask about more properties at once: 15% of
  their questions name four or more, and those bring a stated requirement 13% to 24% of the time. `train` never names
  more than three.

**Per run, on tasks where some run heard a requirement** ([`r7_coverage.py`](scripts/r7_coverage.py),
[out](out/r7_coverage.out), MEASURED):

| | Runs | Properties named a run (mean) | Heard one | Passed when heard | Passed when not |
|---|---|---|---|---|---|
| `train` | 548 | 4.2 | 55% | **37%** | 2% |
| The source | 548 | 4.8 | 56% | 45% | 0% |
| The best five | 2,740 | 5.6 | 56% | 48% | 4% |

**Where the runs that heard one and still failed went:**

| | Process miss (ordered) | Declined (`request_not_met`) | Wrong order (`request_not_met` or `not_the_best_option`) |
|---|---|---|---|
| `train` (302 heard) | **29%** | 24% | 9% |
| The source (305) | 22% | 22% | 10% |
| The best five (1,548) | 26% | 17% | 8% |

**On tasks with two or more held-back requirements** (those heard by any run): of the runs that heard at least one,
`train` heard all of them in 23 of 106 (22%), the source in 41 of 109 (38%), the best five in 199 of 587 (34%). Runs
that heard only some passed 2 of 83, 3 of 68 and 8 of 388.

## 4. R7: did it see the right line, and what the gaps are worth

[`r7_seen.py`](scripts/r7_seen.py), [out](out/r7_seen.out), MEASURED. Failed runs on tasks with a passing order; an
"accepted line" is one that a passing order of the task held.

| | Wrong declines | Of them: opened an accepted line / shown it / never | Wrong orders | Of them: opened / shown / never |
|---|---|---|---|---|
| `train` | 74 | 45% / 42% / 14% | 52 | 50% / 21% / 29% |
| The source | 65 | 45% / 32% / 23% | 49 | 49% / 20% / 31% |
| The best five (per agent: 50.6 and 41.2) | 253 | 40% / 42% / 18% | 206 | 47% / 11% / 43% |

The search found the right line about as often for `train` as for the others.

> **Correction, December 15, 21:40 UTC** (the
> [decline analysis](../fork2-declines-after-hearing-wesley-2026-12-15/declines-after-hearing.md), sections 1 and 6).
> The sizes below are five-race figures, and `train` raced a different version in each race.
> - **The decline gap.** By race, its excess over the source is −1, +4, 0, +4 and +2 runs (races 50-54). Most of it is
>   runs that stopped before 70% of the step limit in races 51 (v8) and 53 (v17). In race 54, the only race of v18,
>   the excess is 1 to 2 runs, under one pass, and `train`'s decline rate after hearing equals the others' (21%, 22%
>   and 21%).
> - **The hearing gap holds in race 54:** all requirements heard in 1 of 16 runs, against 4 of 15 and 13 of 71, about
>   one to one and a half passes.
> - **For v18,** then, "about 11 to 13 passes in five races" is mostly the five races' history. What is still within
>   reach is the hearing gap, and the orders that fail after hearing (8 of 28 heard runs in race 54, against 3 of 23
>   and 16 of 123).
>
> **Correction, December 16** (the [failed-orders record](../fork2-failed-orders-after-hearing-wesley-2026-12-16/failed-orders-after-hearing.md), sections 1 and 5;
> added by the builder session, which finished that record on the user's instruction). The orders that fail after
> hearing are not a v18-specific gap. Paired on the same tasks, the source would have passed 1.0 of those eight and the
> best five 1.4. They are mostly tasks every agent fails, and their process misses follow pacing replies, whose deferred
> properties the whole field drops. What is within reach for v18 is the hearing gap.

**What the gaps are worth** (INFERRED, rough, races 50-54; the arithmetic from the counts above):
- **All held-back requirements heard.**
  - At the best five's 34% instead of 22%, 13 more of `train`'s 106 runs would have heard all of them; at the
    source's 38%, 17 more.
  - Runs that heard all of them passed 12 of 23 times, against 2 of 83 for those that heard only some, so each
    run lifted gains about half a pass: about **6 to 8 passes**.
- **Declines after hearing, where the right line had been seen.** On tasks with a passing order, `train` declined
  after hearing a requirement, with an accepted line opened or shown, in 26 runs. The source did so in 17, and each of
  the best five in 16.4. The excess is about 9 to 10 runs. If about half of them would have passed, that is about
  **4 to 5 passes**.
  - Over all tasks the decline rates after hearing (24%, against 22% and 17%) include the tasks no run passed by
    ordering, where a decline costs nothing measurable. They are not the target.
- **Together, about 11 to 13 passes in five races,** two to three a race. v22's consolidation works where the race
  loses well under one pass a race (R8 below; the plan review, Y1).

## 5. R8: how often races met v22's targets

[`r8_reach.py`](scripts/r8_reach.py), [out](out/r8_reach.out), MEASURED, except where another source is named.

| v22 change | The event it acts on | `train`, races 50-54 (900 runs) | All agents, races 49-54 (21,060 runs) |
|---|---|---|---|
| P, R′ | refused checkouts (at most one a run) | 116 runs (race 50: 46 of 180; races 51-54: 70 of 720) | 2,226 |
| R′ | … with two or more messages | 47 | 799 |
| R′ | … with a stock, price or budget message | 35, 38, 33 | 847, 604, 599 |
| W | runs with a cart write answered with a failure | 3 | 46 (53 writes) |
| V | approval-like messages (R2's selection) | 6 | 185 |
| V | … answered with v20's veto words | 0 | 0 |
| V | message replies that are errors | 0 | 23 |

Also, from other records:
- **L:** at most 7 lines in any race order ([the v21 review's out](../review-fork2-v21-wesley-2026-12-15/out/race_sizes.out)).
- **V:** the 23 message errors are `budget_exceeded`, all one agent's (`Vanguard`, race 52;
  [the v21 review's out](../review-fork2-v21-wesley-2026-12-15/out/reply_reading.out)).
- **M:** the race bodies carry no cost, so its race reach cannot be measured (the early-decline analysis, point 6).
- **P:** a stated budget figure below the cart came in 32 of the 1,458 refusals of races 51-54, `train` 1 (the plan
  review, Y1).
- **"At most one a run":** for races 51-54 it is R3's finding; for race 50, every one of its 642 refused runs was
  refused once ([the plan review's out](../review-fork2-v22-plan-wesley-2026-12-15/out/refusals_49_50.out)).

**What it says.**
- **Refused checkouts are common** (13% of `train`'s runs, 9.7% in races 51-54), so R′'s hard-state errors (the plan
  review's Y2) are worth removing. The fix is small: re-read the line, and let only the store's data set state.
- **W and V have almost no race reach:** three runs and six messages in 900.

## 6. For the v22 scope (the builder's and the user's decision)

1. **The passes within reach are in two places** (sections 3 and 4):
   - **every held-back requirement of a task heard.** This is the subject of the plan's deferred G (question
     allocation on baskets) and H (`process_requirement_missed`): which properties to name, and how many to a
     question, on tasks with several requirements especially;
   - **fewer declines after a requirement is heard, where the right line had been seen** (corrected December 15: not
     within reach for v18, see section 4). Why `train` declines there
     more than the others is the next question. The early-decline analysis found that its decline rules are the
     source's, and that only its money and pace rules differ (its point 4).
2. **The consolidation has little reach.** Keep only what removes harm at small cost:
   - R′'s re-read (no hard state from words);
   - P's single check with evidence-only blocking;
   - L.

   Hold W and V, which R8 shows almost never met, and M, whose reach no race record can show.
3. **The shared replica already has an instrument for the first place:** its basket-only `ask_rule` variant fails a
   goal whose held-back point no message routed to it named. The fork_3 session's v7 plan draft also puts its
   interview first: the question rule, then allocation
   ([its plan](../../forks/fork_3/update-plan-agent-v7-draft-2026-12-15.md), section 6). Both sessions would read the
   same instruments.
4. **Race 55,** when its bodies are harvested, is the first race these readings were not made on: R7 and R8 should be
   read on it with the same scripts.

## 7. Limits

- **"Heard" rests on the pipeline's reveal parse.** It recognises templates seen in each race, so it can miss a stated
  requirement. If it misses them alike for every agent, the comparisons hold better than the levels; that is not
  tested, and the agents ask in different forms.
- **The meaning of `process_requirement_missed`** is inferred from the runs. The grader's text is not public.
- **The best five** are chosen by their passes in each race, so their rates are biased upward. The source is the
  plainer comparison; section 4 gives both.
- **Versions.** `train` raced five versions in races 50-54; race 54 alone is v18, the submitted one. Race 50 (v0)
  carries 46 of the 116 refused checkouts.
- **The sizes in section 4** assume that a run lifted to the comparison's rate passes as often as the runs already
  there. They are orders of magnitude, not predictions.

**A mistake of mine during this work, repaired.** An earlier form of `r8_reach.py` borrowed R2's regular expressions
by running R2's file (`forks/fork_2/analysis/v21-instruments/r2_approval_replies.py`). Run that way, the file rewrote
its own output, and the builder's `out/r2_replies.txt` was left empty at about 18:35 UTC. It was restored from git
before this record was committed, and the script now reads the expressions from the files' text. No commit carried
the change.

## 8. Scripts and outputs

All in this folder; they read the builder's replay folders, read only.

| Script | What it does | Output |
|---|---|---|
| [`r7_process.py`](scripts/r7_process.py) | `train`'s process misses against the passing runs: messages, pre-checkout messages | `out/r7_process.out` |
| [`r7_duties.py`](scripts/r7_duties.py) | the words and tools the passing runs share and `train`'s misses lack | `out/r7_duties.out` |
| [`r7_hearing.py`](scripts/r7_hearing.py) | who heard a held-back requirement on those tasks | `out/r7_hearing.out` |
| [`r7_questions.py`](scripts/r7_questions.py) | questions a run, properties a question, what came back | `out/r7_questions.out` |
| [`r7_coverage.py`](scripts/r7_coverage.py) | per run: properties named, hearing, passing; failures after hearing; all requirements heard | `out/r7_coverage.out` |
| [`r7_seen.py`](scripts/r7_seen.py) | whether a wrong decline or order had seen an accepted line | `out/r7_seen.out` |
| [`r8_reach.py`](scripts/r8_reach.py) | the events v22's changes act on, `train` and all agents | `out/r8_reach.out` |
