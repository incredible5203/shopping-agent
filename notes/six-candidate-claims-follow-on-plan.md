# Claims-informed follow-on plan for the six ORO candidates

**Scheduled, December 8, 2026.** A.4 and D are part of the confirmed
[R18 update](six-candidate-r18-update-plan.md#6-search-and-final-decision-claims-follow-on-amended),
section 6, with the reviews' amendments. Each engine receives them in this
build after passing the real-output replay gate.

**Sequence update, December 7, 2026.** Following the user's instruction in the
[workflow](submission-review-workflow.md#december-7-2026-paid-real-model-evaluation-joins-the-cycle),
there is no R17 submission first. After the three reviews of the current R17
build, the user confirms one comprehensive plan. That plan joins the review
findings, A.4 and D below, and the defects found by paid real-model evaluation.
Wesley builds it (the build role moved from Anthony on December 8, 2026), and a
paid evaluation of the built bytes precedes any
submission. The submission steps under "Current R17 submission" below are
superseded by this sequence.

Status: proposed follow-on work, deferred to the post-submission stage at the
user's instruction. Anthony completes the current R17 build and acceptance for
the approaching submission cutoff. Kevin, Wesley and Anthony review that
delivery. If no material issue remains, the user submits one reviewed R17 file
for qualifying. The Claims-informed implementation starts after this first
R17 submission is accepted and its version UUID is recorded. Keep the final
R17 source commit and six generated SHA-256 values as the controls. Use the
actual R17 sizes, fixes and outcome deltas to scope the follow-on work. Use a
fresh implementation identity for each changed accepted artifact. The user's
[December 7 decisions](#user-decisions-of-december-7-2026) set the scope and
priority of this work.
[Current R17 plan](six-candidate-r17-update-plan.md) · [Operator workflow](submission-review-workflow.md)

The objective is to complete more supported shopping tasks with the existing
six specialized controllers. Introduce a change only where the final R17
baseline has a reproduced completion, effort or proof-acquisition gap. Share
acceptance scenarios and evidence definitions across engines. Implement the
decisions within each existing controller and preserve the original filenames.

## Evidence and transfer decisions

The released Claims v1 artifact is version
`06b12b77-d7aa-7c42-8000-2aeac2977882`, 774136 bytes, SHA-256
`7d5364268d2e65347193226576e51aae17d9ba9bfc5e6d948787706441d92a71`.
It scored 27/30 on each of two qualifying runs on the same public task roster as
the three earlier primary submissions. Suite 160 race 46 records Overall rank
1 and 0.2807, with a single-race score of 0.2945, tied raw rank 3. All 180 released
race observations reached an ending. There were 53 correct outcomes, 87 labelled
procedure failures, 28 request failures and 12 non-optimal choices. All 87
procedure failures ended in an order. The public feedback gives one category
per observation and leaves the exact failed grading clause private.
[Supplemental winner evidence](../winners/research/claims-suite160-race46/evidence.json) · [Official result](https://api.oroagents.com/v1/public/races/38f18d18-27ad-4b48-94a1-92a052141b8f)

| Observed strength | Adopt into our design | Keep outside the implementation scope |
|---|---|---|
| Claims binds result shape after real search responses and uses the returned token with the same search. | Learn missing bindings from actual records and the supplied contract. Let grounded, bounded reads inform the next safe action. | Inferring an authoritative cursor from a similar name, choosing the first of several incompatible interpretations, or caching an empty result as permanent proof. |
| It uses observations to adjust query length and advances cheaper unread rows into some existing comparisons. | Reorder already permitted searches and reads by evidence value, and use spare declared comparison capacity for one relevant contender. | Treating observed counts, ID order, top-k or a cheap display price as an exhaustive catalogue or a lower bound on fees and final payable. |
| Its interviewer uses observed fields and adjusts to actual shopper pacing. | Use unambiguous product, variant and option evidence to prioritize a decisive question, while keeping substantive reply clauses separate. | Title-only property invention, a list of likely hidden needs, dropping a requirement on an ambiguous reply, or grouping optional discovery with required approval. |
| It can use the last few steps to complete a feasible basket, and spends observable resources differently by task. Its C3 keep-buy turns an ending without a purchase into an order only for strictly proven fits that pass an independent cart check. | Reserve a legal finish early. Reuse scoped unchanged read evidence. Use the candidate's existing transaction controller when current proof is complete. At the finishing boundary, buy the best fully verified candidate when only global optimality is uncertified ([D.1](#d1-finishing-purchase)). | Buying when a per-listing requirement, stock, budget, procedure or consent proof is missing or expired, defaulting an unclear answer to yes, assuming units, or copying Claims' model routing, thinking settings, cost constants or runtime. |

The work uses independently written logic based on public behavior and our
existing native algorithms. Preserve Claims' released bytes as static research
material. Review preparation may read its source and released results without
importing or executing it. No Claims source, prompt, task identifier, grader
rule or store-key table belongs in a generated miner.
[Released Claims source](../winners/research/claims-suite160-race46/agent.py) · [ORO code requirements](https://oroagents.com/docs/miners/code-requirements)

### Additional Claims mechanisms reviewed on December 7

The released source documents each add-on component with its own race evidence.
Our column comes from static reads of the six working-tree sources on December 7,
while R17 work was in progress. Line numbers moved during those reads, so the
records cite function names. Treat each statement about our code as a claim to
reproduce before changing it.

| Mechanism | Claims' recorded evidence | Our six candidates | Decision |
|---|---|---|---|
| C3 keep-buy | No-purchase endings after every listing of a passing cart had been opened: 5, 4, 0, 8 and 4 in races 39-43 | No candidate has a finishing purchase for a proven candidate. Objectives other than `none` never buy without a coverage certificate (S0 `optimum_ready`, S1 `optimum`, M0 `complete_scope`, M1 `frontier`). X0's finishing work covers only criterion-free one-item requests, and X1's covers only worlds with an actual cart. | [D.1](#d1-finishing-purchase) |
| C4 order-time steps | Race 42: orders that stated the total passed at 0.48, those that did not at 0.014 | Approval text is a code template in S0, S1, M0, M1 and X1. S0/S1 notices such as "tell the total" send compile-time text without the live total. X0 does not check that the total appears. M0/M1 send even a literal yes to the model. A failed model call stops the order, and in M1 it ends the episode. | [D.2](#d2-order-time-procedures-without-a-model-dependency) |
| C9 cheap rows first | In 54% of 1,118 race-43 passing purchases, the listing bought was the cheapest row of its category on the first search page where it appeared; 76% were among the three cheapest | M0/M1 open the cheapest first. S0, S1, X0 and X1 do not use price. | [D.4](#d4-ordering-hints), tie-break only |
| C5 do-not-ask | Questions about options, condition and model drew no need in races 38-43 | No demotion anywhere. Five candidates rank observed fields by value separation; X1 lets the model choose. | [D.4](#d4-ordering-hints), structural demotion without a word list |
| C2 and C6 value words | Wrapped shopper values failed the listings that stated them. C6 accepts title statements for C3's decision only. | Exact casefold equality everywhere. A word subset is unknown in X0 and a failure in X1. | [D.3](#d3-word-containment-at-the-finish), finish only |
| Early cart | Director guidance: stores often sell out a carted line soon after it is added | Cart at the end in S0, M0 and M1. After certification in S1. Ranked early in X1. Model-chosen in X0. | [D.5](#d5-early-cart-and-grouped-questions), goals without an objective only |
| Grouped questions with pacing | Several properties per message; one at a time after the shopper objects | One property per message in all six | D.5, only when the message budget is short |
| Abstain discipline | 24 of 28 race-46 abstentions failed | All six decline only on proven impossibility | Keep ours |
| Order-time procedure misses | 87 of 152 race-46 orders failed as procedure misses | Procedure gates have been our long-standing focus | Keep, and strengthen with D.2 |

## User decisions of December 7, 2026

1. **Finishing purchase ([D.1](#d1-finishing-purchase)).** Keep every per-listing
   proof, and relax only the global optimality certificate at the finishing
   boundary. The public miner guide scores a task 1 only for a fully correct
   finish and everything else 0, with no deduction. An ending without a terminal
   action always scores 0, and a decline is wrong whenever a fitting listing
   exists. Buying the best fully verified candidate therefore never lowers the
   expected score compared with stopping. Hard requirements, budget, stock,
   procedures and consent remain gates; no deadline fallback relaxes a hard
   constraint, and objectives stay separate from hard requirements.
2. **Word containment at the finish only ([D.3](#d3-word-containment-at-the-finish)).**
   X1's word-subset failure becomes unknown.
3. **Ordering hints ([D.4](#d4-ordering-hints)).** Price breaks ties in each native
   opening order. Question demotion uses structural criteria rather than Claims'
   word list, which would be an unvalidated winner question list.
4. **Newly found reserve defects.** Four defects found by static reading go to
   Anthony now as verification requests for R17
   ([request](r17-reserve-defect-verification-request.md)). Confirmed local repairs
   may enter R17 with recorded post-freeze acceptance cases. Repairs that need a
   design change join D.1 here.
5. **Priority.** First the R17 baseline step of A.1. Then:
   1. D.1, with any confirmed reserve repair that R17 did not take;
   2. D.2;
   3. D.3;
   4. A.4;
   5. D.4 and D.5.

   B and the remaining dialogue work follow only with matched evidence.
6. **Search ([A.4](#a4-search-semantics-and-query-authoring))** as recorded there.
   The assistant drafts the paired search-mode test worlds as harness-only code
   outside `tests/`, so the R17 gates are unaffected. Anthony reviews and adopts
   them when the follow-on starts
   ([draft](six-candidate-claims-follow-on/search-worlds/README.md)).

## A. Learn only the missing observation and search bindings

1. Establish the baseline with the final R17 acceptance tests. R17 already
   targets partial-plan readonly progress, effect and prerequisite validation,
   schema/row binding, explicit continuation, separate coverage proof, and
   feasible traversal. Mark each accepted behavior `retained`. Add only the
   incremental observations below. A missing R17 prerequisite remains an R17
   defect until it has a specific repair and acceptance witness.
2. Reuse the first useful results, generally two or three relevant records when
   already available. Record exact response path, owner, record/schema type,
   item or SKU as applicable, query/filter, revision and uncertainty. Distinguish
   a single conclusive structural record from a single ambiguous row. Keep the
   option to learn after an empty or ambiguous first page. Cache weak or failed
   binding by scope and revision. Reconsider it only after relevant new evidence.
3. If R17 still needs an extra binding interpretation, reuse an existing bounded
   interpretation opportunity with the actual field paths and schemas. Accept a
   proposal only after validating exact types, ownership and effect. Preserve
   scope when forwarding a declared continuation unchanged. With two plausible
   token fields, unowned arguments, an unknown call effect or an unmet before-read
   duty, keep the affected action blocked. A newly identified field by itself
   conveys neither its unit nor its continuation authority.
4. Refine the per-item store profile from observed fields/sparsity, variants,
   duplicate facts, page sizes, actual result overlap and supported search
   capabilities. Compare query behavior only among actual compatible responses
   with one deliberate change and equivalent filters/revision. Existing reads can
   provide the comparison. A deliberate optional probe is permitted only with
   known read effects, all prior duties met and enough reserve for the legal
   ending. Start with at most one optional probe per episode across tasks, and
   measure whether it replaces more work than it costs. Preserve mixed and unknown
   profiles. The profile prioritizes actions and candidate reads. The user's
   decision for search semantics and query authoring is recorded in
   [A.4 below](#a4-search-semantics-and-query-authoring).
5. Keep page traversal and coverage as separate facts. Continue searching for a
   normal eligible candidate if continuation is valid; make a global cheapest,
   frontier or no-fit claim only with the relevant scoped certificate. Use a
   remaining-page upper/lower estimate only with the actual count/cap semantics.
   If a narrow scope or declared lower bound can settle the request, use it
   within its proof. If proof is unavailable within reserves, retain uncertainty.

Required new cases where R17 evidence shows a gap: renamed and reordered nested
or flat results, empty-then-nonempty, sparse one-row first read, two cursor
candidates, query-scoped reused values, stale tokens, count drift, actual opaque
and page-number contracts, and close-to-limit discovery. Include declared
exhaustive and non-exhaustive twins with equal apparent counts and a relevant
second-page candidate. Check the first **legal** action, actual page calls and
terminal result independently. Add strong, weak and contradictory search-mode
observations and a matched no-probe case.

### A.4 search semantics and query authoring

**User decision, December 7, 2026.** Adopt query rules with one conditional
search-mode probe. Code builds the search plan wherever a native code search path
exists; queries written by a model pass a deterministic check. The work belongs to
package A after the first R17 submission, as decided earlier; it is not added to
the frozen R17 scope.

Claims does not put AND, OR or NOT operators into queries. It compares result
counts to measure whether a store's keyword search needs every word (`ladder`) or
lists the rows of any word in id order (`single`), using at most two one-step
probes. It then changes its query plan, and it checks exclusions on rows and pages.
Our six candidates already keep the item kind separate from the condition values
and evaluate their AND/OR/NOT trees only on opened records. However, most query
text comes from an unchecked model call, and no candidate turns search evidence
into a decision. The code fallbacks are the kind alone (S0), one request phrase
replacing the whole query (M0/M1), the entire raw request (X0) and none (X1). The
shared live-world harness implements only an all-words search
(`tests/r16_live_worlds.py`, `matches`), so no candidate has been tested against
an any-word or ranked store.

**Query rules for every candidate.**

1. Search literals come from the compiled eligibility tree. Each alternative
   (same-field OR and grouped OR, expanded to at most four) gets its own literal
   set: the item kind and its positive hard values. Excluded values, `ne` operands,
   numeric limits and soft preferences never enter a query, unless the schema
   declares a dedicated parameter for them. An ordered fallback searches its
   preferred tier first.
2. Start with the kind and the rarest positive value. While the result total
   exceeds the reachable rows, add the next value. After an empty result, step back
   to the last non-empty query. Never add words to a query that already returned
   nothing in a store observed to need every word. Drop a word that is shown to
   be unread, for example when the word alone returns nothing and only reorders
   the rows.
3. Words come from the request and from values the store itself shows on opened
   records. No invented synonyms, operators or query parsers.

**Search-mode evidence**, in this order:

1. **Declared:** the tool description or schema states the matching (for
   example a boolean all-terms argument or "contains all the words").
2. **Observed:** a subset query pair with the same other arguments. Fewer rows
   when a word is added means all words are required. More rows means either an
   id-ordered union or a ranked any-word search. Distinguish these two by the id
   order of the multi-word first page and a position-wise comparison of the two
   first pages: a union lists lower ids first, while a ranked search lists the
   rows holding both words first.
3. **One conditional probe:** only when the first useful query cannot be covered
   (its total exceeds the reachable rows) and the mode is still unknown, search the
   rarest value alone once. It must fit within the existing reserve; it never
   spends required messages, approvals or ending steps.

Equal counts, different filters, later pages and conflicting pairs leave the mode
unknown. Unknown uses the step 2 ladder of the query rules. Mode evidence
orders queries only. It never certifies coverage, cheapest or absence; the
coverage rules in A.5 and the R17 plan are unchanged.

**Plans by mode.**

- *All words required:* the ladder in step 2 of the query rules.
- *Id-ordered union:* one rare value word alone, read to its end within reach,
  then the next word. The item kind is checked on the rows.
- *Ranked:* the kind plus the alternative's positive values, reading only the
  top pages.

**Query authoring by candidate.** Using two authoring styles keeps the
specialists distinct.

| Candidate | Authoring | Native place |
|---|---|---|
| S0 | Code plan; model-written request searches checked | Extend the kind fallback into the ladder and replace the model refinement proposals with code candidates in `search`. Match the rarest literal to the condition the state machine verifies first. |
| S1 | Code plan; model-written request searches checked | Mode evidence as a prerequisite of the search nodes; `refine_search` candidates from the literal sets. |
| M0 | Code plan; compiled searches checked | Order the existing `refine_search` candidates (phrase swaps, single words, larger `k`) by mode; preferred tiers first; use the declared `matching` field as a decision input. |
| M1 | Code plan; compiled searches checked | Mode-aware candidates in `refine`; search first the item whose open domain most affects the frontier. |
| X0 | Planner searches checked; code fallback | Promote `search_behavior` from advice to a decision input with the order checks above. Replace the raw whole-request fallback query with the kind-first ladder. |
| X1 | Check only, plus one mode hint and the conditional probe offered as a menu candidate | Keep the one-call-per-step compact design. |

The check on model-written queries removes excluded literals, splits OR
alternatives, keeps at most three words and requires the kind or a grounded value.
A model may still propose a replacement for an empty code query, grounded in a
request phrase or an observed record.

**Previous-race priors are not used.** Each race compiles a fresh world and its
tools can differ, the sandbox isolates each task of a run, and policy branches
must use current shopper and store evidence. A previous race's observed search
behavior can set the priority of new test worlds, but no generated miner carries
it as a default.

**Evidence.** This decision rests on a synthetic model; it is not a live
measurement. In that model, mean success over six request shapes at a 16-step
budget (10 steps in parentheses) was:

| Strategy | All-words store | Id-ordered union | Ranked | Mean |
|---|---:|---:|---:|---:|
| Current code fallback | 47 (34) | 47 (34) | 47 (34) | 47 (34) |
| Flat model query with NOT words | 80 (79) | 24 (24) | 93 (93) | 66 (65) |
| Flat query, NOT words removed (check only) | 91 (91) | 25 (25) | 95 (95) | 71 (70) |
| Query rules only | 96 (92) | 29 (24) | 97 (75) | 74 (64) |
| **Query rules + conditional probe (selected)** | 96 (92) | 51 (40) | 96 (83) | **81 (72)** |
| Query rules + unconditional probe | 96 (91) | 51 (40) | 96 (91) | 81 (74) |
| Previous-race prior, all words | 97 (91) | 38 (28) | 85 (56) | 74 (58) |
| Previous-race prior, union | 91 (76) | 59 (40) | 94 (80) | 81 (65) |
| Declared semantics (upper bound) | 97 (91) | 51 (41) | 97 (92) | 82 (75) |

A NOT word in an all-words query cut the exclusion task from 100% to 33%. A
same-field OR placed in one query gave 77%, against 94-96% with one query per
alternative. An earlier model revision without the order checks misread ranked
stores as unions and lost most two-value tasks; the saved model includes the
checks. The conditional probe costs nothing in an
all-words store, while an unconditional probe added a step to cheapest tasks. A
wrong prior lost up to 36 points at the tighter budget. Multi-value tasks in a
union store with a 50-row reach stay hard for every strategy.
[Model, outputs and limits](six-candidate-claims-follow-on/search-model/README.md)

**Acceptance.**

- Run all-words, id-ordered union and ranked engines over the same catalogue,
  plus a declared all-terms argument, and compare the actual query sequence,
  page calls and terminal result per engine.
- Cover a NOT literal written into a model query, same-field and grouped OR, an
  empty-then-narrowed query, a total above reach, ranked ties in id order,
  conflicting pairs that stay unknown, a probe denied by the reserve, and an
  unread model code.
- Keep matched no-probe controls and verify that no mode evidence certifies
  coverage.

The paired test worlds can be prepared during the R17 review without changing
miner sources; the user assigns their owner.

**Size.** Expect roughly 4-10 KiB net per candidate, within the allocations below.

## B. Read a better candidate with existing work

When a legal comparison or grouped detail action is already scheduled, use a
spare place for at most one unopened candidate if it answers the same native
proof need. Derive capacity and batch semantics from the supplied contract.
The extra row must belong to the same requested item and relevant scope, and
known exclusion, stock and ownership evidence remain binding. Preserve selected
offers, mandatory references, preferred tiers and relation witnesses already
assigned to the call. If no safe place exists, use the existing single-read or
no-read path. Validate the returned records before releasing any condition.

A lower price is a useful priority only on a comparable proven unit and price
basis. A display price can guide inspection when its meaning is understood. It
cannot stand in for the final payable including fees or become a global lower
bound without authority. For joint baskets prioritize uncertainty that could
change the correct combination. Preserve compatible choices, quantities and
shared availability. A typed compare effect that can mutate or purchase remains
ineligible for this read path.

Acceptance includes a useful cheaper second candidate in an existing compare,
a higher-fee apparent bargain, an unknown currency, wrong variant or item,
limited comparison capacity, and a reference or preferred rival that cannot
be displaced. Require an actual saved read or evidenced improvement in valid
completion in the target cohort, with no increase in invalid ordering. A
candidate can leave this package out when its native path shows no net benefit.

## C. Use the shopper evidence and preserve a proven ending

1. Use observed item/SKU property variation and the exact still-open decision
   to prioritize questions. For an actual instruction about pacing, keep the
   shopper's requested grouping or split and count each real message. Group
   only compatible questions permitted by the contract and reply schema, with
   independently owned answers. An optional question must leave enough budget
   for mandatory clarifications, consent and the ending. A genuine mandatory
   requirement remains due regardless of how a model labels it.
2. Tie each separately meaningful reply to the actual question and owner. Keep
   a value next to `any` or `yes` until evidence establishes it or the shopper
   explicitly withdraws it. A preference revision changes the propositions it
   actually owns. A price/stock event or qualifying reply invalidates affected
   facts and consent only at the relevant identity and revision. Unchanged
   evidence can advance freshness when the actual contract permits it.
3. Reserve enough steps/messages for the candidate's native ending before
   optional searching. Cache unchanged reusable read evidence by scope and
   revision. A required live reread, final payable, SKU, quantity, procedure and
   current consent still have to pass the normal gate. Route a fully proved
   candidate through the existing ending without a redundant whole replan.
   When a known obligation is pending, prefer the existing lawful bounded stop.
   A deadline never proves absence and never relaxes a hard requirement, stock,
   budget, procedure or consent. [D.1](#d1-finishing-purchase) defines the only
   finishing purchase.

Acceptance includes explicit one-at-a-time pacing, equivalent genuine
indifference, indifference plus a need, return to a previous question, new
requirements and exact withdrawals, the same words as consent to a different
question, and a conflict that repeats before a later independent resolving read.
Include order-prohibited, no-contact and notification-before-ending cases,
complete valid basket at the finishing boundary, wrong amount/qty, true
after-consent change, no available reapproval and legitimate unchanged-read
completion. Test both unnecessary repeated-planner calls and that a real
revision still triggers reevaluation. Measure the actual message and action
trace. A finish with a mandatory procedure missing is a failure.

## D. Finish a proven selection and keep order-time procedures

### D.1 Finishing purchase

When the remaining steps reach the candidate's finishing reserve plus its cart
and purchase path, and at least one candidate or basket is fully verified, finish
with the best verified one. Do not continue optional reads or stop.

- **Fully verified** means all of the following:
  - every known hard requirement passes on an opened current record of the exact
    SKU or variant (D.3 widens text equality here only);
  - stock is current;
  - the payable is within budget and any fee rule;
  - quantities, relations and joint-basket rules hold;
  - no required procedure is pending;
  - consent covers this exact cart and payable.
- **Only the global optimality certificate is relaxed.** For a cheapest, most,
  least or ordered-preference goal, choose the best verified candidate by the
  actual objective and tier order. No message may claim global optimality.
- **Do not finish this way when:**
  - the shopper made the purchase conditional on proven optimality or certainty;
  - a reply to a sent question or a due procedure is pending;
  - any known requirement is unknown or failing for the chosen candidate;
  - the request forbids ordering.
- Unasked hidden needs do not block: they cannot be known.
- A decline still needs proven impossibility.
- Apply the rule at most once per revision. After a refusal or an event that
  invalidates the cart, the normal gates apply again, and an unknown purchase
  execution is never retried blindly.

**Acceptance cases:**

- A cheapest goal with an unread second page and two verified candidates at the
  boundary buys the cheaper verified one.
- The same goal with "only if you're sure it's the cheapest" places no order.
- A pending approval reply places no order.
- An unverified hard value places no order.
- An unopened preferred rival keeps the tier order among verified candidates.
- A basket verified for only some items places no order.
- A direct-purchase world without a cart still finishes (X1).
- A fit proven early uses the normal path.
- An event after selection goes back through the normal gates.

### D.2 Order-time procedures without a model dependency

- Code builds approval and notice texts from the live selected lines: titles,
  identifiers where required, quantities, and the current payable with its
  literal unit. A duty to state the total or summarize the order uses the current
  total, never compile-time text.
- Code parses a literal yes or no before any model call. Other replies go to the
  existing interpreter. If that model call fails, the reply counts as not granted
  and the duty stays pending. Send at most one short code-built re-ask, and only
  within the message reserve.
- If the model fails to propose a required procedure message, send the
  code-built message when the duty's fixed text and contract allow it.
- Forbidden contact stays forbidden, and a pending duty still blocks the order.
- A reply-interpretation error must not end the episode (M1, also in the R17
  request).

**Acceptance cases:** a live total after a price change; a literal Yes without a
model call; a model outage at approval leading to a code re-ask and no order
without consent; refusals and conditional replies holding the order; forbidden
contact; fixed-text duties; the message limit.

### D.3 Word containment at the finish

At D.1 only, a text requirement counts as stated when two conditions hold:

- the listing's value for the owning property contains every word of the
  required value, with case and singular/plural folded;
- no negating or privative marker attaches to it, such as not, no, non,
  without, free, faux, anti or -less.

Containment never applies to numbers, units, ranges, exclusions, references or
`ne` operands. Before the finish, the existing relation interpretation or shopper
meaning question remains the route. X1's relation returns unknown instead of
failing for a strict word subset or superset.

**Acceptance cases:** "navy blue" for navy (the finish buys); "non-slip" against
slip-resistant; "leather-free" against leather; "light grey" for grey; values
that carry numbers, which are excluded; exclusion requirements, which are
untouched.

### D.4 Ordering hints

- An ascending price breaks ties in each native opening order: S0
  `inspection_order`, S1 `inspection_priority`, the X0 planner candidate list and
  X1's initial observation rank. M0/M1 keep their price ordering. Price never
  substitutes for comparing a most or least measure.
- Demote, never remove, question fields with any of these properties:
  - values that list several purchase options at once;
  - identifier-like values;
  - values that are uniform across live candidates.

  A field the request names or hints at keeps its rank.

**Acceptance cases:** effects limited to ordering; a demoted field still asked
when it is the only open field; a generator-shift control where the fit is the
most expensive row.

### D.5 Early cart and grouped questions

This is the lowest priority.

- For goals without an objective, cart a fully verified line as soon as it is
  found, provided a cart path exists and the step reserve covers a replacement.
  Keep stockout recovery. Objective goals still finish their comparison first.
- Group two or three independent optional property questions in one message
  only when the open fields exceed the remaining optional messages. Switch to
  one question at a time after any objection to the number of questions.
  Mandatory questions and approvals are never grouped with optional discovery.

### D in each candidate

| Candidate | D.1 | D.2 | D.3 and D.4 |
|---|---|---|---|
| S0 | Force the proven-to-commit transition at the boundary. Skip `clarify_observed_hint` when a verified candidate exists and the reserve is tight. Relax only the coverage clause of `optimum_ready` there. | Live total in `duty` notices; code yes/no before `reply`. | Containment in `condition_value` at the finish only; price tie-break in `inspection_order`. |
| S1 | A finish obligation that outranks `optional_question` near the reserve; relax only the `optimum`/`covered()` clause for it. | Live total in `perform_duty` notices; code yes/no before the interpreter in `ask`. | `predicate_value` at the finish only; price tie-break in `inspection_priority`. |
| M0 | A `best_basket` tier for "feasible, optimality uncertified", used only at the boundary. | `ask` parses a literal yes/no before `infer('interpret')`, with a code re-ask on failure. | `relation` at the finish only; keep price-first acquisition. |
| M1 | `frontier` returns the best verified basket when coverage is incomplete, used only at the boundary. | Catch reply-interpretation errors in `ask` and `duty`; code yes/no first. | `atomic` at the finish only. |
| X0 | Extend `finishing_work` from criterion-free one-item requests to every verified candidate and basket. | Check the total in procedure messages; send a code message when the planner fails. | Probable instead of unknown at the finish; demotion in `question_inventory`. |
| X1 | `finishing_alternative` also for direct-purchase worlds without a cart. | `scoped_message` without the model when the duty allows it. | `relation` returns unknown instead of failure; observed-field counts offered for questions. |

Expect roughly 6-14 KiB net per candidate for D. Together with A.4, this fits the
allocations below; recheck them against the final R17 bytes.

## Independent implementation in each candidate

| File and existing policy | Narrow addition in the native controller | Distinct behavioral witness |
|---|---|---|
| SINGLE `agent.py`, verification state machine | Feed one newly grounded row/binding into the existing decisive-condition verification and search refinement. Choose a cheaper read when the actual objective makes it decisive and preserve direct verified ending. | A short one-condition proof completes with fewer unneeded reads. Adding an unrelated field or a timing limit does not switch the proof into a general planner. |
| SINGLE `agent_v1.py`, obligation graph | Introduce typed observation evidence as a prerequisite to the actual missing node. Resolve only the prerequisite which releases the required proof, using its current owner and revision. | Two potential paths differ in prerequisite dependencies. The graph settles the shared prerequisite first without redundant reads or early consent. |
| MULTI `agent.py`, constraint table | Apply same-scope discovery and comparator scheduling to the first unresolved constraint or preferred tier. Include relation evidence and observed loss where actually relevant. | A preferred exact model/SKU remains first even when an easier or cheaper alternative is already visible. The observed selected loss activates only the authorized replacement. |
| MULTI `agent_v1.py`, joint basket frontier | Direct a targeted read to an unresolved competitive combination or support domain with exact stock/seller/relation ownership. Respect sound lower bounds and the shared 20,000-work cap. | Individually cheapest components form a wrong basket. The frontier finds the eligible joint choice or retains unknown under exhaustion. |
| MIXED `agent.py`, dialogue and evidence orchestration | Prioritize a question or read where current evidence changes an actual dependency. Apply pacing within this dialogue scheduler and update only affected parts of the plan. | Changed shopper evidence triggers a targeted replan, while unchanged evidence and genuine indifference skip redundant work. A material condition survives a misleading label. |
| MIXED `agent_v1.py`, compact transaction | Feed scoped known current rows into its transaction steps and reserve a short finalization path through its existing safety gate. Check at most four independently verified choices. | A proven short transaction completes without speculative cart changes. A stale price, missing consent or unverified fourth choice still blocks purchase. |

Prefer passing newly proved observations into the existing protected native
methods. A necessary protected-method change needs the exact behavioral reason,
minimal diff and retained-cohort witness. Keep both all-family common correctness
tests and separate native behavior evidence. Confirm differences in reachable
action and evidence scheduling, rather than expecting each candidate to win
every cohort.

## Size, resource use and originality review

Measure the actual input and generated files as strict UTF-8 bytes after each
accepted change and at the committed build. The current R16 byte counts below
are references for planning. Recompute the ledger against final R17 before
making changes. The allocations are starting estimates for **net** growth,
including source and embedded prompts. Reallocate across packages with evidence
when needed. Optional work with the weakest measured value is the first work
to defer. The strict repository release limit is `0 < bytes < 900000` per file.
An 800000-byte planning warning leaves space for later repairs. The official
documentation separately describes its under-1-MB submission limit.
[ORO size rules](https://oroagents.com/docs/miners/code-requirements#pre-submission-checklist)

| Candidate | Verified R16 bytes | R18 initial net growth allocation vs final R17 |
|---|---:|---:|
| S0 | 443226 | 24 KiB |
| S1 | 362651 | 24 KiB |
| M0 | 443669 | 32 KiB |
| M1 | 362522 | 32 KiB |
| X0 | 604719 | 40 KiB |
| X1 | 313133 | 24 KiB |

The size ledger records path, baseline bytes, per-package delta, largest changed
prompt/helper, final bytes, headroom and artifact SHA-256. Prefer a small change
to an existing owning parser or state transition. Consolidate demonstrably
redundant instructions inside one candidate after parity checks. Keep test data,
research notes, recorded opponents and acceptance fixtures out of generated
sources. Retain readable code and useful names. Measure runtime prompt bytes,
calls and elapsed time separately from static file size.

Review originality against the six final files and the known public donor.
Run `candidate_structure.py` on all 15 candidate pairs and compare to R17.
Inspect meaningful new overlaps in reachable functions, control decisions and
long prompt text, including a static comparison to the released Claims source.
Record explicit provenance for the reused **idea**, the existing native entry
point, and the newly authored behavior. A numerical similarity metric is a
diagnostic and has no published acceptance boundary for this use. Reject copied
controllers or prompts, one common engine with six configurations, cosmetic
rewrites, unreachable padding, compression/encoding, and swapping the same
policy across hotkeys. Resolve an overlap by restoring substantively distinct
logic and showing its reachable niche in the trace.
[Official structural and one-strategy rules](https://oroagents.com/docs/miners/code-requirements#no-plagiarism)

Keep OpenRouter, existing approved model roles, non-thinking controls, caps,
pins, deadlines and exhaustion handling. A short binding question, clarification
or mode probe must replace work or fit the current envelope. Use matched resource
records for complete valid runs, including optional vs required messages, read
steps, inference calls by role, request bytes and stalls. Where possible exercise
concurrent run-shaped workloads with shopper charges in the offline harness.
The official current caps of $2 and $5 are per run. Simulated spend is an estimate;
there is no assumed equal episode allocation or platform-wide ledger.
[ORO inference budget](https://oroagents.com/docs/miners/inference-providers)

## Current R17 submission

1. **Finish and review the current build.** Anthony seals the completed R17
   sources, generated files and acceptance evidence. Kevin, Wesley and Anthony
   review those exact bytes. Resolve any material issue before selecting a
   candidate. The submission decision uses the R17 artifacts available for the
   current cutoff. The Claims-informed changes are scheduled beyond that upload.
2. **Select and submit just one for qualifying.** Compare one eligible reviewed
   representative per family on a frozen common cohort with a consistent scorer
   and native checks. Order the evidence by lack of known critical defects,
   correct qualifying-shaped outcomes across ordinary and changed interfaces,
   then reliable starting/finishing, resource margin and diagnostic clarity.
   Use SINGLE as the provisional first family, primary S0 under the existing
   deployment mapping if evidence is close. An independently reviewed alternate
   or another family is preferred if it clearly wins those checks. R16/R17
   offline counts and the prior 0-score spend are context for that decision.
   Preserve the user's `ridge` mapping, SINGLE/hot1, MULTI/hot2, MIXED/hot3,
   unless the user changes it. The user submits the chosen exact reviewed R17
   file. Record file hash, bytes, commit, hotkey, returned UUID, suite/race
   references, reported cutoff and next allowed submission. Verify the current
   official threshold and cooldown at that time.
3. **Wait for qualifying evidence before the other two.** Track the exact UUID
   until required included qualifying runs have completed. Save the aggregate,
   task/action outcomes, reported costs and any exhaustion or environment issue.
   If the score meets the applicable official qualifying threshold and no
   material procedure, safety or resource regression appears, the user submits
   the chosen file from each remaining family using the reviewed R17 build.
   Keep each on its own hotkey. Upload acceptance and `ELIGIBLE` alone do not
   establish a passing score. Pinning, when used, is a separate operator selection.
4. **Hold the other two if the pilot fails or remains inconclusive.** Diagnose
   the blocker from released results for the exact submitted version. Separate
   admission, infrastructure/credentials, compile or observation, unproved
   price/coverage, missed procedure, resource exhaustion and wrong selection.
   Review material repairs and rebuild before another user submission. Preserve
   official cooldowns. A similarity rejection calls for a provenance and
   reachable behavior review of the architecture.

## Post-submission Claims-informed build and review

The recorded first R17 submission opens the follow-on work. Anthony can start
from the sealed R17 control while the first qualifying result is pending. Keep
the remaining R17 candidates bound to their reviewed bytes. When released
feedback arrives, compare it with the proposed work and incorporate relevant
findings before freezing the follow-on artifacts.

1. **Start from Anthony's accepted R17 bytes.** Bind all six, their native
   behaviors, manifests, tests and provenance. Run identical-data controls for
   each proposed addition and retain R17 fixes. Follow the priority in the
   [December 7 decisions](#user-decisions-of-december-7-2026): D.1 with any
   confirmed reserve repair R17 did not take, D.2, D.3, A.4, then D.4 and D.5.
   B or extra dialogue work follows only where matched evidence supports it.
   Use a separate development case for each change and keep the independent
   reviewer corpus unread until final candidate freeze.
2. **Build and verify once the source is stable.** Anthony runs the full source
   gate, commits accepted inputs, builds primaries with `prepare_miners.py`, then
   builds all six with `prepare_six_miners.py --source-commit <primary-build>`.
   Run the artifact-mode full suite, `prepare_six_miners.py --check`,
   `verify_strategy_delivery.py`, `candidate_structure.py` and `review_history.py`
   with new output paths where applicable. Keep old evidence and frozen tests.
   Replay both current and control native entrypoints in isolated copied trees.
   Verify scenario IDs, inputs, event reachability and actual tool effects. Scan
   changed and unchanged current results for unsupported dispatch, wrong order,
   unproved decline or skipped required procedure. Resolve or repair important
   losses of previously correct behavior. Keep the unchanged 36-cell matrix and
   the native tests as separate evidence. Seal exact UTF-8 bytes and SHA-256.
3. **Kevin, Wesley and Anthony review the same six frozen artifacts.** Kevin
   focuses on output/role and adversarial behavior, Wesley on source/reply and
   native specialty preservation, Anthony on end-to-end, resource and build
   fidelity. Each reviews the target release as well as that focus. Record
   independent findings and explicit adjudications. A material correctness,
   resource, originality or build issue blocks the affected release. Repairs
   require new build evidence and review of the affected bytes. The user decides
   whether and when to submit a follow-on artifact in its own release.

[Lifecycle and threshold](https://oroagents.com/docs/miners/evaluation-lifecycle) · [Submission and cooldown](https://oroagents.com/docs/miners/submitting) · [Monitoring](https://oroagents.com/docs/miners/monitoring)
