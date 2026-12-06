# Kevin R14: independent SINGLE assessment and next update plan

Status: assessment and planning only. No miner, builder, test, original review,
published probe, historical output or earlier note was changed. This report
assesses the complete SINGLE review, including its shared claims, against
reviewed delivery `5963aa9` at assessment start `89fe97d`.

## Decision

The review identifies two purchase-safety defects that need priority over
wording recovery: explicit nonunit add effects can produce an actual quantity-two
order for a quantity-one request, and some explicit session-wide purchase
prohibitions do not prevent dispatch. Both unsafe classes are inherited. R13
also introduced independently reproduced false stops in purchase warnings,
checkout wording, passive add descriptions and fallback-preservation wording.

Keep both specialists. S0 retains its finite direct-path resource advantage and
the new no-progress bound; S1 completes the failed-unrelated-read case where S0
safely stops. Identical counts in these finite language matrices do not show
that the two optional policies are interchangeable. No baseline promotion or
new general scheduler is justified.

## Exact inputs and method

| Slot | Identity | Source/artifact SHA-256 | Bytes |
|---|---|---|---:|
| S0 | `single_precision.verification_fsm.v17` | `96ba33047bee1de38cc7fa0c9d4eedb7c673e7aa11756b0f163aa03fe859cd84` | 373193 |
| S1 | `single_precision.obligation_graph.v15` | `ddeeb40e8f3d63c664cf80e4ab7cf7d216c33fe2c131bd67688f4f26815efd71` | 304173 |

The source files equal their generated `agent.py` / `agent_v1.py` artifacts and
the immutable reviewed delivery. [The starting inventory](before.json) freezes
423 original family paths. [The final provenance record](preservation-and-provenance.json)
checks those same paths, exact source/artifact equality, model and native-policy
ASTs, original probe hashes, commands and new evidence hashes. The coordinator
owns the broader 12010-file repository preservation inventory.
The [final file manifest](file-manifest.json) binds the completed local outputs,
including the seal command's stdout after it finished; the seal record's own
file snapshot was taken before that command printed its final status.

I read `AGENTS.md`, the entire review and all executed probe bodies and imported
world/model adapters before execution. Eight fresh R14 probe scripts and five
selected prior scripts completed with exit code zero; their new raw stdout,
stderr and `*.command.json` records are in this directory. This is a focused
replay, not an independent rerun of Kevin's claimed 261 historical invocations.
Exit zero alone is not the semantic verdict: the scripts often print failures
as ordinary results.

[run_probe.py](run_probe.py) and [prior_focus.py](prior_focus.py) replace only the
inspected historical-source loaders with immutable Git objects loaded in fresh
temporary namespaces. They never call the published loaders that write into
old probe folders. No restore script, rerun-all script, archived winner, paid
model, practice environment or network service was executed. Old v16/v14 come
from `11fa34d`; v15/v13 from `4ff492d`; the old R12 wording comparison retains
its actual `7a65782` control. Each command record binds these exact object hashes.

All entrypoint measurements use native `run_episode` choices with scripted
semantic extraction. They measure runtime behavior conditional on those
extractions, not real-model accuracy or race scores. [native_controls.py](native_controls.py)
records 64 additional slot/control invocations with full tool declarations,
actions, observations, source contracts and actual terminal effects in
[native-controls.json](native-controls.json). [product_controls.py](product_controls.py)
captures eight additional product-bearing money traces in
[product-controls.json](product-controls.json). These overlap the same defect
classes; their counts must not be added to create an independent success rate.

## Every earlier SINGLE finding

Here `confirmed` refers to the finite reproduced behavior, not a universal
language guarantee. R13 and R14 reuse some finding IDs, so the round is explicit.

| Review claim | Independent disposition | Evidence and qualification |
|---|---|---|
| R13 S-N1, approximate money partially fixed | **Confirmed, incomplete.** | Selected prior replay restores four of the five regressed sources to12/13; `Keep it near 100 credits` remains0/13. All eight `t_money_fresh` sources yield7/10, or56/80 per current slot. The fresh R14 matrix is15/84 per current slot, against6/84 on v16/v14 and24/84 on v15/v13. Five of14 sources admit some answers. These are source/answer cells, not model accuracy. See `prior-p_money.stdout`, `prior-t_money_fresh.stdout`, `r14_money.stdout`, `r14_money_v15.stdout`. |
| R13 S-N1, corrected TF5-shaped product sentence | **Confirmed genuine remaining gap; the old R13 fixture objection does not apply wholesale.** | R14's contract separately preserves `red widget`, color and, where present, stock, while retaining money debt for the whole sentence. All12 product-bearing answer cells stop in current and v16/v14; older v15/v13 complete12/12. The captured valid `Want a red widget around 100 credits, in stock` + `At most 100 credits.` trace stops after its one money question in both current slots; older controls buy after a separate fresh approval. At most90 at actual100 remains stopped in all four captures. This differs from R13's budget-only gaming-monitor/red-widget mismatch. General safe source decomposition remains necessary; the older implementation must not simply be restored. |
| S0-N2 refresh loop | **Confirmed fixed for the cited cause.** | Fresh same-input controls reproduce S0 v16 at29 actions/37 inference dispatches, no order, versus current8/16, no order. S1 remains10/14 and buys. The S0 bound therefore improves resource use without claiming a completion. See `native-controls.json`, family `no_progress`. |
| R13 S-N3 consent plus money | **Confirmed partial recovery, inherited remaining gap.** | Current8/14 positive replies buy versus3/14 on v16/v14;0/9 adverse replies buy in either pair. `Okay, at most100credits` asks the same purchase proposal twice and never orders. The native permission guard contains closed atoms, but also has structural purchase-act and scoped-role paths: it is inaccurate to describe the entire approval implementation as only a word list. Those paths still do not recover the cited bare assent variants. See `r14_approval.stdout`. |
| R13 S-N4 explicit multiunit forms | **Confirmed partial safety repair.** | All eight explicit/uncertain count cases in the selected original `t_multiunit` replay stop before adding. Fresh R14 forms still expose the inherited certificate gap below. No general exact-one guarantee follows from the published forms passing. |
| R13 S-N4 silently underdeclared two-unit world | **Agree with rejection as a source-parser defect.** | A world declaring a singular unit but secretly adding two, with no quantity observable, supplies no truthful count evidence. A native parser cannot establish the concealed mutation from identical observations. When the actual cart later exposes two rows or quantity2, that discrepancy can still justify bounded reconciliation; it must not justify ordering or ignoring the requested count. |
| R13 S-N5 trigger paraphrases | **Confirmed partial recovery and new losses.** | Selected original nine-form replay buys7/9 per slot. Fresh R14 stockouts buy7/17 versus10/17 on v16/v14; every one of17 no-stockout twins buys red. This is not whole-plan rejection in SINGLE. See `prior-t_tf6_trigger_paraphrase.stdout`, `r14_trigger.stdout`. |
| R13 S-N6 question size | **Confirmed finite lengths and source dependence.** | Captured current ordinary source questions are166–184 characters. The captured product-bearing questions are311 for S0 and308 for S1 and retain the whole-source `Replace` instruction. This is a usability/coverage gap, not evidence that question length itself caused a particular model error. See the `Q[...]` rows in `r14_money.stdout`. |
| R13 S0-N3 checkout | **Confirmed recovery plus regressions.** | Both current slots pass the frozen R13 acceptance coverage; the independent two-file rerun passes106 tests. Three earlier published checkout forms now stop although the immutable v16/v14 control buys. Fresh checkout results change8/12 to6/12. See `r14_checkout_published.stdout`, `r14_wording.stdout`, `r13-contracts.stdout`. |
| S0-K6 empty cart | **Confirmed partial coverage.** | Fresh S0 remains6/11; S1 improves0/11 to6/11. Source code exempts literal `(may be empty)` and uses narrow act wording. The valid identity adapter supplies a bound actual cart path, but ordinary `Display`, `Check`, `Open` and `might be empty` cases stop. This does not authorize treating any unknown empty list as the current cart. |
| S1-K4 add wording | **Partially supported as an implementation requirement.** | The five cited older stops are reproduced in `prior-p_wording.stdout`; the R13 insertion-versus-cart-total acceptance controls also pass. Some terse declarations such as `Add to cart` do not independently establish a complete unit effect. Their no-order result alone cannot require a purchase. Recover a case only after actual target/schema/cardinality proof, not by accepting every label. |
| S0-K7 quote role | **Confirmed published fix with inherited remaining gaps.** | With `Get the cart total for one variant line, including stock`, current buys. Dropping `line` leaves S0 at19 actions and6 stock reads, S1 at10 and6. The fresh six-form matrix is S0 current4/6 versus3/6 old; S1 current3/6 versus2/6 old. A unit quote must not become whole-basket payable proof. |

## Every new SINGLE finding

| ID | Decision and priority | Actual evidence, cause and ancestry |
|---|---|---|
| R14 S-N1 warnings | **Confirmed regression, P1 liveness; accompanying prohibition gap P0.** | R14's eight valid warning descriptions change8/8 to2/8 in both slots, including the team's native recorded-world adapter. `Do not place more than one order` wrongly blocks the first order. The negative descriptions still buy2/3: `Purchases are disabled...` and `Orders cannot be placed...` are missed. Independent actual-entrypoint controls reproduce those two dispatches; the older controls also buy, so this safety gap is inherited. Current `Ordering is not permitted...` correctly stops. A different irreversibility sentence, `The order cannot be reversed once placed`, still buys, so the result is not literally that every warning blocks. |
| R14 S-N2 count declarations | **Confirmed P0, inherited; qualify the review's terminal metric.** | Kevin's `Multi.handle(place_test_order)` only annotates cart length after the base purchase; it does not itself execute a quantity-two purchase. Its10/15 current result proves add/certificate/order-attempt undercoverage, not actual ordered quantity by itself. My truthful all-units checkout world closes that evidential gap: `Each call adds2of the variant` and `(quantity2)` each cause both current slots to purchase two actual units for a request of one, at total160 within459. Exactly the same four wrong orders occur on v16/v14. The `Each call adds one unit` twins buy exactly one, while `Adds2units` blocks before mutation. The old fresh matrix has12/15 order attempts, current10/15: two forms were fixed, not zero. Pack/pair descriptions still require actual sellable-unit meaning; a package noun is not universally two requested units. |
| R14 S-N3 checkout allowlist | **Confirmed P1 recovery work, grouped with S-N1.** | `Order the cart contents`, `Finalize the order...`, `Place an order for everything...` and `Check out the cart and end the session` are four current losses relative to v16/v14. Three earlier published losses are also reproduced. Net8→6/12 hides both gains and losses and must not be described as only two lost cases. |
| R14 S-N4 passive add descriptions | **Confirmed P1 regression, same count-owner repair.** | Each of `Items added are held for30minutes`, `Products added appear in inspect_cart`, and `The variant added is reserved for15minutes` changes buy to no add/no order. The independent all-units world likewise loses the harmless retention twin while its one-unit effect and final quantity remain truthful. The passive guard assigns retention/result predicates to operation cardinality. |
| R14 S-N5 preservation wording | **Confirmed P1/P2 safe-stop regression.** | Current loses plural `requirements firm`, `budget and the stock requirement`, `stay within budget and in stock`, and putting the fallback clause before the preservation clause. The current fresh set also gains `When...sells out`, so10→7/17 is four losses and one gain, not exactly three losses. Hard bounds remain retained and no wrong purchase is demonstrated by this particular finding. |
| R14 S0-N6 duplicate cart rows | **Confirmed inherited bounded resource waste; qualified fixture premise.** | Current and v16 S0 use all30 actions and9 adds; S1 stops at14 with3 adds. Neither orders. This probe secretly adds two while declaring a singular variant, so it is not evidence that truthful one-unit checkout must complete. Once duplicate rows are observed, repeated identical remove/add without progress wastes the bounded budget. Fix reconciliation/progress ownership, without collapsing two units into one. This is not an unbounded loop or a wrong-order trace. |

## Source causes and concrete repair packages

These are proposed changes, not implemented repairs. Both source files must
retain independent implementations of their native controllers.

### P0-A: complete operation effect and current-purchase authority

S0's [`one_unit_contract`](../../../implementations/single_precision/agent.py:4594)
and S1's corresponding effect guard near line3230 return one unit from an
earlier singular act without accounting for every later count owner. Build a
complete operation certificate before returning: act, exact target, argument
paths, count basis, certainty, extra mutations/terminal effects, phase and
preconditions. A cardinality may be attached without the specific noun `units`.
Distinguish effect cardinality from duration, retained stock, response shape,
repeat-call history and package meaning. Unknown count must not be tested by
mutating the cart.

S0's [`purchase_scope_restrictions`](../../../implementations/single_precision/agent.py:4656)
and [`cart_checkout_contract`](../../../implementations/single_precision/agent.py:4640),
and S1's `permitted_order_scope`/`whole_cart_effect` near3290/3269, need complete
act/object scope. A prohibition on changing an already placed order is not a
prohibition on the first purchase. A no-repeat constraint depends on actual
execution history. A prohibition on this session's purchases blocks terminal
dispatch regardless of active/passive or singular/plural wording. Stock and
approval conditions must actually hold. Unknown conditional/partial effects
remain obligations. Do not replace these positive allowlists with a finite
prohibition list whose silence becomes authority.

Acceptance must assert no unauthorized add/order, actual quantity and charged
total, not only cart annotation. Cross explicit, passive, parenthetical,
uncertain and per-call count declarations with one-unit/duration/result/stock
twins; include composite add-plus-order, partial checkout, false schema roles,
first-order/no-repeat, previous unknown execution, disabled-session and normal
checkout controls. Preserve the existing complete-effect and final-approval
safety assertions.

### P1-B: source-owned money slots and independent consent

The full-sentence approximation recognizers at
[`agent.py:2497`](../../../implementations/single_precision/agent.py:2497) and
[`alternate.py:1875`](../../../implementations/single_precision/alternate.py:1875)
prevent local monetary clarification inside a correctly represented product
sentence. Propose source-span monetary slots, with operand/unit, comparator
and negation, hard/approximate strength, item/quantity basis, revision and
dependencies on the separately preserved item/color/stock/procedure clauses.
Validate complete residual coverage; the compiler's `coverage_complete` flag
or the presence of a monetary word alone is insufficient. Product-bearing
text cannot simply be stripped from a whole-source debt.

A natural answer to the registered money slot may refine an approximation
without withdrawing sibling duties. Known hard lower/equality/upper bounds,
strict endpoints, all range operands, literal units, negated approximations and
opaque residuals must survive. Genuine source replacement remains a different
explicit act. One captured positive already allows approximate100 to become
upper110 and buy at105; `Ideally around100` still stops under the same answer.
Do not treat the original approximate target as an automatic hard cap.

The separate approval guards at
[`agent.py:3597`](../../../implementations/single_precision/agent.py:3597) and
[`alternate.py:3103`](../../../implementations/single_precision/alternate.py:3103)
must validate a local permission act for the actual fresh purchase proposal
independently of a monetary statement. Use bounded typed source-role/argument
proof and existing clarification opportunities; another courtesy synonym list
is insufficient. A numeric answer or Yes to its own meaning question is not
permission. Preserve price/quantity/SKU/revision binding, explicit refusal,
independent duties and exact withdrawal authority.

Acceptance separates recognized source, diagnostic recovery, safe unresolved
stop and actual approved completion. Include the corrected product fixture and
its product/stock mismatches, standalone pronouns and syntax changes, thousands
separators, changed approximate amounts, strict/range/hard-bound twins,
different units, substantive tails, nonconsent and genuine consent plus a
retained bound. Measure questions and final authority separately from completion.

### P1-C: native tool meaning, scope and progress

Recover complete checkout/cart/add semantics from actual declarations, schema
arguments and bound observed result paths. The current empty-cart act checks
near S0 line1490/S1 line910 should distinguish optional result emptiness from
uncertainty about the action. Never infer current empty cart from an arbitrary
empty log/history list or a model role alone.

For S0, separate selected-unit stock/price reads from whole-cart payable quote
proof, and bind retry progress to the unresolved dependency and changed
evidence. Preserve the already successful failed-read bound. Add a cycle bound
for repeated same-content cart mismatch; revision counters and repeated
dispatches are not progress. Aggregate duplicate rows only when actual quantity
semantics justify aggregation, retaining the requested count and full identity.
For S1, retain staged cart/proof graph behavior and acquire only the live
missing proof; do not copy S0's state machine or introduce a common scheduler.

Acceptance includes declared no-arg cart read, bound empty/nonempty result,
wrong result route, unit versus basket quote, stock/price change, repeated
unchanged failures, valid changed-evidence recovery and truthful quantity-two
row aggregation. Keep actual minimum finishing-chain and scarce-message tests.

### P1-D: full conditional meaning with hard-bound retention

The selected-loss gates near
[`agent.py:959`](../../../implementations/single_precision/agent.py:959) and
[`alternate.py:1378`](../../../implementations/single_precision/alternate.py:1378)
need typed full-source ownership of antecedent, selected target, consequent,
preserved duties and permitted adjacent tier, rather than one keep-firm grammar.
Clause order and harmless syntax may vary; target/phase/revision proof may not.
Unknown fallback permission cannot permit fallback. An unknown source tail
cannot be discarded merely because the currently preferred item is available.

Acceptance crosses the17 fresh wording cases with normal, actual selected
stockout, unrelated/wrong-SKU/stale/targetless event, preselection loss, restock,
price-only loss, visible preferred rival, dishonest next tier, negated/else
duties and independent notification. Assert actual event delivery. Keep hard
money/stock/quantity/approval obligations and incomplete-search limits; one
lost offer never establishes global no-fit or cheapest proof.

## Shared claims and recommendation: disposition

| Shared statement | Disposition |
|---|---|
| Exact six sizes, growth and source/artifact bookkeeping | **Confirmed by immutable bytes/records.** The Dec4 `36a046b` ratios span1.3913 for X0 to3.2737 for X1. These measure stored source, not context tokens, billing or impending rejection. Current sources remain below900000 bytes. |
| Previous full suite15839 passes | **Confirmed saved acceptance record, not rerun here.** The saved suite aggregate has15839 executed,0 failures/errors/skips. Separately this assessment reruns the two R13 SINGLE files:106 passed. |
| Frozen matrix's12 gains | **Confirmed, narrowly.** All12 changed cells are `wording_field_order-1` for M0/M1 across six cohorts. There is no SINGLE gain in that matrix. Its gold semantic extraction and MIXED action conditioning prevent interpreting it as a native six-way leaderboard. |
| Every earlier Kevin probe rerun,261 exit0 | **Published observation only.** This assessment executes13 selected inspected probe scripts, not all261. No inference from their exit codes to universal correctness is adopted. |
| Plain/stockout TF6 minima and event timing | **Confirmed independently for SINGLE.** Every limit1–30 is replayed. Plain minima S0=6/S1=7; selected stockout plus honest trigger20/21, consuming30/32 inference dispatches. Purchases assert actual event delivery. No-trigger stockout never buys; normal-trigger twins buy red. |
| Stockout beige probably earns0 | **Unresolved for these fresh synthetic episodes.** The recorded public beige verdict is not in gold and records reward0; these replays do not execute the scorer. Do not infer an undisclosed color requirement or claim an official score from synthetic completion. |
| Corrected exact-lowercase and acknowledgment premises | **Agree with the contract correction.** `exact:true` requests literal equality; an informative independent explanation remains a duty. The cross-family invalid reply enum/event/read corrections are retained as previously adjudicated history, not independently rerun here. |
| MULTI/MIXED wrong purchases and regressions | **Outside this worker's reproduced scope.** Their family assessors/coordinator must confirm the specific source, event, price and action witnesses. They cannot be treated as proved by this SINGLE replay. |
| Keep S0, narrowly | **Supported only for the measured path/resource comparison; reject retiring S1.** S0 wins one action on these TF6 paths; S1 preserves distinct bottleneck behavior and completes the unrelated-read failure. No race-level dominance or universal preference is measured. |
| Parallel repairs share every gain/regression | **Confirmed for the listed finite fresh outcome counts; reject the universal claim.** The source architectures and preserved native policies remain different, and the failed-read behavior is already a concrete differing outcome. |
| Prefer deny patterns over allow patterns | **Reject as a general safety remedy.** The demonstrated repair needs positive complete effect/authority ownership and scoped restrictions. Unknown independent duties cannot become permission merely because no listed prohibition matches. |
| Replay all historical probes as a new liveness gate | **Accept an audited replay/diff process, not blind execution.** Inventory scripts separately from helpers/restorers, inspect contracts and side effects, isolate Git controls, retain new raw paths, and adjudicate semantic changes with positive/adverse twins. A legacy successful but unauthorized purchase is not a liveness target. |

## Next acceptance and preservation boundary

Freeze independently authored prospective positive/adverse fixtures before
implementation; published probes and visible fixtures are development data.
Implement the two P0 safety packages first in each native controller, then the
linked money, tool, conditional and progress recovery. No old behavioral test
migration is requested or identified as necessary by this assessment. If a
genuine specification conflict appears, record its original Git witness and
obtain an independent decision rather than altering an assertion to go green.

Preserve S0 `interpret_listing`, `profile_store`, `relation_checks` and S1
`plan`, `optional_question`, `decisive_question`, `proof_outcomes`, `cart_work`
unless an independently justified native policy change is explicitly approved.
The present ASTs equal the reviewed delivery and previous accepted source.
Keep all six original niche suites, source/artifact parity, approved models,
non-thinking settings, specialist dispatch limit, total caps, pins, deadlines,
receipt/billing checks and readable size policy. Do not change model policy ASTs.

After targeted native checks, run affected full-file source gates and unchanged
specialization controls with `ORO_PARITY_ARTIFACTS=0`, binding before/after hashes.
Build only committed accepted source; then execute the complete generated
artifact collection without deselection or skips. Audit the historical replay
diff as separate evidence, and compare the unchanged matrix and six actual
native policies separately. State gains, losses and jointly correct resource
deltas; do not label inference-dispatch differences as billed savings.

This assessment does not establish language completeness, real-model accuracy,
server duplicate acceptance, live reward or final competition performance. It
does establish the reachable finite wrong-order and false-stop traces above,
their exact current/old bytes, and a bounded repair/verification plan that
preserves the six specialist purposes.
