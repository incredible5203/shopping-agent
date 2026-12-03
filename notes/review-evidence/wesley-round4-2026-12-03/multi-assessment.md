# Independent assessment of Wesley round four: multi optimizer

Assessment date: 2026-12-03. Working HEAD: `71d803d`. Reviewed runtime commit:
`1211214`. The current standalone source and generated artifact are byte-identical:
116,147 UTF-8 bytes, SHA-256
`787bf830b87d9d5567b54cfbe87a00073b32c0a3a75e71ff6f3f44299210dcdf`.
Wesley's original review and all runtime files remain unchanged.

Evidence: [multi-probes.py](multi-probes.py) executes 37 synthetic cases through
the actual generated artifact's `agent_main`, with ProxyClient replaced by the
existing offline fixtures. [multi-results.json](multi-results.json) preserves
actions, models, typed failure metadata and selected internal state. The script
asserts the reviewed hash, source/artifact equality, and key observed outcomes.
It uses no network, paid inference, wallet, archive execution or real shopper
data. A listed purchase is a **purchase attempt**; `finished` separately records
environment success. All model output is scripted; explicitly wrong-extraction
cases demonstrate robustness gaps, not real model error rates or race scores.

Run from `private/oro`:

```bash
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/review-evidence/wesley-round4-2026-12-03/multi-probes.py
```

Line references below are to the identical source/artifact. Findings concern
reachable behavior and the stated contract, not structural similarity clearance.

## O1 — Global cheapest with incomplete ordinary BM25

**Partially supported.** The operational limitation is reproduced: two opened
products priced 20 and 10 produce no purchase after three steps under a BM25
contract. The identical products under an exhaustive catalogue contract purchase
the 10-credit product in five steps. See `O1_*` cases; source lines 653–695,
1186–1203 and 1840–1842.

The missing premise is that a top-k result set establishes a global optimum.
It does not. An unseen eligible 5-credit product is consistent with the very
same BM25 observations. Calling the observed 10-credit product "cheapest" would
relax the explicit objective. Upstream `src/search_engine/worlds.py:213–237`
confirms a top-k backend, but does not prove that every world interface lacks
an exhaustive search, trustworthy optimum guarantee, or supported pagination.
The passing catalogue and O10 cursor cases are concrete counterexamples to a
claim that this family cannot optimize at all. "Certain 0 for every cheapest
task" is not established by these offline probes or the backend excerpt.

**Decision:** retain unknown when global coverage cannot be proved. Improve
bounded, evidence-grounded retrieval and recognize actual completeness/optimum
guarantees without relying on broad lexical exclusions. An observed-scope choice
requires that scope to be explicit in the shopper's objective or freshly
authorized, and must not silently replace global cheapest.

**Acceptance:** exhaustive/paginated scope buys the true cheapest; incomplete
top-k with a possibly better unseen product cannot buy as global optimum;
explicit observed-scope authorization is source-scoped and preserves all other
conditions. No claim of live score improvement without evaluation evidence.

## O2 — Decline with incomplete ordinary BM25

**Partially supported.** `O2_bm25_all_seen_over_budget_unknown` and zero-hit BM25
stop unfinished after two and one steps. Complete inventory with all products
over budget declines in three. The terminal branch is reachable; the blanket
"decline is unreachable" premise is false. Source lines 1177–1179 and 1817–1839.

All *observed* products failing does not establish that *all available* products
fail. A zero-hit keyword query also does not prove catalogue absence. The
proposed bounded-search exhaustion rule cannot replace a global no-fit proof.
A shopper may expressly permit decline after a bounded search; that distinct
procedure must be compiled and sourced rather than presumed.

**Decision/acceptance:** preserve scoped no-fit semantics; add bounded retrieval
recovery without fabricated completeness. Full feasible inventory must not
decline, complete infeasible inventory may decline, incomplete inventory remains
unknown unless the actual request explicitly authorizes a different decline rule.

## O3 — Shopper-message recognition

**Confirmed compatibility defect; reject the proposed blanket trust rule.**
`O3_upstream_message_description_rejects_before_steps` reproduces zero steps with
the exact upstream fixture description, "Message the shopper; the reply is the
result." Changing only that description to "Send a message to the shopper"
finishes with approval in six steps. The upstream wording is present in
`subnet/tests/world_pack_fixture.py:79–82`. Source lines 398, 409–427 and 1362.

The compiled message label plus a string schema does not establish that a tool
actually contacts a shopper. Read tools and mutating tools can have string
arguments. Blindly trusting the compiler would reverse the existing protection
against treating observations as consent and against relabeling terminal tools.

**Decision:** broaden grounded capability recognition to real message/chat/talk
interfaces and support bounded clarification of genuinely ambiguous effects.
Retain independently recognized terminal/cart effects, exact action binding,
fresh reply provenance, and actual question accounting.

**Acceptance:** upstream wording and schema-compatible paraphrases work;
compiler-labeled read, cart mutation and terminal tools still cannot produce
shopper consent or bypass gates; all actual messages consume their allowance.

## O4 — Rejected or unresolved approval

**Confirmed loop/recovery defect.** Four available questions cause four identical
approvals after repeated "No, do not buy it." No purchase occurs. A counterquestion
before any revision stops after one message; after a prior budget revision,
unknown counterquestions consume all four questions. Source lines 1537 and
1793–1803; see three O4 rejection/counterquestion cases. The review's exact 23/25
counts depend on its allowance; our four-question contract correctly caps at four.

`O4_fresh_explicit_yes_can_reverse_prior_no` purchases only after the actual
shopper freshly changes the answer to Yes. That sequence alone is **not** an
approval bypass: consent can change. A No is also not proof of a product's hard
ineligibility, so permanently blacklisting the product would overinterpret it.

**Decision:** retain proposal/action-scoped refusal context, bound identical
re-asking, distinguish new revision progress from historical revision counters,
and answer one relevant counterquestion using actual title/SKU/quantity/payable
evidence. Clarify what must change before a new proposal; allow an explicit fresh
reversal of the previous refusal.

**Acceptance:** repeated No does not loop or buy; a product identity question
gets a bounded factual response; unrelated old revisions cannot mark new unknown
replies as progress; fresh Yes applies only to the exact current proposal.

## O5 — Newly introduced shopper predicate

**Confirmed for unsolicited revisions, with narrower scope than all new needs.**
`O5_new_observed_predicate_remains_pending_after_yes` introduces material=steel
on an actually observed material field. The initial approval reply becomes a
pending `predicate:material`; one confirmation receives Yes but the predicate
cannot be installed and purchase stays blocked. Source lines 1205–1224 and
1499–1503. Unknown-target confirmation failure is swallowed.

New conditions *can* already be added through the separate observed-field
clarification path at 1466–1482 and opening confirmation at 1516–1528. Therefore
"the implementation can never add a requirement" would be incorrect. The gap
is converting a fresh, unsolicited requirement into the same validated typed
predicate representation, preserving its item/field/operator/value/unit/hardness.

**Decision/acceptance:** add a typed, source-scoped new-predicate revision with
observed-field binding or bounded binding confirmation, then invalidate affected
ranking/cost/approval evidence. Test fresh material requirement, explicit
negative requirement, wrong item/component, unsupported/ambiguous field and
partial multi-condition reply. Keep existing hard constraints; no unknown target
may disappear solely because the confirmation was Yes.

## O6 — Hidden-needs questioning

**Partially supported.** Automatic proposal creation is limited to one
alphabetically first differing observed field because it only runs while the
entire clarification ledger is empty (1678–1694). Our differing brand/material
products ask about brand twice, then proceed; material is never automatically
proposed. With two messages and an approval duty, our run uses only approval.
The source condition is `allowance > reserved + 1` at 1681. Multiple explicitly
compiled clarification records are supported, so the one-question limit is
specific to automatic discovery, not every question pathway.

The scripted hidden steel preference demonstrates a missed opportunity, not a
measured hidden-needs detection rate or proof of a generally optimal question.
Brand vs material effectiveness is task-dependent. A broad ungrounded "any other
must-haves" question would violate the observed-field policy. Simply replacing
the inequality also fails to account for the steps and repeat approval needed
when a new condition changes the cart or price.

**Decision:** rank observed differing fields using current feasible-candidate
discrimination and store profile, allow another scoped field when budget permits,
retain field-specific answered/no-preference/unknown status, and calculate the
actual remaining procedure, reapproval and ending reserve.

**Acceptance:** different store observations change useful field priority;
two messages may support one field question plus approval only when all required
steps/reapproval remain affordable; multi-field and partial replies do not merge
unresolved properties. No fixed product-to-property tables.

## O7 — Particular cart interfaces and phases

**Three confirmed completion gaps; reject the blanket cart-world failure.**

- `O7_verified_two_line_cart_checkout_without_line_args_blocked`: actual cart
  contains the exact two requested lines, then purchase instantiation returns None
  after 11 steps because lines count >1 and no purchase line slot exists
  (432–475, especially 469–470). Single-line and lines-argument carts already work.
- `O7_contract_unit_rows_without_quantity_repeat_view`: even with an explicit
  actual tool guarantee "Each returned row is one unit of the identified SKU,"
  missing quantity causes cart parsing to fail and 26-step view repetition
  (612–627, 1627–1631). Without that real guarantee, inventing quantity=1 would be
  unsafe. A model cannot create the missing contract.
- `O7_before_cart_approval_deadlock`: the represented duty is approval before
  cart mutation; cart creation waits for approval while the main loop attempts
  cart before scheduling approval. Stops after two steps with no question
  (1624–1625 and 1774–1803).

**Decision:** bind checkout-to-cart only when the actual checkout contract
consumes that current exact cart; support declared unit-row semantics and bound
unrepresentable-cart attempts; schedule approval according to actual phase and
dependencies, while retaining fresh final cost and any subsequent reapproval.

**Acceptance:** valid argumentless multi-line checkout works; wrong/dirty/stale
cart blocks; guaranteed unit rows work but unguaranteed missing quantities stay
unknown; before-cart approval precedes mutation, after-cart approval follows a
fresh actual cart, and neither phase bypasses current payable/stock checks.

## O8 — Environment business-error recovery

**Confirmed for the two demonstrated paths.** A purchase result containing an
error with `finished=false` immediately returns the episode; no purchase success
is established (`O8_purchase_business_error_returns_unfinished`, 1815–1816).
A detail error for product a resets **all** products, scope and approvals, then
repeats search(a)/read(a) for 26 steps despite another product being available
(`O8_one_detail_error_restarts_store_until_reserve`, 632–646, 1752–1760).

Do not generalize this to absence of all recovery. Environment delivery already
retries the identical unresolved envelope (1369–1395). The parent audit's separate
actual-entrypoint stockout probes establish existing multi recovery for cart-add
stockout, numeric shortage and after-approval stockout; atomic purchase business
error remains unfinished. Those findings require their separate stockout files.

**Decision:** distinguish transport uncertainty, definitive action-local business
errors and genuine global store-change events. Preserve the affected evidence
invalidation, bound repeat attempts, continue with viable alternatives, and run
the full actual cart removal/replacement/cost/reapproval path after stockouts.

**Acceptance:** one unavailable listing cannot starve the other; definitive
purchase failure is not falsely marked finished, blindly retried, or used to
reuse stale approval; uncertain dispatch retries the identical envelope only;
real global events still invalidate all relevant stale evidence.

## O9 — Inference semantic validation and recovery

**Partially supported; the headline's one-call claim is false.** A single HTTP503
on compilation falls back to Luna and finishes in four steps in our positive
control. `infer` already tries up to two dispatched model attempts (1288–1350).
Two failed relation attempts end a partial episode at two environment steps.
The failed operation here is inference about a successful product read, not
necessarily a failed environment product read.

Confirmed separately:

- One semantically invalid compile result (`complete:false`, an inexact budget
  quote, or changed kind case) receives no repair and ends with zero environment
  steps; one model call was made (332–349 and 1709–1710).
- A JSON reply with string `reply` causes AttributeError; null `revisions` causes
  TypeError (1455, 1463). `run_episode` catches both and returns partial dialogue
  (1846–1862); neither escapes `agent_main`.

Rejecting unsourced/incomplete compilation is correct; accepting invalid quotes
is not a fix. `complete:false` may truthfully represent an unsupported duty, so
the review's "for a soft preference" premise depends on its uncommitted fixture.
What is established is no semantic repair opportunity, not that every such
refusal was mistaken.

**Decision/acceptance:** validate typed model payloads before mutation, allow one
bounded source-preserving semantic compile repair with safe diagnostics, and keep
local interpretation failure unknown while trying other useful acquisition.
Malformed replies cannot approve or partially apply unsourced revisions; genuine
unsupported requirements remain unresolved; two-call per-inference and global
cost/time/model limits remain enforced.

## O10 — Adaptive search queries

**Partially supported; literal claim disproved.** Source lines 697–703 append
actual next-cursor actions from observations. Our `O10_observed_cursor_appends_non_compiled_search_positive`
executes queries with cursor values [None, "1"], opens a cheaper second-page
product and buys it. Only the first search was present in the compile output.
Thus "only compile-time searches ever run" is incorrect.

There is no subsequent *query-text refinement* mechanism. Ten returned
accessories exhaust the initial query and stop at 11 steps in our O10 negative
case. This supports a bounded-retrieval feature gap, not inability to paginate.
The hidden actual product in Wesley's uncommitted fixture is not independently
observable here, and top-k refinement cannot guarantee uncovering every product.

**Decision/acceptance:** add a bounded ledger of source-grounded query variants
from exact requested kind/qualifiers and observed vocabulary, avoid repeats and
scope mixing, and preserve ending reserve. Test accessories ranking above a real
product, zero results, misleading optional metadata, duplicates and valid/invalid
pagination. Additional queries do not manufacture a global optimum/no-fit proof.

## O11 — Specialist billing guard and request-purpose quarantine

**Partially supported observation; reject the 503 change as a bug fix.** Our
503→Luna success case finishes with no Sonnet call and telemetry retains
`transport_cost_unknown=1`. The 429 positive control still uses Sonnet. This is
the settled billing policy: an indeterminate dispatched request may have incurred
cost, so missing reported cost cannot be assumed zero. Source 186–189, 213–231
and 1322–1324. Restore Sonnet only after a supported way to establish compatible
cost accounting, not because a status code looks retryable.

The relation shape key contains response mode and purpose, not actual content
(1285). A synthetic first-record-specific 400 then sends every later relation to
Luna, while compilation and approval remain available on their other models.
That broad *within-task* quarantine is reproduced. It complies with the existing
task/shape isolation rule; the review has not established that a real generic400
proves a narrower content scope. This is a granularity/performance concern unless
structured error evidence supports a narrower scope, not global model loss.

**Decision/acceptance:** retain conservative indeterminate billing and cross-task
availability. Consider a stable supported request-feature/schema signature and
explicit diagnostic scope when justified; do not key solely on raw content to
evade a genuine incompatible shape. Verify 400 on relation leaves compile/reply
available; structured model/account scope and wrong-model/thinking quarantine
remain distinct; no unpriced Sonnet dispatch after indeterminate cost.

## O12 — Wrapped conditional approval

**Confirmed robustness defect.** With a 60-credit item, actual shopper reply
`{"reply":"Yes, but only if it costs under 50 credits."}`, and an explicitly
wrong extractor returning yes with the **actual inner text as its exact source
quote**, the artifact buys in six steps. The same text as a bare string blocks
after four steps. Source 1455–1465 and 1489–1490. See the O12 paired cases.

An invalid `json.dumps(dict)` source quote containing fabricated formatting would
mask this defect; our probe deliberately uses a valid exact substring. A correct
interpreter rejects the condition, but that does not remove the deterministic
wrapper gap. No real model failure frequency is inferred from this forced case.

**Decision/acceptance:** unwrap only valid single answer wrappers before lexical
guards, preserve every field of compound replies, represent typed material
conditions/revisions with exact scope, and keep consent unresolved until the
condition is satisfied or clarified. Bare/wrapped forms behave identically;
under-50 condition never authorizes a 60-credit cart; unrelated metadata/error
objects cannot become affirmative consent. Do not remove independent guards in
favor of unverified interpreter output alone.

## O13 — Product-dependent message phase

**Partially supported.** A duty with `when:after_selection` and sourced shopper
text requiring the chosen product is sent as the first action, before search,
then the run buys. The optional phase field is accepted but ignored by the
upfront nonapproval-duty loop (1722–1742). See O13 case. That phase is not a
fully documented current runtime protocol, so a fixture merely inventing a
dependency value cannot demonstrate a supported path has regressed. The actual
request still needs a representation that preserves this temporal obligation.

Dependencies among known completed duties are supported (1724), and genuine
required pre-search reads/messages should remain early. The defect/feature gap
is selection-dependent duty representation and scheduling, not that all required
messages are misplaced. The review's fixed "I picked a widget" also fails to
identify an actual chosen product, so sending that same vague text later alone
would not implement the complete requirement.

**Decision/acceptance:** define validated phases and dependencies on selection,
actual cart, fresh quote and approval, plus evidence-backed dynamic message slots.
Selected-product duty follows real selection and names the exact product/SKU;
required initial procedures retain their order; cyclic/unsupported obligations
cannot be marked complete and cannot authorize terminal execution.

## O14 — Raw JSON approval presentation

**Confirmed presentation issue, not independently a wrong-purchase result.**
The O14 case asks `May I buy [{"id":"a","item":"1","quantity":1,"sku":""}]
for 30 credits?` (1800) and finishes correctly. It contains the internal item key
instead of the observed product title. The claim that this increases real
counterquestion frequency is plausible but unmeasured.

**Decision/acceptance:** generate concise title, exact SKU where applicable,
quantity and current payable amount in plain words. Preserve exact fixed text
where the shopper expressly required it and preserve the underlying exact-action
approval binding. Title collisions and variants must remain distinguishable;
cosmetic text must not hide a basket or final-price change.

## O15 — Claimed waste and negated revisions

**Partially supported; assess the five subclaims separately.**

1. **Three selected reads: observation confirmed, removal rejected by default.**
   O14 reads a three times: initial discovery, preapproval validation and
   postapproval validation (1779–1788). These are deliberate freshness gates,
   useful for prices/stock changing during approval. Do not remove them as generic
   waste. Only an actual unchanged revision/reservation/atomic guarantee may
   justify reuse; see the separately recorded stockout follow-up.
2. **Identical unresolved preference retry: confirmed, bounded.** O6/O15 asks
   brand twice verbatim; attempts are capped at two (1695–1704). Rephrase once
   precisely or stop with that field unresolved; never equate uncertainty with
   no preference. This is not an unlimited retry loop.
3. **Membership question while price unknown: observation confirmed; "cannot
   unblock anything" rejected as universal.** Our O15 rival case asks once and
   stays unknown because no price source is available. However a No can eliminate
   the rival and thereby resolve a competing optimum, and an actual quote/cart
   action can later resolve price. Those are useful paths (1578–1615). Prioritize
   questions by which unknowns can actually affect the feasible frontier and
   acquire affordable price evidence first when it dominates question value.
4. **Sonnet used for preferences: allocation fact supported; quality benefit
   unresolved.** Every `interpret` purpose uses the same specialist-first policy
   (186–189); optional field replies may consume the two-attempt allowance before
   approval. A paid-model or live-performance gain from reservation has not been
   measured. Consider subtask priority and reserve without weakening the billing
   guard, bounded fallback or nonthinking policy.
5. **Negated revision substring: confirmed robustness defect.** O15 supplies
   actual reply "Do not lower my budget to 80 credits." and a deliberately wrong
   extractor quoting the contained text "lower my budget to 80 credits". The
   budget changes from100 to80, with fresh approval later, despite the negation
   (1205–1229, 1455–1460). Exact substring provenance does not prove assertion
   polarity. Validate the full actual proposition, preserve negation/conditions,
   and confirm a source-scoped ambiguity rather than applying the proposed value.
   The test demonstrates an erroneous request mutation; it does not claim that
   every such mutation produces a wrong terminal purchase.

**Acceptance:** stale stock/cost cannot survive an approval refresh; unresolved
property retries are bounded and purposeful; definitely irrelevant rivals consume
no questions; price/membership acquisition can still prove an optimum when both
have valid sources; negated/unrelated budget language changes nothing even with
an overconfident malformed interpretation; fresh explicit budget revisions still
work with cost recomputation and reapproval.

## Priorities for the later authorized code update

1. Wrong-consent/request-mutation boundaries: O12 and O15.5, typed reply handling
   from O9, exact proposal refusal/recovery from O4.
2. Grounded message compatibility O3 and action-local recovery O8, with the
   user-requested full actual cart stockout recovery evidence retained.
3. Cart and procedure phase gaps O7/O13, source-scoped new predicate O5.
4. Bounded semantic repair and retrieval O9/O10; profile-informed observed-field
   questions O6; factual approval wording O14.
5. Measure scheduling refinements O11/O15 separately. Retain valid global
   objective/no-fit uncertainty, billing conservatism and freshness checks.

These are change decisions and acceptance targets, not implemented fixes. The
original 1,070-test result is a baseline reported by the review/root, not a claim
that these newly demonstrated cases pass as desired behavior. This audit's 37
cases passed their recorded-observation assertions on the unchanged artifact.
