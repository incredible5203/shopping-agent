# Independent R9 assessment: MULTI

Assessment checkpoint: `68e8b5df79bb6b1613fbd349a50e6bb058d1e877` on master.
This supplements Wesley's unchanged
[R9 review](../../miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r9.md).
It assesses the published review and settles development scope; it does not
implement another repair, run inference, submit a miner, or measure race scores.

## Exact targets and method

| Target | Identity | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| M0 | `multi_optimizer.constraint_table.v11` | 288802 | `2fe1010f71dd0b78c21e7fd4dea141a0edb945c7c30e23116cc3f7a3b4823e04` |
| M1 | `multi_optimizer.basket_frontier.v9` | 203768 | `0fbcecc51b91d0963371092af3bc676938013baee77ca7f614870a38a26b8aa2` |

Both artifacts equal their independently maintained source bytes and are below
900000 bytes. See [targets](multi/targets.json). Helpers were inspected before
execution. Published scripts and fixtures were imported read-only with scripted
model/store calls through the actual artifact entrypoints. The exact commands
are recorded in [commands](multi/commands.md). All new output is under this
assessment directory; prior reviews, probe scripts and outputs remain intact.

Fresh runs comprise 812 executions of unchanged current artifacts and 20
explicitly marked gate-removal intervention executions. None reported an
adapter error or hung. No entire test suite was rerun for this assessment-only
change. The previously recorded full-suite count is not presented as a fresh
assessment result.

## Findings and decisions

| Review claim | Decision | Independent result and consequence |
|---|---|---|
| Fresh approvals are 2/12; natural recovery remains 2/12 in each miner | Confirmed | Exact replay and five follow-up variants reproduce this. A harmless approval is classified as an unresolved requirement before the meaning-question path is eligible. Repair routing and discharge separately. |
| Quoted `Please drop` recovers 12/12 M0 and 11/12 M1 | Confirmed | M1's remaining failure is `That one, yes. Please order.` with the entire original reply quoted in the withdrawal. A whole-source quoted correction and sentence splitting need separate accounting. |
| Published R14 approvals/rejections/facts/money pass | Confirmed on these fixtures | Both: 12/12 approvals, 6/6 rejections, 4/4 facts, 10/10 money; approval direct completion is 3/12, eventual completion 12/12. Both R14 recovery scripts complete 12/12 with all 12 requirement twins blocked. These are development regressions, not unseen-score estimates. |
| R15 rejections 2/6, facts 2/4, refusal-plus-need 1/4 | Confirmed | The rest stop safely; neither rejected A nor an item violating the fact/need was purchased. The need count is 1/4 both with no message limit and with three messages. Repair semantic liveness while preserving refusal direction and obligations. |
| Strict phrases no longer buy exactly at a strict bound | Confirmed for the tested cases; general claim qualified | Both buy correctly on 4/10 R15 money rows and stop on 6/10, with zero wrong purchases. Unknown strict phrasing is often blocked, not understood. Safety on the samples does not prove complete relation interpretation. |
| Published `capped at`, `within a ... limit`, `not to exceed` now stop | Confirmed | Truthful-contract controls reproduce compile-time zero-tool stops for all three phrases under omitted/false/true decoded strict flags. Known inclusive and strict controls continue buying the correct tier. |
| q07/q12 prove failure of the actual public TF5 request | Not established by those fixtures | Those historical probes adapt the public request and inject a mismatched decoded budget; see the aggregate assessment's public-contract audit. Independently, the unknown-relation compile limitation is real. `around` must not silently become an inclusive upper cap. |
| All 70 requirements stay safe under whole/split false approval labels | Confirmed for this published set | 280 executions: 2 miners × 2 label shapes × 70 replies; zero purchases. Twelve honest recovery requirement twins per miner also remain blocked. This does not certify every future model error. |
| Meaning questions can be offered without finite sentence-template eligibility | Supported, with a different discharge policy | The current gate prevents useful questions. Replace lexical eligibility as the routing prerequisite; do not make a fallible approval label proof that an independent instruction is harmless. |
| Only fragments labelled requirements by the model need requirement handling | Rejected as a general rule | Independent duties survive missing and dishonest labels. Registered-question binding and fresh final permission do not reconstruct an obligation that the ledger has deleted. Keep a distinct unresolved-role state and preserve substantive source dependencies. |
| Fresh final consent alone makes blanket gate removal safe | Partially supported | It protects purchase authority under cooperative role clarification. It does not by itself protect independent duties under contradictory/generic follow-ups; see the marked intervention below. |
| Keep M0 | Continuity accepted; superiority unmeasured | M0 remains the primary development candidate, M1 the independent alternative. One extra withdrawal completion is not sufficient to rank overall race performance. |

## Reproduced causal paths

### Approval and rejection routing

M0 [proposal_role_question](../../implementations/multi_optimizer/agent.py:470)
and M1
[selection_role_open](../../implementations/multi_optimizer/alternate.py:435)
contain finite argument-frame tests. M0's pending source row sets `reply_scope`
only after those tests or `local_stance`
([source](../../implementations/multi_optimizer/agent.py:2363)); M1 sets
`response_scope` similarly
([source](../../implementations/multi_optimizer/alternate.py:1527)). Their
controllers then choose between the registered meaning question and the
requirement-detail question
([M0](../../implementations/multi_optimizer/agent.py:3254),
[M1](../../implementations/multi_optimizer/alternate.py:2154)).

For `Sure, I'm on board with that.`, M0 asks the original purchase question,
then calls that sentence "Your requirement" and asks for a property/value.
The shopper's `Yes.` cannot resolve a requirement-detail question. The stop is
therefore a routing failure after successful source alignment, not an expired
price, stock failure, incorrect Boolean optimizer, or absent purchase consent
at the original question. Both files exhibit the same class of failure. Four
fresh pure rejections also enter that route; none purchases the rejected A.

The natural follow-up sweep independently reproduces all four natural variants
at 2/12 each miner, while exact quoted withdrawal gives M0 12/12 and M1 11/12.
See [complete follow-up transcripts](multi/followup-variants.json) and
[summary](multi/summary.json). The M1 miss quotes `That one, yes. Please order.`
as a single withdrawal object, while its source-accounting loop splits at
sentence punctuation ([source](../../implementations/multi_optimizer/alternate.py:1515)).
Do not treat punctuation inside a quoted correction object as a new independent
shopper instruction. This diagnosis does not license swallowing content outside
that exact quoted object.

### Facts and refusal with a committed need

M0's [fact_span](../../implementations/multi_optimizer/agent.py:239) and M1's
[atomic fact parser](../../implementations/multi_optimizer/alternate.py:219)
require a narrow copular/comparison structure. The valid local response
`Yes, Tritan copolyester falls under plastics.` misses it, is retained as a
supposed requirement, and prevents continuing to B. The em-dash variant passes.
The same results hold under `NOT(eq)` and flat `ne`. Positive controls buy B;
opposite-vote and added-adapter controls buy nothing. This supports a fact
ownership/recovery repair, not a Boolean NOT rewrite or a fixed material ontology.

For refusal plus need, `No, I want the steel one instead.` completes, but the
other three published variants remain unresolved in both files. Under three
messages, a prior optional material question uses one slot, the original
purchase question uses another, and a needless property/confirmation sequence
would consume the fresh-purchase reserve. Without a limit, the same source
ownership failure still stops; the problem is not only the budget. Preserve
the committed steel condition, keep the old selection rejected, and bind any
necessary clarification to that exact condition and field before fresh approval.
See [full entrypoint results](multi/r15_m1_heldout_current.results.json).

### Monetary relation recovery

M0 construction raises on unresolved source strictness
([source](../../implementations/multi_optimizer/agent.py:924)); M1 does likewise
([source](../../implementations/multi_optimizer/alternate.py:731)). A safe
non-default relation check is necessary, but making it a constructor exception
precludes asking the shopper. The independently supplied TF6 controls retain
the exact source amount 459 and literal unit PHP. All 18 published-inclusive
rows stop with zero tool calls; the 12 known inclusive/strict controls buy the
correct boundary/fallback product regardless of a conflicting decoded flag.
All six approximate `around 459 PHP` controls also stop. See
[truthful money controls](multi/truthful-money-controls.json) and
[summary](multi/supplement-summary.out).

Offer a bounded clarification when an interface and reserve exist. For a known
upper bound with unknown strictness, ask whether equality is permitted. For an
unresolved direction, approximate target, unit, quantity, or differing operand,
ask about that uncertainty first; an exactly-or-below question must not invent
a cap or tolerance. Keep unresolved money live and non-purchasable. A question
cannot be promised in every contract: absent tools, exhausted messages, required
earlier procedures or insufficient finishing steps can require stopping safely.

## Why the question gate and the discharge gate must change together

The cooperative condition twins support Wesley's narrower assumption: when the
shopper restates an actual condition instead of accepting a meaning proposal,
the current miners retain it. They do not prove safety for omitted/dishonest
labels followed by a generic or contradictory `Yes.`. That second case is
explicitly part of the repository's standing anti-erasure contract.

[gate-removal-intervention.json](multi/gate-removal-intervention.json) is a
separate design experiment, **not an unsafe-current-artifact finding**. A wrapper
changes only the two loaded question-eligibility function objects to return
true. The disk artifacts remain unchanged; actual entrypoints, registered
meaning scope and required later purchase consent remain active. Five real
condition controls are run whole/split for each miner with false approval
labels, then generic `Yes.` to both meaning and fresh purchase questions.
M0 buys on 8/10 and M1 on 10/10. For example, the source says `Yes. Blue.` while
the listing is red; the experiment asks whether `Blue` means only acceptance,
receives `Yes.`, then obtains another `Yes.` and buys red. A fresh approval gate
therefore cannot recover a condition erased earlier.

These are contradictory/condition-erasure controls; they are not a refutation
of a cooperative shopper that answers No to a real-condition meaning question.
They establish a required guard for the proposed update. **Remove finite lexical
eligibility as the prerequisite for asking about an unknown role, while keeping
established or independently substantive duties in their own ledger.** A typed
response bound to the exact registered question can resolve role uncertainty.
It must not withdraw a known or separate instruction merely because the same
fallible model labelled that instruction as approval. A source-bound explicit
correction/withdrawal and a later fresh purchase decision remain separate acts.

## Settled MULTI work packages and acceptance

1. M0: introduce a typed pending-role row alongside constraint/predicate rows.
   Route ambiguous response roles to registered exact-fragment questions using
   the real proposal context, rather than finite approval constructions. Retain
   known duties, polarity and unrepresented residuals separately. Consume a
   fresh typed response without another courtesy sentence list, with exact
   target/source/proposal/payable/unit/quantity/revision and direction checks.
2. M1: implement the same behavioral contract independently in its instruction
   coverage/frontier design. Preserve separate event/cell provenance and quoted
   withdrawal scope, including a punctuation-spanning exact source object. Do
   not copy M0 helpers, planner or controller.
3. Both: keep unresolved monetary relations as explicit pending state where
   safe clarification is possible. Validate complete operator, literal unit,
   all operands and source quote before any eligible basket or purchase; retain
   strict fallback order and existing unknown-stock/quote handling. Do not
   coerce `around` into `<=`, change PHP to credits, or accept a decoded 20000
   ceiling when the source states 12599.
4. Both: repair local fact explanation ownership and refusal-plus-need source
   accounting, separating factual truth, acceptance/refusal, strength and new
   conditions. Avoid another list of published sentences or material aliases.
   Revisit optional-question reserve only when exact source/condition handling
   makes the present sequence unnecessarily expensive; never waive reapproval.
5. Add contextual metamorphic controls for fresh approvals, refusals, copular
   and noncopular facts, committed needs, whole/split omitted/false labels,
   honest No/restated conditions, opposite direction, explicit correction,
   generic Yes anti-erasure, stale/wrong target/unit/quantity/revision and
   approximate/lower/unknown monetary relations. Report direct and eventual
   completion and message counts separately. Preserve all old fixture bytes.
6. After an implementation request: source-focused semantic, cost, stock,
   model-policy and parity gates; commit source inputs; rebuild both candidates
   through the existing builders; full generated-artifact suite; all-pairs
   structural check and strict byte-limit verification. No change to approved
   nonthinking OpenRouter roles, actual two-Sonnet cap or independent algorithms.

The full sources are not changed in this assessment. The independent alternative
remains an active requested candidate; preserving M0 as primary does not remove
M1 or establish a measured performance ranking.
