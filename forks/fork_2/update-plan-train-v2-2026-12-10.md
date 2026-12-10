# fork_2 update plan: the version after `train` v1

**Version names.** ORO numbers each agent's submissions from 1, so fork_2's first
submission is **`train` v1**. The repository numbers completed versions from 0
(AGENTS.md, version directories), so `train` v1's bytes are the version file
`agent_v0.py`. This plan builds the next completed version: the file
`agent_v1.py`, which becomes **`train` v2** if it is submitted. Below, "`train`
v1" always means the submitted version, and "the next version" means the one
this plan builds.

Prepared December 10, 2026 (13:10 UTC) from Kevin's session, at the user's
request.

**Builder and author.** Kevin's session takes over fork development and builds
from Wesley when the user signals the handover after a Wesley commit, even with
fork_1 unfinished (AGENTS.md, fork track roles). Until then this plan is preparation: Phase 0 needs no build. Wesley's
working records stay his: `README.md`, `plan-2026-12-09.md` and `analysis/`.

**Scope.** Similarity is excluded at the user's instruction. It is handled
only by the existing originality and wallet/hotkey checks at submission.

## 1. The binding method: updates come from root causes

This plan follows AGENTS.md "Standing development guidelines" without
exception:
- Every failure is evidence. Locate the decision stage where it arose
  (reading the request, searching, judging evidence, choosing, dialogue,
  finishing) and the shared mechanism behind it. Check passed episodes for
  the same latent weakness.
- Each package states the wrong design assumption and the general change that
  removes it before any code changes. No package is framed as "make these
  tasks pass".
- Each change is judged on the full task set and on store variants: single
  goals, baskets and race-48-form worlds. Tests built from analysed cases are
  guards only.
- Causes are ranked by expected main-race score, not by how many analysed
  cases they explain.

The other rules that bind every build:
- **Run cost and key refusals:** one ceiling of $0.0377 per episode with a
  pre-call check, a key total at or below 80% of the cap, and refusals read
  as the validator reads them.
- **Submitted source explains nothing**, and no identity strings.
- **Version files:** `forks/fork_2/agent_vN.py` with records.
- **Fork rule 5:** below 900,000 bytes.
- **Fork rules 3 and 9:** no code or prompts from unpublished agents or from
  team lines.
- **Submissions:** the wallet and hotkey check before each one.
- **Paid runs:** only on the user's instruction (fork rule 8).

## 2. Baseline: `train` v1 (`agent_v0.py`)

| | |
|---|---|
| Artifact | `agent_v0.py`, P-O2, 747,005 bytes, SHA-256 `7c605e8d…` (headroom 152,995 bytes under the fork limit) |
| Qualifying (real) | 0.9333, 28/30 in both runs. Failed: `t-fc0b16b797` both runs (an order where the correct ending is a decline, the glasses task), `t-6d9462687c` (an order, 13 steps), `t-108fbf1075` (a decline, 30 steps); all `request_not_met` |
| R20 replica (paid run22) | 28/30 plus 1 unjudged; $0.0142 mean and $0.0307 max per episode |
| Four-goal baskets (run20) | 15/24 goals, 2 complete and 1 declined of 6; $0.021 mean and $0.036 max per episode, close to the $0.0377 ceiling |
| Race | Active qualifier in race 50: the first real race measurement of fork_2. No race result yet. |

The race-48 profile of the source, `sasu_v8`, is the only race evidence for
this line so far:

| | Episodes | Passed | Declined | Failures |
|---|---|---|---|---|
| Single item | 30 | 12 (40%; field 32%) | 6 | request not met 9, not the best option 7, process missed 2 |
| Several items | 60 | **4 (6.7%; field 3%)** | 21 | **process missed 28**, request not met 25, not the best option 3 |

Race 48 had 30 single-item and 60 multi-item tasks (19 two-item, 25 three-item
and 16 four-item). Several items are two thirds of the race and the lowest
pass rate, so that is where the score is.

## 3. Candidate root causes, ranked by expected race effect

Each row is a hypothesis to confirm or reject in Phase 1, with the evidence
that ranks it. Nothing is built before its cause is confirmed.

| Rank | Class (stage) | Evidence now | Suspected wrong assumption, to be tested | Ceiling of the effect |
|---|---|---|---|---|
| **H1** | Process requirements on multi-item tasks (dialogue, finishing) | 28 of 56 multi failures for `sasu_v8`, and the largest class for the whole field (1,157 of 2,640 multi episodes). Untouched by P-A to R-O2: W4 ("duties due before choosing are never run") was deferred for lack of evidence. A revealed firm requirement goes with 25.9 points fewer process misses within task (B4). | One or more of: stated duties are not timed (before search, before choosing, before the order, before the end); hidden procedural requirements are not drawn out; the message budget is spent on questions and leaves none for a required confirmation; a confused or pacing reply leaves a duty undone (25 confused multi episodes, 1 passed). | Up to 28 of 90 race episodes |
| **H2** | Multi-item completion (finishing) | `sasu_v8`: 21 of 60 multi episodes declined, each scoring 0. P-A, P-H and P-N fixed the code paths. The model's own decline call remains: one basket declined after 123 steps in runs 08, 11, 13, 17 and 19. | A decline the model calls (`sound_end`) is accepted without the code checking whether every item still has an uncontradicted candidate. Under all-or-nothing scoring, such a decline is right only when some item truly has none. | Up to 21 of 90, less what P-A/P-N already recovered (to be measured in race 50) |
| **H3** | Not the best option on single items (choosing) | 7 of 30 single episodes for `sasu_v8` (field 153 of 1,320). R-L1 and R-L2 touched the final check only. The old package 5 ("best option") was never done. | The search stops before the cheapest or best fitting listing has been seen, or the comparison set is limited to listings already read. To be split by the trace: unseen against seen-but-not-chosen. | Up to 7 of 90 |
| **H4** | Hidden needs per item (dialogue) | Replica: the sugar-free cola's hidden need. run19: the shirt missed a need it found in run18. A reveal adds 11.6 points of passes within task (B4). P-D and P-G changed who is asked and what. | The question budget is split evenly, not by where each item's needs hide. A reply is read for the asked property only, missing needs volunteered alongside. To be confirmed on traces. | Overlaps H1 and H2; measured within task |
| **H5** | Single-item evidence errors (judging evidence) | Qualifying: `t-6d9462687c` (a wrong order) and `t-108fbf1075` (a wrong decline), one run each. `sasu_v8` race 48: 9 of 30 single episodes request not met. P-B to R-O2 cut these on the replica. | Unknown until the two traces are read. Possibly a key-spelling or unit reading, or a shelf-silence call at the threshold. | A few of 90 |
| H6 | The decline-correct task ordered (judging evidence) | `t-fc0b16b797` fails in both qualifying runs and on the replica. Race 48 had no task whose correct ending was a decline (B3), so the race effect is small today. | The evidence test accepts a value that the judge reads as not meeting the requirement. N2 was dropped because it let these glasses through. | Qualifying only, unless races add decline-correct tasks |
| H7 | Cost headroom on large baskets (all stages) | Four-goal max $0.036 against $0.0377; R-L3 (two heavy calls) open | Large baskets use nearly the whole ceiling, so any added check for H1 to H4 can crowd out the loop | A constraint, not a score source |

## 4. Phases

### Phase 0: refresh the evidence (no paid call, no build)

1. **Race 50, train's own race.** Harvest `train`'s episodes when race 50
   completes, with the field's, through the public feedback API, as for race
   48.
   - Profile by basket size and failure class against `sasu_v8` (race 48/49)
     and the field.
   - This re-ranks H1-H6 on fork_2's own race output.
2. **Race 49.** Harvest it (D19). `sasu_v8` was rank 1 there (raw 0.25). Its
   passed and failed multi-item episodes are the closest comparison for
   process requirements.
3. **The four qualifying failures.** Read the three tasks' episodes from the
   qualifying feedback.

**Deliverable:** `analysis/race50-profile.*` and a short evidence note.

### Phase 1: root-cause analysis (no paid call)

For each class, in rank order:
- **H1.** Classify every stated procedure in the race-48, 49 and 50 multi-item
  requests: when it is due, and what it asks.
  - Classify every revealed procedural requirement in the shopper replies.
  - For each process-missed episode, find the duty that was missed and the
    agent action at that point.
  - Compare with the passed episodes of the field.
  - Check whether any message was left for the duty when it fell due.
- **H2.** List every model decline in the paid runs and in race 50. For each,
  test whether every item had an uncontradicted candidate at that moment.
- **H3.** For each not-best episode: was the better listing seen? If seen, why
  not chosen; if not, why the search stopped.
- **H4.** For each missed hidden need: which item, which property, how many
  messages were left, and what the reply said.
- **H5 and H6.** Trace the three single-item failures to the first wrong
  reading.

**Deliverable:** one section per confirmed cause, each giving the stage, the
wrong assumption, the passed-episode check, the general change, and its
expected race effect.
- A hypothesis the traces do not support is dropped, with the reason recorded.
- Phase 1 ends with a package list re-ranked by expected race effect.

### Phase 2: design and build the next version (Kevin's session, after the handover)

- **Write it in fork_2's own structure.** Each package goes into the working
  source `forks/fork_2/agent.py` as fork_2's own functions, with thin hooks.
  No code is copied from X0, X2, fork_1 or any unpublished agent; strengths
  are re-implemented (fork rule 9).
- **Expected direction, subject to Phase 1:**
  - **H1:** a duty schedule kept per episode, each stated or revealed duty
    with its due point, and messages reserved for duties that need one
    before optional questions spend them.
  - **H2:** a model decline verified by code. Where every item still has an
    uncontradicted candidate, the episode goes to the P-N finish instead.
  - **H3:** a best-option search that keeps reading while a cheaper or
    better candidate is plausible and steps remain. Extra reading uses code
    paths, not model calls, to stay inside the ceiling.
  - **H4:** the question budget allocated across items by where needs hide,
    and each reply read for every item's properties.
- **Cost.** Every new model call goes through the pre-call check. A package
  that needs model calls shows its cost on four-item baskets, within the
  ceiling.

### Phase 3: gates and measurement

1. **Build gate.** `build_fork.py --line fork_2`, which checks:
   - size below 900,000 bytes;
   - `agent_main` present;
   - no security fault;
   - no task identity;
   - no docstring, bare string or comment;
   - team identity strings, against the approved list with declared
     collisions;
   - the run-cost and refusal rules.
2. **Offline no-regression.** All existing `checks/*.py` suites stay green,
   with new guards for each confirmed cause. A guard is a guard, not the
   acceptance.
3. **Paid measurement, on the user's instruction:**
   - the R20 replica's 30 goals;
   - the four-goal baskets;
   - the race-48-form worlds (text records, wrapped observations, renamed
     contract, pacing shopper);
   - the long-basket world.

   Compared with `train` v1 on the same goals.
4. **Acceptance for the next version.**
   - **Score:** the expected race score improves on the weighted mix
     (race-48 basket sizes), and the replica score does not fall below `train` v1's
     28/30.
   - **Correctness:** no new contradicted order.
   - **Cost:** the cost per episode stays within the ceiling. The projected
     key total stays at or below 80% of the cap for qualifying and for the
     race, with the validator's share.
5. **Freeze** as `forks/fork_2/agent_v1.py` with `agent_v1.json`; if submitted, it is `train` v2.

### Phase 4: submission

- **Wallet and hotkey check.** Run the check-and-recommend procedure. The
  line already holds `train` v1 on emerald `hot2`, and a hotkey's own earlier
  versions are never compared.
- **Decision.** The author (Kevin after the handover) decides, and the
  ledger records the result.

## 5. Budget and decisions (confirmed by the user, December 10, 2026)

The user confirmed all three as proposed ("세가지 결정을 제안대로 확정하시오").

| Decision | Confirmed |
|---|---|
| D-F2-1. Paid budget for the next version's cycle | **$5.** One replica run is about $0.43, one basket run about $0.13 and a race-48-form set about $0.3, so the budget allows about three measurement rounds. Every paid run is entered in the line's ledger against this budget. A run that would pass it needs the user again. |
| D-F2-2. Harvesting races 49 and 50 | **The public feedback API, as for race 48; no cost.** The raw downloads stay outside the repository. Derived profiles and hashes are committed under `forks/fork_2/analysis/`. |
| D-F2-3. Order | **Phase 0 now (no build). Phase 1 as soon as race 50 data exist. Phase 2 after the handover.** |

## 6. What this plan does not do

- **No similarity work,** at the user's instruction.
- **No package before its cause is confirmed.** In particular, H1's mechanism
  is open, and the design direction in Phase 2 is a hypothesis.
- **No change to `train` v1's version file (`agent_v0.py`) or its record.** A
  fix makes the next version.
