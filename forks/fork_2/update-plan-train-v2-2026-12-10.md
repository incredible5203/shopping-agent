# fork_2 update plan: the version after `train` v1 (confirmed)

**Status.** Reviewed and confirmed by the user on December 10, 2026 (15:10
UTC). This version supersedes the draft of `7f3200e2a`, which it
re-ranks and re-schedules on the Phase 0 evidence.

**Outcome (December 11, 2026).** Built as version 1 ([`agent_v1.py`](agent_v1.py), packages 1-7; see the
[build log](next-version-log.md)). The next version follows the
[`agent_v2.py` plan](update-plan-agent-v2-2026-12-11.md).

**Builder and author.** Kevin's session. The fork handover took effect at
14:12 UTC (`ddebc7998`).

**Version names.** ORO numbers each agent's submissions from 1, so fork_2's
first submission is **`train` v1**. The repository numbers completed versions
from 0 (AGENTS.md, version directories), so `train` v1's bytes are the version
file `agent_v0.py`. This plan builds the next completed version: the file
`agent_v1.py`, which becomes **`train` v2** if it is submitted.

**Scope.** Similarity is excluded at the user's instruction. It is handled
only by the existing originality and wallet/hotkey checks at submission.

## 1. The binding method: updates come from root causes

This plan follows AGENTS.md "Standing development guidelines" without
exception:
- Failures are evidence. Locate the decision stage and the shared mechanism,
  and check passed episodes for the same latent weakness.
- State the wrong assumption and the general change before any code changes.
  No package is framed as "make these tasks pass".
- Judge every change on the full task set and on store variants. Tests built
  from analysed cases are guards only.
- Rank causes by expected main-race score.

The other rules that bind every build:
- run cost and key refusals: the $0.0377 ceiling with a pre-call check, the
  key total at or below 80% of the cap, and refusals read as the validator
  reads them;
- no explanatory text and no identity strings in the artifact;
- version files with records;
- fork rule 5: below 900,000 bytes;
- fork rules 3 and 9: no code or prompts from unpublished agents or other
  team lines, re-implemented instead of copied;
- the wallet and hotkey check before a submission;
- paid runs only under D-F2-1.

## 2. What the review changed

1. **Phase 0 is done except for race 50.** The evidence notes:
   - [qualifying failures](analysis/phase0-qualifying-failures-2026-12-10.md);
   - [race 49](analysis/phase0-race49-2026-12-10.md);
   - the [fork_1 handover inspection](../fork_1/analysis/handover-inspection-2026-12-10.md),
     which holds `cruz`'s race 49.
2. **The replica does not predict the race.** fork_1 v0 (`cruz`) scored 22/30
   on the replica, 0.70 in real qualifying and **0.0333 in race 49**, rank 168
   of 170. The same can hold for fork_2. So acceptance changes:
   - a cause must be confirmed on **race traces**;
   - the replica and the basket worlds become no-regression guards;
   - the race itself is the measurement of a submitted version.
3. **H1 (process requirements) is confirmed as the first cause, and its
   mechanism is still open.** Four candidate mechanisms were tested on race 49's
   placed orders and rejected:

   | Candidate mechanism | Finding |
   |---|---|
   | Pacing compliance | Complied: 73% process-missed, against 63% overall |
   | A confirmation message after the last cart change | 66% with it, 61% without |
   | Procedural shopper replies | Only 87 of 1,796 orders, mostly pacing requests |
   | Question count | 60% with 1-2 questions, 66% with 3 or more |

   The procedures are most likely stated in the request text, which the public
   feedback does not include. New sources for Phase 1 are listed in section 5.
4. **H3 (not the best option) is demoted.** Race 49 shows 6 of 180 for
   `sasu_v8`.
5. **The handover happened,** so Phase 2 no longer waits for it. It waits
   only for Phase 1's confirmations.
6. **Shared analysis with fork_1.** H1, hidden needs and shelf silence are
   common to both lines. The analysis is done once; each line implements its
   own change, and no code is copied between forks.
7. **Target.** Race 51, through `train` v2.

## 3. Baseline: `train` v1 (`agent_v0.py`)

| | |
|---|---|
| Artifact | `agent_v0.py`, P-O2, 747,005 bytes, SHA-256 `7c605e8d…`, version `06b1a93e…` on `emerald`/`hot2`. Headroom 152,995 bytes. |
| Qualifying (real) | 0.9333, 28/30 in both runs. Failures: the decline-correct glasses task (both runs), one dining-set order and one cola decline. |
| R20 replica | 28/30 plus 1 unjudged; $0.0142 mean and $0.0307 max per episode |
| Four-goal baskets | 15/24 goals, 2 complete of 6; $0.021 mean and $0.036 max per episode |
| Race | Active qualifier in race 50. Race 50 starts after qualifying closes at 19:00 UTC and should complete around 01:30 UTC on December 11. |

The source's race record (`sasu_v8`):

| Race | Single items | Several items | Process requirements among failures |
|---|---|---|---|
| Race 48 | 12/30 | 4/60 | 30 of 74 |
| Race 49 | 29/50 | 16/124 | 97 of 135 (72%; field 64%) |

## 4. Root causes, final ranking

| Rank | Cause (stage) | Status | Evidence | Wrong assumption | General change |
|---|---|---|---|---|---|
| **1** | **H1. Process requirements (dialogue and finishing)** | Class confirmed; mechanism open | Race 49: 97 of 135 `sasu_v8` failures, 71 of 174 `cruz` failures, 1,074 of 1,672 for the field. Race 48: 30 of 74 for `sasu_v8`. | To be established in Phase 1 | Decided only after Phase 1 |
| **2** | **H2. A model decline accepted unverified (finishing)** | Confirmed | Qualifying, cola: every requirement of a read candidate proven by step 5, then a model decline at step 30. Baskets: the same basket declined in runs 08, 11, 13, 17 and 19. Race 49: `sasu_v8` declined 14 of 40 four- and five-item episodes; `cruz` declined 72 of 124 multi-item episodes. | A decline the model calls is final | Before a model decline is accepted, the code checks what it holds. If every item has a candidate that its listing does not contradict, the episode goes to the P-N finish instead of declining. |
| **3** | **H4. Questions and hidden needs (dialogue)** | Confirmed in part | Qualifying, cola: a message spent re-asking an answered property. Replica: the sugar-free cola's need. fork_1 v8's real qualifying failed 4 hidden-need tasks, the same cause in the other line. | A property stays open after the shopper settles it; the message budget is split evenly | A settled property leaves the question pool, twin names merge before asking, and messages go where an item's needs are unresolved |
| **4** | **H5. Title contradiction not used to rank (judging evidence)** | Confirmed | Qualifying, dining set: all 8 candidates state "table base: solid", and the one bought says "Metal Legs" in its title. The team's X0 review found the same cause. | The facts alone carry the evidence | Among candidates that pass the evidence test, rank those whose own title and description do not contradict a requirement first. This is a ranking signal only, never a veto. |
| **5** | **H6. Capability "up to" read as an upper bound (reading the request)** | Confirmed | Qualifying, glasses, both runs: "go up to +/- 6.00" passed "0.1-0.4". fork_1 met it too. | "Up to X" always bounds the value from above | The bound's direction is read from the phrase's role. For a capability range, the listing's maximum must reach X. |
| 6 | H3. Not the best option (choosing) | Demoted | Race 49: 6/180; race 48: 7/30 single items. Qualifying, cola: an unbounded cheapest search, 21 extra searches. | The cheapest search has no stopping rule | Stop once the cheapest fitting candidate is established. This is folded into H2's work where it touches the same path. |
| 7 | H7. Cost headroom on large baskets | Constraint | Four-goal max $0.036 against $0.0377 | | Every new model call passes the pre-call check. Packages prefer code paths. |

## 5. Phases and schedule

### Phase 0: race 50 (when it completes, about 01:30 UTC on December 11)

- Harvest `train` v1's and `cruz` v2's (fork_1 v8) race-50 episodes and the
  field's, through the public feedback API (D-F2-2).
- Profile them by world, basket size and failure class, as for race 49.

### Phase 1: confirm the causes (no paid call)

**H1 mechanism.** These sources are used together:
- **Per-task differentials.** Compare the same task across 13+ agents and two
  runs. Look for the action present in passed orders and absent in
  process-missed ones, and test whether it is a stated duty, an order of
  steps or a forbidden step.
- **Tool-sequence leads per world**, from race 49: `RangeScreen`, `Refuse`,
  `WeighItems`, `BagList` and `summaryBag`. Control for agent and task.
- **The public `oro-env-runtime` 4.1.0 package.** It is the validator's
  declared dependency.
  - **Use:** read it, without executing it, for how procedures and duties are
    represented.
  - **Limit:** ORO's code requirements forbid reimplementing the grader, so
    nothing from it is copied or rebuilt in the agent. It informs the analysis
    only.
- **`train` v1's own process-missed race-50 episodes,** checked against the
  candidate mechanisms.

**H2, H4, H5 and H6.** Confirm each on `train` v1's race-50 traces:
- whether each cause occurs in the race;
- how many episodes it costs.

**Output.** One section per confirmed cause, each giving the stage, the wrong
assumption, the passed-episode check, the general change and its expected race
effect, followed by the package list in rank order. A cause not seen in the
race is recorded and dropped from this version.

### Phase 2: build the next version (`agent_v1.py`)

- **Packages, in rank order,** each in fork_2's own structure with thin hooks.
  Each package states its cause and its general change, and comes with
  trace-based tests built from the race episodes it came from and from their
  store variants.
- **H2 to H6 can be built as soon as their race confirmation is in.** H1 waits
  for its mechanism.
- **Cost.** New model calls go through the pre-call check. Each package shows
  its four-goal basket cost.

### Phase 3: gates and acceptance

1. **Build gate** (`build_fork.py --line fork_2`):
   - size and `agent_main`;
   - no security fault and no task identity;
   - no explanatory text and no team identity strings (with the declared
     collisions);
   - the run-cost and refusal rules.
2. **Mechanism shown on race traces.** Each package changes the decision on
   the race episodes that confirmed its cause. Recorded observations are
   replayed through the changed code, or scripted twins built from them are
   used. Each package also holds on store variants.
3. **No-regression guards (paid, within D-F2-1):**
   - the R20 replica's 30 goals: at least 27/30, with no new contradicted
     order;
   - the four-goal baskets: no fewer goals or complete baskets than `train`
     v1's 15/24 and 2/6, adjudicated pair by pair;
   - the race-48-form worlds.
4. **Cost.** Every episode stays within the ceiling. The projected key total
   is at or below 80% of the cap for qualifying and for the race, with the
   validator's share.
5. **Freeze** as `forks/fork_2/agent_v1.py` with `agent_v1.json`. If
   submitted, it is `train` v2.

**The race is the measurement.** A version that passes 1-5 is proposed for
race 51. Its race-51 episodes then become the evidence for the next round.

### Phase 4: submission

- **Wallet and hotkey check.** Run the check-and-recommend procedure for
  `emerald`/`hot2`, the line's own hotkey; its own earlier versions are never
  compared.
- **Timing.** `train` may be submitted again from 2026-12-11 05:58 UTC. If the
  daily cadence holds, race 51 qualifying closes at 19:00 UTC on December 11.
- **Decision.** The author (Kevin) decides, and the user uploads.

**Schedule (target).**

| When (UTC) | Step |
|---|---|
| December 11, about 01:30 | Race 50 completes |
| From then | Harvest race 50 and run Phase 1 |
| December 11, morning | Build `agent_v1.py`, run its gates and the paid guards |
| December 11, before 19:00 | Hotkey check, then submission for race 51 |

## 6. Budget

**Paid runs approved (user, December 10, 2026, 16:40 UTC).** The paid evaluations the update needs
are approved and run without asking each time; every run is recorded exactly, with its command, bytes, cost
and result, in [next-version-log.md](next-version-log.md).

D-F2-1 is unchanged at **$5**. Planned spend:

| Run | Cost |
|---|---|
| Two replica runs | about $0.86 |
| Two four-goal basket runs | about $0.26 |
| One race-48-form set | about $0.30 |

That is about $1.4, leaving the rest in reserve for a repair round. Every run
is entered in the ledger against the budget.

## 7. Shared work with fork_1

- **The analysis is shared:** the H1 mechanism, hidden needs and shelf
  silence. One analysis serves both lines.
- **Implementations are separate.** Each fork writes its own change in its own
  structure. Code is never copied between forks or into an X agent.

## 8. What this plan does not do

- **No similarity work,** at the user's instruction.
- **No package before its cause is confirmed on race traces.** In particular,
  H1 is built only once its mechanism is established.
- **No grader reimplementation.** The runtime package is read only to
  understand how procedures are represented.
- **No change to `train` v1's version file (`agent_v0.py`) or its record.** A
  fix makes the next version.
