# Single precision: independent assessment of Wesley round three

This is an assessment and update plan, not an implementation record. No source,
builder, existing test, review, probe or saved output was edited. All execution
used scripted inference and stores, with network connections disabled. No winner
archive was executed, no models or cost policy changed, and no build, practice
run or submission was performed.

## Exact targets and reproducible evidence

The review is commit `893637e`,
[REVIEW_Wesley_six_candidates_r3.md](../../miners/01_single_precision/REVIEW_Wesley_six_candidates_r3.md),
for input `d017022` and delivery `e139b4b`. The source and built file in each row
are byte-identical:

| Target | Current identity | UTF-8 bytes | SHA-256 |
| --- | --- | ---: | --- |
| S0 source `implementations/single_precision/agent.py`, delivery `miners/01_single_precision/agent.py` | `single_precision.verification_fsm.v5` | 244514 | `98a72407d0c2ca7557dfc2787183e03ccc639b3366c518a0ffc8cc60f23941c3` |
| S1 source `implementations/single_precision/alternate.py`, delivery `miners/01_single_precision/agent_v1.py` | `single_precision.obligation_graph.v3` | 163154 | `283a36dd564e11c316196e5457653a553efc0ccbce47d3edb903ecfb1a4160ec` |

- [Input bindings](single/input-bindings.json) bind the actual reviews, reply,
  harness, published probe scripts/outputs and four target files. All recorded
  hashes still match after assessment.
- [The replay adapter](single/replay.py) executes inspected published scripts
  without changing their files. Its explicitly recorded adaptations select
  current source versus artifact paths, omit historical our-agent comparisons,
  and omit those historical summary columns in `e2e7`. Original helper code
  remains untouched. It records actual actions, responses, finished state and
  decision events behind printed outcome labels; redundant inference/context
  telemetry is omitted. This is not a claim to have reproduced historical
  comparisons or byte-identical wall-clock stdout.
- [Five new-probe pairs](single/new-probe-replays.json) and
  [24 previous-probe pairs](single/previous-probe-replays.json) give **58
  successful processes**, each bounded by a 60-second subprocess limit. Raw
  replay stdout/stderr and structured results are separate new files named
  `source-PROBE.*` and `artifact-PROBE.*` in this directory.
- [Independent controls](single/independent.py) execute **164 entrypoint cases**:
  41 scenarios for each implementation at both targets. Their actual contracts,
  shopper replies, actions and results are in
  [independent-results.json](single/independent-results.json). They pair correct
  labels with omitted/mislabelled ones, positive/negative source semantics,
  budget boundaries, different authority channels and truthful receipt/time
  controls.
- [Parity and preservation](single/parity-and-preservation.json) records **528
  captured replay business-trace pairs** and **82 independent pairs**, all
  equal. Imported module setup cases repeat some worlds, so these are not 610
  distinct benchmark tasks. The scripts that dispatch directly rather than
  through the shared `run` helper additionally have their raw stdout; they are
  not silently counted as captured `run` records.

The independently reviewed prior decisions remain unchanged in
[the round-two assessment](../wesley-six-candidate-r2-assessment/single.md), and
actual earlier implementation evidence remains in
[the family repair record](../six-candidate-r2-remediation/single.md).

## Decisions on every new numbered finding

| Finding | Decision | Evidence, cause and necessary scope |
| --- | --- | --- |
| S0-A1 inclusive budget becomes strict | **Confirmed: deterministic completion regression.** | `agent.py:552` searches for `below/under/less than N UNIT` anywhere in the request, so `below` inside `at or below` marks the numeric budget strict. `source-r8_s1_inclusive_budget.json` records both files stopping at price459 and buying at458; `at most459` buys. Independent `budget:at or below100 credits:100` and `budget:at or under100 credits:100` reproduce this with another schema/unit. Price101 and genuinely strict boundaries remain excluded. This is overblocking, not proof of an over-budget purchase. |
| S1-A1 same inclusive budget error | **Confirmed**, same behavior through a separate compiler. | `alternate.py:495-497` matches the same substring and sets `rules.budget_strict`. Both source/artifact pairs agree. The current final money gate itself applies its stored strict flag correctly (`alternate.py:1435-1438`); the initial operator binding is wrong. |
| S0-A2 missed requirement wording and correct em-dash labels | **Confirmed safety omission; the defect is broader than an em-dash split.** | `agent.py:2067-2073` supplies clause splitting and a syntactic backstop. At `2197`, a semantic condition is recognized only when its quoted string equals the complete deterministic clause/body. `2204` then lets the presence of any decoded answer/committed change skip other uncaught wording. The published natural corpus and minimal pairs produce actual accepted orders without delivery/wrapping proof, even with correct condition subspans. Independent cases below isolate correct-span, omission and authority-channel causes. |
| S1-A2 same missed requirements | **Confirmed**, with graph-owned causes rather than a failure of graph NOT evaluation. | `alternate.py:1443-1444`, `1467-1505`, `1556-1570` use an equivalent boundary/coverage approach. A real condition subspan not equal to one of `source_parts` is neither proved nor left pending. Actual accepted orders match S0 in the new/independent controls. |
| S0-A3 persistent compile nulls / null money unit stop at zero steps | **Observed safe unresolved behavior; rejected as a correctness defect or blanket-normalization target.** | `source-q06_compile.out` shows bounded typed repair and no environment action for persistent malformed source-bearing containers. A no-budget request with the documented empty-string unit buys. `money_unit:null` violates the present typed protocol; it is not proof of absent obligations. Optional-null efficiency is a feature proposal, not authority to replace arbitrary nulls with emptiness. Keep typed repair/unknown and the standing cost cap. |
| S1-A3 restoration costs an extra withdrawal question | **Confirmed bounded liveness/overblocking issue**, not a demonstrated wrong purchase. | Corrected `r8_s3` finishes with red `w2` in both engines: S0 uses6 messages and S1 uses7. S1 asks to withdraw `I do need it red after all`, then asks to replace the retired condition. `alternate.py:1386` admits direct restoration only for `restore/again/reinstate/require`, missing this explicit need/restoration statement; the rejected proposal's real source is then retained as another condition (`1621-1625`). S0's own restoration validation at `agent.py:2485-2497` admits `need/after all` with source/polarity checks. Fix the restoration intent/coverage path, not by deleting unrelated pending conditions. |

The source of the inclusive wording is real: the public TF6 recording's query
begins `I need headphones at or below 459 PHP, in stock.` and its viewed BL22B
variants cost459. However, `r8_s1` reuses that recording's tool schemas and a
simplified synthetic world; it is **not** a replay of every recorded preference,
stockout event and relaxation tier. The narrow one-product control establishes
the parser regression without claiming full recorded-episode performance.

## Source omission, source coverage and useful counterexamples

The following are independently scripted entrypoint outcomes in both source and
artifact targets. All successful purchases below have actual accepted order
responses, not just printed last-call labels.

| Control | S0 / S1 result | Interpretation |
| --- | --- | --- |
| `condition_subspan`: `Yes. Shipment by Friday is essential.`, correct condition quote `Shipment by Friday` | buy `w1`, one message | **Confirmed safety omission.** The quote is a real source span; it is not a full parser clause. No dash is needed to reproduce ignored semantic content. |
| `declared_subspan`: same actual text, actual `conditions:[{quote:...}]` rather than `source_clauses` | buy `w1`, one message | An explicit decoded condition can also disappear through the equality requirement. This is not merely failure to call the model or an omitted condition list. |
| `condition_entire_clause`: same sentence, correct quote of the complete substantive clause | unresolved, no buy | The same semantic content is noticed when its segmentation happens to match. |
| `neutral_mislabel`: same complete substantive span incorrectly labelled neutral | buy `w1` | Exact source alignment verifies provenance, not the truth of a semantic neutral label. The independent omission guard remains incomplete. |
| `condition_ascii_dash`, `condition_em_dash`: `Yes -/— gift wrap it, please.`, correct substantive condition quote | buy `w1` | Both separator forms expose the coverage bug. Do not split every hyphen inside an opaque ID, signed number or model version. |
| `courtesy_dash`: `Yes — thanks for checking.` | buy `w1`, one message | A correct repair must retain ordinary consent without a withdrawal tax. |
| `property_extra_needs_to:False`: committed premium-grade requirement plus `It needs to arrive by Friday.`, omitted extra condition | buy `w1` | **Confirmed safety omission on a property answer**, independently of purchase-approval wording. A correctly represented premium value does not cover the neighboring delivery requirement. |
| `property_extra_needs_to:True`: same actual reply and tuple, correct additional condition label | no buy | Same source, different extraction: distinguishes semantic omission from a general inability to retain an additional property condition. |
| `declared_event_needs_to_neutral_mislabel` | buy `w1`, no message | **Confirmed safety omission on a genuinely declared nested shopper statement**. The store description explicitly authorizes that path; this is not seller text masquerading as a shopper. |
| `represented_restatement:eq`: retained mandatory red, actual red, `Yes. It must be red.` | buy, one message | Valid proof can account for a restatement. |
| `represented_restatement:ne` and `:not`: retained exclusion of red, actual blue, `Yes. It must not be red.` | unresolved at the one-message limit | **Additional confirmed overblocking.** The exclusion is already mandatory and verified, but restatement credit is restricted to positive equality leaves (`agent.py:2143-2154`, `alternate.py:1525-1533`). Recognizing a legitimate negative restatement must preserve formula/item/field scope and cannot let an exclusion cover a new positive red instruction. |
| `inclusive_actual_source_with_wrong_decoded_strict_true` | unresolved at inclusive equality | Additional model-robustness/overblocking boundary: merely excluding the `or below` substring does not source-validate an erroneous decoded strict flag. Resolve the actual whole operator, not an unsupported flag. |

The published fresh corpus is reproducible. Per engine and target, its eight
ordinary approvals buy8/8 and all four rejections select `w2`. Of the eight
substantive additions, legacy and mislabel modes block5/8; ideal labels block6/8.
The two ideal-label wrong purchases are the em-dash `make sure` and gift-wrap
cases. In the eight minimal pairs, legacy/mislabel modes buy6/8; ideal labels buy
only the em-dash case. These rates characterize these finite scripted cases,
not the deployed shopper distribution, live model frequency or measured score.

A label quoting a genuine substring must not silently vanish because a local
parser uses different clause boundaries. Conversely, a model labelling an
entire reply neutral cannot establish that its real requirements are absent.
Both errors require a source-accounting design, not just a larger cue regex.

## Decisions on all previous-status rows in this review

“Supported” below means the status claim is **confirmed within the supplied
control**, not that every related world is solved.

| Review row | Decision and evidence |
| --- | --- |
| S0-N1 ordinary replies | **Confirmed within tested wording.** `r01/r02/e2e7/r8_s4` complete ordinary approvals; the new corpus preserves all four rejections and advances to `w2`. No evidence of the multi/mixed approval whitelist failure in these single controllers. |
| S0-N1 missed conditions partly fixed | **Confirmed.** Bare `must` examples are noticed. In `r02`, the shopper subsequently answers Yes to a specifically quoted withdrawal, so later purchase is authorized in those controls. The new omission cases above remain unsafe when the shopper insists on the extra requirement. |
| S0-N2 NOT fixed | **Confirmed within the corrected proposition scope.** `r03` truthful literal replies buy navy `w2` in all four encodings; the inconsistent intent/prefix variant stops safely. A full-reply contradiction still does not justify promising a purchase for every malformed scripted answer. |
| S0-N3 normalized spelling fixed | **Confirmed bounded spelling behavior; broader number-word completion is not claimed.** `r05` WiFi6/Wi-Fi6 finishes; `wifi six` without the required observed-field witness can remain unresolved. Keep the witness, exact IDs, units, suffixes and polarity boundaries from the prior repair. |
| S0-N4 parent facts as decided | **Confirmed.** `r8_s6` actual affirmative shared declarations, including capitalized Brand, permit grounded brand/model use. Undeclared facts remain unavailable. A missing child override is still not an invariant guarantee. |
| S0-N5 wording improved; foreign opening cart safe stop | **Confirmed within controls.** Current messages use readable field names/plain atomic questions. `r06` unknown foreign opening quantity stops rather than purchasing an unexplained basket. The withdrawn capitalization fixture remains invalid for its original lowercase evidence quotes. |
| S0 H2 TF6 cart broken at equality | **Confirmed narrowly by A1.** At-most controls still finish (S0 seven steps); the at-or-below parser regression is not evidence that every cart/quantity proof regressed. |
| S0 H4 restore fixed | **Confirmed in corrected `r8_s3`.** The corrected actual atomic answer rejects blue; accepted order is red `w2`. The old `r09` shopper fails to recognize the new question, so its unfinished S0 trace cannot refute this. |
| S0 H5 A2 ranking fixed | **Confirmed for both supplied field orders.** Corrected `q11` and `r08` ask Wi-Fi and select `r03`. This establishes those controls, not universal latent-need recall. |
| S0 M6 timing open | **Partially supported as a recall/resource trade-off; rejected as evidence of losing a received hard requirement.** At20 seconds/call both buy latent-unwanted `r01`; no Wi-Fi requirement has yet been supplied. A timeout-respecting independent twin reproduces that purchase. Adding the actual Wi-Fi requirement to the initial query/contract instead buys `r03` at20 seconds/call; at30 seconds it stops safely. Do not infer the latent answer from inventory, remove deadlines or spend approval reserve. |
| S0 H1 order errors improved | **Confirmed for S0.** `q09` declared no-order refusal leads to accepted `w2`; generic error stays effect-unknown; lost transport redelivers the identical envelope and accepts `w1`. See the separate S1 limitation below; this row belongs to S0 and is not a reviewer claim that both recovered. |
| S0 C1/C2 within policy | **Confirmed in the supplied scopes.** Persistent malformed compile/observe/relation source data stops; one-shot observe/relation nulls repair and buy (`q06/r07`). Reply-null probes using a literal actual Yes do not by themselves prove null was normalized: direct fresh literal consent can bypass the unused extraction. |
| S1-N1 ordinary replies fixed | **Confirmed within the same tested corpora.** New substantive-condition misses remain A2, not a return of the old ordinary-wording regression. |
| S1-N2 NOT fixed | **Confirmed with truthful atom answers; safe unknown remains valid for conflicting scripted intent.** S1's NOT evaluator was already separate; that historical correction remains accepted. |
| S1-N3 cheapest hidden need fixed | **Confirmed in `e2e7` plain and actual variant-facts worlds**, chatty/terse, cheapest `r07`. Parent-only undeclared facts do not become SKU evidence. A finite world-specific result does not settle M6 or universal discovery. |
| S1-N4 fee churn fixed | **Confirmed in `r06`.** Price-rise/fee/fee-without-total controls obtain accepted `p2` in13 steps, without repeated unchanged `p1` reinsertion. Their alternative is in budget even under the separate initial strictness bug. |
| S1-N5 sent:true loop fixed | **Supported with an important reach qualification.** Current `r06` success asks zero questions, so that success does not exercise a receipt-reading path. The independent mandatory-approval `{sent:true}` control actually sends two bounded messages and stops without consent or a purchase; root-bound retry state at `alternate.py:1906-1915` supports the loop repair. It does not turn a sent receipt into an answer. |
| S1-N5 normalized literal at limit3 | **Confirmed for spelling only**, same witness qualification as S0-N3. |
| S1-7 routing fixed | **Confirmed for supplied fake receipts (`q07`)**: 400/429/503 and malformed fenced output recover within current policy; the approved Haiku pin buys, an unapproved pin makes zero calls. No live routing/cost measurement is established. |
| S1 H4 buys with an extra question | **Confirmed**, the same bounded liveness defect as S1-A3. |

### Order-effect reporting and remaining S1 recovery

The review's H1 row is under S0. The independent replay also shows that **S1
still stops after the q09 declared no-order refusal**, despite a valid `w2`
alternative. This is an independently observed remaining **recovery/completion
limitation**, not a false claim by Wesley that S1 recovered and not an unsafe
retry. The contract explicitly declares the `error` path to mean no order; the
fixture keeps subsequent `w1` detail stock unchanged. `alternate.py:570` blocks
an identical known-refused dispatch, but its option selection does not exclude
that same refusal context as S0's `agent.py:1805` does. It reselects/refetches
`w1` and stops. A different proved basket can be tried under this contract;
there is no order-effect uncertainty requiring a universal stop. With a global
objective or conflicting availability evidence, proof may still be insufficient.

Physical stockout, a definite no-order response and an effect-unknown error are
three different controls. Do not rewrite the refusal fixture to call it an
independently observed stock transition. Existing physical-stockout evidence
remains separate in the prior assessment and repair record.

S1's generic-error trace still prints `BUY w1` while **`finished:false` and
`episode.outcome=unresolved`**, with the actual response `{error:...}`. It records
an attempted order only. Original `r09` one-unit handling also remains flawed:
it sets `finished=True`, then accesses an omitted `quantity` argument. A printed
BUY, or even that fixture's finished flag alone, is not a confirmed accepted
order. The corrected quantity-less handler control in the prior assessment is
the valid positive. Wesley explicitly accepts these distinctions in his reply;
this assessment does not reattribute the old labelling mistake to his new
reported acceptance of that correction.

## Shared findings, recommendations and accepted reply

| Review section / proposal | Decision |
| --- | --- |
| 2.3A inclusive operators; add recorded TF6 acceptance | **Confirmed and accepted**, with source-bound full-operator tests. A small regex guard can address the minimal case but does not by itself validate contradictory decoded strictness, operator scope or later retained conditions. Preserve genuinely strict under/below/less-than and current payable boundaries; applicable bounds compose by minimum amount, retaining strictness at equal amounts when any actual instruction requires it. |
| 2.3B empirical lexical brittleness | **Partially supported.** The fresh minimal pairs prove a coverage weakness, including a correct-label loss. They do not prove implementer intent, live error frequency, a statistically independent held-out population, or categorical suite-specific hardcoding. Single approvals already generalize to all eight new affirmative forms in this sample. |
| 2.2 shared constants imply submission rejection; remove them all | **Rejected as a categorical conclusion; architectural concern retained.** Identical generic English cue patterns and a similar clause-split routine are observable; they do not alone establish a server detector result or suite-specific routing. The engines still have independent FSM/graph algorithms. Root owns official-rule/static-metric evidence. Repair the source-accounting weakness independently in each engine, rather than permuting strings merely to change a metric. |
| 2.3B(1) use same-call semantic labels and exact source spans | **Accepted as one component, insufficient alone.** The current prompts already request `source_clauses` (`agent.py:349`, `alternate.py:269`). Labels must be consumed completely, with actual tuple/proof ownership and item scope; source alignment alone cannot certify a neutral label. Mislabel controls remain mandatory. |
| 2.3B(2) deterministic checks only in the high-risk direction | **Partially accepted.** Broader grammatical need/directive/negation/money checks are useful omission alarms, not a complete natural-language parser. Do not replace source semantics with an ever-growing list or accept all residual text merely because it lacks listed cues. Do not split identifier hyphens or signed values blindly. |
| 2.3B(3) ask one plain question when model and checks disagree | **Accepted where budget and source scope permit.** Persist the exact unresolved content before asking, preserve actual rejection, and keep it pending if the answer is unrelated or a generic Yes. One clarification cannot guarantee fulfillment of an unsupported delivery/wrapping duty. If no required question remains affordable, safe noncompletion is appropriate. |
| 2.3B(4) hold out another corpus | **Accepted as an evaluation proposal.** Use Wesley-controlled unrevealed data, plus metamorphic source/segmentation/semantic controls and ordinary positive cases. Do not claim that seeing a published corpus proves deliberate overfitting or that any finite corpus guarantees live accuracy. |
| 2.3C corrected shopper fixtures | **Confirmed.** Readable field labels and exact atomic question scope explain the old q03/q11/e2e_src/r09 artifacts. Preserve both originals and corrected copies; never change source to satisfy a known nonverbatim/incorrect shopper oracle. |
| 2.3D / feedback reply accepted corrections | **Supported.** Source capitalization, S1 NOT evaluation, literal fresh Yes, two-Sonnet cap, timeout-respecting timing, `OK-NONE`, attempted-vs-confirmed order, parent provenance, nulls and generic-approval scope remain the settled boundaries. An accepted historical correction is not a new current defect. |
| Section6 keep S0 | **Partially supported as a provisional operational preference**, because these controls show shorter restoration and existing selection-level no-order recovery. It is not a measured universal performance ranking or authority to discard either of the user's six requested candidates. Keep both for their separate repair and validation. |

## Concrete update plan for both engines

| Package / priority | S0 FSM implementation | S1 graph implementation | Required positive and negative acceptance controls |
| --- | --- | --- | --- |
| S-A: source-span obligation accounting, highest safety priority | Replace clause-string equality as the ownership primitive with source occurrence/span accounting. Union only actual committed proposition fragments and scoped retained proof: a broad tuple quote is a provenance envelope, not coverage of its neighbors. Preserve every declared condition subspan that is not actually accounted, even if it crosses/occupies only part of a parser clause. Track unrepresented material spans in pending state before any clarification or proposal rejection. Broaden grammatical omission alarms through the FSM's own representation. A new requested action such as wrapping must not be collapsed into consent to the actual bound purchase action. | Represent source dispositions as independently owned graph obligations/proof edges. Match exact occurrences to source intervals and require a proposition owner/proof for all declared concerns; quoting a whole answer for one value cannot own its neighboring duty; never let a neutral/answer node absorb neighboring source text. Preserve condition nodes when transactions fail. Express its own grammar/graph transitions rather than copying the FSM parser. | All published8 minimal pairs and8 substantive additions must avoid unproved purchases in legacy/ideal/mislabel modes. Include correct subspan and declared `conditions` quotes; comma/semicolon/em/en/standalone-dash variants; compound property and declared-event channels; gift-wrap/delivery without available proof. Preserve all fresh ordinary approvals/rejections and the courtesy dash. Invalid/nonverbatim spans stay unknown. Keep opaque IDs, signs, suffixes and quantities intact. |
| S-B: whole budget-operator binding, high completion priority | Bind operator, number and literal unit from the actual budget clause at compilation, distinguishing inclusive composite phrases from strict operators. Validate or repair source-inconsistent decoded strict flags. Apply the same semantics to retained source-backed reply bounds. | Derive the graph policy's numeric comparator from the corresponding source operator, not substring presence. Preserve separate numeric amount, strictness and source dependency; reject/repair inconsistent typed proposals. | Inclusive at-or-below/under, at-most, no-more-than, up-to and trailing-or-less/below at N-1/N/N+1; strict under/below/less-than at the same three points; erroneous strict flag versus real source; quoted/negated or differently scoped numbers; literal unit/sign preservation. Add the actual TF6 request/prices and stockout/relaxation path, not just its schema. Do not let a later inclusive reminder erase an existing tighter strict condition. |
| S-C: polarity-aware entailed restatements and scoped restore, completion without weakening safety | Extend its formula entailment witness to correctly represented negative obligations, still tied to the asked item/field and selected branch. A current proof can consume only the same proposition, polarity, operator, value and strength. Preserve its existing direct restoration checks. | Extend graph proof propagation to recognized negative/exclusion restatements without treating negative leaves as positive ones. Admit explicit source-backed reinstatement of the retired exact tuple through graph transaction intent, then discharge only the matching restored source obligation; unrelated delivery nodes stay pending. | The known `ne(red)` and NOT(eq red) blue-item restatements must approve within one message. A new positive red condition, optional OR/one_of member, another item/field or unselected item must remain pending. Restore/withdraw/reinstate cycles: truthful red need, negated need, hedged suggestion, wrong ne tuple, incompatible units/operators and an additional delivery tail. Old H4 positive must finish red without deleting other conditions. |
| S-D: known no-order alternative recovery, bounded liveness | Preserve the current scoped refused-selection filter, fresh approval, payable and stock gates. Maintain uncertainty behavior for generic errors and identical-envelope transport replay. | Filter already definitely refused selection contexts from candidate exploration while retaining the final dispatch guard. Explore a different proved basket instead of reselecting an unchanged refused one. Bind the rejection to actual scope/revision/offer facts, not a permanent product blacklist. | q09 declared no-order with alternative selects/approves/orders w2; generic effect-unknown error never retries/changes purchase; same-envelope transport recovery stays idempotent. Include changed relevant evidence, no alternative, a global-objective proof limitation, and the separate physical-stockout/removal/reapproval controls. |
| S-E: bounded question value and pacing, measured feature work | Preserve ending/approval reserve. Measure whether avoided duplicate semantic work or earlier evidence-relevant optional questions improve the 20-second case without new models, extra specialist attempts, hidden answer tables or late dispatch. Keep unsupplied latent needs distinct from received instructions. | Apply graph-specific action/proof scheduling with the same resource boundaries; preserve root follow-up caps and actual-reply authority. Do not interpret sent receipts as replies to achieve completion. | Both field orders and multiple unrelated observed hidden fields; truthful timeout-respecting0/20/30-second clocks; initial explicit Wi-Fi versus unspoken Wi-Fi; required question/step limits; no provider call after the deadline reserve. A latent miss is a measured trade-off, while every actually received hard condition remains binding. |
| S-F: independent design and witness usability | Keep the FSM architecture and its own extraction/validation boundaries; document source-to-observation `value_evidence` expectations without adding domain aliases. | Keep graph-owned evidence/transactions and its distinct execution design. Preserve typed repair, exact invariant declarations and source-bound presentation witnesses. | Current six filenames, frozen bases/controls and separate algorithm identities remain. Non-thinking OpenRouter roles, explicit pins, two Sonnet dispatches, unknown billing and deadlines stay unchanged. UTF-8 source remains strictly below900000 bytes. Root-owned official/structure checks must be reported as local evidence, never server acceptance. |

Implementation must add meaningful failing entrypoint controls first, then run
source gates with `ORO_PARITY_ARTIFACTS=0`, including the shared specialist
parity fixtures. After committing source/build inputs, rebuild the six artifacts
and run the complete suite with `ORO_PARITY_ARTIFACTS=1`. Keep all failed
intermediate records separate. These are future implementation acceptance
requirements, not claimed results of this read-only assessment.

The highest priority is actual unrepresented source content. The inclusive
operator regression and legitimate negative/restore overblocking should be
repaired alongside it so safety fixes do not reinstate the old withdrawal tax.
Model-dependent natural-language interpretation and bounded hidden-need recall
remain practical limits; neither a finite cue grammar nor a held-out synthetic
corpus can prove universal completeness.
