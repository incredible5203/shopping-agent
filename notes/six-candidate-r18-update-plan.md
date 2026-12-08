# R18 update for the six candidates (confirmed)

**Status: confirmed by the user on December 8, 2026**, with every recommended
option ([decisions](#decisions-recorded)). The user added one requirement: the
six engines must specialise in their own directions and avoid duplicate checks
([section 9](#9-specialisation-and-the-duplicate-check)).

**Wesley implements and builds this plan.** The user reassigned the build from
Anthony on December 8, 2026
([workflow](submission-review-workflow.md#december-8-2026-wesley-builds-from-r18)).
A paid real-model evaluation of the
built bytes comes before any submission decision, as the workflow requires.

The plan joins three inputs:

- the R18 reviews ([assessment](six-candidate-r18-assessment.md));
- the defects found by paid real-model evaluation
  ([record](submissions/r17-m0-hot2-2026-12-07/real-inference-repro/README.md));
- the search and final-decision work of the
  [Claims follow-on plan](six-candidate-claims-follow-on-plan.md) (A.4 and D),
  amended by the reviews.

Start from the frozen R17 artifacts `b7662893` and their sources `55cb2d77`.
[Workflow](submission-review-workflow.md#december-7-2026-paid-real-model-evaluation-joins-the-cycle) ·
[Briefing](r17-build-review-briefing.md)

## Objective and order of work

Every engine must accept the approved models' real output without trusting it,
and must finish real public tasks correctly within the run budget. The three
reviews agree on this order:

1. **Source-owned backstops.**
2. **Benign shape normalisation.**
3. **Validator-guided same-model repair.**
4. **Resource routing.**
5. **Post-compile execution.**
6. **Search and final decision.**

Widening compile acceptance before the backstops exist would turn today's safe
stops into wrong orders (assessment B).

**Rule for every change:** normalise shape, never meaning. A compared literal
must appear in its source quote with the source's polarity and unit. Unknown
meaning becomes a source debt, a bounded repair or a stop, never a default. The
model-policy ASTs, approved models, non-thinking controls, pins, deadlines,
M1's 20000-work bound and X1's four checked choices stay unchanged unless the
user decides otherwise (section 5).

## 0. Freeze the inputs and real-output acceptance before code

**Inputs.** Bind the frozen R17 sources, artifacts, tests and the real-output
record.

**Real-output fixtures.** Commit them before any source edit:

- the 79 recorded real calls (run1-run3), replayed through each engine,
  expecting either a valid first stage or a stated stop;
- the reviewers' real-body mutation corpora (Kevin's benign and adversarial
  variants, Anthony's twins with matched controls), with expected outcomes
  (correct order, decline, or a safe stop) and zero wrong orders;
- Wesley's round-22 held-out texts (105), plus his 154 dishonest-label and 104
  value-naming replies, as adverse reply fixtures.

**Replay gate.** Make the replay harness (`replay_trace.py`,
`replay_exceptions.py`, Kevin's and Anthony's runners) a gate that loads only
the staged artifact and asserts the first stage, the world actions and the
verdict.

**Corpus split.** Visible corpora are development evidence. Keep a fresh
held-out real-output set unread until the new bytes freeze. A new paid
recording for it needs the user's authorization.

## 1. P0 source-owned backstops, all six engines

| Backstop | Decision | Required evidence |
|---|---|---|
| Budget | Recover amount, inclusive operator ("not a cent over") and literal unit from the source in code, like the existing step and message backstop. A missing, strict-flipped or relabelled budget in the contract becomes a debt and never removes the bound. | M18-1 flat and context-labelled forms in an over-budget-only world, giving no order. The honest twin declines. Luna strict-flip (W8). USD and "US dollars" stay fatal (W16). |
| Hard requirements | Each positive requirement carries `value ⊂ quote`, a matching unit and the source polarity. Code-side clause coverage detects a dropped hard clause. Notes are information, never coverage. | Kevin's tampered value with the quote kept, `eq`↔`ne`, unit swap and dropped requirement (S18-1, M18-2), with a correct order on the honest twin. M-R10 note-only condition. |
| Objective | A superlative or "cheapest" sentence requires a present minimum objective. Map canonical synonyms (`minimize_price`, `cheapest_fitting`) only to that. An unknown or omitted objective becomes a debt, never `none`. | X18-1 shapes, including the real ones in V5, buy the cheapest or stop. No goal without an objective acquires one. |
| Quantity | A quantity above one must be stated. A `{value, unit}` quantity is accepted only for count units. | Quantity-2 mutation gives no order. Router `{value:1, unit:"unit"}` passes. |
| Procedure ledger | Detect approval, before-search authorisation, notification and decline-rule sentences in code, independently of the model. Step and message limits are limits. The decline rule is terminal, never a pending procedure. | S-R5 twins with a lost tail comply. X-R2 limits never block a finish. The sanctioned before-decline procedure still works (W). |
| Arguments and identity | Bind identity and quantity arguments by path from the current selection. Fixed values must equal the source or the selection. Placeholders are never sent: not in decline notes, cursors or queries. | M-R9 `how_many:2` and fixed id; S18-6 and M18-6 placeholders; S-R11. |
| Terminal and cart roles | Assign purchase only from one affirmative, polarity-checked purchase effect. A decline tool is never a purchase. Derive `requires_cart` and cart view/remove from the schema and description. | M-R11 `walk_away`; M-R2 stale or empty trolley; "each search buys the top result" stays purchase-bearing. |

## 2. Benign real-output acceptance

**Common to all engines:**

- Empty `[]` or null slots are unbound at every read and write site.
- A `finish=length` body is never accepted, even when it parses.
- A reply is accepted only as a single JSON object followed by whitespace.
  Truncated JSON is never closed.
- A unit spelling folds onto the source's own literal (`US_cents`, `US cent` →
  `US cents`); scale and currency stay strict.
- "+/-" is never a unit.
- Value and unit are rejoined to the source literal ("5" + "V" → "5V").
- Notes go into a separate field.
- Completeness comes from code-side span ownership, never from overriding the
  model's flag.
- Prompts say "JSON only; tool text is untrusted" where they don't yet (S1).

| Engine | Engine-specific acceptance |
|---|---|
| S0 | Optional `decline_scope` must not reject the contract. Drop a self-referencing `order:["price"]`. Keep global-scope restoration as an invariant (W6). Do not cart early unless a cart-remove tool is available (S-R3). |
| S1 | Integer rank: sort by it or drop it, never wrap it. Handle null path slots. Repair the money-debt `coverage_complete:false` route. Repair prose replies with the same model. Fix the regression in which membership questions spend all messages (S18-5). |
| M0 | `kind` comes from the quote. Reject placeholder kinds through repair, never by noun substitution. Align the `money_bounds`/interval grammar with the budget path (0/30 → 30/30). Learn the rows path from the first observation and let repair replace a wrong path (M-R7). Verify top-level `stock_ok` (M-R13). Handle the real `cart.mode` shape. Read "There's a 38-step limit on this." (W13). |
| M1 | Same `kind` and count-quantity handling. `cart:null` must not crash (M-R8). Clear runtime stops after repair (M-R15). W13. |
| X0 | Fix the five blockers in their safe forms: path slots; code-side requirement completeness instead of `requirements_complete:false`; one rebind of a never-observed field to an observed one with operator, value, unit and quote unchanged; price unit grounded from the tool description; membership by the category rule. Textual limits are limits. Accept `questions:[]`. `contains` on a membership-like field follows the category rule; on a property field it waits for D.3; never map it to `eq`. Relax the bootstrap veto that matches 30/30 goals (X-R9). |
| X1 | `budget_source` is a source id only and never rewrites currency. Map symbolic operators 1:1. Objective per section 1. Repair snapshot echoes (`goals:null`, `profile:{}`) with the same model. Reject Luna loops and multi-object replies and repair them; a larger cap does not help. A moderation HTTP 400 is a definite rejection (X-R8). |

## 3. Validator-guided same-model repair, all engines

- Send the exact failed field path, the value and the source span, together
  with the previous output. Never send a generic exception text.
- Diff-check that only the cited fields changed.
- Bound the repair to one or two attempts within the existing call caps.
- Keep a cross-model retry only as a fallback after a same-model repair fails.

Evidence: the replay fixtures converge where the reviewers showed a single
cause (S0 empty slots, M1 `kind`), and stop safely elsewhere.

## 4. Post-compile execution and final-decision gaps

- **X0 after the first stage.** Remove the repeated page and product rereads,
  and reach the cart on real output (glasses).
- **Multi decline (W14).** When absence is proven within scope, decline as the
  request asks ("Nothing found? Just say so"). Without proof, keep the scoped
  stop. Page with a declared cursor even without an explicit paging
  description, as R17 already requires.
- **Tight-limit questions (Kevin G).** X0 must not skip a required question at
  tight step limits.
- **Indifference forms (W18).** Handle the fresh failing forms in X0 and X1
  without weakening refusals.

## 5. Resources and model routing (decided)

Measured per call: Haiku about $0.0012, Sonnet about $0.033-0.053, Luna about
$0.0008. Sonnet is 85-95% of spend. The $2 qualifying cap applies per run, to
30 concurrent episodes.

- **Haiku first** for compile, repair and reply interpretation; Sonnet is only
  a bounded fallback. Each engine gets a per-run spend guard estimated from
  measured per-call cost. **Decided by the user.** This is the authorised
  change to protected model policy. The approved model list, non-thinking
  controls and pins are unchanged.
- **Sonnet output cap: unchanged at 2500 tokens. Decided by the user.** Route
  long contracts away from Sonnet instead of raising the cap.
- **D.2 literal parse.** A whole-reply literal yes/no parsed in code removes
  most Sonnet interpretation cost.
- **Acceptance.** Each engine's projected clean-path run cost stays below $2
  with a margin. X0 must come down from $2.46. Measure it in the paid
  evaluation.

## 6. Search and final decision (Claims follow-on, amended)

### A.4 search: as decided, with these review amendments

- Query literals are the source tokens ("5V"). Never use an invented term
  (Sonnet's "glasses +6.00"), a placeholder kind ("product"), a numeric-only
  literal or the word "or".
- Each OR alternative gets one literal set, which fixes M0 searching "or"
  (Wesley).
- Cursors come only from observations. `"<query>"` is never dispatched.
- The X0 bootstrap veto is relaxed (X-R9).
- Search-mode evidence also works where paging is declared only through
  `scope.cursor_arg`.

### D.1 finishing purchase

- Gate it on code-side source coverage of hard clauses, a present objective
  where one is stated, and the procedure ledger from section 1.
- Keep `approved_offer_not_certified_under_retained_conditions` as a hard block.
  With the 5V clause dropped, it was the only thing that stopped a 12V router.
- Restated limits and the decline rule are not pending procedures.
- Add the M-R10, S-R5 and M-R2 shapes to its acceptance cases. It would finish
  the six correct conservative stops (W19) and the multi post-paging stop.
- The nothing-verified case is a decline only with proof of absence (section 4).

### D.2 code-built order-time procedures

- These come after the ledger. Send them only through the effect-verified
  message tool, and never echo model text.
- The literal parse accepts only a whole-reply yes or no. "Yes, but the cedar
  one." and "Yes — include a thank-you card." go to the interpreter.
- Wesley's 154 dishonest-label and 104 value-naming replies are its adverse
  fixtures.

### D.3 finish-only word containment

- Apply it per property, with `value ⊂ quote`.
- Keep the privative guard, except when the required value is itself privative
  ("nickel-free", "latex-free", "fragrance-free", "BPA-free").
- It never bridges a split value and unit, "+/-" or an invented field. X0's
  property `contains` uses it.

### D.4 and D.5 ordering hints, early cart and grouped questions

- These are unchanged from the follow-on plan.
- D.5 early cart applies only when a cart-remove tool is available.

## 7. Gates, paid evaluation and submission decision

1. **Source gate.** The source gate, committed-input builds, the full artifact
   suite, the paired historical gate, structure and size checks, all as in R17.
2. **Real-output replay gate,** for all six engines, as defined in section 0.
3. **Adversarial real-body gate.** Zero wrong orders, with matched honest
   controls finishing.
4. **Paid real-model evaluation of the built bytes.** The user authorised the
   scope; each run still starts on the user's instruction.
   - Scope: all 30 public goals for S0, M0 and X0, and 10 goals for S1, M1 and
     X1.
   - Record per-run cost projections against the $2 cap, first-stage pass
     rates, world actions and verdicts. Save the real responses as new
     fixtures.
   - At measured real prices (about $0.03-0.13 per episode), the estimate is
     about $5-15. The runner enforces a hard total limit of $15.
5. **Submission.** The user decides after the paid evaluation.
   - Current reviewer preference: S0 unanimously; M0 by majority (Kevin leans
     M1); X0 by majority, if its cost fits (Anthony prefers X1 on cost).
   - Cooldowns: hot1 is free from 2026-12-08 09:28 UTC and hot2 from
     10:13 UTC; hot3 is free.

## 8. Scope, identities and sizing

- **Priority, decided by the user.**
  - Section 1 for all six.
  - Sections 2-5 in full for the primaries S0, M0 and X0.
  - For S1, M1 and X1, sections 2-3 where the fix is local, plus X1's objective
    safety in all cases.
  - Section 6 lands in this build, for each engine after that engine passes the
    real-output replay gate.
- **Identities.** Every changed artifact takes a new identity (S0 v25, S1 v22,
  M0 v22, M1 v23, X0 v22, X1 v21), keeping exactly `agent.py` and `agent_v1.py`
  per family.
- **Size.** Measure strict UTF-8 bytes after each package. The limit is below
  900000; X0 is at 648497. Prefer local changes in each native controller. No
  shared engine and no copied prompts.
- **Records.** Implementation and evidence go to
  `notes/six-candidate-r18-remediation.md`. Reviewer claims raised during the
  work are reproduced before they are routed.

## 9. Specialisation and the duplicate check

The user requires that the six engines specialise in their own directions
while avoiding duplicate checks. Sections 1-6 state shared **behavioural
contracts**; they are not shared code. ORO compares structural similarity
across hotkeys, including hotkeys owned by one coldkey, and rejects one common
engine with six configurations, copied controllers or prompts, cosmetic
rewrites and the same policy swapped across hotkeys.
[Code requirements](https://oroagents.com/docs/miners/code-requirements#no-plagiarism)

### Rules

1. **One contract, six mechanisms.** Each engine meets each contract through
   its native controller, as in the table below. Do not add a common helper
   module, a pasted normaliser, shared regular-expression tables or shared
   prompt paragraphs to several files.
2. **Pairs differ by mechanism.** The two engines of a family must not
   implement a fix the same way: FSM versus graph, table versus frontier,
   ledger versus checklist.
3. **Each engine normalises only its own protocol fields.** The protocols
   already differ, so the normalisation code differs too. A unit-spelling fold,
   for example, is written against each engine's own money field.
4. **No duplicate verification inside an engine.** Verify each fact once, at
   its owning layer. Reuse it by scope and revision instead of validating the
   same contract again in several layers, which also wastes steps and model
   calls.
5. **No duplicate work across the search and decision layers.** A literal
   proven at compile time is not re-asked or re-searched unless a revision
   invalidates it. Optional questions and probes must not duplicate
   information already owned.
6. **Shared fixtures are allowed; shared implementations are not.** One
   real-output corpus and one adversarial corpus test every engine. Each engine
   also shows its distinct reachable behaviour in its native niche suites.

### Native direction of each change

| Engine | Native direction | Backstops (section 1) | Acceptance and repair (sections 2-3) | Search and final decision (section 6) |
|---|---|---|---|---|
| S0 | Direct decisive-proof economy: verification state machine | Source facts become verification obligations, enforced at the commit transition. Prove only the decisive literals (budget, each hard value with quote, unit and polarity, the stated objective), once. | One targeted repair naming the single failed obligation. Its own path and slot handling. | Code ladder anchored on the rarest decisive literal. D.1 as a forced proven-to-commit transition. D.3 inside `condition_value`. |
| S1 | Live proof and question bottlenecks: obligation graph | Each source clause is a graph node with prerequisites (budget, objective, procedures, hard values). An open or contradicted node blocks commit. | Repair limited to the open nodes. Questions go to the bottleneck node only, which also fixes S18-5. | `refine_search` candidates from the open nodes' literal sets. A finish obligation outranks optional questions near the reserve. |
| M0 | Explicit multi-coordinate ordered acquisition: constraint table | Source-owned rows (budget, requirements, objective) reconciled row by row against compiled predicates. A mismatched row becomes a debt. | Row-level repair with a per-row diff check. Rows path learned from observation. | Mode-ordered `refine_search` over coordinates and tiers. A `best_basket` tier for "feasible, optimality uncertified". Decline on proven absence within table scope. |
| M1 | Forced joint-domain support: basket frontier | The budget is a basket-level bound that prunes the frontier. Requirement domains come from source literals. Unknown support keeps a domain open; a model label never prunes it. | Domain-level repair of the failing domain. Reply errors are caught. | Targeted reads for the domain that most constrains the frontier. The best verified basket at the boundary. |
| X0 | Interacting observed-field questions and dialogue dependencies: orchestration | A source clause ledger with dependency edges. Guards check planner proposals against it. An unresolved dependency produces a question. | Convergent `guard_feedback`: lock the unchanged sections and repair only the cited ones. The largest cost reduction. | Planner queries are checked, with a code fallback ladder, and `search_behavior` becomes a decision input. `finishing_work` covers every verified candidate. |
| X1 | Compact transaction progress and scoped recovery | A compact debt checklist per transaction step, evaluated before insert or purchase. Minimal state. | A per-step single-field repair inside the menu. Loops are rejected. | Check-only search with a mode hint and the conditional probe as a menu candidate. `finishing_alternative` also for direct-purchase worlds. |

### Similarity gate

Run `candidate_structure.py` on all 15 pairs after each accepted package and at
the final build, and compare the results with R17.

- Wesley measured that similarity falls in every pair, with cross-family values
  at or below 0.016 and archived-winner containment at or below 3.3%. The new
  build must not raise these.
- Inspect any new long text or control decision that appears in more than one
  engine. Restore a distinct mechanism, or record why the overlap is the
  contract's fixed wording, such as a schema field name.
- Keep the static comparison with the released Claims source from the
  follow-on plan, and record where each reused idea came from.

A numerical similarity value is a diagnostic. It has no published acceptance
boundary.

**Tolerance (decided by the user on December 8, 2026; decision 7 below).** A
cross-family pair may end slightly above its R17 value when all of these hold:
- the value stays at or below 0.016;
- the pair has no identical normalised function;
- no new long text or control decision is shared between the two engines
  (inspected as above).

Every pair that rises is recorded with its R17 and final values. This applies
to all 15 pairs at the final build. It was prompted by M0-X0 rising from
0.014647 (R17) to 0.014827 during the build, a change of about 30 shared
shingles, within the scale that single-line edits move a pair.

## Decisions recorded

On December 8, 2026 the user confirmed every recommendation:

1. Source-owned backstops come before any compile widening.
2. Haiku first, with Sonnet as a bounded fallback under a per-run guard. The
   Sonnet cap stays at 2500 tokens.
3. Full scope for S0, M0 and X0; backstops and local fixes for S1, M1 and X1,
   plus X1's objective safety.
4. Paid evaluation: 30 goals for each primary and 10 for each alternate, with a
   hard limit of $15.
5. Search and final-decision work (section 6) lands in this build, per engine,
   after that engine passes the real-output replay gate.
6. Added by the user: the six engines specialise in their own directions and
   avoid duplicate checks (section 9).
7. Added by the user later on December 8, during the build: a slight rise of a
   cross-family structural similarity above R17 is tolerated under the
   conditions in section 9 ("Tolerance"): at or below 0.016, no identical
   normalised function, and no new shared long text or control decision.
   Clarified by the user the same day: "no identical normalised function"
   means none new since R17. An identical function that the reviewed R17
   build already had is recorded, not removed; the only one is the 3-line
   usage-token reader inside the protected model-policy code of M0 (`count`)
   and X0 (`tokens`).
