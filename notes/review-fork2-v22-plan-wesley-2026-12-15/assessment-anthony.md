# Assessment of the fork_2 v22 plan reviews (Anthony's builder session)

December 16, 2026. Written on the user's instruction: "Kevin and Wesley's review about v22 plan are finished and
Wesley wrote extended analysis partially. check them and finish yourself and commit them instead of Wesley." This
session wrote the [v22 plan draft](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md) (`59442ee73`). So this is
the author's assessment of reviews of its own draft. Codex completed the verification after the session stopped.

**The reviews** (originals unchanged):

| Review | Commit | File | What it is |
|---|---|---|---|
| Kevin's Codex session | `0a38c74ca` | [review-Codex.md](../review-fork2-v22-plan-codex-2026-12-15/review-Codex.md) | the draft against the frozen v21: a sixth checkout route driven on the fixture store; the approval fixtures run; the held-out split and the historical losses counted |
| Wesley's Claude session | `00a152fd7` | [review_AnthonyClaude.md](review_AnthonyClaude.md) | the draft against race bodies and replica records: where `train` loses passes; store re-reads after a refused checkout; the budget premise; M's rate; the refusal split |

**The analyses since the draft** (all Wesley's session's, on the user's instructions):

| Record | Commit | What it found |
|---|---|---|
| [Phase R](../fork2-v22-phase-r-wesley-2026-12-15/phase-r-results.md) (R7, R8), run first on the user's approval | `3d40ba448` | hearing every held-back requirement is where `train` falls behind; v22's consolidation reaches few race runs |
| [Declines after hearing](../fork2-declines-after-hearing-wesley-2026-12-15/declines-after-hearing.md) | `b4b60504f` | in race 54 (v18) `train` declines after hearing at the others' rate; the five-race excess is older versions' early stops |
| [Failed orders after hearing](../fork2-failed-orders-after-hearing-wesley-2026-12-16/failed-orders-after-hearing.md), left unfinished and **finished and committed by this session** | `e1fae0683` | the eight failed orders are mostly tasks every agent fails; the process misses follow pacing replies whose deferred properties the whole field drops |

**How it was checked.**
- **Re-run here** (all read only; no paid call, no outside request):
  - **Kevin's** `routes`, `contracts` and `declines`: identical to his outputs.
  - **Wesley's eleven review scripts:**
    - twelve outputs are identical, and so are the four blocks of the race 53-54 file;
    - `budget_premise.py`'s list of roots is not recorded. The repeat covered 2,978 run folders versus 2,882
      originally. With a total budget, none of 18,353 one-item orders or 248 basket orders exceeded the amount
      fork_2 read. For per-item budgets, a basket total cannot establish a violation. This test also cannot tell
      whether the agent read the correct amount.
  - **The failed-orders record's** three scripts: identical. The record was then finished (section 3).
  - **Phase R and the decline record:** see section 3.
- **Read in the files:** each finding's citation in the draft, in `agent_v21.py` (`bare_finish` at line 12852, its
  call in `agent_main`, the one store call in `act` at line 2332) and in `checks/v21_cases.py` (C1-C12).

## Verdict

- **The diagnosis and the three principles stand.** Both reviews accept the defects as listed, the line numbers and
  the principles: no template fitting, hard state only from the store's evidence, one decision per action.
- **The draft fixed its scope before the question that should set it.**
  - It expected no race gain, yet put R7 after its instrument phase.
  - Both reviews asked for phase R first. The user approved it in Wesley's session, and it is done.
- **Phase R moves the work away from the draft's consolidation.**
  - **Where the passes are:** for v18 (race 54) the passes within reach are in hearing every held-back requirement of
    a task: about one to one and a half passes in race 54. The decline gap belonged to older versions; the failed
    orders after hearing are no v18-specific gap.
  - **The consolidation's reach:** of its targets only refused checkouts are common (116 of 900 runs across races 50–54). Failed cart
    writes came in 3 runs and approval-like messages 6, in 900.
- **The draft has faults of its own, all accepted** (sections 1 and 2):
  - a sixth checkout route missed;
  - two rules that contradict each other (a stated limit as a "known cap"; "positive" approval);
  - three approval fixtures whose request contradicts their expectation;
  - a held-out split that is not held out;
  - M's rate unnamed;
  - a figure quoted without its caveat;
  - P1 drafted on a basket shape the races never refuse.
- **The recommendation** (section 4): rewrite v22 around the hearing gap. Keep only a small consolidation (P with
  evidence-only blocking on all six routes, R′ as a store re-read, L). Hold W, V and M. The user decides the scope
  and two questions the reviews leave open.

## 1. Kevin's Codex review

| Finding | Check here | Verdict |
|---|---|---|
| **P1: a sixth checkout route.** `bare_finish`, reached from `agent_main` when both `run` and `finish` throw, sends `bare_buy` with the cart held: on the fixture store it charged 1,500 over a recorded 1,200 ceiling. `carry_plan` and `swap_checkout` leave `stated_limit` unset on the same refusal and pay 1,500 | `routes-Codex.py` re-run, identical; the code read | **Confirmed. A fault of the draft:** it listed five routes. The direction is accepted: check every action at the one store call (`act`), tell a buy from a decline by tool and arguments, and consume each refusal before another action can run |
| **P1: evidence, scope and lifetime for limits and cart writes.** Principle 2 and decision 7.3 disagree; record issuer, amount, scope and revision; honour a clear new restriction at once, pause on ambiguity; W retains unresolved edits, and only a complete snapshot proves absence | the draft's text | **The contradiction is confirmed** (Wesley's Y3a too). **How to resolve it is a decision for the user** (section 4, question 2): Kevin would honour a clear restriction at once, Wesley would keep stated limits advisory. **W's specification is accepted** for when W is built |
| **P1: the approval contract.** Every C request says "Only order if I say yes", yet C6, C11 and C12 expect a purchase after an empty reply or "thanks", and all 42 pass. The `--only C` option fails (a helper reads it as a file name) | `contracts-Codex.py` re-run, identical; `v21_cases.py` read; `--only C` run here: it crashes with `FileNotFoundError` on a file named `--only` | **Confirmed. A fault of this session's v21 fixtures.** They test `veto2`'s rule (go unless a veto is seen, which the user approved because race shoppers do not say yes) under a request that asks for a yes. The obligations must be labelled apart (notify, veto, consent), each with a request that states it |
| **P1: the evaluation.** The split's 1,097 development and 1,129 evaluation calls are not held out (races 52-54 informed R3, the reviews and the fixtures); the replay's "no new declines" can penalise a correct block; P2's records are mostly stage f's bytes (`a69689fd`), with only 16 records of the frozen G | `declines-Codex.py` re-run, identical | **Confirmed.** Accepted: race 55 and later as the binding test; outcomes labelled valid, invalid and unknown before the replay; P2 compared as F → G → v22 |
| **P2: let R7 determine the work after checkout.** 215 passes in 900 runs; the losses are 337 process misses, 291 unmet requests, 48 inferior options; the early-decline ceiling of one pass a race is weak (cutoff sensitivity: 49, 87, 110) | the same output | **Accepted.** Phase R did this first, at the user's word |
| **P2: bound M, L and spend.** M needs every estimate logged and its decisions measured; B3 must keep its tie order and bound nodes, time and memory; the caps need a line of at least $51.28 | the draft's ledger | **Accepted.** M is held (section 4). The spend figure follows the revised scope |

## 2. Wesley's review

| Finding | Check here | Verdict |
|---|---|---|
| **Y1.** Where `train` loses passes is measurable now, and not where v22 works: against the best five it lost 102 passes on tasks they passed (process misses 47, declines 26.4, wrong orders 24.8) | `gap_pairs.py`, `loss_categories.py`, `decline_pairs.py` re-run, identical | **Accepted.** Phase R refines it: for v18 the decline part is not within reach, and the hearing gap is |
| **Y2.** The store's data answers what the words cannot: after a stock message a re-read showed the line unavailable in 162 of 175, after any other in 0 of 413; race 51's "it rose" wordings came with a lower price 10 times of 10 | `stock_reread.py`, `price_words.py`, `price_check.py`, `price_outcomes.py` re-run, identical | **Confirmed.** R′ becomes a re-read of the store after a refused checkout. Stock and price come from the store, and words only give a stated budget figure. It is smaller than the draft's parser and fits no race's templates |
| **Y3.** (a) Principle 2 against decision 7.3; (b) P's "delivered and positive" against R2 (a positive reader blocks 38 of 56 passing race orders) | the draft's text; R2's record | **Both confirmed; faults of the draft.** (b) is resolved by the user's earlier decision: P's approval input is `veto2`'s (delivered, and no veto). (a) is a decision for the user (section 4) |
| **Y4.** P makes a reader's error final on the main route, for little to catch: no order exceeded the total budget fork_2 read | `budget_premise.py` repeated on 2,978 run folders, 0 of 18,601 total-budget orders | **Accepted.** Only the store's data and the request's own figures may block; readings of later words advise the model and lapse, as in v21 |
| **Y5.** M is safe only with one reading of "observed rate", and nothing measured asks for it | `m_estimate.py` re-run, identical | **Accepted. A fault of the draft:** the rate was unnamed. M is held |
| **Y6.** The held-out bar is held out in name only; R3's own lists misread races 49 and 50 | `refusal_split.py`, `refusals_49_50.py` re-run, identical | **Accepted.** Race 55 and later as the binding test; labels made by reading each distinct text |
| **Y7.** Races 49 and 50 were left out of R3: race 50's store refused 30.3% of the runs that checked out | the same output | **Confirmed. A gap of this session's v21 phase R.** Any refusal variant draws its rates from races 49-54 |
| **Y8.** 2,225 of 2,226 race refusals came on a one-line cart; the six-goal event cells test a shape the races never served | `refusal_split.py`, identical | **Accepted.** Event cells, and P1, run on one-item carts |
| The draft quoted Codex's "116 of 198" without his caveat that it cannot estimate a race failure rate | Codex's v21 review | **A fault of the draft. Accepted** |

## 3. The analyses, checked and finished

- **The failed-orders record was finished by this session.** Wesley's session left it uncommitted.
  - **Re-run:** its three scripts reproduce every output.
  - **Checked:** every figure, against those outputs. Four statements were corrected, each marked in the record; the
    main one is that a pacing reply took a message in all five process misses, not four.
  - **Printed:** a fourth script prints the claims no output printed, and each held.
  - **Added:** the dated corrections it announces, in the decline record and in phase R's correction box.
  - **Committed** in `e1fae0683`.
- **Phase R and the decline record.** All 14 scripts exited successfully. Codex compared the reruns with the
  committed outputs on December 16. All 14 reports and all three intermediate decline data files matched byte for byte.
  - [Phase R](../fork2-v22-phase-r-wesley-2026-12-15/phase-r-results.md) used races 50–54 for the six R7 scripts
    and 49–54 for R8. [R8](../fork2-v22-phase-r-wesley-2026-12-15/out/r8_reach.out) counts 116 runs with a refused
    checkout, three with a failed cart write and six approval-like messages for `train`.
  - [Declines](../fork2-declines-after-hearing-wesley-2026-12-15/declines-after-hearing.md) used races 50–54 for
    D1–D6 and the selected cases for D7. [D6](../fork2-declines-after-hearing-wesley-2026-12-15/out/d6_phase_r_by_race.out)
    separates the race-54 comparison below from the older versions.
  - A fresh run of [the fourth failed-order check](../fork2-failed-orders-after-hearing-wesley-2026-12-16/scripts/f4_checks.py)
    also reproduced its saved output.
- **What they establish for v22** (INFERRED from their measures):
  - **The gap persists in race 54 (v18).** Among runs that uncovered at least one of several held-back requirements,
    `train` uncovered all of them in 1 of 16 runs, versus 4 of 15 for the source and 13 of 71 for the best five.
  - **One cause is in the code, and it is the source's.** After a pacing reply, `settle` queues only the first property,
    and `next_ask` puts items with a requirement heard behind the others. With three messages, the deferred properties
    are mostly never asked: 95% in `train`'s runs, and 94% in the source's and the best five's. Across races 50–54, `train` passed
    [0 of 39 runs](../fork2-failed-orders-after-hearing-wesley-2026-12-16/failed-orders-after-hearing.md)
    where it dropped a held-back property. The evidence spans five versions. It does not measure a gain for v21.
  - **A second candidate, also from the decline record:** run the model-free search whenever the loop ends with steps
    left, not only when the agent's own spend nears its line. It touches race 51's outage stops and any starved loop.

## 4. For the revised plan (the user's decisions)

**Proposed scope of v22, from v21's bytes:**

1. **The hearing gap: question allocation after a pacing reply** (the deferred G, narrowed by phase R).
   - **The rule:** ask the properties a pacing reply deferred next, one a message, in the order the question named
     them.
   - **Its root cause:** the assumption that their order does not matter, when the message budget decides whether
     they are asked at all.
   - **Before building:** test it on the replica's pacing shopper and `ask_rule` cells, which both sessions use. Its
     net is untested, because a message spent there is not spent elsewhere.
2. **A small consolidation.**
   - **P:** one purchase check at the one store call (`act`), on all six routes. Only the store's data and the
     request's own figures block. The approval input is `veto2`'s. Each refusal is consumed before the next action.
   - **R′:** a re-read of the line after a refused checkout. Stock and price come from the store, and words only give
     a stated budget figure.
   - **L:** B3 enumerated lazily, with its tie order kept.
3. **The model-free search on any early loop end with steps left**, after a replica fixture in which model calls
   fail after the questions.
4. **Held, with their findings recorded:**
   - **W and V:** R8 found 3 runs and 6 messages in 900. Kevin's specifications are kept for when they are built.
   - **M:** no measured defect, and its rate must be named first.

**The evaluation:**
- **The binding held-out test:** race 55 and later, with labels made by reading.
- **Races 49-54:** development and regression.
- **Outcomes:** labelled valid, invalid or unknown before any replay.
- **Event cells:** on one-item carts.
- **P2:** compared as F → G → v22.

**Questions for the user:**
1. **The scope above,** against the draft's consolidation-first scope.
2. **A stated budget figure** (Y3a; Kevin's P1):
   - **Kevin's view:** honour a clear new restriction at once, and pause on ambiguity.
   - **Wesley's view:** keep stated limits advisory. A misread figure would block a valid order, and in races orders
     over the stated figure and declines both failed (5 of 5, and 3 of 3).
   - **This session's proposal:** advisory, as in v21's model path, with G's end-path decline kept only for a figure the
     shopper states in a refusal of this basket.
3. **The spend line.** The user approved a raise in Wesley's session, with no figure. The revised plan states its paid
   phases first. Until then, this session proposes $55, above Kevin's $51.28 minimum for the draft's caps.
