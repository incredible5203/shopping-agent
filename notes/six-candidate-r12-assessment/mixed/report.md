# MIXED round-twelve independent assessment and update plan

Status: assessment and plan only. No miner, generated artifact, builder, test,
original review, published probe or earlier evidence was changed. The inspected
HEAD is `2c10dec97438df5c77eb2fc7706858541b7f1866`; the four current MIXED source/
artifact files are byte-identical to reviewed delivery `4ff492d`.

| Slot | Identity | Exact SHA-256 | Bytes |
| --- | --- | --- | --- |
| X0 | `mixed_adaptive.orchestrator.v15` | `b511c873d51dd9883d22e1d9cc1c02a217b32250076076b2b29388c05705d694` | 508077 |
| X1 | `mixed_adaptive.transaction_workflow.v13` | `8d3327e83a113ffdece4670a08e22303b6317f605b3e0fc9404f4a9ba2a9af9f` | 249599 |

## Main decisions

1. **Confirmed inherited unsafe X1 purchase:** when insertion returns only
   `added`, then a later cart read reports historical prices, the dispatched
   SKU never receives a post-mutation freshness floor. Native entrypoints buy
   an unavailable h1-r or buy it at 499 PHP against 459. This is a synthetic,
   unrecorded return shape, but a real reachable safety defect under that shape.
2. **Confirmed finite completion regressions:** different-amount precise
   answers to a registered approximate-target question are rejected; X1's
   reserve rejects the published planner's next read; repeated membership
   uncertainty can consume 26 messages. The proposed fixes need source-bound
   authority and actual action costs, rather than blanket cap/read exceptions.
3. **Confirmed interface gaps with qualifications:** supported text alongside
   additional metadata is misrouted; truly optional null collections are not
   normalized; quantity-less cart semantics are tied to description grammar.
   Missing mandatory proof, unknown metadata and unknown cardinality must not
   be silently defaulted away.
4. **Additional independently reproduced X1 policy-envelope defect:** malformed
   message structure can bypass reasoning quarantine and, through the new
   wrapper, billing accounting before the policy class runs. Repair the outer
   projection without changing the approved policy AST.
5. **The preposed-value safety repair works on the tested fresh forms.** The
   appraisal completion loss remains disclosed. A friendlier question may
   preserve actual argument-disposition authority; an ordinary meaning Yes
   cannot erase the retained value.

These are offline controller/protocol results with scripted model decoding.
They do not rank X0 versus X1 in competitions or establish paid-model quality.

## Evidence and preservation

[`before.json`](before.json) binds reviewed inputs, exact Git controls and all
published files inspected in the two probe trees. [`after.json`](after.json)
confirms those inputs unchanged and no tracked diff. Exact commands, arguments,
output paths/hashes and exit status are in [`commands.json`](commands.json).
Every stdout and stderr is retained separately in this new directory.

Published scripts were inspected before use. `run_probe.py` changes only legacy
local control-file locations: it redirects the published `old` directory to
exact Git exports here, or adjusts `h.VERSIONS` to those exports. Current targets
remain the reviewed source/artifact bytes. It does not change actions, scorer,
decoded goals or assertions. Controls come from `7a65782` (v14/v12) and
`03a58df` (pre-direct-buy-correction X1), with hashes in the manifest. No winner
agent was executed. No network, paid inference, practice or build was used.

The focused reruns were added-only freshness, reserve sweeps, approximate-money
answers, reply envelopes, eight add descriptions, 24 nullable/type cases and
Wesley's fresh money script. New contrary controls exercise six fresh preposed
forms in both follow-up modes, one appraisal recovery, repeated membership,
actual reserve states and malformed inference receipts. Old whole corpora and
the complete test suite were not rerun in this planning turn.

## Kevin's findings

The following retains each original ID. “Code-only” is not a new measured live
failure; “confirmed” names the demonstrated scope rather than every possible
store or output shape.

| ID | Independent disposition | Evidence and consequence |
| --- | --- | --- |
| X0-K1 | **Partial:** existing global-coverage stop is intentional; a separately scoped offer-loss trigger is worth adding | The public-shape/fallback code still requires earlier-tier inventory proof. A selected-offer stockout can authorize a different conditional branch without proving all preferred inventory absent. Keep these proof types separate. |
| X0-K2 | **Partial interface/liveness gap** | `agent.py:2019` has actual category/certificate/shopper membership routes. Recorded TF6 lacks category, so that addition cannot remove its questions. Acknowledgement is not membership or consent. Use a valid grounded source/view relation when one exists; otherwise keep unknown. |
| X0-K3 | **Confirmed partial repair** | Fresh `kevin-envelope-x0.stdout` reproduces unsupported metadata becoming shopper conditions and a string error becoming a condition. A nested `response.text` positive works; the claim that every extra shape fails is too broad. Arbitrary string text is not universally identifiable as transport error. |
| X0-K4 | **Fixed in observed scope** | Source catches/normalizes the earlier null crash. The new 24-case subset has zero escapes; the published 184-case result is consistent but was not repeated wholesale. Safe stopping on required malformed proof is separate. |
| X0-K5 | **Partial:** brittle description support; universal one-unit inference rejected | Seven fresh descriptions stop in `kevin-descriptions.stdout`, versus the original buying. Some descriptions omit a unit-count guarantee, so failure alone does not prove all seven must buy. See X0-N6. |
| X0-K6 | **Partial:** typed rejection is intentional; lossless optional repair can improve it | Null optional lists stop the repeated first plan in the flat fixture. Missing roles/requirements and unsupported types cannot become empty valid proof. Complete role-array replacement is already explicit policy. |
| X0-K7 | **Unresolved live performance; inherited code concern** | Deadline/transport behavior was not retested with live calls. Existing bounded deadline/dispatch controls remain; a saved elapsed-time script is not official latency evidence. |
| X0-K8 | **Partial feature proposal** | A bounded fail-closed exit after repeated unchanged invalid inference is valid. Improve useful diagnostic/repair progress inside current limits; do not extend inference merely to force completion. |
| X0-K9 | **Partial redundant-question issue** | The fixture asks about a model already named in the request. Skip an optional question only after the actual source is bound to the exact observed field/value; a coinciding token alone does not prove that binding. Preserve genuinely unelicited fields. |
| X0-K10 | **Supported maintenance concern** | `agent.py:2298` onward retains many prompt appendices with later precedence text. A canonical role schema would be clearer, but no current wrong purchase follows merely from prompt length/append count. |
| X0-K11 | **Partial** | Whitespace/fence handling improved. `tool_choice:auto` is a liveness/configuration choice, not itself unsafe. X0 still extracts a leading fence rather than validating one whole fenced object; plan a strict nonthrowing format layer after policy checks. |
| X1-K1 | **Mostly fixed, with confirmed inherited residual** | Current rows/events and quantity safeguards work in published controls; added-only stock/price failures reproduce on both v12 and v13. No claim that every new event shape is unsafe. |
| X1-K2 | **Intentional global-proof policy; qualified fallback extension** | Global optimum, no-fit and preferred-tier exhaustion cannot follow from top-k. An actual source-bound selected-offer-loss branch has different authority. Preserve the request's conditional meaning. |
| X1-K3 | **Partial** | Current membership recovery improves the finite natural-answer cohort. It still needs about three messages for some phrases. A no-message/ack-only source cannot supply a missing identity fact; avoid the question only when independent evidence already proves it. |
| X1-K4 | **Bounded stopping intentional; repair quality conditional** | `alternate.py:2967` stops after three actionless rounds. That is not inherently a defect under the cost policy. Prefer a legal alternative/repair within that budget instead of blindly increasing rounds. |
| X1-K5 | **Partial, with confirmed different-bound regression** | Vague tolerance correctly stays unknown. A precise answer at another amount to an actual approximate-target question is a useful source-authority extension; it must not relax an original hard limit. |
| X1-K6 | **Fixed regex crash; setup refusal intentional** | Unsupported regex is caught by `accepts`; malformed initial proof still cannot justify effects. No fresh crash was observed in the scoped reruns. |
| X1-K7 | **Partial, not proof that unrelated debt may be discarded** | `alternate.py:2282` clears a failed read after fresh matching evidence and bounds reads. The “unrelated” h3 label is the reviewer's gold description, not native proof after an oversized source is discarded. Use bounded validated headers/exclusion evidence or keep relevant uncertainty. |
| X1-K8 | **Unresolved served-model compatibility** | Policy still requires approved served-model identity. No live evidence justifies aliases or weaker pins. This is distinct from the newly reproduced malformed-envelope ordering defect below. |
| X1-K9 | **Partial confirmed regression** | Exact tight sweeps lose completion; first declined reads are redundant h2/h3, not inherently mandatory. `reserve()` conservatively overestimates this fixture's actual remaining chain. Replan around declined work and compute real phases; do not admit every `optional:false` read. |
| X1-K10 | **Supported byte-count increase; paid-cost conclusion unmeasured** | Added instructions increase scripted request bytes. Exact billed/live token savings or harm was not measured. Keep accounting, non-thinking and caps intact. |
| X1-K11 | **Supported maintenance concern, not correctness proof** | Additional prompt paragraphs/grammar make review harder. Consolidate each native protocol independently; do not merge optional strategies or remove hard gates for brevity. |

### New Kevin findings

| ID | Independent disposition | Exact reproduction and update boundary |
| --- | --- | --- |
| X1-N1 | **Confirmed inherited safety defect, P0** | `kevin-added-only.stdout`: both stock and price cases buy h1-r in 8 steps; v13 keeps listing price459/stocktrue/step2 and floors `{}`. `_observe` cannot reconcile missing cart rows, while `cart_result_offers` (`alternate.py:2289`) floors only `actual_cart`. Floor the dispatched affected lines even before successful cart reconciliation; bind actual `added` fields or require a supported fresh read. |
| MIXED-N2 | **Confirmed regression; scoped specification extension** | `kevin-money-around.stdout`: same30 buys, caps32/35/31 buy on old and stop on current. `money-authority-controls.stdout` confirms an actual registered money question is answered. Same unit alone does not authorize replacing an established hard bound; distinguish an approximate target and obtain separate purchase permission. “Between25 and32” fails old and current, so is not an observed regression. |
| X1-N3 | **Partial confirmed completion loss; suggested blanket fix rejected** | Normal7/8 and late11/12 losses reproduce. `contrary-controls.stdout`: normal7 blocks view(h2) at step2 with rem5/reserve5; late11 blocks view(h3) at step7 with rem4/reserve5 after h2 was opened. Both are unnecessary alternative reads for the already available branch. Runtime should select/replan a legal finish or useful recovery step, not bless a model's mandatory flag. The existing direct-buy finishing fix must remain. |
| MIXED-N4 | **Confirmed supported-shape gap; arbitrary-envelope proposal rejected** | Null `error`, `status`, `role` and extra counters are not treated as metadata. X0 exposes them in withdrawal questions. But nested `sent:true,response:{text:...}` works on both current files. Ack-only no purchase is correct where identity remains unknown. Validate actual result-channel bindings/types and preserve real `condition` siblings rather than locate/discard arbitrary JSON. |
| X0-N5 | **Partial inherited liveness limitation** | In `kevin-null-subset.stdout`, fallbacks/criteria/procedures null stop while empty lists buy; required null structures also stop safely. Normalize only omission-equivalent optional values and retain previous commitments. Do not blanket-convert every null collection to empty. |
| X0-N6 | **Partial confirmed brittleness** | `single_unit_operation` (`agent.py:5773`) uses a phrase grammar and all seven fresh rewrites stop. “Fitted” motive is not independently established. Some supplied rewrites do not prove one-unit cardinality. Use schema/effect semantics plus actual returned quantity/cart delta; keep unknown cardinality pending. Never infer one merely because a quantity parameter is absent. |
| X1-N7 | **Confirmed introduced resource regression** | Repeated “Sure, that works.” consumes 26 messages/30 steps; cooperative Yes completes in 9 steps/3 messages in the same live helper. Membership re-asks include source ID (`alternate.py:2367`), allowing a new root after each identical response. It is episode-bounded, not literally infinite. Bound by stable question/proposition/revision, with real progress permitting a reset. |
| MIXED-N8 | **Partial UX/semantic recovery issue** | Raw fragments/state tuples are cumbersome; actual preference confusion/model cost was not measured. A friendlier registered argument-disposition question and source-bound informative explanation can help. Merely renaming an ordinary meaning question or treating its Yes as withdrawal would recreate the safety defect. |

## Wesley's material findings and feedback reply

| Point | Independent decision |
| --- | --- |
| §2.2 / §3.1 preposed values safe | **Supported finite result.** Fresh R18 six-form rerun: each engine buys 5/6 only after actual named withdrawal Yes, and 0/6 when the shopper insists. Teal remains unfinished even after meaning Yes. Thus “all handled safely in this cohort” is valid; universal recognition/withdrawal coverage is not shown. |
| §2.4 fresh money 3/3 | **Supported.** The ordinary fresh nominal sources ask a registered question and accept same-operand natural/bare relations. This does not conflict with Kevin's different-amount approximate-target failure. |
| §2.4 bare Yes never completes | **Only conditional on an actual money question.** The full script reports bare-Yes correctness3/10; seven other sources are already parsed, so the real question is purchase approval and Yes legitimately buys. Those seven are not money-clarification acceptances or safety failures. |
| §2.5 appraisal side effect | **Confirmed finite liveness loss.** Fresh Good-pick recovery leaves the retained argument after a natural explanation. This is safe. Accept an informative explanation only through actual exact-fragment disposition authority; a generic comment/meaning Yes is insufficient by itself. |
| §2.6 8/12 typed approvals, 11/12 recovery; LED/no-preference and money splits | **Consistent finite development results, not race scores.** Typed/direct and recovered counts must remain separate; eligible purchases and correct no-orders have separate denominators. Saved broad-sweep counts were read, not independently rerun wholesale. |
| §2.7 structure/history/check results | **No contrary evidence in this audit.** These are local build/structural metrics, not server acceptance or a competitive ranking. No new structural run was needed for unchanged sources. |
| Keep X0 | **Unresolved ranking.** X0 has no wrong order demonstrated in these probes; X1 has the inherited added-only defect. That does not establish niche performance or justify dropping either of the user's six fixed policies. |
| Feedback reply's narrowed claims | **Accepted.** Withdrawal authority, monetary-question context and corrected eligible/no-order accounting are appropriate. The current R18 corpus is published development material now. |

### Additional policy-envelope finding

`followup-controls.stdout` includes actual pinned-Haiku `run_episode` receipts:

| X1 receipt | Requests | Disabled model | Recorded mocked cost |
| --- | ---: | --- | ---: |
| Normal message, reasoning_tokens=1 | 1 | Yes | 0.001 |
| message=null, reasoning_tokens=1, v12 | 3 | No | 0.003 |
| message=null, reasoning_tokens=1, current v13 | 3 | No | 0 |

No environment action occurs. `inference_json_envelope` (`alternate.py:397`)
dereferences a non-dict message before `models.receive` (`:2956`). The existing
policy itself also assumes a message dict before reasoning-token checks. Thus
the quarantine gap is inherited, while the pre-policy wrapper additionally
skips accounting. A well-formed contrary receipt disables the model correctly.
X0's inspected route accounts and checks reasoning before planner JSON/fence
parsing (`agent.py:6227` onward); no analogous ordering defect was found there.

Plan a non-executable defensive envelope projection outside the unchanged
policy AST. Preserve original receipt/model/usage/errors/finish reason, retain
an invalid-original sidecar, give a malformed message a rejectable empty view
for metadata validation, and still reject the complete result. Do not fabricate
content or normalize arbitrary invalid choices into accepted proposals.

## Public TF6 qualification

The exact-offer-loss event and global preferred-tier infeasibility are different
facts. Add a typed source-bound conditional fallback trigger only when the
request actually authorizes that transition, the selected exact target and event
revision match, and current evidence confirms the loss. Another preferred
candidate, a wrong/stale event and global-cheapest obligations must remain
independent. No event implies complete search coverage.

The recorded message description only promises sending a short message;
`sent:true` acknowledges delivery, not shopper content. A later empty gated
reaction does not prove every possible shopper call is empty. The request has
no unconditional purchase-consent duty. Therefore a plain purchase can avoid an
unnecessary membership message when grounded product evidence already proves
the named kind; an unknown identity must remain unknown. Do not interpret ack
as consent or invent a no-message identity fact.

The public recorded outcome is incorrect, and a beige pick is not gold. This
does not establish an undisclosed colour preference: the scorer's complete
ground truth is not supplied. Keep the reason unresolved rather than encoding
a colour rule or treating that trajectory as a success oracle.

## Concrete specialization-preserving update plan

1. **P0, X1:** invalidate action-bound mutation scope even with missing/partial
   cart rows; ingest correctly bound `added`/cart/event facts; require fresh
   exact stock, quantity and payable before purchase. Cover add/remove,
   ambiguous results and business-effect uncertainty. **P0, X1 inference:**
   repair defensive projection/accounting/quarantine order as above. Preserve
   model-policy AST, pins, non-thinking controls and dispatch caps.
2. **P1, both:** represent approximate target separately from a hard cap and
   unresolved direction. Stage a bounded source-bound approximate clarification
   before wasting approval. Admit a fresh explicit same-unit cap/range at a new
   amount only through that registered approximate-target authority. Keep every
   original hard relation and require an actual correction to replace it.
   A decoder's scalar30 is not independently proven hard-upper authority.
3. **P1, X1:** replace fixed item-count reserve estimates with the actual
   current finishing/recovery chain and shared reads. When a proposed read is
   declined, consider valid grounded alternatives from the same existing menu
   or bounded replan. Do not turn `optional:false` into proof; preserve unknown
   effect barriers, direct-buy approved ownership and at most four clone/live
   checked candidates. Use stable semantic recovery roots instead of source IDs.
4. **P1, both:** separate validated shopper text from delivery/error metadata
   using actual channel/result contracts and typed envelopes. Retain substantive
   siblings, and keep unresolved channel ambiguity as environment evidence
   rather than showing raw metadata as a new shopper condition. Recognize null
   error only as a null error value, not blanket permission to discard siblings.
5. **P1, X0:** normalize omission-equivalent optional nulls, preserve prior
   requirements/duties and keep mandatory wrong types invalid. Improve add-tool
   semantic/cardinality acquisition using supported schemas and actual cart
   evidence, not a larger paraphrase inventory. Add a valid grounded named-kind
   evidence route and skip already-entailed optional fields without inventing
   product/property mappings.
6. **P2, both:** shorten questions while explicitly stating the exact argument
   disposition and its effect. Accept genuinely informative natural answers
   within source/action/revision/field/value scope; preserve natural refusal and
   independent siblings. Consolidate each native prompt separately. X0 retains
   interacting observed-field/dialogue priorities; X1 retains bounded compact
   transaction progress. Do not create a common scheduler or promote a base.

Proposed next identities follow the coordinator's plan: primary v16 and
alternative v14, keeping each family's `agent.py` and `agent_v1.py`. No such
identity or code change occurs in this assessment.

### Prospective test-specification migration: exactly four MIXED cases

`tests/test_mixed_r11_remediation.py::test_complete_range_answer_retains_original_endpoint_and_conservative_cap`
currently supplies pure `around 30 credits`, decoded cap30 and actual registered
financial answers, but expects no purchase for:

- `at least 29 credits and at most 31 credits`, price29, both engines (2).
- `at least 30 credits and at most 31 credits`, price31, both engines (2).

If the new approximate-target authority is implemented, these four expectations
must deliberately migrate to purchase after actual exact financial clarification
and **separate fresh approval**. The decoded30 is not a sourced hard cap in
this pure-around fixture. Preserve the original Git witnesses and disclose the
contract change. Known hard-upper/equality/lower/range constraints, ordinary
nominal `limit30`→32, wrong literal units/sources, stale answers, extra duties
and bare Yes remain negative. No current expectation is edited here.

### Regression and delivery gates

- First freeze exact current witnesses and question contracts. Test each new
  source-bound authority with its opposite direction, stale/wrong target,
  independent tail and missing-proof twin.
- Native X1 added-only stock/price/quantity tests must prevent stale orders,
  preserve honest current-row completion and exercise no-approval paths.
- Sweep actual small resource graphs, including the existing exact10-step
  direct-buy positive and unapproved/wrong-SKU/quantity/epoch negatives; compare
  legal alternative selection separately from stubborn-model failure.
- Repeat finite fresh money/envelope/null/description/recovery controls and
  malformed-receipt pin/accounting tests. Preserve every old assertion except
  explicitly approved, Git-authenticated specification migrations.
- Retain actual X0 interacting-field and X1 menu policy cohorts with scarce
  budgets, unknown needs and ID/field/menu permutations. A conditioned matrix
  remains controller evidence, not a native strategy leaderboard.
- After implementation, require stable source gates, committed-input builds,
  complete rebuilt-artifact suite, policy AST/cap/size/parity/history checks and
  all 15 pair checks. Current planning probes do not substitute for those gates.

## Limits of this assessment

The initial `contrary-controls` around cases intentionally used ordinary
`claim=False` records. They never received a money question, so configured
answers were not delivered and cannot measure answer rejection. The corrected
`money-authority-controls` retains that trace as a limitation and separately
uses validated debt metadata. Native staging of ordinary around targets remains
a liveness gap in this helper. Repeated/scoped malformed observations still
need actual relevance/replacement proof; a reviewer's “unrelated” label is not
enough. Fixed synthetic worlds and scripted decoders do not measure race
frequency, official scores, paid token cost, served-model compatibility or
server duplicate acceptance. No claim of universal nominal or language closure
is made.
