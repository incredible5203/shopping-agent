# X0 rebuild plan: one controller, an expected-score decision rule, sealed acceptance (December 9, 2026)

Written by Wesley's builder session after the user approved U1-U4 of
[Kevin's essential-defects review](x-family-essential-defects-2026-12-09.md) (about 16:50 UTC). This plan supersedes
the control part of the [R20 X0 update plan](r20-x0-update-plan.md). That plan's D14 semantics, D18 membership,
race-48 normaliser and adaptive dialogue carry over unchanged. It follows the standing development guidelines: each
defect is the failing design assumption with its stage, and each change says why it removes the cause and how it is
checked.

## Decisions

| # | Decision (user, December 9, 2026) |
|---|---|
| D20 (U1) | **Decision rule.** "Prove, else stop" is replaced by the expected-score rule under audited hard vetoes, with a guaranteed finish (review E1). D13 and D14 become applications of this rule. The X0 backstop wording in AGENTS.md changes accordingly; the text is relayed to Kevin. |
| D21 (U2, option a) | **One controller.** X0 is rebuilt in plan-and-execute form, keeping X0's identity (review E2). Grafting code tasks onto the model actor, as v34 does, is not continued as the design. |
| D22 (U3) | **RC-C as a stopping signal.** A declared result order (the qualifying `find_goods` description says "cheapest first") is used only where the world's contract declares it, and only as a stopping signal for search. It never becomes a purchase condition. No global-optimality claim is made, so AGENTS.md:585 is respected. |
| D23 (U4) | **Sealed evaluation in ORO's practice world** is approved when a build is ready, at about $2 per engine. With the review's E5, acceptance moves to data the team did not write, with a target of at least 0.70. |

## What carries over from v34 (`eaffcfad…`, 846,025 bytes)

These are self-contained, each with its own tests:
- the E3 record normaliser (`_record_*`, one call in `observe`);
- D14 attribute semantics (`semantic_assessment` and its helpers);
- D18 category membership (`category_member`, one call in `DecisionEvidence.member`);
- the adaptive dialogue (pacing as a duty, and a re-ask after confusion).

v34 itself completes its gates and is kept as a version. It is a **fallback candidate** for the next qualifying
window, if it passes sealed acceptance before the rebuild does. It does not count as the design.

## The rebuild, by defect

### E2 and P2/P5: one controller

- **Plan-and-execute.**
  - At an interpretation event the model returns an ordered plan with its own invalidation conditions: queries,
    candidates to open, questions with their properties, and duties with their timing.
  - The interpretation events are the request, each shopper reply, an observation the plan did not predict, and a
    candidate whose meaning code cannot settle.
  - Code executes the plan step by step and calls the model again only when an invalidation condition fires.
- **A run-level budget plan.** Before the first step, the share of $5/90 per episode in both phases is converted into
  a call allowance, using the measured cost per call. Reserves are held for reading replies and for the commit-point
  reading (E4).
- **A code-only finish for baskets of any size.**
  - Commit and decline read only code state: cart lines, the ledger, vetoes and the ranking.
  - No dirty flag waits on a model patch.
  - If a commit fails, the next candidate is tried.
  - `LivePlan`'s model-patch dirty states are removed from the finish path, not worked around.
- **Removal first.** The model actor's per-step loop and the guard paths that exist only to police it are removed in
  the same package. The size stays under the builder's 900,000-byte preflight (D16), with the release artifact under
  1,000,000 bytes.

### E1: the decision rule (D20)

1. **Hard vetoes.** Only conditions that make an order score 0 and that the listing itself evidences:
   - out of category (D18);
   - a stated requirement contradicted by the listing's own key and value (D14);
   - over budget, wrong quantity or out of stock;
   - a due procedure duty not done (the ledger).
2. **The veto audit.** It runs before coding the rule, with no paid call, on the R19 census (26 ablation variants)
   and on graded real output: the replica's labelled orders, 4,453 episodes. A veto stays hard only if the finishes
   it blocks are mostly ones that would have scored 0. Every other check becomes a ranking signal.
3. **Ranking signals.** Coverage completeness, the declared-order stopping signal (D22), and attributes that are
   unknown rather than contradicted.
4. **A stopping rule for search.** Keep reading while the expected gain of one more read exceeds its cost in steps
   and in the spend reserve. Stop at once where a declared-order certificate holds.
5. **A guaranteed finish.**
   - At the reserve point, buy the top-ranked candidate that no veto excludes.
   - Decline only when the vetoes exclude every candidate of the category read to its end.
   - Never stop while a candidate that no veto excludes exists.

### E3: a normalising boundary and an invariance gate

- v34's normaliser becomes the single boundary. Decision logic reads only canonical records. Tool roles come from the
  schema and the description.
- **A metamorphic gate.** For every corpus world, rename keys, tools and arguments, wrap observations, serialise
  records as text, and reorder rows and pages. The decisions must be identical before and after the transforms.

### E4: the specification against its source

- **A deterministic, negation-aware coverage check.** Every content clause of the request is owned by a compiled
  requirement or explicitly marked as not a requirement.
- **One independent reading at the commit point.** The chosen candidate is judged against the original request
  text. A disagreement ranks the candidate down and the next is tried; it never causes a stop.

### E5: acceptance on data the team did not write

- **Development data:** the qualifying replica (all 30 tasks, including the 60 analysed live episodes) and its
  variants.
- **Sealed acceptance data:**
  - ORO's practice world: 30 tasks with official grading, never used for patching (D23);
  - released race-48 and race-49 episodes, for the race-form checks that need no goal text: reading, pacing,
    confusion and spend.
- **Prediction before measurement.** Each change states its mechanism and predicted effect before it is run. A gain
  concentrated in the episodes that motivated a change marks it as fitted, and it is rejected.

**Acceptance targets.**

| Form | Targets |
|---|---|
| Qualifying | Score at least 0.70; finish rate at least 95% where a candidate that no veto excludes exists; zero requirement-violating orders; zero wrong declines |
| Race | Process misses below 33.5%; wrong declines below 23.6%; spend at most 60% of the race share; identical decisions under the metamorphic transforms |
| Fault injection | The finish happens with every model call failing |

## Order

| Step | Work | Who and when |
|---:|---|---|
| 1 | Veto audit (E1 item 2) and the decision-rule specification | Analysis agent; runs now, in parallel |
| 2 | Practice-world setup (Docker build of ORO's local runner on the verified pack) and the sealed-evaluation harness. No model call until an engine is run | Runs now, in parallel |
| 3 | v34 completes its gates, then its sealed evaluation in the practice world | Fallback candidate |
| 4 | The rebuild (v35): E2, then E1 with the audited vetoes, then the E3 gate and E4, removing old paths first | Builder, after v34 |
| 5 | Independent review, precheck, release gate, then sealed acceptance (practice world, paid, once) | |
| 6 | Submission decision by the user | |

## Audited decision rule (filled in from the veto audit, December 9, 2026)

The source is [r20-veto-audit/README.md](r20-veto-audit/README.md) (commit `d097c6ecf`): 3,292 real labelled orders
from 75 agents, the R19 census and released race episodes.

**Hard vetoes.** Only these six blocked no correct order on real data:

| Veto | Condition |
|---|---|
| V1 | Out of the requested store category (D18). An unresolved category never vetoes. |
| V2 | A stated requirement contradicted, in the audited form. Every value the listing gives for the property is collected: merged key spellings, held lists and variant lists. The requirement is contradicted only if every value is comparable and differs. Word forms and stems do not count as a difference, and a missing key is unknown. |
| V3 | Over budget, inclusive. A bare listing price is read in the request's money unit; only an explicitly stated conflicting unit makes the price unknown. This also fixes S7: the qualifying tools declare no price unit, and v33 refused every cart insertion. |
| V4 | Wrong quantity or lines. |
| V5 | Out of stock. |
| V6 | A due duty not done. It is a precondition: do the duty, then finish. It never causes a stop. |

**Ranking order.**
1. Fewer requirements without positive evidence (unverifiable clauses drop out).
2. More of the unknown values written in the listing's own text.
3. Category member before unresolved.
4. The declared objective, price ascending for cheapest goals.
5. Tie-breaks.

An E4 disagreement only ranks a candidate down. Evidence before price measured 3,373 correct against 3,081 for price
first.

**Stopping rule.** Read while the best read still fits above the finish reserve and the call reserve. Stop when the
top candidate fits on evidence and either there is no ranking objective or the declared-order certificate holds
(D22: declared order only, never a purchase condition).

**Guaranteed finish.** At the reserve point, buy the top unvetoed candidate, and try the next one on any refusal.
No model call is needed. Never stop while an unvetoed candidate exists.

**Baskets.** Each item is ranked in its own category. V3, V4 and V6 apply to the whole basket. There is no
single-item restriction.

**Demoted or removed:**
- as ranking or stopping signals: R8 optimality, unknown requirements, the kind fold, and D14's clause that a
  variant list counts only when the variant is chosen (S3: 191 correct against 3 wrong blocked; relayed to Kevin);
- as finish blocks, removed: latches, reserves and the dirty plan.

**Pending user decision: the decline condition.**
- D20's literal form declines only when every candidate of a category read to its end is vetoed. It permits 51 of
  240 correct declines, because unknown candidates always remain.
- **The proposed extension.** At the reserve point, decline when:
  - the request allows "nothing found";
  - no read candidate fits on evidence; and
  - no live candidate states every verifiable requested value.
- It permits 229 of 240 correct declines and turns 9 of 2,631 correct orders into declines.
- Applied at each real episode's decision point:

  | | Score |
  |---|---:|
  | The agents themselves | 0.720 |
  | D20 literal | 0.779 |
  | With the extension | 0.848 |

- **Thin spots:**
  - the extension was fitted after seeing qualifying declines;
  - race declines are rarely correct (27 of 1,622);
  - stock has no graded evidence;
  - budget and quantity rest on few orders.

  All of these need sealed confirmation.
