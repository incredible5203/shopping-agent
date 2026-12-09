# X2 rebuild plan: a code-controlled core without "prove, else stop" (draft, December 9, 2026)

Written by Wesley's builder session at the user's request. The request: if Kevin's X2 proposal is sound, plan X2's
update concretely. The proposal is in [x-family-essential-defects-2026-12-09.md](x-family-essential-defects-2026-12-09.md),
section 4 and U2 (b). This plan follows the standing development guidelines: each defect is the failing assumption
with its stage, and each change says why it removes the cause and how it is checked.

**Status: draft.** X2 is stopped by D15. Building this plan needs the user to reverse D15 for X2 as a second X line
on `hot5`, beside the X0 rebuild (D21). It also needs D20, D14, D18, D22 and D23 extended to X2 (section 1).

## 0. Is Kevin's X2 proposal sound? Yes, as a second line, with conditions

**What makes it sound.**
- **X2 already has the property X0's rebuild is after (review E2).**
  - Code chooses every action, and the model only reads text into typed facts (design 1.2).
  - Measured: 5.9 model calls per episode, about $0.04 per 30-task run, 2% of the run cap. X0 v33 used 32 calls,
    96% of the cap, and finished 0 of 60.
  - Spend does not grow with pages read. That suits the race share ($5/90) and race episodes of up to 128 steps.
- **It has its own race-relevant machinery,** written in its own structure:
  - a code Charter that reads money, limits, the stock clause, the decline rule and procedure sentences;
  - a `DutyLedger` with phases, reserves and code-built messages, for process requirements, the race's largest loss
    at 33.5%;
  - joint baskets for several items;
  - decisive questions.
- **What failed is the decision rule and the contract reading, not the control.** In R16, v4 scored 16/30 with E1 in
  place. On the replica it finished 0, because its role reader did not recognise the real buy and decline tools, a
  failure that comes before any decision. Both causes have general fixes (sections 2.1 and 2.3).
- **Two lines with distinct mechanisms are two independent bets.** X0 is the model planner with code execution; X2
  is code choosing every action. A world that defeats one design need not defeat the other. Their structural
  similarity is 0.0095, which the duplicate rules require to stay low.

**Conditions.**
- X2's own principle 4, "unknown never turns into an order or a decline", and its R7/R8 coverage authority must give
  way to the expected-score rule (D20). That changes X2's core, not one exception.
- Nothing is copied from X0 v34/v35 or from the forks. The normaliser, D14, D18 and the dialogue rules are written
  again in X2's own classes (`PathBook`, `Compare`, `Frontier`, `Questioner`, `DutyLedger`), and the precheck's
  duplicate check must pass.
- The acceptance is the same sealed acceptance as X0's (D23).

## 1. Decisions needed

| # | Decision |
|---|---|
| X2-a | Reverse D15: X2 resumes as the second X line on `hot5`. |
| X2-b | Extend D20 (the decision rule), D14 (attribute semantics), D18 (category membership), D22 (declared order as a stopping signal) and D23 (sealed acceptance at 0.70) to X2. |
| X2-c | Replace X2's design principle 4 and R7/R8: unknown cells rank candidates instead of blocking them, and a boundary finish applies to every aim, including minimum price. |

## 2. Root causes and changes (X2's own mechanism)

Ranked by expected race effect.

### 2.1 Contract roles (stage: understanding the tools). Assumption: tools announce their roles with familiar verbs

- **Evidence.**
  - On the replica, `Toolbox` refused `submit_purchase` ("turn bag into order; chat closes after this call.") as
    buy, and `decline` ("wrap up with no order; chat closes.") as decline, whatever the model answered.
  - It has no slot for the set-quantity cart's `verb_type` (`plus|discard`) argument.
  - Race worlds rename every tool and argument (16 tool names in race 48).
- **Root cause.** Roles come from a closed list of verb cues. A world that words its tools differently loses its
  terminal roles, and then no finish is possible at all.
- **Change.**
  - Assign roles from the schema's structure first:
    - an item id plus a count, or an enum argument whose values mean add and remove, marks a basket set;
    - no item arguments plus an ending effect marks a terminal tool;
    - a terminal tool that states no order is a decline;
    - a terminal tool that turns the basket into an order is a buy.
  - Use description words only as a second cue. When a role is still unassigned, ask the existing ROLES reading
    (design 5.1), with verbatim description words and code's polarity check.
  - Bind enum arguments by their declared values.
- **Why it removes the cause.** Roles become a property of the schema. A renamed or reworded tool keeps its role.
- **Check.** The metamorphic gate (2.3) with renamed contracts: the role assignment is identical across the
  replica's `renamed_contract` styles and the practice world's tools.

### 2.2 The decision rule (stages: choosing and finishing). Assumption: buy only on a certificate, else stop

- **Evidence.**
  - X2 cannot reach 0.55 in the qualifying world without crossing R7/R8, which need a complete page chain and
    authority wording before a cheapest purchase, and the rule that a multi-valued field never passes `same`
    (R20 relaxation analysis).
  - X2-2 allows no boundary finish for a minimum-price aim.
  - Principle 4 says unknown never leads to an order.
- **Root cause.** The same as X0's E1: a conjunction of obligations with "stop" as its default. Several of the
  obligations cannot close in large, noisy catalogues.
- **Change: D20 in the frontier.**
  - **Hard vetoes.** Only the ones the audit keeps (shared audit: `notes/r20-veto-audit/`): out of category,
    contradicted by the listing's own key and value, budget, quantity, stock, and a due duty not done.
  - **Ranking.** Cells that are unknown rather than contradicted rank a basket down and never block it. Coverage
    completeness and the declared-order signal (D22) rank, and also decide when to stop reading.
  - **A guaranteed finish.**
    - At the reserve point the frontier commits the top-ranked unvetoed basket, for every aim.
    - It declines only when the vetoes exclude every basket of the categories read to their end.
    - It never stops while an unvetoed basket exists.
  - **Multi-valued fields by meaning (D14).** A list of held properties passes `same` for a member. A list of
    selectable variants passes only when that variant is put in the basket.
  - **"No shared words" alone is never a FAIL.** A FAIL needs a contradiction stated by the listing's own key and
    value, because disjoint wording otherwise opens a wrong-decline route.
- **Why it removes the cause.** One rule replaces the stacked certificates. Under 1/0 scoring a stop is never better
  than the best unvetoed finish (review, section 1).
- **Check.**
  - Finish rate at least 95% where an unvetoed basket exists.
  - Zero requirement-violating orders and zero wrong declines on X2's adversarial, world-variant and
    dropped-requirement sweeps, the Brief-mutation sweep and the replica.

### 2.3 Observation reading (stage: perception). Assumption: observations are JSON at SHAPE routes

- **Evidence.**
  - `PathBook` verifies rows as a list of objects, so race-48 text records (`k: v | …`, `details: a=b; c=d`) and
    wrapped observations read 0 rows.
  - fork_1 read 0 of 1,522 such observations.
- **Change.**
  - A normaliser at `PathBook`'s entry, written for X2: parse text records and `a=b; c=d` blocks, unwrap wrapper keys
    at any depth by structure, merge key-spelling twins, and emit canonical rows.
  - SHAPE then reads canonical rows, so fewer shapes need a model call.
- **Check: the metamorphic gate.** For every corpus world, rename, wrap, serialise as text and reorder rows and
  pages. X2's decisions must be identical before and after. The replica's five race-48 contract variants serve as
  the sealed form of this check.

### 2.4 Membership (stage: judging evidence). Assumption: kind needs a declared category rule, a JUDGE "yes" or the shopper

- **Change: D18 in X2's terms.**
  - Membership is the listing's store category matching the requested kind.
  - The category field is located generically: present on every listing, partitioning the listings, and labelled
    as a category, aisle, department or section.
  - The request's kind maps to a category label in code. A model proposal counts only if code finds that label
    among the observed categories.
- **Check.** The membership evidence in `notes/qualifying-replica/membership.json` holds for X2's decisions on the
  replica and its variants.

### 2.5 The specification against its source (stage: understanding the request)

- **Kept:** v5's token ownership with negated occurrences (N1-N4) and v6's guard against unrelated bindings (W).
- **Added:** one independent reading at the commit point. The chosen basket is judged against the original request
  text. A disagreement ranks the basket down and the next is tried; it never stops the episode.
- **Check.** The run-9 episode and the dropped-requirement sweep: zero violating orders.

### 2.6 Dialogue under pacing and confusion (stage: dialogue)

- **Change** (`Questioner` and `DutyLedger`):
  - a pacing request is a procedural duty, and from then on there is one property per message;
  - otherwise up to three properties per message, named in everyday words with store example values;
  - after a confused reply, re-ask the same property once, shorter, with examples;
  - the approval reserves stay.
- **Check.** On the replica's `pacing_shopper` and `confused_shopper` variants, no question breaks pacing, and
  confused replies lead to answers.

### 2.7 Budget

`EPISODE_CEILING = 0.05` becomes the documented share ($5/90 for both phases), with reserves for reply readings and
the commit-point reading. X2's measured use is far below it.

## 3. What carries over, and what is re-written

- **Carries over:** X2 v5 (`5f7fcf70…`) plus the package-5 review's W guard. X2 v6 is in the scratch tree, and its
  gates passed with every corpus identical to v5.
- **Re-written, never copied:** the normaliser, D14, D18 and the dialogue rules. X0 v34 already has them, and the
  precheck's duplicate check (no identical function, no shared long text with X0, X1 or the forks) must pass.
- **Removed first:** R7/R8 as purchase conditions, X2-2's "no boundary finish for minimum price", and principle 4's
  blocking form. The size stays under the real limits (D16).

## 4. Acceptance (shared with X0, D23)

| Data | Use |
|---|---|
| Development | Qualifying replica (all 30 tasks) and its variants |
| Sealed | ORO's practice world, 30 tasks with official grading, never used for patching; released race-48 and race-49 episodes for reading, pacing, confusion and spend |

Targets:
- **Qualifying form:** score at least 0.70; finish rate at least 95% where an unvetoed basket exists; zero
  requirement-violating orders; **zero wrong declines** (X2's known risk).
- **Race form:** process misses below 33.5%; wrong declines below 23.6%; spend at most 60% of the race share;
  identical decisions under the metamorphic transforms.
- **Fault injection:** the finish happens with every model call failing.

## 5. Order

| Step | Work |
|---:|---|
| 0 | User decisions X2-a, X2-b and X2-c |
| 1 | Integrate X2 v6 (the W guard) as the starting point |
| 2 | Roles from structure (2.1) and the normaliser (2.3), with the metamorphic gate. Without these no finish is possible in real worlds |
| 3 | The decision rule (2.2), using the shared veto audit, then membership (2.4) |
| 4 | Commit-point reading (2.5), dialogue (2.6), budget (2.7) |
| 5 | Independent review, precheck (similarity with X0's rebuild in particular), release gate, then sealed acceptance (practice world, about $2, once) |

The X2 build runs in its own scratch tree, in parallel with the X0 rebuild. The two share the veto audit and the
acceptance data, and no code.

## 6. Re-check: X2-b and X2-c without duplicating X0 (user, December 9, 2026)

The user asked that X2-b and X2-c be re-checked so that X2 avoids duplication with X0. Two kinds of sameness
matter:
- **Code and prompts.** The precheck's duplicate check and ORO's similarity check compare the artifacts of `hot3`
  and `hot5` as separate miners.
- **Logic.** ORO asks for "meaningfully different logic". And if both lines share one decision procedure, a world
  that defeats it defeats both, which removes the point of two lines.

### What may be shared: the policy, not the procedure
The six hard vetoes and the decline condition (D24) define what makes an order score 0 or a decline correct. They
are facts about ORO's scoring, measured on real data (the veto audit), not code. Both lines respect them. Each line
**decides, ranks, stops, reads and asks by its own procedure**, built from its own classes. None of X0 v34's
functions (`_record_fields`, `_normal_record`, `category_field`, `kind_category`, `property_judgement`,
`stated_judgement`, `finishing_candidate`, `code_question_task`) is ported.

| Part | X0 (v34 and the D21 rebuild) | X2: a different procedure in X2's own classes |
|---|---|---|
| Decision rule (X2-c) | Lexicographic evidence tiers, then the objective. A rule-based stopping test | **Decision-theoretic frontier.** Each basket gets an estimated success probability from its cell states (pass, open, contradicted). The priors per cell state are calibrated once on the veto audit's labelled orders. The frontier buys the basket with the highest expected score. **Stopping by value of information:** each gap's read or question is valued by how much it can change the best expected score, against its step and spend cost. The hard vetoes are frontier constraints |
| Decline (D24) | Reserve-point test over read candidates | The same condition, evaluated as a frontier state: no basket has evidence-fitting cells, the Charter allows "nothing found", and no live offer states every verifiable value |
| Category (X2-b, D18) | `category_field`: label words in key names or descriptions, plus presence on every row | **From the search contract and the result structure.** First, the search tool's declared category or department filter argument (as in the practice world). Otherwise, the field that stays constant within a query's results and partitions rows across queries. Membership is a frontier domain restriction, not a per-listing check |
| Attribute contradiction (X2-b, D14 and V2) | `property_judgement` over merged key spellings | X2's existing `Compare.relation` (equal, differ, contains, unknown) applied to each observed value. A cell fails only when every observed value is `differ` |
| Record normaliser (E3) | Fixed patterns per separator and mark (`_RECORD_KEYS`, `_record_fields`) | **A record grammar learned per tool shape in `PathBook`.** On a shape's first observation, code infers the field separator, the key-value mark and nested blocks by frequency, then parses rows with that cached grammar. Wrappers are found by searching the tree for the largest homogeneous list |
| Tool roles (2.1) | Roles compiled by the model from schema and description | Code classifies from schema structure (argument types and enums, terminal effect), with ROLES only for an unassigned role |
| Questions (2.6) | `code_question_task` and the clarification ledger | `Questioner`'s existing order (the question that flips the most rival baskets per message), with pacing as a `DutyLedger` duty and confusion read by REPLY's typed facts. The prompts are X2's own |

### Distinctness gates (every X2 package, against X0's latest bytes)
1. The precheck's duplicate check: no new identical normalised function, and no shared string constant of 60
   characters or more, with X0's current source **and** the latest X0 rebuild bytes. X0's builder runs the same check
   in the other direction.
2. Structural Jaccard between X0 and X2 at most 0.02 (now 0.0095), and prompt-word Jaccard at most 0.02. Both are
   reported per package.
3. **Logic diversity.** On the replica and its variants, report the per-task outcomes of both lines and their
   agreement. Identical failure patterns across worlds would show the procedures have converged, and are reviewed.
4. **Separate builders, no shared code.** Each line is built in its own scratch tree by its own builder. Neither
   builder reads the other's new source while building; it reads only this plan and the shared policy records (the
   veto audit and D18's verification).

### What this changes in X2-b and X2-c
- **X2-b becomes:** X2 adopts the shared *policy* of D14 (contradiction only when every value differs), D18
  (category is kind), D22 (a declared order is only a stopping signal), D23 (sealed acceptance) and D24 (the
  decline condition), implemented by the procedures above.
- **X2-c becomes:** X2's principle 4 and R7/R8 give way to the decision-theoretic frontier: expected score with hard
  vetoes as constraints, and value-of-information stopping. It does not take X0's lexicographic rule.

