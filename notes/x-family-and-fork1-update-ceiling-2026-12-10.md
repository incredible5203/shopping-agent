# X family and fork_1: where updating stops paying, and whether to continue (Kevin, December 10, 2026)

Written by Kevin's review session at the user's request: judge strictly how far updates can take X0, X2 and fork_1,
and decide whether to keep updating them.

- State: commit `bce1f12bd` (X0 v40 integrated), 14:30 UTC.
- No paid call was made and no agent was changed.
- Records cited:
  - X0, X2: the version tables in `xfamily/X0/README.md` and `xfamily/X2/README.md`; the
    [R19 remediation record](six-candidate-r19-remediation.md), sections 69–76.
  - fork_1: the [handover briefing](../forks/kevin-fork1-handover-briefing-2026-12-10.md); the fork_2 README's paid
    runs, which use the same replica.
  - Race 49: the fork_2 [race-49 profile](../forks/fork_2/analysis/phase0-race49-2026-12-10.md).
  - Public race data, outside the repository: standings and the top-50 statistics, from
    `/work/_tensor/oro/harvest/race49-2026-12-10/raw/` (`race-selection.json`, `index/races-history-0000.json.gz`).

## 0. Verdict

| Line | Best result on a world the team did not write | Ceiling | Update limit | Decision |
|---|---|---|---|---|
| **X0** | 0.0 three times: qualifying for v19 and v33, the sealed run of v39 | Below the qualifying acceptance, even on solvable worlds of our own (flat twins 0.61) | **Reached** | **Stop development.** v40 is already built: run the sealed run D37 approved as a terminal test with a pre-set rule (section 4). Build no v41. |
| **X2** | 0.067 (sealed run of v13) | Below 0.70 on every instrument: R19 0.533, the replica real-output check about 0.3–0.6, flat twins 0.67 with 32% wrong orders | **Reached** | **Stop development.** Do not build v14 for the D38 run: no plausible outcome of it changes the decision (section 5). |
| **fork_1** | Qualifying 0.70 (v0); race 49 **0.033**, rank 168 of 178 (v0) | On the replica it is below the base fork_2 starts from (unmodified `sasu_v8`), with no complete four-item basket in v5–v8 | **Not established in the race; flat on baskets** | **No v9 now.** Submit the frozen v8 to replace v0 on `cruz`. Then continue or stop by its race score, with pre-set thresholds (section 6). |

**The common cause behind the X ceiling** (section 7):

- The X lines keep their model of the world in code: assumed tool shapes, closed vocabularies and hand-written rules.
- Every real measurement so far has exposed one more unanticipated world feature, one per cycle:
  - the race-48 contract;
  - spend;
  - the plan protocol on real output;
  - the structure of tool parameters.
- ORO's guide says race worlds include "situations, tools and rules no public world" has. A design that must
  anticipate each feature in code cannot reach a field whose top-50 band is 0.19–0.22 in such worlds.

## 1. The target, and the rule that decides "continue"

- **The target.** The race score is the anchor plus the mean of the last three deltas (raw score minus anchor). The
  anchor sits near the top-50 level.
  - In race 49 the top-50 mean was 0.206, with a standard deviation of 0.016. The winner (`sasu_v8`) scored 0.25,
    rank 20 scored 0.228 and rank 40 scored 0.211.
  - A line earns a positive delta only at a raw score of about 0.21 or more, sustained.
  - Qualifying (0.55) must pass, and D23 sets 0.70 as the acceptance level, for margin.
- **An update limit is reached** when either of these holds:
  - real-world gain per cycle has been about 0 over several cycles;
  - a structural bound puts the line's ceiling below the target.

  "Real-world" means a world the team did not write: qualifying, a race, or the sealed practice world.
- **Continue only if** both hold:
  - the line has a measured route to the target on such data;
  - its expected race gain per cycle beats the best alternative use of the same effort.
- **How much one race tells.** A race is 180 episodes. At a pass rate of 0.2, the standard error is about 0.03. One
  race therefore separates 0.21 from 0.12 at about three standard errors.

## 2. The race as it is now (race 49, 12 agents, 2,160 episodes)

| | Single item (25 tasks) | Several items (62 tasks) | All |
|---|---|---|---|
| `sasu_v8`, rank 1 | 29/50 (58%) | 16/124 (12.9%) | 0.25 |
| Field | 56% | 10.3% | 22.6% |

- Process misses are 64% of the field's failures and 72% of `sasu_v8`'s.
- Every task scores 0 or 1. There is no partial credit for a multi-item order (the scoring answer of December 10).
- 178 agents qualified. fork_1 v0 (`cruz`) scored 0.033, rank 168.

## 3. What the X lines produced that remains useful

These keep their value whatever happens to the engines:

- the veto audit and the expected-score rule (D20);
- the sealed practice-world protocol (D23, with the runner in place);
- the shared held-out corpus (D31) and the held-out interface set (720 worlds);
- the real-output check (D37);
- the race-analysis tooling.

All of them can gate the forks.

## 4. X0

**Every measurement on a real world or with real models:**

| Version | World | Result |
|---|---|---|
| v19 (`mind`) | Live qualifying | 0 |
| v24–v26 | R19 worlds, real models | 5/30, 7/30, 5/10 |
| v32 | R16 LiveWorld (ours), real models | 22/30 (0.733): passed our acceptance |
| v33 (the same program as v32) | Live qualifying | **0.0** (60 of 60 without an order) |
| v33 | Qualifying replica, real models | 0/30 |
| v39 (`agent_v1`) | Sealed practice world | **0.0** (30 of 30 stopped on the real model's first plan) |
| v39 | Held-out interface set | varied worlds 42/360; flat twins 219/360 (0.61), 29 wrong, 112 stops |
| v40 (`agent_v2`), recorded after this evaluation was written | Held-out sets; replica real-output check (D37) | interface varied 110/360, flat 221/360; shared corpus 336/736; **real output: 2/10 correct**, 4 wrong declines, 2 wrong orders, 2 unfinished |

**Trajectory.** Over v34–v39, the shared corpus rose from 270 to 342 of 736. The real-world score stayed at 0. The
v32 → v33 pair is the clearest case: 0.733 on our world, 0.0 live, with the same program.

**Structural bounds.**

1. **Size.** The v40 source is 861,377 bytes; the release artifact of v39 was 839,817. Against the 900,000-byte
   limit, that leaves about 40–60 KB for the race's two largest problems, baskets and process duties, which X0 has
   never been measured on in a real world.
2. **The protocol.** X0's planner protocol failed on real output in v39. v40 falls back to code when the plan fails,
   but that code-only path scores 22 correct in its replica sweep with the planner failing throughout (152 finished).
   It is a floor, not a route to 0.70.
3. **The solvable-world bound.** On the flat twins, where the interface is not in the way and a schema-built
   reference solves 720 of 720, X0 v39 is correct in 61%. That is below the 0.70 acceptance level, on easier worlds
   than a race.

**Judgement.**

- About 30 versions have produced no real-world point, so real gain per cycle is 0.
- The remaining headroom cannot hold the race's main problems.
- **The update limit is reached.**

**The terminal test (pre-set, already approved, no new build).** Run v40's real-output check (D37), then its one
sealed run.

- **Sealed score below 0.70:** X0 is retired. No new root-cause cycle starts from its result.
- **Sealed score at or above 0.70:** the qualifying ceiling estimate above is wrong. X0 may be submitted for one race
  measurement, with no feature work until that race shows at least 0.17.

## 5. X2

**Every measurement:**

| Version | World | Result |
|---|---|---|
| v4 (R19) | R19 paid evaluation | 16/30 (0.533), one wrong order; mixed 4/10 |
| v13 (`agent_v2`) | Replica, real models (D37 check) | 10/10 finished: 3 correct, 3 unjudged, 4 failed |
| v13 | Sealed practice world | **0.067**: 2 correct, 25 did not finish (search refused) |
| v13 | Held-out interface set | varied 75/360; flat twins **242/360 (0.67) with 116 wrong orders** |
| v13 | Shared corpus | 364/736 |

**What is right.** Code chooses each action: 5.9 calls per episode and about 2% of the cap. The basket frontier is
designed for the race's main task type.

**The structural bound.** The interface fix (v14) would address the sealed run's 25 unfinished episodes. Where the
interface is not in the way, the measurements bound what X2 can be:

| Instrument | Score |
|---|---|
| Flat twins | 0.67, with 32% wrong orders |
| R19 | 0.533 |
| Replica real-output check | at most 0.6, even if every unjudged episode were correct |

Every one is below 0.70. X2's decision layer is hand-written code over an open world, and its wrong-order rate on the
flat twins shows the limit of that layer.

**Judgement.**

- **The update limit is reached.**
- D38 approved one more sealed run after an interface-fixed v14. On the measurements above, its likely outcome is
  below 0.70, which would retire X2 under the same rule. A v14 cycle would therefore spend a build and a sealed run
  without a plausible change of decision.
- **Recommendation: stop X2 without building v14.** The user may still choose to run D38 as a terminal test. If so,
  use the same pre-set rule as X0.

## 6. fork_1

**Measurements on shared instruments.** The R20 qualifying replica scored v0 at 22/30 against its live 0.70, so it is
calibrated for single goals.

| | fork_1 v5 | fork_1 v7 / v8 | Unmodified `sasu_v8` (control) | fork_2 (best builds) |
|---|---|---|---|---|
| Replica, 30 single goals | 19/30 (7 wrong) | **23/30 (6 wrong)** | 26/30 | 27–28/30 |
| Six four-goal baskets: goals | 13/24 | 14/24 | 13/24 | 15–18/24 |
| Complete baskets (the task score) | 0/6 | **0/6** | 0/6 | 2/6 |
| Race 49 | — | — | **0.25 (rank 1)** | — |

v0 raced in race 49 at **0.033** (rank 168 of 178). The likely main cause is the race-48 contract: v0's parser read 0
of 1,522 race-48 listing observations (winners' note, section 7). This is inferred: race 49's episodes for `cruz` were
not harvested. v3 and later read the contract: 88,581 of 88,581 race-48 text listings.

**Trajectory.**

- Single goals rose by 4 over three versions.
- Complete baskets stayed at 0 from v5 to v8, while two-thirds of the race is multi-item.
- On every shared instrument, fork_1 v8 is at or below the unmodified public base that fork_2 starts from.

**Structural position.**

- fork_1 has the architecture that holds up in the race:
  - a model tool-calling loop with code vetoes, a code finish and spend governance;
  - 164 KB, so the size limit does not bind;
  - tool arguments filled by the model against the declared schemas.
- Its open causes are the same as fork_2's: questions that find hidden needs, requirements bound under the store's
  property, and silent listings. fork_2 tackles them from a stronger base.

**Judgement.**

- fork_1's limit is not established in the race. Its v8 has never raced.
- Another development cycle before a race measurement would repeat the X lines' error: tuning on our instruments
  while the objective is unmeasured.
- v0 is a known 0.033 and costs `cruz` a negative delta in every race. Replacing it with v8 is strictly better.

**Decision.** No v9 now. Submit v8 as the next `cruz` version after the hotkey check; it is frozen and gated, and its
cap holds. Then decide by its first race score, with these thresholds set in advance:

| v8 race raw score | Action |
|---|---|
| ≥ 0.17 (top-50 mean − 2σ) | fork_1 is in the band. Continue, on the open causes, re-implementing whatever fork_2 solves first. |
| 0.12–0.17 | At most one more cycle, only on a cause already solved and measured in fork_2. |
| < 0.12 | Freeze fork_1. The hotkey goes to the next best candidate. |

## 7. Why the X ceiling is structural, not a matter of more cycles

The X lines discovered their failures one real measurement at a time:

| Real measurement | Feature not anticipated in code |
|---|---|
| Race 48 (other agents' data) | Text-record listings, wrapper keys, renamed tools |
| v33 qualifying | Spend growing with observation size; proofs that cannot close |
| v39 sealed | The plan protocol on real model output |
| v39 / v13 held-out interface | The structure of tool parameters (typed, nested, enumerated) |

**Each was fixed in code after it was seen, and the next one appeared at the next measurement.** The race compiles
fresh worlds per race, with tools and rules no public world has. An engine that must anticipate each feature in code
meets the next unanticipated one in the race itself, where it costs the score.

The lines that hold up in the race keep the model as the general reader of tools and observations, and use code for
vetoes, the finish and budgets:

- `sasu_v8`: top 5% in the race-48 shock, rank 1 in race 49;
- fork_2 on that base: 0.933 in qualifying.

D20 fixed the X lines' decision axiom. It did not change where their world model lives.

## 8. Decisions that need the user

- **U1.** Retire X0 after the terminal test of section 4, and stop X2 now, without v14 (or after D38, under the same
  rule). This ends the X-family focus of December 8.
- **U2.** Submit fork_1 v8 on `cruz` after the hotkey check. No fork_1 development until its race score, then the
  thresholds of section 6.
- **U3.** Concentrate development effort on fork_2.
- **U4.** Keep the X assets of section 3 as shared gates for the forks: the veto audit, the sealed practice-world run,
  the held-out interface set and the real-output check.

## 9. Decisions (user, about 14:50 UTC, December 10)

The user decided "Decided as recommended" (translated) on U1-U4. They are recorded in AGENTS.md, "Decisions D39-D43", and in the R19
remediation record, sections 79 and 80.

| Here | Decision | Content |
|---|---|---|
| U1 (X2) | **D39** | X2 development stops. v14 is not built, and D38's sealed run is not used. The user also gave this directly: "Stop the X2 updates" (translated). |
| U1 (X0) | **D40** | X0 is retired, and the X-family focus ends. See below. |
| U2 | **D41** | fork_1 v8 is proposed for `cruz` after the hotkey check. No v9 before its first race score; the thresholds of section 6 then apply. |
| U3 | **D42** | Development effort concentrates on fork_2. |
| U4 | **D43** | The X assets become shared gates for the forks. |

**How X0's terminal test ended.** Section 4 set a real-output check followed by one sealed run, with retirement below
0.70. The real-output check, recorded after this evaluation was written (R19 record, section 78), already decides it:

- 2 of 10 correct. The exact 95% upper bound is 0.56, and a true rate of 0.70 gives 2 or fewer correct with
  probability 0.0016.
- 4 wrong declines and 2 wrong orders, which fail D30's zero target before any sealed run.

The further sealed run that D37 granted is therefore not spent. If the user wants it run anyway, it remains possible,
but no outcome of it would lift X0 to the acceptance level on this evidence.
