# R13 SINGLE review assessment and next update plan

This is an assessment and plan, not an implementation. No miner, builder, test,
original review, original probe or old evidence was changed. The reviewed
delivery is `11fa34d`; assessment HEAD is
`598ed4672c7641f4afc872a67f63fced0b6bcbbf` (review additions only).

| Slot | Identity | Exact current source and artifact SHA-256 | Bytes |
|---|---|---|---:|
| S0 | `single_precision.verification_fsm.v16` | `ea53280f127b1c9a7a4575beb0045701732acfde927aa9bc22fa75447ec9ecc3` | 365728 |
| S1 | `single_precision.obligation_graph.v14` | `6557737b531c250a7be68e81a642e80f6621e8f141bde463148b9210a5ab2bb0` | 295956 |

The main accepted changes are: repair the unsafe declaration-to-one-unit
inference; restore source-scoped natural approximate-budget clarification;
bound S0's unchanged-evidence refresh loop; and repair remaining tool/result
contract liveness without weakening ownership. Keep S0 direct-proof economy
and S1 graph bottleneck priorities separate. There is no measured reason to
promote either candidate to a frozen baseline or to claim a competition score.

## Method and evidence

Read `AGENTS.md`, the whole Kevin R13 SINGLE review, all executed probe bodies
and their import helpers before execution. The review's proposed
`restore_old_agents.sh` was **not run**. Original `lib13.load_prev()` writes
historical files into the original probe folder, so the new
`run_probe.py` replaces only that helper with immutable `git show 4ff492d:...`
loading in memory. All original probe inputs and scripted outputs remain
unchanged. No network, paid inference, practice, archived winner execution,
submission, build or commit occurred.

`before.json` binds 74 relevant original files. Every `t_*.command.json`
records the exact command, probe SHA, four current source/artifact hashes before
and after, duration and the one read-only loader adaptation. Each command has
fresh `.stdout` and `.stderr` files here. `native_controls.py` and its
`native-controls.json` preserve fresh full native action/event traces and exact
Git-control hashes. `minimum-trigger.stdout` contains an additional exact
19/20/21/22-step sweep, rather than inferring a minimum from even limits.
`preservation.json` and `evidence-manifest.json` bind the completed assessment.
`replay-counts.json` records 858 invocations in the 14 published scripts plus
24 additional native/control invocations (882 with overlap). This is a work
inventory, not 882 independent tasks or an aggregate success percentage.

Independently rerun 14 focused published R13 scripts: money cause/fresh,
failed observation, multiplicity, wording, trigger/paraphrases, approval/plain
and richer source clauses, rank, ranges, prompt lengths, physical units and
provider framing. These are actual miner entrypoints with scripted offline
model/environment adapters. They are not real-model accuracy tests. The 199
old-script reruns, full prior test suite and frozen six-way matrix were **not**
replayed by this assessment; their earlier records remain earlier evidence.
Do not add overlapping row counts into a single success rate.

## New finding decisions

| Review ID | Decision | Independent result and qualification | Source / fresh evidence |
|---|---|---|---|
| S-N1 approximate-source regression | **Confirmed**, introduced in R12; universal wording claim rejected | In the fresh 8-source/10-answer matrix, five source forms fall from **3/10** old completions to **0/10** per slot. `100 credits is my limit`, `My budget is around 100 credits`, and `Spend about 100 credits` improve from 3/10 to 7/10. Ordinary `At most 100 credits.` fails after `I can spend about...`; explicit whole-source replacement still completes. Therefore it is not true that only `my budget is around...` can work. The separate published 8/13→0/13 and 12/13 figures use a different answer set and are not independently reproduced counts here. | S0 `initial_money_debts` at 2455–2482 and `clarify_initial_money` at 2505–2592; S1 `money_nodes` near 1830–1853 and `resolve_money_node` at 1883–1969. `t_money_fresh.stdout`, `t_money_cause.stdout`. |
| S0-N2 repeated selected refresh | **Confirmed resource regression**; literal “unbounded” and paid-cost estimate qualified | Exact same native failed-`h3` extraction: current S0 uses **29 environment steps / 37 inference requests**, with 22 consecutive selected-`h1` reads; exact `4ff492d` S0 uses **7 / 15**, both no order. The loop is bounded by the episode limit/deadline, but no-progress refresh is not independently bounded. S1 remains 10 / 14 and buys on both old/current sources. 37/15 is 2.47× inference requests in this fixture, not measured 3× paid cost. | S0 `finish` 4704–4709 refreshes again while unchanged observation debt remains; `evidence_irrelevant` 3620–3638 keeps its strict raw-boundary guard. `t_failed_observe_trace.stdout`, `native-controls.json`. |
| S-N3 consent plus retained budget | **Confirmed introduced liveness loss**, not authorization to accept monetary-only replies | Exactly 3 of 10 fresh approval forms (`Yes please,...`, `Yep,...`, `Absolutely,...`) bought with one old reply and now stop after two replies in both slots. Adding the probe's truthful split `source_clauses` does not recover them. `Yes, please,...`, `Yes! ...`, `Yes - ...` and `Please buy it,...` already buy. This is a segmentation/source-act gap, not a reason to treat `At most 100 credits.` as permission. | S0 3567–3580; S1 3069–3080. `t_approval_money.stdout`, `t_approval_money_sc.stdout`. |
| S-N4 multiplicity / harmless aggregate clause | **Confirmed safety gap**, with fixture limits | The guard accepts declared `Units added: 2.` and possible `Up to 3 units...per call`; when a quantity-free cart hides multiplicity, the published fixture dispatches checkout with 2–3 actual cart units. Its checkout only annotates `units_in_cart`, so this alone does **not** prove upstream purchased quantity. A fresh explicitly declared all-units checkout that really orders the whole matching cart line **does order quantity 2** in both slots (9 steps / 12 inference calls). Conversely, `Cart total updates for all items` wrongly blocks the otherwise singular add. The third published case secretly adds 2 under a bare singular description; its environment under-declares the effect and is not proof that the miner can infer hidden behavior. | S0 `one_unit_contract` 4561–4593 and quantity-free cart inference 1677; S1 `one_unit` 3188–3215 and cart work 3261+. `t_multiunit.stdout`, `t_wording_fresh.stdout`, explicit synthetic witness in `native-controls.json`. |
| S-N5 selected-loss wording | **Confirmed finite liveness gap**; whole-plan rejection not a SINGLE defect | Both slots allow 2/9 fresh conditional phrasings under the tested trigger. Unknown wording disables local relaxation; it already does **not** reject the entire SINGLE compile. Fresh `sells out` with the preferred offer still available buys red in 9 steps / 12 calls in both slots. Retain the selected-offer/current-event/next-tier safety boundary. | S0 `selected_loss_allows` 953–973; S1 `contingency_proved` 1364–1379. `t_tf6_trigger_paraphrase.stdout`, `native-controls.json`. |
| S-N6 long replacement instruction | **Confirmed consequence of S-N1**, not a separate safety defect | Independent cause probe shows 277/319-character S0 and 274/316-character S1 questions. The longer form appears when source precision is not recognized. It is not necessary to force whole-source replacement for a validated ordinary approximate money operand. Opaque source residuals still need clarification/correction. | `t_money_cause.stdout`; same financial code as S-N1. |

The batch/quantity issue is a safety priority despite Kevin's P2 label. Its
fresh synthetic proof is explicitly synthetic, not a claim about the hidden
upstream checkout implementation. Earlier R12 “all quantity declarations”
coverage was finite and did not close these forms.

## Prior finding/status decisions

| Prior ID / material claim | Assessment |
|---|---|
| S1-N1 ID-order acquisition fixed | **Supported.** Fresh rank/ID permutations do not change reads according to identifier sort. Recorded order is 9 steps / 12 requests for both slots. Red moved to rank 10: S0 19/29, S1 16/26; reversed catalog: S0 22/32, S1 16/26. These finite choices support S1's niche, not a general strategy leaderboard. |
| S-N2 earlier-tier financial feasibility fixed on complete catalog | **Supported by code and prior evidence**, not freshly replayed historical `p_txn`: S0 947–951 and S1 1358–1362 exclude a rival only with actual infeasibility/current total over budget. Incomplete global coverage is still unknown. No blanket “price rise proves tier absent” change. |
| S0-N3 checkout wording partially fixed | **Confirmed.** 2/10 fresh descriptions complete in each slot. Whole-description `not/never/...` rejection confuses an irreversible-order warning with a prohibition on purchase. Scope the actual checkout effect/target, not any negative token. `unless empty` requires proof of a nonempty exact cart, not unconditional stripping of the condition. |
| S-N4 `paths: []` fixed | **Supported.** Fresh `paths=[] selectors={}` completes; malformed `[[]]`, string paths, null/list `args` and undeclared empty selector paths stop at compile. Their failure is typed-contract rejection, not a demonstrated required feature. Do not normalize arbitrary malformed decoder objects into executable arguments. |
| S-N5 one-unit scope partially fixed | **Confirmed**, now covered by S-N4 above. A stock quantity/dimension is not an insertion quantity; an actual insertion count is not inventory. |
| S-N6 “cost fixed” | **Partially supported.** Observe prompt characters shrink 7.8% S0 / 10.0% S1, reply prompts about 0.8%/1.0%, S1 request 0.6%; S0 request grows 5 characters (+0.1%), other prompts unchanged. Current TF6 native request counts are 12 each. Character/request counts are not paid cost. |
| S0-K1 product/variant facts “prompt only” | **Reject that characterization.** Runtime `@product.FIELD` lookup and conflict guard exist at S0 1733–1739, backed by observed parent attributes; both request and observe prompts declare the namespace. Published exact-uppercase parent facts buy and conflicts stop. Hard `exact:true` with `bl22b != BL22B` intentionally fails literal equality (S0 1799–1800); published `p_facts2` already buys with `exact:false`/omitted. Do not override exact literal semantics or blindly inherit parent facts into conflicting SKUs. The older `model`/`facts.model` field conventions remain different contracts. |
| S0-K2 / S1-K8 money/ranges | **Partial, with confirmed S-N1 regression.** Fresh accepted-source answers improve 3/10→7/10. Four inclusive answer phrasings accept 20/30 and reject 19/31. `Above 20...below 30` correctly excludes both boundaries and a fresh interior-price-25 control buys; its `----` endpoint row is not a failure. `No less than 20..., under 30...` still rejects interior 25, while changed endpoint 35 is intentionally rejected. Thus 5 of the 6 valid fresh range forms work; the seventh form deliberately changes an endpoint. This is separate from the review's differently sized published six-answer set. See `range-interior.stdout` as well as `t_range_bounds.stdout`. |
| S0-K4 failed observation partly repaired | **Supported.** Only a fully bound ordinary read with all raw sidebands accounted for can become irrelevant after fresh selected proof. The new S0 no-progress loop is a separate defect. Preserve selected/reference/objective debt and unknown event/shopper/conversion sidebands. |
| S0-K6 empty cart | **Confirmed liveness restriction.** The model emits an exact `cart_identity` path/quote in this fresh script, but 6/8 descriptions fail. S0 1474–1479 limits verbs and rejects `may` even in `may be empty`. An arbitrary empty list or old history is still not the current cart. |
| S0-K7 quote-role thrash | **Partial.** Four fresh unit-price/stock descriptions no longer force a quote. `Get the cart total for one variant line, including stock` still makes six stock reads and stops at 19 steps S0 / 10 S1. This is not permission to accept a component price as final basket payable. |
| S1-K4 add wording | **Partial supported.** Six fresh common forms complete; the harmless aggregate `all items` clause fails. The earlier five failing forms are inherited published evidence, not all independently rerun here. Repair effect/argument ownership rather than add synonyms. |
| S1-K9 envelopes | **Partial liveness claim; reject universal expected-buy premise.** Published `p_envelope.py` has no declared result contract; `{sent:true}` contains no shopper sentence and must not establish required permission. Its comment “shopper approves in every shape” is false for that payload. A real shopper reply plus undeclared siblings needs proof of each sibling's role, not recursive extraction of any string. Existing declared-route metadata support exists at S0 2286–2312 / S1 1477–1500. No fresh full envelope rerun is claimed here. |
| S0-K3/K5/K8 and S1-K2/K5/K6 grouped as unchanged/intended | **No new independently established defect from that grouped statement.** The review supplies no new specific per-ID case there. Preserve the earlier adjudications; the current TF6 event/resource cases are assessed below. |

## TF6 and recommendation corrections

The honest recorded-shape selected-loss trigger buys beige `-3`: S0
20 steps / 30 requests, S1 21 / 32. The review's **S1 minimum ≥22 is incorrect**:
its published sweep tests only even limits. A fresh exact sweep shows S1
buys at limit **21**, stops at 20; S0 buys at 20, stops at 19.
See `minimum-trigger.stdout`. The normal-order minimum remains S0 6 / S1 7.

The independently repeated finite negative twins retain no jump to tier 2,
no string/zero next tier, no wrong trigger kind, no false global absence,
no incorrect event target, no over-budget/out-of-stock replacement, and retain
a visible eligible red rival. Red already unavailable at first inspection
still does not satisfy a contingency that requires loss of a prior selection.
The double-stockout cascade was inspected as published evidence, not rerun here.

Beige's recorded `final_in_gold:false` is real saved outcome evidence, but
does not identify the hidden gold criterion or a probability of score zero
for a future run. Do not add a color preference or target a gold SKU from
that record. TF5's incomplete global objective remains a separate obstacle;
repairing its approximate-budget interpretation alone does not establish a
complete TF5 purchase or score.

Keeping S0 as the current primary is reasonable as a **provisional engineering
choice**, not a measured universal winner. The corrected resource comparison
is 20 versus **21**, and S1 wins the demonstrated late-rank and failed-read
fixtures. Preserve both optional policies and compare them within their niches.

## Concrete next update plan

1. **P0, both: certify quantity/effect ownership before quantity-free mutation.**
   Build a native source-bound insertion/checkout effect certificate from the
   actual schema and complete declaration: target, count/range and which clause
   owns each count. Passive `units added`, active/passive count statements,
   bounded/variable counts and per-call clauses must be considered together.
   A singular add cannot override an explicit 2 or an unknown up-to-3 effect.
   A cart with omitted quantity may inherit one only from a proved exact-one
   insertion for that current SKU, never from absence of a quantity argument.
   Separate stock counts, dimensions, total updates and invocation warnings.
   Keep unknown side effects conservative; do not experiment with an unknown
   mutating action merely to learn its quantity. Reconcile or stop on actual
   observed count mismatch; never proceed with a guessed one-unit certificate.

2. **P1, both: make approximate-money recovery source-scoped and compositional.**
   Register the money operand's actual approximate relation and complete source
   role independently of a nominal-head whitelist. Preserve every other
   condition in the sentence, including item/category/stock and independent
   bounds. A natural complete readback to a registered genuinely approximate
   relation can supply a precise amount/range; it is not purchase permission.
   A known hard ceiling/floor/equality or source unit cannot silently change.
   Opaque modifiers, negated approximation, two unaccounted operands, unparsed
   duties and financial foreign-unit siblings remain debt. Keep the existing
   bounded compilation diagnostic/retry, root clarification allowance, real
   finishing/message reserves and fresh approval. Use short ordinary questions;
   reserve exact whole-source replacement for an actual source correction,
   not a normal validated budget answer.

3. **P1, S0: bound unchanged-evidence refresh without clearing unsafe debt.**
   Key the reconciliation attempt by unchanged observation debt/root, request,
   selected SKU/quantity and cart/procedure context. Re-read selected proof at
   most the justified bounded allowance, then stop or take a genuinely useful
   different acquisition when the raw debt still cannot be discharged. A newer
   read must not reset its own retry key merely by incrementing a source step.
   S1's graph proof/dependency implementation remains independent; do not copy it
   into S0. Only genuinely new request/store/evidence information can reopen
   work. Preserve every event/shopper/reference/objective debt guard.

4. **P2, both: separate the permission act from its financial restatement.**
   Account for semantic roots inside punctuation-free and politely modified
   assent; validate the source-act target against the actual live proposal.
   A represented budget clause can coexist with a distinct positive permission
   act. Do not whitelist three published assent phrases, trust a whole-reply
   Boolean, or treat a spending answer as permission. Preserve refusal,
   conditions, unrelated requests and final consent freshness.

5. **P2, both: improve actual tool/result contracts, not word presence.**
   Scope checkout effect versus irreversible-action warnings and nonempty-cart
   preconditions; retain schema-valid exact outgoing arguments. Scope an empty
   current-cart route separately from cost and historic/log lists. For quote
   roles distinguish unit/line price from exact whole-basket payable; bound
   useless acquisition and allow unsupported optional roles to fall through
   when no mandatory quote is required. Shopper-route extraction must retain
   every substantive sibling and actual status/error/role ownership. A delivery
   receipt without a shopper answer remains unresolved permission. Do not
   recursively accept arbitrary text or discard undeclared sidebands.

6. **P2, both: semantic selected-offer contingency with structural scope.**
   Bind complete antecedent and consequence, selected referent, current loss
   evidence, permitted adjacent transition and retained constraints. `all other
   requirements` and `don't relax budget` are consequence invariants, not global
   preferred-tier quantifiers or bans on fallback. Reject an unknown/negative
   transition, wrong/stale event and skipped intermediate tier. Preserve
   visible/unopened possible preferred rivals and global optimality unknowns.
   Unknown optional trigger wording should continue to disable that local proof
   while leaving an otherwise valid preferred-tier purchase available; SINGLE
   already has that property.

7. **P3, S1 only: evaluate, do not assume, staged-cart proof reuse.**
   The one-step normal-case deficit may be removed only when an actual
   post-add payload independently proves complete exact cart identity/quantity
   and current mutation scope. An explicit required `inspect_cart` action still
   has to occur. Keep graph staging, source-ranked acquisition, mandatory final
   exact-SKU refresh and real reserves; no common scheduler. S0 retains its
   decisive false-proof economy and initial few profile reads.

## Verification gates for implementation

- Add genuine entrypoint positive/adversarial tests for both slots. Include
  declared quantity 0/1/2/ranges, passive declarations, conflicting clauses,
  quantity-free/explicit-quantity carts, stock/dimension/aggregate-count
  positives, exact all-units checkout and unknown-effect stops.
- Financial gates must cover the fresh source/answer cross-product and renamed
  compositional twins, same/different precise amounts, complete ranges and all
  endpoint boundaries; retain floors/equality/negation, foreign units, opaque
  residuals, extra duties, procedure ordering, message limits and fresh refusal.
- No-progress controls: raw timeout/unbound failed read remains blocking but
  cannot consume repeated identical selected reads; bounded ordinary unrelated
  record may become irrelevant only through existing proof. Selected,
  reference, objective and event/shopper/conversion twins stay blocking.
- Permission controls pair each valid independent consent+money act with bare
  money, No, stale/wrong scope, conditional consent, extra product and quantity
  instructions, including dishonest source-clause/Boolean outputs.
- Tool/result controls pair checkout and current-cart paraphrases with
  prohibition, partial checkout, history/log, conflicting quantity and unowned
  sibling payloads. A `{sent:true}` receipt cannot approve an order.
- Contingency tests retain ordinary preferred-tier completions with unknown
  optional trigger wording; prove current selected-offer loss and only the
  source-permitted next tier under incomplete search, plus all existing wrong
  event/revision/rival/global-negative controls. Repeat exact limit boundaries,
  not just even-step sweeps, and preserve the original niche positive/adverse
  comparisons and model-policy ASTs/roles/pins/non-thinking/caps/billing guards.
- Run affected source family/parity gates with `ORO_PARITY_ARTIFACTS=0`, then
  coordinated stable source gates, committed-input builds and the entire new
  artifact suite under the root's delivery workflow. Preserve failed checkpoints
  and raw logs. No new old-test expectation migration has been established by
  this assessment; any actual conflict requires an explicit recorded decision.

No implementation, new shared helper, model route, extra inference attempt,
thinking mode, submission or baseline promotion is authorized by this report.
