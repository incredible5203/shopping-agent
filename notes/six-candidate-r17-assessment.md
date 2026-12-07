# Review assessment of the R16 delivery

Kevin R17, Anthony R17 and Wesley R15 reviewed the same delivery,
`e8bb2e5b0a662dfebd9f57896c2884c322383461`. This assessment and the proposed
update plan are inputs to the user's final plan. Anthony implements and validates
the finalized plan under the existing workflow.
[Update plan](six-candidate-r17-update-plan.md) · [Workflow](submission-review-workflow.md)

| Family | Kevin R17 | Anthony R17 | Wesley R15 |
|---|---|---|---|
| SINGLE | [Review](../miners/01_single_precision/REVIEW_Kevin_six_candidates_r17.md) | [Review](../miners/01_single_precision/REVIEW_Anthony_six_candidates_r17.md) | [Review](../miners/01_single_precision/REVIEW_Wesley_six_candidates_r15.md) |
| MULTI | [Review](../miners/02_multi_optimizer/REVIEW_Kevin_six_candidates_r17.md) | [Review](../miners/02_multi_optimizer/REVIEW_Anthony_six_candidates_r17.md) | [Review](../miners/02_multi_optimizer/REVIEW_Wesley_six_candidates_r15.md) |
| MIXED | [Review](../miners/03_mixed_adaptive/REVIEW_Kevin_six_candidates_r17.md) | [Review](../miners/03_mixed_adaptive/REVIEW_Anthony_six_candidates_r17.md) | [Review](../miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r15.md) |

The six files are S0/S1 v21/v19, M0/M1 v20/v18 and X0/X1 v20/v18. Their
implementation inputs are `4519e72f`, primary build `c82d4506` and six-file build
`2ad79345`. The build check and historical-preservation check pass. The local
source/artifact comparisons and review input hashes are bound in the assessment
record. The prior 20,504 passing artifact tests and 537/576 matrix results
describe the delivered offline tests. This review used targeted checks and
the recorded full-suite evidence.
[Delivery](six-candidate-r16-remediation.md) · [Evidence binding](six-candidate-r17-assessment/evidence.json)

## The three submitted scores and the current evidence

The three zero scores belong to the earlier `4520891` submitted-primary
witnesses. All 180 released observations ended without a completed order or
decline. SINGLE and MULTI each recorded 58/60 zero-action observations. MIXED
recorded 34/60 and both its runs reported key exhaustion. The original model
responses, full tool bootstrap and per-episode stopping stages remain
unavailable. The reviews reproduce mechanisms and show which persist; they
cannot identify every original live stopping stage or give a score to the six
new files. Anthony and Wesley accept the earlier attribution and diagnostic
corrections, and Wesley withdraws the proposed raw model/source logging.
[Zero-score record](submissions/primary-v19-4520891/zero-score-analysis/README.md) · [Wesley's reply](wesley-six-candidate-r14-feedback-reply.md)

The reviewers independently found sensitivity to equivalent wording and
contracts. Kevin's engineering controls get 30/30 with the team's declared unit
and exhaustive-search description, 21/30 with declared units and plain search,
and 0/30 without unit authority. The nine cheapest cases lose completion under
plain search. These are counts under specific scripted worlds. The live
description is unknown, and different complete contracts or sound lower bounds
can support different outcomes. In particular 21/30 is **not a live ceiling**,
and the 0/30 arm does not show that live tools lack units. R16's harness labels
its descriptions and finishing tools as invented.
[Kevin's controls](../miners/01_single_precision/REVIEW_Kevin_six_candidates_r17.md) · [R16 harness](../tests/r16_live_worlds.py)

| Family | Anthony's matched public controls | All varied axes together |
|---|---:|---:|
| SINGLE | 30/30 per engine | 3/30 per engine |
| MULTI | 9/10 per engine | 3/10 per engine |
| MIXED | 18/20 X0, 20/20 X1 | 0/20 per engine |

These are different cohorts, not an aggregate score or a cross-family ranking.
Some adverse arms remove necessary authority rather than paraphrase it, and
some matched controls already stop. Separate meaning-preserving liveness
losses from justified stops. Anthony discloses authoring order and later
additions to the MIXED corpus. Wesley's published comparisons include a
different set of raw replies and typed adapters. All published corpora are
available for development now.

## Findings and review feedback

| Area | Ruling and scope | Plan |
|---|---|---|
| SINGLE literal budget | Explicit USD/US-dollars relabel rejection is fixed on the published tests, including Anthony's 44 relabel checks. **Empty-unit and budget omissions are unsafe**. Kevin S17-9 shows both buy under an empty compiled unit and undeclared store despite a `405 US cents` source. A new independent test changes the source cap to 300 and omits the compiled cap and unit. Both buy at 324, even with a declared store unit. Close source cap omission before orders and declines. | 1, 3 |
| SINGLE source step limit | A new independent test presents a source cap of four steps and an environment cap of 38. Both engines accept the honest `steps` clause and buy at step six. The inverse case honors the environment's tighter cap. This route also exists in the prior files. The harness oracle checks runtime steps, so the new assertion must independently check the source limit. | 1, 2 |
| SINGLE transaction and tool safety | Keep the prior ban/count/fee fixes for their tested forms. Fresh gates report 5/12 wrong counts, 11/14 ignored present bans and 4/4 purchase-bearing read dispatches per engine. In 10/10 fee cases the agents buy without consulting an applicable over-cap quote. The fixture records no actual checkout charge. Treat this as unverified payable authorization. Keep valid first orders, real unit counts and innocent read wording as contrary controls. | 1 |
| SINGLE reply and continuation | Seven released indifference forms and whole-list decoding improved. Kevin's fresh mislabeled substantive replies buy in 3/5 cases per engine, while Anthony and Wesley's own safety cohorts pass. These results concern different inputs. Fee-scope quote and readonly retry positive controls remain valid. Grouped amounts, sentence-final prefix units, scoped money/quantity facts, optional cursor bindings, explanation tails, S0 removal/loop issues and needless question cases remain liveness work. | 1, 3, 4, 5 |
| MULTI M0 exclusion, objective and source order | Kevin NF3's isolated replay yields 7/9 wrong M0 orders and zero M1 wrong orders. The M0 shortcut grants `ne` when another opened offer has the exact excluded literal, before testing the actual variation's relation. Relevant patterns in 5/30 public goals indicate exposure. NF2 yields 3/8 non-cheapest M0 orders under dropped price preference. Retain its actual force. The fresh wrong-model purchases in loss-labelled controls occur **before** loss is delivered. Correct that classifier so actual pre-loss and triggered paths are both tested. | 1, 5 |
| MULTI shared source, replies and tool effects | Kevin NF1's fresh mixed indifference-plus-need rows order a misfit in 11/12 per engine. Independent checks of NF5 also order a violator on empty condition/preference targets and false context, and dispatch 2/2 first searches before a binding contact duty, in each engine. NF6 dispatches purchase-bearing reads in 4/8 M0 and 5/8 M1 cases. Retain independent source/reply arguments and action effects even when labels are omitted or false. | 1, 2 |
| MULTI entry and native optimization | Public budget recognition reaches 30/30 and a grounded ledger compiles. This does not close count comparisons, unset-question-cap scope, unbound rows, `complete:false`, or the `cart.mode` plus trolley route. M0 leaves the new runtime and cursor targets out of its compile prompt. **M1 already lists `max_steps`, `decline_scope` and `scope.cursor_arg`**. Both need sound ownership and repair. Keep Pareto tests with numeric and literal unit-bearing facts, actual basket requirements, and a valid control. Identical results in Anthony's 330 paired trials describe that probe set, not identical engines. | 2, 3, 4, 5 |
| MIXED reply safety | Published F3 and Wesley's six fresh value forms no longer permit a meaning-only Yes purchase. Anthony's ten different fresh forms still produce 4/10 wrong orders in each candidate. Both findings can hold. Kevin also shows X0 loses a real co-occurring requirement on some omitted/mislabeled indifference paths. Keep yes, denial, exact withdrawal, genuine indifference and independently resolved value as distinct tests. | 1, 5 |
| MIXED current-price evidence | The old `view`/`inspect_stock` witness improved. Kevin's later-read replays still order at 470 against 459 after an actually delivered compare observation in X0 or a changed search row in X1. Anthony shows X1 4/10 above-budget arms produce wrong orders, concentrated in 4/4 older-row/conflicting-event arms involving an `events` list or a repeated singular conflict. The independent replay with an explicit event target and receipt ID still gives 4/4. X0's discriminating safe controls are the `view` arms. Its failing `inspect_stock` nominal control cannot establish a price-gate pass. | 1 |
| MIXED ordering, replies and resources | A fresh continuation of source fallback intent can be missed before losing the selected product. Check each outcome against the actual force/order of the follow-up. Natural exact identity confirmations, renamed X1 terminal effects, X0 optional reserve and X1 repeated cart operations still need work. Declared-Boolean and seven public no-preference gains, compact X0 requests and stopping at definitive exhaustion should survive. | 1, 4, 5, 6 |

Anthony's finite safety cohorts and Wesley's named gains are useful, and Kevin's
additional probes identify unsafe cases outside those sets. Keep these records
side by side. Currency aliases such as an ungrounded `cents` to `US cents`, or
an unspecified `dollars` to `USD`, cannot bypass the literal-unit invariant.
If the exact source supplies the true literal, use a validated repair and keep
all operands and operators. A compiled empty unit cannot turn a unit-bearing
budget into a unitless comparison.

Kevin's separate MULTI grey-stock negative in `g_source.py` is a classifier
error. The actual order targets the in-stock grey ID `p-f7e8db23a2e2`; the
out-of-stock grey ID is `p-7dfbf7c76106`. All four reviewed/prior candidate
cases gave the correct in-stock outcome. The same label can describe multiple
SKUs. Keep the confirmed exclusion failures and replace that control's
color-only verdict with an exact stock and SKU assertion.

## Remaining reviewer claims and retained controls

| Review claim | Disposition and decision |
|---|---|
| Wesley's grounded SINGLE before-decline and step-target examples compile 4/4. The unresolved, targetless and incomplete representations still stop. | **Confirmed in the scoped controls.** Both prompts already mention `steps` and `before_decline`. Demonstrate the grounded mapping and execute the actual source cap. Preserve a safe stop if a duty remains unbound and could affect the next action. |
| Wesley's sanctioned MULTI representation works on 3/4 step forms. `Under N steps` and Anthony's later cap/operand forms still fail. | **Confirmed.** Do not recreate M1's existing prompt fields. Type the operand and comparator, and verify both source and runtime bounds. On the partial hoodie replay, pagination can work while the global coverage gate correctly stays unknown. |
| Wesley's live and fresh budget results show uneven coverage. | **Confirmed for the executed forms.** Both families read the 30 original caps. SINGLE reads only three of eight fresh live-style forms directly. `Spend up to` still stops MULTI in the tested form. Round-21 natural answers complete 1/4 questioned SINGLE, 5/8 MULTI and 4/4 MIXED. A formulaic-answer requirement on Anthony's examples does not establish that all natural replies fail. Keep approval-only Yes from resolving a money relation. |
| Wesley finds no wrong order in 142 dishonest-label and 84 value-naming cases, and gains in all 11 changed reruns. | **Confirmed for those inputs.** Preserve their safe outcomes, plus ordinary rejection and eligible recovery controls. Kevin and Anthony's new counterexamples exercise different reply structures. The local structure ratios demonstrate retained differences on the recorded metrics. Server acceptance remains unmeasured. |
| Wesley's direct confirmations still cost messages. SINGLE appraisal/explanation, MULTI facts and refusal-plus-need, and MIXED new no-preference forms still stop in some fresh cases. | **Partially supported as defects.** Run each against the actual question. Preserve an explicitly phrased refusal and independently stated need. Recover a direct consent only if the reply owns the asked purchase. MIXED's 4/12 direct and 12/12 recovered approvals characterize the typed fixture and reserve. Genuine indifference may safely avoid a follow-up when every substantive adjacent proposition is accounted for. SINGLE appraisal 1/6 and MULTI fact/refusal 0/4 and 1/4 are useful retained cases, with exact issue attribution before changing outcomes. |
| Anthony's fresh path-binding, compatible continuation, money, identity and tool tests stop under valid paraphrases. | **Confirmed on matched controls.** Transfer the field and effect semantics to the actual bound schemas. Unknown sources of unit or global completeness remain unresolved. Existing complete-catalogue and structured coverage paths refute a general claim that only one exact sentence can ever certify scope. |
| Kevin's X0 superficially negated add is accepted, and Anthony's X1 can refuse documented equivalent add/order effects. | **Confirmed as role/dispatch sensitivity.** The negated fixture still mutates even though its declared effect is a preview. This supports checking the declared polarity and whole effect. It cannot establish the real-world behavior of such a preview. |
| Nearby aliases, facts and joins cost questions or cause premature stops. | **Partially supported.** SINGLE exact observation comparison and parent-value display, MULTI fact preference and MIXED duplicate/category questions have specific finite controls. Validate representation-only equivalence within the same owner. Do not equate distinct values or treat title/aisle resemblance as proof of a latent attribute. Keep optional question savings distinct from known hidden-need misses under insufficient resources. |
| X1 repeated row/event conflict now stops on some prior completions, and X0 lost a tight-step scripted path. | **Partially supported.** Repeated ambiguity warrants withholding approval. Test independently resolving reads and exact fresh approval to restore legitimate completion. The disclosed X0 12-to-14-step tradeoff in the scripted planner remains a resource comparator, not evidence that every additional step was unnecessary. |

The focused files are bound to their source/control hashes. The 76-episode
SINGLE replay independently checks step, budget and unit scope and keeps the
simulator oracle's limits explicit. The MIXED action traces include a target
sensitivity control. The MULTI logs retain original script classifications
where relevant; the assessment separately corrects the stock and loss oracles.
[SINGLE replay](six-candidate-r17-assessment/single/results.json) · [MIXED exact-event replay](six-candidate-r17-assessment/mixed/p12-exact-event.e8bb2e5b.out) · [MULTI exclusion replay](six-candidate-r17-assessment/multi/g_vocab_live.out)

## Historical-gate coverage correction

The saved R16 comparison catalogued 947 attempted invocations. It has **162
untraced invocations**, including **49** classified as missing historical
arguments or context. The 18 missing Kevin MIXED episode-producing or
orchestrating entries comprise **16** zero-episode drivers with empty arguments
and **two** blocked utilities. The latter are `live/matrix.py` (child process)
and `liveness/cmp.py` (archive write). Those two are not missing-argument errors
and must remain quarantined. Extract only their audited case parameters or use
equivalent traced entrypoints. Six further zero-episode Kevin MIXED entries
completed at process level. They do not prove an episode outcome either.

The 43,142 scanned current historical episodes remain evidence for the executed
cases. Add an inventory of intended scenario IDs, candidate sets, invocation
parameters, and expected traced reachability. Missing scenarios and diagnostic
runs with no candidate episodes must have their own coverage status; do not
count them as safe behavior or include them in episode denominators.
[Paired comparison](six-candidate-r16-remediation/paired/release-historical-2/comparison.json) · [Extracted rows](six-candidate-r17-assessment/evidence.json)

## Resource and candidate decisions

Kevin measures padded SINGLE traces with 36–38 world steps and 63–67 scripted
inference calls. His dollar figures apply observed mean dollars per call to
different workloads. Anthony's MIXED estimates are X0 $1.92–3.64 and X1
$0.66–2.22 per 30 scripted episodes, using assumed token ratios and excluding
shopper spend and repairs. These show pressure and concrete unnecessary work.
They cannot certify cap compliance, an inevitable overrun, or a particular
usable per-episode dollar share. X0 routing changes would alter a protected
policy. The candidate selector prefers Sonnet on eligible, non-finishing
interpretations within its existing cap. Anthony's 1.9 mean in nine fixtures
does not establish that every reply uses Sonnet. Measure resource gains from avoiding redundant work with the existing
policy first. The pinned validator stops the run on definitive key exhaustion.
[Anthony's resource evidence](../miners/03_mixed_adaptive/REVIEW_Anthony_six_candidates_r17.md) · [Pinned validator](../../../public/oro/subnet/validator/session_registry.py)

Kevin favors S1/M1/X0, Anthony favors S1, ties MULTI and provisionally favors
X1, and Wesley favors S0/M0/X0. Retain all six native specialties. Compare
each repaired candidate against its own current control, then against its
family peer on the relevant scenarios and resources. The current record
supports no automatic promotion or live-readiness declaration.
