# X family: essential defects and root-cause countermeasures (Kevin, December 9, 2026)

Written by Kevin's review session. Scope:

- X0 v33: submitted; live qualifying score 0.0. The R20 update is in progress.
- X2 v4–v6: stopped by D15.
- The X-family design: the AGENTS.md sections "X-family focus and child agents", D8 and D13–D19.
- [Wesley's R20 X0 update plan](r20-x0-update-plan.md).

Method:

- Each defect is stated as **the design assumption that fails**, together with its decision stage. Symptoms are
  listed only as evidence.
- Each countermeasure says why it removes the cause rather than the symptom, and how its effect will be checked.
- No paid calls were made, and no code or other reviewer's file was changed.

Sources:

- Live qualifying of X0 v33: [submission record](submissions/x0-v33-hot3-2026-12-09/README.md) and the
  [R20 relaxation analysis](r20-relaxation-analysis/README.md).
- [R19 remediation](six-candidate-r19-remediation.md), sections 4, 5, 12, 23 and 30.
- [R19 over-restriction analysis](r19-overrestriction-analysis/README.md).
- [Winners' consistency selection](../winners/notes/2026-12-09-consistency-selection.md).
- Kevin's reviews r11–r18.
- X0 source: `implementations/mixed_adaptive/agent.py`, 808,894 bytes; line numbers refer to these bytes.
- X2 source: `implementations/mixed_adaptive/x2.py`, 267,835 bytes.

## 0. Verdict

The X family does not fail for want of a feature. It fails because its core design rests on assumptions that the
live worlds do not satisfy:

| # | Stage | Failing assumption | Live consequence |
|---|---|---|---|
| E1 | Choosing, finishing | "Act only on proof; when proof is missing, stop." | Stops score 0. The gates blocked 247 correct finishes for every 29 wrong ones. |
| E2 | Control | "The model chooses each step. Code only guards, and finishes after a model update." | Spend ran out before the finish: 0 of 60 episodes ordered. |
| E3 | Observation | "Observations are JSON at paths the model compiles once." | Race 48 serialises listings as text, wraps them under random keys and renames tools. |
| E4 | Understanding | "The compiled requirement list is the request." | A dropped requirement passes every downstream check (X2's wrong order in run 9). |
| E5 | Development | "Corpora and worlds we build predict the live world." | Results were perfect offline and zero live, several times. Each patch then fitted the last probe. |

E1 and E5 are the root of the others:

- E1 turns every unmet assumption into a stop.
- E5 is why no assumption was falsified before submission.

E2 and E3 are the two assumptions that the live worlds broke first. E4 is the residual risk once the gates are
correct.

**The plan.** The R20 X0 plan treats E2 and part of E1 correctly. It keeps E1's default ("otherwise stop"). It
retrofits code control into a model-first engine, which AGENTS.md itself classifies as a control conflict. It judges
the result on a replica that repeats the E5 pattern. Section 3 sets out each gap and section 6 the decisions that need
the user.

## 1. The scoring facts the countermeasures follow from

Each task scores 1 or 0. A wrong order, a stop and an unjustified decline all score 0. A decline scores 1 only when
the task is infeasible: 2 of the 30 qualifying goals.

Three consequences follow, and every countermeasure below rests on one of them.

**F1. A veto earns a point only when it leads on to a scoring action.**

If a veto blocks a wrong order and the agent then stops, the score is 0 either way. If it blocks a correct order and
the agent then stops, the agent loses 1. For a set of vetoes:

```
net gain = N_wrong_blocked x r_w  -  N_right_blocked x (1 - r_r)
```

Here `r_w` and `r_r` are the probabilities of reaching a scoring action after a wrong block and after a right block.
A veto whose only exit is a stop has `r = 0`, so it can only lose points.

Applied to X0's census (247 correct finish proposals refused, 29 wrong ones):

- Even if every wrong block were recovered (`r_w = 1`), the gates break even only if `r_r ≥ 1 - 29/247 = 0.88`.
- Live, `r_r` was 0: no episode finished.

**F2. Stacked obligations shrink the finish rate multiplicatively.**

```
P(score 1) = P(finish) x P(correct | finish)
```

A finish that needs N obligations to close, each closing with probability p_i, has `P(finish) = Π p_i`. Tightening
obligations raises `P(correct | finish)` slowly and lowers `P(finish)` geometrically.

**F3. Running out of spend is a stop.**

Model spend is therefore a correctness variable, not an efficiency variable. Any design whose spend grows with steps
or observation size has a hidden limit on its finish rate.

## 2. The essential defects

### E1. Decision rule: act only on proof (stages: choosing and finishing)

**Root cause.**

- X0 inherits the axiom "zero wrong orders by proof" from the mixed control. X2 inherits it as R7/R8 coverage
  authority.
- Every finish must discharge a conjunction of obligations:
  - a complete page chain and an empty `pending_ids` (R8);
  - membership;
  - literal attribute equality;
  - authority wording (X2).
- When any obligation stays open, the default action is a stop.
- In a closed world each obligation is sound. In the live worlds several cannot close at all:
  - qualifying has 31–750 results at 4 per page;
  - race search is unsorted;
  - facts are noisy.
- The project's own rules say these obligations cannot close. AGENTS.md:585 reads "Top-k exhaustion, empty queries
  and deadlines do not prove global optimality". AGENTS.md:905 reads "Continuation authority is never coverage
  authority". The design therefore demands a certificate that the rules themselves say the world never supplies.

**Evidence.**

| Fact | Source |
|---|---|
| X0 refused 247 correct finish proposals against 29 wrong ones; the blocks are stacked. | R19 remediation §5 |
| Live v33: 60 of 60 episodes ended `no_final_order`. | Submission record |
| X0 had seen the judge-accepted listing in 39 of 40 episodes and opened it in 36. | Relaxation analysis, line 67 |
| R8 paged 13 of 52 pages (12–14 of 77) on one query, chasing a chain that cannot close. | Relaxation analysis, line 253 |
| X2 cannot reach 0.55 without crossing R7/R8 and its multi-valued `same` rule. | Relaxation analysis, line 669 |
| The terminal act tries once (`terminal['stage'] = 'tried'`), and the stop is its fallback. | `agent.py:10084-10094` |

**Why symptom-level fixes keep failing.**

D8 (classes A and B), D13 (the budget boundary), D14, D16, D17 and the proposed RC-C each relax one obligation by
exception. The structure stays: a conjunction with "stop" as its default. The next world then finds the next
obligation that does not close.

The history shows the oscillation:

- v29 bought a router part in 56 of 112 runs, failing open.
- v30 bought it in none, failing closed, with every corpus unchanged (R19 remediation §12).
- Each step fixed one case and moved the boundary somewhere else.

**Countermeasure: invert the default.** Choose the action with the highest expected score under a small set of
audited hard vetoes:

1. **Hard vetoes.** These are only conditions that make an order score 0 and that the listing itself evidences:
   - out of category (D18);
   - a stated requirement contradicted by the listing's own key and value (D14);
   - over budget, wrong quantity or out of stock;
   - a due procedure duty not done (the ledger).
2. **The veto audit.** A veto stays hard only if, on graded real output, the finishes it blocks are mostly ones that
   would have scored 0, and its blocks lead on to a scoring action. Otherwise it becomes a ranking signal. The R19
   census and its 26 ablation variants already hold the counts for X0's gates, so this audit needs no paid call.
3. **Ranking signals.** Everything else ranks candidates instead of blocking them:
   - coverage completeness;
   - an optimality certificate (RC-C's ordered scan, or a declared sort or filter);
   - attributes that are unknown rather than contradicted.
4. **A stopping rule for search, not a certificate.** Keep reading while the expected gain of one more read exceeds
   its cost in steps and in the spend reserve. Where a certificate holds, stop at once.
5. **A guaranteed finish.**
   - At the reserve point, buy the top-ranked candidate that no veto excludes.
   - Decline only when the vetoes exclude every candidate in a category read to its end. A proof of infeasibility
     is finite; a proof of optimality is not.
   - Never stop while a candidate that no veto excludes exists.

**Why this countermeasure.**

- **The arithmetic.** F1 and F2 show that, under 1/0 scoring, a veto without a recovery path is never positive. The
  live record matches: blocks were never recovered.
- **External evidence.**
  - The consistent race winner Sasu (mean percentile 0.15) uses exactly this pattern: layered gates and a guaranteed
    finish.
  - The VENUS fork reached 0.70 in qualifying with "buy when the cart has lines and no hard fault".
- **One principle instead of many exceptions.** D13, D14, RC-C and RC-G become applications of the rule rather than
  separate exceptions. That removes rule interactions instead of adding them. The masked latent defect that R19
  found (a hard condition installed soft, hidden by unrelated gates) is an interaction of exactly this kind.
- **RC-C settled within the rules.**
  - Buying the best observed candidate is never worse than stopping: it scores with probability above 0, while a
    stop scores 0.
  - The quality of "best" is then raised by coverage strategy: queries that carry the requested values, declared
    filters and the ordered-scan certificate as a stopping signal. Blocking does not raise it.
  - This does not conflict with AGENTS.md:585, because no claim of global optimality is made.

**Check.**

- Finish rate is at least 95% on episodes where a candidate that no veto excludes exists.
- Every remaining hard veto passes the audit on graded real output.
- Zero requirement-violating orders on the adversarial actor corpus (129 episodes).

### E2. Control: the model chooses each step, and the finish depends on the model (stage: control)

**Root cause.** In X0 the model is the step controller (planner and actor), and code is a guard. Code can finish
only through `code_commit_task`, which returns nothing in two cases:

- **A dirty plan.** It refuses when `cart_dirty` or `process_dirty` is set (`agent.py:7103`). Every cart add, remove
  or view sets both (`agent.py:9061-9064`), and they are cleared only inside `_apply`, which applies a model patch
  (`agent.py:7919`, clearing at `8245-8253`). After any cart action, a code finish is impossible until the model has
  run again.
- **More than one item.** It refuses when `len(quantities) != 1` (`agent.py:7103`). The code finish never covers a
  basket of several items, and race worlds have such baskets.

When the episode's spend share runs out, the failure chain is:

1. `inference()` skips every model (`agent.py:9835-9837`) and raises `PlanningFailure` (`agent.py:9945`).
2. `code_discovery_task` opens further listings.
3. The single terminal attempt calls `code_commit_task`, which still refuses the dirty plan.
4. The episode stops.

The spend guard is calibrated to qualifying: `RUN_SHARE_USD = 2.0 / 30` (`agent.py:3108`). The race share is
$5/90 = $0.0556.

**Evidence.**

| | X0 v33 | Fork (VENUS) |
|---|---:|---:|
| Model calls per episode | 32.1 / 31.1 | 14.8 / 14.3 |
| Cost per episode | $0.064 | $0.017 |
| Share of the run cap used | 96.3% / 95.2% | 26.5% / 24.9% |
| Finishes | 0 / 60 | eligible at 0.70 |

- All 60 X0 episodes stopped with 6–20 steps left (relaxation analysis, line 422).
- X0's $0.064 per episode already exceeds the race share of $0.0556, and race episodes run to 128 steps. X0 would
  run out in the race even if it passed qualifying.

**Why symptom-level fixes keep failing.** Shorter prompts, caching and a cheaper model only lower the slope. Cost
stays proportional to steps × observation size, and the race has more steps and larger observations.

**Countermeasure: one controller.** Code executes; the model is consulted only at interpretation events; the finish
is code-only. Concretely:

1. **Plan-and-execute.** The model writes a program, not a step. At an interpretation event it returns an ordered
   plan with its own invalidation conditions: queries, candidates to open, questions with their properties, and the
   duties with their timing. Code executes the plan step by step and calls the model again only when an
   invalidation condition fires. Interpretation events are:
   - the request;
   - each shopper reply;
   - an observation the plan did not predict;
   - a candidate whose meaning code cannot settle.
2. **A run-level budget plan.** Before the first step, the budget is converted into a call allowance:
   share ÷ the measured cost per call. Reserves are held for reading replies and for the commit-point check (E4). The
   share is $5/90 for both phases, as the relaxation analysis itself recommends: 30 shares are $1.67 of the $2 cap.
3. **A code-only finish.** The commit and the decline read only code state: cart lines, ledger, vetoes and ranking.
   No dirty flag waits on a model patch. The finish works for any number of items, and it can run more than once:
   if a commit fails, the next candidate is tried.

**Why this countermeasure.**

- **Calls scale with interpretation, not with paging.** The number of model calls becomes proportional to dialogue
  turns and surprises, not to steps. That removes the F3 limit at its cause.
- **A single point of failure is removed.** A finish that a missing model call can block turns one failure (spend,
  rate limit, malformed output) into a 0. The live 0 of 60 is exactly that failure.
- **Precedent.**
  - X2's code control ran at 5.9 calls per episode with a $0.05 cap (`x2.py:1649-1653`): $4.50 for 90 tasks.
  - Sasu guarantees its finish in code.
  - Marklatte budgets each call before making it.
- **It keeps X0's identity.** The model still plans the dialogue and the evidence; it just plans more than one step
  at a time. X0 stays distinct from X2, where code chooses every action.

**Check.**

- Spend per episode is at most 60% of $0.0556 on race-length episodes of 40–128 steps.
- Model calls per episode do not grow with the number of pages read.
- The finish happens with the key exhausted and with every model call failing (a fault-injection test).

### E3. Perception: reading is bound to one representation (stage: observation)

**Root cause.** X0 has the model compile JSON paths and tool roles once, then reads through those paths and a closed
vocabulary (437 regex calls). The assumption is that the contract is stable JSON. Race 48 broke it:

- listings serialised as text records (`key: value | …`, `details: a=b; c=d`);
- observations wrapped under random keys;
- tools and arguments renamed in each world.

The literal equality between attributes (RC-B) is the same defect at the level of values.

**Evidence.**

- fork_1 read 0 listings in 1,522 race-48 observations (winners' note, section 7).
- X0 binds JSON paths and has no text-record reading (R19 remediation §30).
- Sasu's price logic switches off under a wrapped observation (winners' note, Sasu weakness 1).
- Kevin's r16–r17 probes found that a fresh tool wording ("trolley" for cart) or a harmless conditional ("If
  possible, please ship it quickly.") stopped the agents at 0 steps. Wording, not the task, decided the outcome.
- One-field questions met "no preference" in 121 of 126 replies (relaxation analysis, line 252). This is
  vocabulary-bound dialogue: raw keys instead of the shopper's words.

**Why symptom-level fixes keep failing.** Each new representation gets one more pattern. A closed list fails closed
on the next unseen shape and fails open on look-alikes. Kevin r14–r18 recorded this oscillation.

**Countermeasure: a normalising boundary and an invariance gate.**

1. Every observation passes once through a structure-agnostic normaliser before any logic reads it:
   - JSON at any depth under any wrapper key;
   - `k: v | …` records and `a=b; c=d` blocks;
   - tables;
   - merged key-spelling twins.

   The output is canonical records. Tool roles are read from the schema signature and the description, never from
   the tool's name.
2. Decision logic reads canonical records only. Nothing downstream sees the raw shape.
3. **A metamorphic gate.** For every corpus world, apply contract transforms:
   - rename keys, tools and arguments;
   - wrap observations;
   - serialise records as text;
   - reorder rows and pages.

   The agent's decisions must be identical before and after.

**Why this countermeasure.**

- **The defect class is "the decision depends on representation", and invariance is its exact negation.** Adding
  patterns tests one shape at a time; the metamorphic gate tests the property itself.
- **External evidence.** This property is what survived the race-48 shock: Sasu reached the top 5% and Marklatte
  the top 2% with format-agnostic parsing.
- **It shrinks code.** One boundary replaces representation checks spread through hundreds of regex sites.

**Check.** 100% identical decisions under every transform on every corpus world, and on the replica's race-48
variants.

### E4. Understanding: the compiled specification is trusted as the request (stage: understanding)

**Root cause.**

- Code checks the shape of the model's compiled requirements (schema, fields, enums), then proves the finish against
  them.
- When the model drops or mislabels a requirement, every later proof is sound relative to a wrong specification.
- Under the proof axiom this is invisible: the agent is certain and wrong.

**Evidence.**

- X2 v4's only wrong order, run 9 `t-3553587b35`: "formal occasion" was not entered as a must. The cheapest listing,
  whose occasion was "not formal", passed `not casual` and was bought (R19 remediation §23).
- Kevin r18: semantic mislabels pass the validators and are masked by compile failure.

**Countermeasure: check the specification against its source at the one irreversible step.**

1. **A deterministic coverage check.** Every content clause of the request must be owned by a compiled requirement or
   explicitly marked as not a requirement. The check is negation-aware ("not formal" does not own "formal").
2. **One independent reading at the commit point.** The chosen candidate is judged against the original request text,
   not against the compiled list. If the reading disagrees, the candidate is ranked down and the next one is tried.
   A disagreement never causes a stop (E1).

**Why this countermeasure.** Once the gates are right, specification error becomes the main remaining source of wrong
orders. The purchase is the only irreversible action, so one call there buys the most safety per dollar. Checking
every step would bring back E2.

**Check.**

- The run-9 episode and the adversarial actor corpus give zero requirement-violating orders.
- Added cost is at most one call per episode.

### E5. Validation: the same hands built the agent and its worlds (stage: development)

**Root cause.** Acceptance was decided on worlds the team built:

- the synthetic R16 LiveWorld;
- scripted and adversarial actors;
- replays of recorded corpora;
- probes that the next patch was then fitted to.

Such worlds share the agent's assumptions, because the same people wrote both. They therefore cannot falsify those
assumptions. Each failed assumption surfaced live, was patched against the episode that revealed it, and became the
next corpus.

**Evidence.**

- v29 and v30 matched on every corpus, 752 episodes in all: run 6 recorded 19/30, hybrid 130/150, honest 30/30,
  adversarial actor 129/129, mixed 10/10 (R19 remediation §12).
- The paid feasibility runs gave 5/30, 7/30 and 5/10 (R19 remediation §4).
- v33 live scored 0.0. The submission record names the cause: the qualifying world differs from the R16 LiveWorld.
- X0 grew from 428,667 bytes (December 4) to 563,440 (December 6) and 808,894 (December 9). Accretion without
  removal leaves 91 KB below the 900,000-byte limit, against a normaliser, a code finish and adaptive dialogue still
  to add.

**Why symptom-level fixes keep failing.** The new replica (`tests/r20_replica_world.py`) is better: it is built from
real qualifying data. But it is one snapshot of 60 episodes, its variants are written by the same team, and
acceptance is decided on it. It reproduces the pattern with better inputs.

Variants of our own can test invariance (E3). They cannot test meaning, such as what the judge accepts as membership
or as an attribute. Only graded real outcomes can.

**Countermeasure: separate development data from acceptance data, and accept only on data the team did not write.**

1. **Real ground truth as the primary judge.**
   - Released race episodes: 3,960 episodes of race 48, covering 22 agents and all 90 tasks; race 49 follows.
   - The public practice world: a real ORO world, fetched and verified. Running engines there needs Docker and about
     $2 per engine, which is the user's decision.
2. **A sealed split.**
   - Split the real tasks into a development part and a sealed part.
   - Nobody reads sealed episodes while patching, and acceptance is measured only on the sealed part.
   - The 60 analysed qualifying episodes are development data, which the plan already recognises.
3. **Prediction before measurement.**
   - Each change states its general mechanism and its predicted effect before it is run.
   - A change whose gain is concentrated in the episodes that motivated it is rejected as fitted.
4. **A statistical margin.** With 30 tasks at a true rate of 0.55, the standard deviation of the score is about
   0.09. Passing 0.55 with about 95% confidence needs a true rate of about 0.70. The acceptance target is therefore
   0.70, not 0.55. That is also the fork's live qualifying result.
5. **A size budget with removal first.** A package that adds bytes must remove the mechanism it replaces: the
   stacked proofs that E1 demotes, and the regex sites that E3's boundary replaces.

**Why this countermeasure.** The live 0.0 was the first measurement on data outside development. A sealed split is
the only estimate of the next live world available before submission. Real graded data is the only judge that does
not share the agent's assumptions.

**Check.** The acceptance numbers in section 5 are met on the sealed part and, if approved, in the practice world.

## 3. The R20 X0 update plan measured against these causes

| Plan item | Cause it addresses | What remains |
|---|---|---|
| Rank 1: code-first control and a budget plan | E2, in part | It is a retrofit inside the model-first engine: two mechanisms decide the next action (P2). The code finish still covers single items only (P5). |
| Rank 2: adaptive, information-dense questions with a structured confusion signal | Race dialogue: VENUS v10 missed process duties in 33.5% of episodes | Correct. Keeping the confusion signal structured, rather than phrase-matched, is the right root form. |
| Rank 3: D14 semantics | E3, at the value level | Correct. It belongs inside the E3 boundary, so that it applies to text records too. |
| Rank 4: D13 budget-aware evidence | E1, in part | "At the boundary … otherwise stop" keeps stop as the default (P1). |
| Rank 5: open every live candidate before a decline | E1, the finish | Correct. |
| Race-48 normaliser (R19 §30) | E3 | No invariance gate yet (P4). |
| Replica and variants | E5, in part | One snapshot, variants of our own, and acceptance on the same data (P4). |
| Withdrawal of "observed price order" | E5 | Correct: it was world-fitting. |

**Gaps.**

- **P1. The default is still "stop".** D13 applies only at the budget boundary. Until then, and wherever "code-verified"
  cannot close, the conjunction still ends in a stop. Without the veto audit (E1, item 2), gates whose blocks are
  mostly correct finishes stay hard.
- **P2. A control conflict by the project's own definition.** AGENTS.md ("Child agents when strengths conflict")
  defines "two mechanisms deciding the next action" as a control conflict that calls for a child agent, not a graft.
  - The relaxation analysis keeps X0 as model planner and actor and only reorders.
  - The likeliest next live failure is an interaction between the `LivePlan` dirty-plan states and the new code
    tasks. Today's 0 of 60 is already such an interaction: the code finish waits on a model patch.
  - E2's plan-and-execute form resolves this with one controller and keeps X0's identity.
- **P3. RC-C is open, and it covers 30% of qualifying.** The 9 cheapest goals carry it. Under E1 it needs no
  exception to AGENTS.md:585: the ordered-scan certificate becomes a stopping signal, and the fallback buys the best
  observed candidate instead of stopping.
- **P4. Acceptance on development data.** One paid replica run (D10) on 30 tasks has a standard deviation of about
  0.09. It cannot separate 0.55 from 0.65. There is also no invariance gate for the race-48 normaliser.
- **P5. Race-specific gaps.**
  - The code finish refuses baskets of several items (`agent.py:7103`).
  - The spend constant is still $2/30 (`agent.py:3108`).
  - Race episodes run to 128 steps.
- **P6. Size.** 91 KB of headroom against ranks 1–5 plus the normaliser. Without removal first, the package will reach
  the limit, or the new code will be squeezed into the old paths.

## 4. X2

- **What was right: E2.** Code chooses every action. It ran at 5.9 calls per episode and cost $0.04 for a 30-task
  run, with no regex.
- **What was wrong: E1 and E4.**
  - R7/R8 coverage authority and the multi-valued `same` rule are E1. With them, X2 cannot reach 0.55 in this world.
  - The run-9 wrong order is E4.
- **The split put the strengths on opposite sides.** X0 holds the dialogue, the duty ledger and membership. X2 holds
  the economical control. Both carry E1.

X2 v4 scored 16/30 (0.533) at about 2% of the run cap, with E1 still in place. X0 scored 0/60 at 96%. The evidence
therefore favours removing E1 from a code-controlled core over adding code control to X0.

Whether that core is X0 rebuilt in plan-and-execute form or X2 revived is a decision on D15 (section 6).

## 5. Recommended order and acceptance

The order is ranked by race effect, with qualifying as a must-pass gate.

| Step | Work | Cost | Gate |
|---:|---|---|---|
| 1 | **E1 veto audit** on the existing R19 census and graded real output. Demote each gate whose blocks are mostly correct finishes. Write the decision rule. | No paid call | Each hard veto passes the audit. |
| 2 | **E2 single controller:** plan-and-execute, the budget plan at $5/90, and a code-only finish for baskets of any size | Build | Fault injection: the finish happens with every model call failing. Spend at most 60% of the share on 40–128 steps. |
| 3 | **E3 boundary and the metamorphic gate** | Build | 100% identical decisions under the transforms. |
| 4 | **E4 coverage check and one commit-point reading** | At most one call per episode | Zero requirement-violating orders on run 9 and the adversarial corpus. |
| 5 | **E5 sealed acceptance** on the released race-48 and race-49 episodes, and in the practice world if approved | About $2 per engine in the practice world | See below |

Sealed acceptance targets:

- **Qualifying form:** a score of at least 0.70; a finish rate of at least 95% where a candidate that no veto excludes
  exists; zero requirement-violating orders; zero wrong declines.
- **Race form:**
  - process misses below 33.5% and wrong declines below 23.6% (VENUS v10's levels);
  - a confused-shopper pass rate above the field's 5 of 105;
  - spend at most 60% of the race share.

## 6. Decisions that need the user

- **U1. The decision rule (E1).** Replace "prove, else stop" with the expected-score rule under audited hard vetoes.
  D13 is a partial form of it. The full form changes the wording of the X0 backstop in AGENTS.md.
- **U2. The control conflict (E2 and P2).** Choose one:
  - (a) X0 is rebuilt as plan-and-execute: one controller, and X0's identity kept.
  - (b) D15 is reversed, and X2's code control becomes the core. It carries X0's ledger, membership and dialogue,
    re-implemented under the child-agent rules.

  Grafting code tasks onto the model actor, as the plan now does, is the option this review advises against.
- **U3. RC-C as a stopping signal (P3).** This form needs no exception to AGENTS.md:585, but it changes how R8 is used.
- **U4. Sealed evaluation in the practice world (E5).** It needs Docker and about $2 per engine.
