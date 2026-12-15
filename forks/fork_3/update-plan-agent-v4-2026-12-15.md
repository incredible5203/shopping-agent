# fork_3 update plan: agent v4 (December 15, 2026)

Anthony's builder session. **Status: plan; the offline build starts now. Paid steps and the submission wait for the
user.**

**The instruction** (translated): "Make the fork_3 update plan and tell me its contents. You take charge of the build
and carry it out." Recorded in AGENTS.md, "Roles" (fork_3 update build).

**Where it comes from.**
- [Wesley's analysis of fork_3 after v3](../../notes/review-fork3-v3-wesley-2026-12-15/analysis.md) (`1af3a791a`):
  races are decided in the interview; v1 to v3 changed only the money guard; the judges measure what a race does not
  pay.
- [Codex's analysis of v3](../../notes/fork-diagnostics-2026-12-15/fork_3-v3-analysis-Codex.md) (`412cc31cd`) and
  [this session's assessment](../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v3.md) (`25226886a`):
  the code's own orders cannot satisfy an exclusion; two checkout paths ignore the store's answer and the shopper's
  refusal.
- [The XING v2 study](../../notes/xing-v2-vs-fork2-wesley-2026-12-14/analysis.md), sections 4.6, 5.4 and 5.7, and
  F2 of [the fork plan](../../notes/xing-v2-vs-fork2-wesley-2026-12-14/fork3-plan.md).

**The starting point.** v3's working source, `forks/fork_3/agent.py` (895,013 bytes, `58bf45d2…`, built in
`9b48e488a`, not frozen). v3 keeps L2 and L4, which removed two faults certain in the logs: plan calls and decline
reviews that returned nothing. v0 (`me` v1) raced in race 54: 31 runs of 180 against XING v2's 30 on the same tasks,
5 under the anchor, eliminated on its two seed races.

**The principle.**
- **Unchanged from the standing guidelines.** Each change removes a root cause in a decision of the agent; no change
  targets named tasks; regression fixtures guard, they never accept.
- **Stop tuning the money guard** (Wesley, section 7.1). v4 changes no ceiling, no allocation and no call's model.
- **Judge as the race pays**: one-item passes and complete baskets, not goals correct.
- **A change whose evidence is uncertain enters only through its own registered judge** (C below).

## 1. Root causes, ranked by expected effect on the race score

| | Root cause | Where in the decision process | Evidence | Expected race effect |
|---|---|---|---|---|
| R1 | **The interview reaches too few of the plan's properties.** XING v2 names a median of 4 properties a run, mostly one a message at a budget of three. The question plan holds the held-back property in 135 of 140 replica episodes but ranks it fourth or lower in 54, and then a message names it in 13 | dialogue | Wesley 3.1-3.5: a run that heard every held-back property passed 56%, one that heard none 3% (races 51-53, 12,240 runs); "process requirement missed" is mostly unheard needs | the largest lever; Wesley puts a tenth of its ceiling at about 3 runs a race, the size of a new version's carry line |
| R2 | **The code's own orders cannot satisfy an exclusion** ("material: not leather"). `states_needs` (8734) looks for the words "not" and "leather" in a field; `_v16_fit` (1086) routes a "not" value to the numeric test, which returns unknown. So `fill_short_cart` and the strict rescue can never fill an item that carries one | finishing | 5 of the 30 qualifying tasks carry "cross off anything with …"; 3 of the 5 declined baskets of v1-v3 hold lines and lost the Mary Jane line this way (assessment, extension) | the wrap-up and the rescue on every task with an exclusion; size in races unknown |
| R3 | **Two checkout paths skip what the store and the shopper said.** `finish` discards the order gate's refusal (11554, 11588); `fill_short_cart` records a cart write the store refused (8767). The other code cart writes (8629, 10613) do not check either | finishing | reachable (Codex's probes, reproduced); recorded incidence low (1 of 3,746 cart writes refused in races 51-53) | small by itself; **a precondition of R2's fix**, which makes the code order more often |
| R4 | Long-task loop turns cost three to four times a short one: they go out with no reasoning field, and the provider thinks at its default | money on long tasks | Wesley 5 | small: tasks of four items or more are a fifth of a race and pass about 1 in 10 |
| R5 | The heavy cart judge approves listings that leave a required property unstated, and orders where the right end is no purchase | judging evidence | replica: 31 of 149 heavy approvals failed, on two tasks; races: XING v2 has the fewest "request not met" of the agents compared | unknown; the race evidence points the other way |
| R6 | A basket's per-item budgets are not kept (the brief returns one budget, `Item` has none) | reading the request | 11 of 11 long-basket briefs returned a null budget | unknown; no over-budget order attributed |

**Rejected before the build, on the evidence** ([`analysis/v4-plan/`](analysis/v4-plan/)):
- **"Ask the properties that split the candidates first."** Demoting the plan's labels whose values do not differ
  among the listings read before the first message moves the held-back property into the first three in 1 episode
  of 140 and out of them in 1 ([`decisive_rank.out`](analysis/v4-plan/decisive_rank.out)). Most labels already split
  the candidates. The limit is how many properties a run asks, not their order.
- **"After a refused list, ask the next unasked property."** In races 51-53, when XING v2's list drew "one at a
  time", the held-back property stood first in that list in 34 cases and later in 23
  ([Wesley's `after_pacing` output](../../notes/review-fork3-v3-wesley-2026-12-15/out/after_pacing_r51-53.out)).
  Asking the next one instead of the first would trade the larger group for the smaller.

## 2. v4 = v3 + A + B, and C only through its judge

### A. Checkout follows what the store and the shopper said (R3)

- **A1. The wrap-up honours the gate.** In `Cairn.finish`, when `gate('order')` or `gate('end')` returns "not yet"
  (a refusal or a change the shopper made): with `again` the gate's text goes back to the loop, as the model's own
  checkout already does (11342-11345); without `again` no order is placed, and the episode ends by the end path. A
  shopper's refusal never becomes an order.
- **A2. A code cart write counts only when the store took it.** At each code cart write (`fill_short_cart` 8767,
  `place_lines` 10613, the swap at 8629): when the store's answer carries an error, or lists the cart without the
  written line, the line is not recorded and that code path stops before any checkout.
- **Fixtures**: Codex's two probes with their outcomes reversed (refused write: no order; refused approval: no order,
  text returned with `again`), and the accepted branches unchanged.

### B. An exclusion can be met by a listing that states another value (R2)

- **One test, used by both code paths** (`states_needs` and `_v16_fit`). For a must whose value is an exclusion
  ("not X", "no X", "non-X", "without X", "anything but X", "other than X"), a listing meets it when:
  - a field named for the property states a value; and
  - no field named for the property contains the words of X.
- **What that means.** The knit Mary Jane (`material=knits`, `material_filter=knits`) meets "material: not leather";
  the PU pair (`material_filter=pu leather`) does not; a listing that does not state the property is never filled by
  code (the sweatshirt with no sleeve length, 36 recorded failures). Positive musts keep today's test.
- **Not in B.** No rule about PU; no restoring of a line the loop removed; no change to the cart judge's reading.
- **Fixtures**: the four cases above; every one of the 42 existing guard checks unchanged; a component replay of the
  v3 K4 decline with B alone, which should fill the knit listing at the wrap-up (a simulated continuation, not a
  measured pass).

### C. The interview reaches further down the plan (R1): a test arm

- **Where the single properties come from** (static map of the live path, checked at the lines named):
  - At a budget of three, a task whose plan carries a hint ("clue") sends each hinted property **alone**:
    `KmAsk.ask_hinted` (14188) asks for a partner from `scarce_partner`, whose guard returns none whenever the budget
    is above two (14259: `self.msg_limit > KM_SCARCE_MESSAGES or …`). Later messages are pairs (the clue cap of two,
    `_v16_ask_cap`, 1245). That is the "1-1-1", "1-1-2" and "1-2-2" of the logs.
  - A task with no clue already sends lists at a budget of three (2, then 3; `list_now`, 14743). The pair branch of
    `next_ask` (`pairs_on`, 14208) is unreachable: `KM_PAIR_FIRST = not KM_KEY_LISTS` is False.
- **The change.** A hinted property is sent with one partner from its item's own lane at a budget of three or more,
  by the one-partner rule inside `scarce_partner` (after 14259), which today never runs above a budget of two. At a
  budget of two XING v2 already pairs a hint (through `scarce_partners`), and that is where its lead over its source
  is (+22 runs over five worlds in races 51-53). The rule's other conditions stay: one item, lists still on, two or more messages left. So the
  last message stays single, tasks with no clue and tasks of several items are unchanged, and after a reply that asks
  for one thing at a time the existing fall-back to single properties (`settle`, 14862-14865) stands.
- **Side effects to cover by fixtures** (`settle`): an answered hint moves its partner to the front of the lane; an
  unanswered first pair marks only the hint used (14871-14874); a two-property message can mark the shopper as one
  who answers lists, which lets a later message grow (capped at two on a clue task).
- **Why it is only an arm.** At a budget of three XING v2 asks "1-2-2" and its source "2-2-3"; the source heard more
  held-back properties on one-item tasks (67% against 59%), with passes level. A list loses its later properties to
  a pacing shopper (Wesley 3.2). The gain is likely and its size unknown, and pacing worlds pull the other way.
- **Its judge** (paid, registered before any run): the seven one-item replica tasks that hold a need back, in cells
  A-D, seeds 0-3, the arm against v4 without C.
  - **Enters** if held-back needs heard rise by 4 or more of 112 and passes are not lower at z ≤ −2, overall and in
    the pacing cells (C, D) taken alone.
  - **Stays out** otherwise; the result is recorded and the next version starts from it.
- **Fixtures**: the question sizes at budgets two and three, with and without a hint, one item and several, before
  and after a pacing reply; budget two unchanged.

### Not in v4

| | Why not now | Next step |
|---|---|---|
| R4, cheaper long-task turns | a guard-side change of small race value | a replay of logged long-task turns at effort "low" and without thinking, comparing the tool calls chosen (paid, about $0.20); enters a later version only if they agree with the source's |
| R5, the cart judge on unstated properties, and correct declines | race and replica evidence disagree | read race 54's bodies first: failed "request not met" orders where another run passed with another listing |
| R6, per-item budgets | no harm measured | count over-budget orders in race 54's bodies |
| Keeping a removed line until its replacement is carted | B may cover the recorded cases; the PU question is open | replay the three declined baskets with B; decide on the result |

## 3. Gates and judges

**Offline, before any paid call.**
- Size and form first: strict UTF-8 below 900,000 bytes (v3: 895,013; A, B and C must fit in about 5,000 bytes,
  with subtraction first).
- `python3 -I -B forks/fork_1/build_fork.py --line fork_3`: security, identity strings, no explanatory text.
- Originality (fork rule 3): every change reachable from `agent_main` with an execution trace; no unreached code.
- **No team code** (fork rule 10): no identical normalised function or shared long text with fork_2 (v18, v19, and
  the v20 draft of the other Anthony session, which plans checkout fixes of its own) or the six. A and B are written
  in fork_3's own structure.
- The fixtures of A, B and C, and the 42 guard checks of v3.

**Paid, on the user's instruction only** (fork rule 8).

| Judge | What | Cost | Bars, fixed before the run |
|---|---|---|---|
| J3 + J4 | v3's cells and runner: one-item A-D and baskets K2-K5, seed 0 | about $3.7 (limits $6.40) | **binding:** one-item passes and complete baskets together not below v3's 107 of 153 by more than 5 (the paired noise); no error, hang or episode over 300 s; no episode above the ceiling by more than its last call's estimate; no order after a refused write or a refused approval. **Reported:** goals correct, declines with what the cart held, needs heard |
| JC | C's arm, as above | about $6 | as in C |
| R4 replay | logged long-task turns | about $0.20 | reported only |

**Race reading.** A readout is registered before any submission of v4: passes against XING v2 and fork_2 in the same
race, by world and budget, needs heard, runs the validator stopped, and code-made orders with exclusions.

## 4. Order of work and race 55

1. Now: build A and B offline, with their fixtures and the gates (about two to three hours).
2. Build C's arm with its fixtures, offline.
3. On approval: J3 + J4 on v4 (A + B); JC on the arm.
4. Freeze v4 as `agent_v4.py` when its binding bars pass, with C in or out by its judge.
5. In parallel: the builder's race-54 readout of v0 (R1-R8 of the race-55 registration) once race 54's bodies are
   public.

**Race 55's qualifying closes today at 19:00 UTC.** fork_3 has no version in it: v0 was eliminated. A version at
XING v2's level would have cleared a new version's carry line (the anchor less one run) in three of XING v2's four
races, and every race missed delays the three-race window. If A and B pass their judges in time, v4 can be submitted
before 19:00 UTC, with C following in v5. The submission decision is the author's (AGENTS.md, "Submission decision").

## 5. Records to correct (for the user's approval)

- The README's and the v2 and v3 build logs' "declined with an empty cart": true of v1's two declines only. Proposed
  as dated corrections that leave the original sentences in place.
- `analysis/v3-build/judge34_read_v3.py` counts a declined basket as one goal (`len(parts) or 1`); the v3 reader
  printed 13 of 21 for K4, which holds 24.

## 6. What the user decides

1. **Paid steps:** J3 + J4 on v4 (about $3.7), JC (about $6), the R4 replay (about $0.20); at most $13 in all.
2. **Race 55:** whether v4 is submitted before 19:00 UTC if its binding bars pass.
3. **The record corrections** of section 5.
