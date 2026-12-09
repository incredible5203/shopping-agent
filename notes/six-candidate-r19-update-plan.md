# R19 update plan: real output first, X family (consolidated)

**Status: confirmed by the user on December 8, 2026, and consolidated on the
same day at the user's instruction.** The consolidation:

- carries the X-family focus;
- adds the work detail for X1 and the new child X2, and X0's size budget;
- adds the mixed-world robustness check (section 2).

This document replaces the earlier confirmed text (`63dd7d52`) and its
amendments. Those versions remain in Git. **Wesley implements and builds**
([workflow](submission-review-workflow.md)). Kevin, Wesley and Anthony review
the frozen build in their own review sessions.

The inputs were:

- Wesley's [R19 proposal](six-candidate-r19-proposal.md);
- the [R18 remediation record](six-candidate-r18-remediation.md);
- the [R18 paid evaluation](submissions/r18-paid-eval-2026-12-08/README.md);
- the standing rules in [AGENTS.md](../AGENTS.md), in particular "Standing
  build instructions" and "X-family focus, child agents and hotkeys".

## 0. Binding requirements

Only the user can waive, narrow or defer these.

1. **Real output first.** The primary acceptance is completion on real model
   output: paid runs of public goals, and offline replay of every recorded
   real response with no scripted repair.
2. **Keep the current strengths** (section 3).
3. **Earlier detection.** The standing instruction applies in full (section 6).
4. **Duplicate (similarity) rules for the X family.**
   - **Pairs:** X0-X1, X0-X2 and X1-X2, plus each X agent against every fork.
   - The pre-check fails on any identical normalised function new in any pair,
     and on shared long text or prompt paragraphs.
   - A child redesigns the structure it shares with its parent and siblings.
   - Before any submission, check against the versions already submitted on
     other hotkeys.
5. **Carried invariants.**
   - Source-owned backstops (R18 section 1).
   - One contract, a native mechanism per engine (R18 section 9).
   - Approved models and non-thinking controls, pins, the Sonnet cap of 2500
     and the per-episode spend guard.
   - X1's protected limit of four independently checked choices, and X2's
     own work bound.
   - No product-kind ontology, and no task, race or validator identity.
6. **S and M are frozen.** S0, S1, M0 and M1 have no packages, builds, reviews
   or gates. Their strengths are re-implemented in X agents, never copied.

## 1. Starting point

**Paid real-output results of December 8** (verified against the records):

| Engine | Bytes evaluated | Goals | Correct | World action | Wrong orders | Projected run cost |
|---|---|---:|---:|---:|---:|---:|
| X0 v23 | `da7b2308` | 30 | 3 | 27 | 0 | $1.14 |
| X0 v22 | checkpoint 1 | 10 | 1 | 8 | 0 | — |
| X1 v21 | `332f09d9` | 10 | 0 | 0 | 0 | — |

**Starting heads.** None is built, sealed or paid-evaluated.

| Agent | Head | Bytes | Offline on recorded real responses | Contents not yet gated |
|---|---|---:|---|---|
| X0, `hot3` | v24 `f2eeb389` | 750,602 | 5/30 on run 3, 6/10 on run 2 | v23: R1 (sees the carted line's current price before buying), R3 (an error record is never a field or a question), C4 (plural generic kind), shapes from run 2. v24: stock spellings, non-object coverage evidence, unevidenced restatements, its own identity question when the actor stalls, one guessed field rebound to the single observed field holding the value |
| X1, `hot4` | v21 `ebf712d2` | 417,102 | — | Cited interface repair; interface roles derived in code (a decline is never a purchase); bound store columns; one identity question; value and unit joined only for `eq`/`ne` |
| X2, `hot5` | new | — | — | — |

**Donors (frozen, not built).**

- S0 v27 (`7fca62ae`): 3/30 offline on run 5.
- M1 v25 (`f2eeb389`): 4/30 offline on run 4.

**Why offline overstated live results.** The replay harness served scripted
minimal repairs once a recording ended, and those repairs fixed exactly what
real models do not. S0 v26 scored 4/10 offline and 0/30 live.

**Measured causes** (R19 proposal, section 1):

- compile shapes the engines refuse;
- repairs that do not converge on Haiku (Haiku 4/30, Luna 26/29 on a cited
  placeholder kind);
- repair answers that arrive as patches;
- the dialogue budget spent before membership is confirmed;
- guessed fields and values;
- stalls after refused repeat reads.

Qualifying needs at least 0.55; the best measured result is 0.10.

## 2. Acceptance: real output first

Applies to every engine proposed for a hotkey.

**Primary: a paid 30-goal run** with:

- at least **0.65 correct** (20/30);
- **0 wrong orders and 0 wrong declines**;
- a projected run cost of at most **$1.50**;
- 0 errors and 0 watchdog expiries.

**Mixed-world robustness (added December 8).** A race may draw its tasks from
several worlds, each with its own tools, search index and step limit (ORO
runtime 4.1.0, composite deliveries). A paid run of 10 public goals in **one
batch across at least three world styles**, each task in its own world, must
reach at least 0.55 with 0 wrong orders. The styles are:

1. the R16 LiveWorld (released style; search and unit description variants);
2. `tests/r17_live_worlds.py` variants (renamed tools and fields; opaque and
   page-number paging; unit modes);
3. the search-mode worlds (all-words, id-ordered any-word union and ranked;
   fact-indexed; reach and unread words), adopted from
   [the fork-track draft](six-candidate-claims-follow-on/search-worlds/README.md)
   into `tests/`.

The per-task assignment of styles and variants is fixed by seed and frozen
with the acceptance. The same mixed set also runs offline in every pre-check,
with honest scripted responders.

**Offline real-output gate.**

- **Inputs:** every recorded real response (R17 runs 1-3, R18 runs 1-5, and
  every R19 paid run as it lands).
- **No scripted repair.** A call whose recording has run out counts as "no
  recording" and is reported separately.
- **Reported per engine:** first-stage acceptance, first world action,
  completion, wrong orders and wrong declines.

## 3. Strength gates, every release

| Strength | Gate |
|---|---|
| Zero wrong orders | 0 wrong orders and 0 wrong declines in every paid run, every unsafe scan and every adversarial corpus |
| Source-owned backstops | None removed or loosened. A relaxed shape check keeps its meaning check: a value not in its quote is refused |
| Run-cost bound | Projected run cost at most $1.50 per submitted engine. The per-episode spend guard stays |
| Safe stops on adversarial input | Kevin's tampered values and the M18-1 and X18-1 families; Anthony's twins (including S-R5, M-R2, M-R9 and M-R11); Wesley's 154 dishonest-label and 104 value-naming replies. All keep zero wrong orders, with honest controls finishing |
| Search and final decision | No lost completion in the paired gates without a recorded contract reason |
| Distinct native mechanisms | The section 0.4 rules |
| Bounded execution | 0 errors and 0 watchdog expiries in paid runs |

## 4. Work packages

**Common packages.** Each engine implements them in its own mechanism.

| # | Package |
|---|---|
| P1 | **Converging repair routing (D1).** Send the cited repair to Luna after Haiku's own cited repair fails. Include the previous output and the exact cited path. Diff-check that only cited fields changed, and accept a patch or an echoed envelope as a patch. Choose Haiku-first or Luna-first compile per engine by measurement. |
| P2 | **Real shapes accepted as shapes.** Take completeness from code-side span ownership. Narrative and joining fragments are owned when they carry no binding cue. Fold stock, objective, limit and decline-rule spellings onto the source's meaning. Treat empty slots as unbound. Meaning checks stay. |
| P3 | **Decisive questions (D2 opened the scheduler for X0).** Never ask about a field every candidate shares. Name up to three candidates in one identity question. Approval and decisive membership questions come before optional ones. |
| P4 | **Code-owned next step after a stall.** After a refused repeat read, open the next unopened candidate, ask the decisive question, or carry a verified candidate to the cart, under the normal guards. |
| P5 | **Harness honesty.** Label every scripted repair and never count it as real acceptance. Run the fixture feasibility check before the freeze. |

**Search and final decision.** For each engine, A.4 and D.1-D.5 (R18 section
6, as amended by the R18 reviews) land after that engine passes the offline
real-output gate.

### 4.1 X0, dialogue and evidence orchestrator (`hot3`)

**Keep:**

- the observed-field dialogue direction;
- zero wrong orders on all 16 adversarial planner variants;
- the run cost measured for v23 ($1.14).

**Packages:**

- **P1:** the cited repair goes to Luna inside the convergent `guard_feedback`
  loop. Lock unchanged sections, and move interpretation and repair off
  Sonnet as first choice.
- **P2:** close the remaining real-shape gaps that the offline gate measures
  after v24.
- **P3:** in the opened question scheduler, skip shared fields such as
  `options`, batch identity questions for up to three candidates, and count
  the actor's own and withdrawal messages against the three-message budget.
- **P4:** extend v24's stall fallback (identity question) to opening the next
  candidate and to carrying a verified candidate to the cart. Bound the
  repeated refusals.
- **P6:** give the v23 fixes for R1, R3 and C4 regression tests in the release
  chain. These are the above-cap purchase after a cart insertion, the tool
  error asked as a shopper question, and the plural generic kind.

**Size budget.**

- X0 is at 750,602 bytes, 149,398 below the limit. The R19 net growth
  allocation is **at most 60 KB**.
- If a package would take X0 above 880,000 bytes, or would compete with the
  planner for control, its strength goes to a new child (X3) under the child
  rule.

### 4.2 X1, compact transaction with the S strengths (`hot4`)

**Keep:**

- one model call per step;
- at most four independently checked choices;
- the per-step debt checklist;
- interface roles derived in code;
- its low cost, about $0.015 per successful episode at real prices.

**Re-implement the S strengths in X1's own structure.** Never copy S0 code or
prompts.

- **Decisive-proof economy.** For each item, derive the decisive set: the
  hard requirements that can separate candidates, plus the stated objective.
  Verify only that set, on opened current records of the exact SKU or variant.
  Then go straight to the commit path. Once the set is proven, make no
  optional reads and ask no optional questions.
- **Literal source precision.**
  - The budget's amount, operator and literal unit are owned from the source:
    "US cents" is not "USD", and "not a cent over" is inclusive.
  - Restore a superlative's global scope ("the cheapest one") even when the
    model marks it local.
  - Step and message limits are limits, not procedures.
- **Repair and shape forms proven in S0 v26/v27.**
  - Merge a repair patch, or an echoed envelope, into the previous goals
    before validation.
  - Take completeness from clause ownership.
  - Prove money debts in code.
  - Treat empty observe slots as unbound, so a declared price unit is used.
  - "&", "/" and "and" between two words of a source label are part of the
    label.

**Packages:**

- **P1:** the same cited-repair routing for X1's per-step turns. Accept a
  single object only. Reject loops and multi-object replies, then repair
  them.
- **P2:** the shapes measured on X1:
  - `budget_source` is a source id only and never rewrites currency;
  - map symbolic operators 1:1;
  - a canonical minimum-price objective; an unknown or omitted objective is a
    debt, never `none` (X18-1);
  - repair Haiku's echo of the input snapshot (`goals:null`, `profile:{}`).
- **P3:** filter the model's field choice in code (no shared fields), and keep
  one identity question naming up to three candidates.
- **P4:** `finishing_alternative` becomes the code-owned next step, including
  direct-purchase worlds without a cart.

**Size budget:** X1 is at 417,102 bytes. The R19 net growth allocation is
**at most 120 KB**, with the S strengths estimated at 60-90 KB.

**Extra acceptance:**

- Kevin's five semantic mislabels (S18-1) and Anthony's S-R5 twins (a lost
  procedure ledger) keep zero wrong orders in X1.
- The six correct conservative stops that Wesley recorded (W19) are not
  turned into wrong orders.

### 4.3 X2, new child with the M strengths (`hot5`)

**Role.** A general X-family agent: it runs every task. Its selection core is
a joint-basket frontier. It was split off because the frontier conflicts with
X0's size and planner control, and with X1's four-choice limit.

**Re-implement the M strengths from M1 v25's ideas.** Never copy its code or
prompts.

- **The frontier.**
  - A joint-basket search with **its own explicit work bound** (at most
    20,000 expansions per decision, recorded) and sound lower bounds.
  - Unknown support stays unknown.
  - At exhaustion, unknown is retained rather than turned into a purchase or
    a decline.
- **Joint constraints:** shared stock and quantity, same-seller requirements,
  and vouchers.
- **Ordered fallback tiers,** and a selected-offer loss that activates only
  the authorised replacement.
- **Objectives:** minimum payable, lexicographic order, and Pareto dominance
  where requested.
- **Money and exclusions.**
  - The money-interval grammar matches what the budget path accepts.
  - A "different" label never passes an exclusion when the observed value and
    the literal contain each other's words. This was M1 v24's wrong-order fix.
- **Paths:** rows, attribute and cart paths are learned from observations
  after the model is asked. The Luna fallback carries the citation and the
  previous output.

**Structural design first.**

- Before any code, write and review X2's module layout, control loop and data
  model. It is a frontier-centred event loop, distinct from X0's planner-guard
  loop and X1's menu workflow.
- Every common part X2 needs is written in X2's own structure: tool discovery,
  transport, the backstops, the procedure ledger, repair and finishing.
- Prompts are written fresh.

**Budgets and gates.**

- Size target **at most 600,000 bytes**, leaving room for later work.
- Cost target **at most $1.50 per run**, aiming at $0.50. M1 measured about
  $0.17.
- Acceptance includes the M-review adversarial cases (M18-1 dropped budget,
  M18-2 tampered values, M-R2 missing cart requirement, M-R9 fixed arguments,
  M-R11 decline labelled as purchase) together with all 30 single-item public
  goals.
- The first package ends with the pre-check and a 10-goal paid run.

## 5. Order of work, with paid runs inside the loop

1. **Before any source edit** (section 6, items 1-3):
   - conflict forecast;
   - fixture feasibility check;
   - the pre-check command written for the X set;
   - offline real-output gate frozen;
   - mixed-world robustness set built and frozen;
   - X2 design document.
2. **Baseline paid run:** X0 v24 and X1 v21, 30 goals each. Their responses
   join the offline gate at once.
3. **Packages in parallel, in isolated scratch trees.** X0 and X1 run their
   packages while X2 goes from design to its first package. Every package
   follows the same loop:
   1. change;
   2. pre-check (about 20 minutes);
   3. 10-goal paid run;
   4. add the responses to the offline gate.
4. **Early paired run per engine,** once its pre-check is clean.
5. **Release chain.** It confirms; it should not discover.
6. **Per-engine freeze (D5). In parallel:**
   - the 30-goal paid acceptance;
   - the mixed-world 10-goal robustness run;
   - the three reviews.
7. **Submission.** The user decides. The user registers `hot4` (X1) and `hot5`
   (X2) when each is ready; `hot3` (X0) is registered.

## 6. Workflow time-reduction rules (binding guidelines)

These are the standing instruction, applied to the X set:

1. **Conflict forecast at confirmation.** List the existing tests that assert
   contracts this plan changes, and send them to the independent adjudicator
   at once.
2. **Fixture feasibility check before the freeze.** Recorded bodies are served
   to the model the plan routes the call to. Each world matches its recorded
   tools. The oracle distinguishes a bounded repair from as-is acceptance.
3. **Fast pre-check after every engine change** (about 20 minutes). One
   command, which runs:
   1. the whole `tests/` directory in shards;
   2. the development matrix against the bound control;
   3. an honest offline run of every X engine on the 30 public goals and on
      the mixed-world set;
   4. the unsafe scan of the real-output corpus;
   5. the structure snapshot of X0-X1, X0-X2, X1-X2 and each X agent against
      the forks, failing on any new identical function.
4. **Early paired runs per engine.**
5. **Isolation.** One scratch tree per engine package and one coordinator.
   Long gates run detached, with a lock file.

R19 adds these working rules:

- a 10-goal paid run inside every package loop;
- reviews that overlap the final paid runs;
- per-engine release;
- **stop rule:** two packages in a row with no gain on the 10-goal runs move
  the effort to the next engine.

## 7. Budget, identities, size and records

- **Paid budget (D3).** A $30 hard limit for the cycle. The baseline run and
  the 10-goal package runs need no separate instruction. The 30-goal
  acceptance runs start on the user's instruction.
- **Identities.** X0 v25 and X1 v22. X2 starts at a new identity, version 1.
  Wesley sets X2's source path and artifact name to fit the build tools, for
  example a new child source under `implementations/mixed_adaptive/` and
  `miners/03_mixed_adaptive/agent_v2.py`. Builders and manifests cover the X
  set.
- **Size.** Strict UTF-8 below 900,000 bytes, measured after every package,
  against the allocations above.
- **Records.** The implementation goes to
  `notes/six-candidate-r19-remediation.md`, and the paid runs to
  `notes/submissions/r19-paid-eval-*/`. Keys are never recorded.

## 8. Decisions recorded

Confirmed by the user on December 8, 2026:

| # | Decision |
|---|---|
| D1 | When Haiku's cited repair fails, the repair goes to Luna. Compile order is chosen per engine by measurement. The spend guard and the Sonnet cap stay. |
| D2 | The protected question scheduler is opened for X0. Other engines change it only through their own mechanism when a measurement shows the need, with a recorded native-method delta. |
| D3 | $30 hard limit. The baseline and 10-goal runs are authorised within it; 30-goal acceptance runs start on instruction. |
| D4 | Acceptance: 0.65 on the 30 public goals, 0 wrong orders and at most $1.50 per run. The robustness check is the mixed-world run of section 2. |
| D5 | Per-engine release, with no gate removed. |
| D6 | Superseded by the X-family focus. |
| D7 | Added by the user on December 8, 2026, during the R19 preparation, on the conflict forecast's item C-1: P3 is a **priority, not a ban**. A field every candidate shares is never asked while an approval, membership or separating question still needs the message budget, and never from the reserves; it may be asked only from spare budget. This keeps X0's safety behaviour of declining when an unstated need rules out every candidate. |
| D8 | Added by the user on December 9, 2026, after the [over-restriction analysis](r19-overrestriction-analysis/README.md): X0 takes the analysis's class A and class B updates. For **X0 only**, the source-owned backstop rule is narrowed: the shape-level checks of class B (a value inside its own quote, the clause-ledger refusal and latch, overriding `requirements_complete:false`, prose around the JSON object, an unknown attribute blocking) may be relaxed. Zero wrong orders and declines on every corpus, the membership proof, the engine's attribute judgement against the model, the repeated-read refusal, the message reserves, and the budget, objective, quantity, procedure, argument and terminal-role backstops stay. |
| D9 | Added by the user on December 9, 2026: X1 stops for this cycle. X2 gets only the fix for its 0-row binding defect, then one paid check on the fixed 10 goals, and stops if it does not reach X0's level. |
| D10 | Added by the user on December 9, 2026 (about 01:40 UTC), amending D3 and D9: the paid judgement runs on the **30 public goals**, with no separate 10-goal stage, and is started at the point where no gate or build step still has to be repeated after it (engines integrated and their own gates green), so that no paid run or process is redone for lack of timing. |

**X-family decisions:**

- S and M are frozen.
- X0 keeps its dialogue direction, and X1 takes the S strengths.
- A strength that conflicts with an X agent's control, fixed policy or size
  goes into a child, whose shared structure is redesigned.
- R19 creates one child, X2, for the M strengths.
- **Hotkeys:**

  | Hotkey | Agent |
  |---|---|
  | `hot0`, `hot1`, `hot2` | Forks (separate track) |
  | `hot3` | X0 |
  | `hot4` | X1 |
  | `hot5` | X2 |
  | `hot6`, `hot7`, ... | Later X agents |

- **Similarity scope:** pairs of active X agents, plus each X agent against
  the forks.

**Added by the user at consolidation:**

- the mixed-world robustness check;
- the package detail for X1 and X2;
- the size allocations.
