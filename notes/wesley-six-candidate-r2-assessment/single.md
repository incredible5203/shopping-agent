# Independent assessment and update plan: single precision, six candidates round 2

Assessment date: 2026-12-04. This is an assessment and implementation plan. No
miner implementation, generated candidate, original review, published probe or
historical evidence was changed.

## Targets and reproduction

The reviewed sources are from `85eba17`, the delivery is `5447b8e`, and Wesley's
new review is in `77844117512407fcfa671abd730d967c71f15c8b`:
[original review](../../miners/01_single_precision/REVIEW_Wesley_six_candidates_r2.md).

| Target | Implementation | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| S0 `agent.py` | `single_precision.verification_fsm.v4` | 230201 | `e7d09ebccf56f9dbf6d5d2d63a5f649d42d78a39676584bb5b017fbb400f0f40` |
| S1 `agent_v1.py` | `single_precision.obligation_graph.v2` | 150560 | `4c3c69a62611312446a22ce8e4ec6336dc325259f667e3a4e5c917af668179a6` |

Both generated files equal their corresponding current implementation sources.
[Target witnesses](single/targets.json) record this equality. `S0:L` below means
`implementations/single_precision/agent.py:L`; `S1:L` means
`implementations/single_precision/alternate.py:L`. Line references describe these
exact bytes, not a future repair.

All 22 selected published scripts were read before execution, including their
imported helper and fake environment/model harness. The scripts use scripted
model results and tool observations. Their historical comparison imports only
our own prior single implementations read from Git at `f85f1bc`, never archived
winner code. No network, paid inference, wallet, registration or submission was
used. Output was redirected to this new assessment directory.

There are **44 successful published-script processes**, 22 against generated
artifacts and 22 against source entrypoints. Every source/artifact stdout pair is
byte-identical: [parity](single/source-artifact-parity.json),
[artifact runs](single/artifact-replay.json), [source runs](single/source-replay.json).
These are process counts, not counts of independent behavioral assertions.
Some probes deliberately import another script with top-level scenarios.

There are also **68 independent entrypoint controls**: 17 scenarios per target
and implementation, covering invalid versus corrected source quotes, four
one-shot compilation nulls, a contract-correct quantity-less order, a definite
stockout refusal, five inference failure receipts, and four actual reply forms.
Their complete source/artifact behavioral records match:
[script](single/independent_controls.py), [records](single/independent-controls.json),
[summary](single/independent-controls.out).

```sh
PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-r2-assessment/single/replay.py
PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-r2-assessment/single/replay.py --source
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/wesley-six-candidate-r2-assessment/single/independent_controls.py
```

The replay helper uses the existing local test dependency directory when present.
The initial environment lacked `requests` on the default Python path; adding
that already installed offline directory resolved imports. No package was
installed for this assessment. The root assessment owns the broad regression,
preservation, model-contract and structural checks; this family record does not
claim an additional full-suite run.

## Overall decision

The ordinary-reply regression is real and urgent. Both implementations turn
politeness, explanations and denial tails into unresolved conditions. Worse,
their prefix-dependent safeguard simultaneously misses an actual delivery
instruction after `Sure` or `Absolutely` when the scripted extractor omits it.
Repair the false positives and the missed material statements together; removing
the source safeguard wholesale would recreate the previous safety defect.

S0 also has a genuine mismatch between the proposition it asks and the atom it
caches under NOT. S1's operator wording is difficult for a shopper, but its NOT
evaluator does not itself invert an atom incorrectly: part of Wesley's wrong-buy
probe forces an inconsistent interpretation of the full reply. Both need plain,
proposition-bound questions and robust handling of conflicting answer evidence.

S1's mandatory-fee cart churn is a demonstrated completion defect. The hidden
need ranking and artificial latency results demonstrate bounded recall risk;
they do not demonstrate deletion of a hard requirement already received.
Automatic parent-fact inheritance, blind null-to-empty conversion, and clearing
conditions with generic approval are rejected repair strategies.

Both S0 and S1 remain development candidates. S0 is a reasonable first regression
target, not a measured superior live miner. The user's six-candidate requirement
means S1 also receives the justified repair packages; it is not dropped or
replaced with a copy of S0.

## Every new S0 finding

| ID | Independent decision | Evidence, qualification and disposition |
|---|---|---|
| S0-N1 ordinary residuals | **Confirmed: urgent completion regression plus a separate source-omission safety gap** | `r01`, `r02`, `e2e7` reproduce extra withdrawal questions and failure within three messages. Natural plain-task S0 stops at 14 steps/29 model calls; the old source buys. `S0:2093` treats arbitrary text left after an applied quote as an obligation; `S0:2124` uses a narrow yes/no/ok whitelist. `Sure, go ahead. It must arrive by Friday.` and the `Absolutely` variant buy in one approval message even when the real arrival condition has no evidence. Independent controls reproduce both unsafe forms on source/artifact. Fix classification and source coverage together. |
| S0-N2 NOT value question | **Confirmed in S0; not every probe interpretation is ideal** | `r03` buys crimson when the atom is `eq red`, the tree is NOT(atom), and the actual question quotes `anything but red`. A shopper's No to that whole requirement is cached as atom false at `S0:2556`, then NOT passes. The flat `ne` shape with a quote of only `red` has the opposite wording mismatch. Ask a plain equality/atomic relation and transform the result exactly once, or ask the full condition and cache that exact condition. Do not mix the two scopes. The scripted shopper that answers only about its overall intent regardless of the actual question is not an ideal literal atom oracle. |
| S0-N3 normalized value refused | **Confirmed bounded liveness regression; proposed broad equivalence needs constraints** | `r05`: source `WiFi 6` or `wifi six`, extracted value `Wi-Fi 6`, gives no finish (16 steps/5 messages without quota; 14 steps/3 messages with quota). Exact spelling control buys. `S0:2304` demands a literal positive value occurrence in its quoted source; residual ownership also compares literal values. Permit justified presentation normalization with source-to-observation evidence and retained polarity. Merely returning any value found in a listing is not source authority. Never conflate Wi-Fi 5/6, a suffix-bearing version, a negated value, different quantities or units. |
| S0-N4 parent facts unavailable | **Partially supported; blanket inheritance rejected** | `r04` confirms that undeclared parent brand/model/condition is unavailable for a SKU, and both files buy when the actual tool description and extraction provide an affirmative shared-field declaration. This is the intended exact-SKU provenance boundary, not proof that missing child fields are shared. The independent field-name test is real: `Brand is the same for all variants.` fails because `S0:1125` uses case-sensitive `name in quote`. Accept case-insensitive field-name matching within the unchanged exact affirmative declaration; retain the prohibition on inherited parent offers and conflicting child facts. A container called `facts`, or a product category, proves no invariance by itself. |
| S0-N5a internal wording | **Confirmed usability defect** | `r02` exposes withdrawal of `please`; `r01/r05` expose `wifi_standard`. Remove false obligations first, then render human field labels and exact propositions without losing SKU identity, negation, units or operator meaning. Internal stable IDs may remain where needed for disambiguation; their existence is not itself a defect. |
| S0-N5b capitalization | **Rejected as the stated search-query defect** | `q06` changes actual text to `Red widget, please...` but leaves `item.quote='red widget'` and condition quote `red`, violating the explicit verbatim-quote contract at `S0:519/530`. An independent control fixes only those quotes to `Red widget`/`Red`, retains the lowercase search query, and buys in five steps in both files and targets. Improve invalid-source diagnostics; do not weaken source authority or silently bless a nonverbatim quote to satisfy this fixture. |
| S0-N5c foreign opening cart | **Partially supported: safe stop, recovery proposal** | `r06` stops after five steps with `cart_identity_acquisition_exhausted`. A quantity-less unrelated opening line has not been justified by a known single-unit insertion. Stopping avoids an unexplained basket. A bounded factual clarification or authorized removal path could improve completion, but do not assume the line's quantity, silently erase somebody's cart, or declare no-fit from that uncertainty. |

## Every new S1 finding

| ID | Independent decision | Evidence, qualification and disposition |
|---|---|---|
| S1-N1 ordinary residuals | **Confirmed, same urgent two-sided repair as S0-N1** | `S1:1381/1440/1444` has the same remainder and prefix-tail rules. Natural plain task stops after six steps/two messages, before approval. `No, thanks.` loses the rejection and later reoffers the same item. Both bare material-delivery controls buy incorrectly. Implement as graph-owned source/condition obligations, independent of S0's FSM. |
| S1-N2 NOT question | **Partially supported: usability and inconsistent-answer robustness; deterministic NOT inversion rejected** | `S1:2118` explicitly asks about `color eq red` before NOT; `S1:908` caches predicate truth and `S1:946` evaluates NOT separately. A literal Yes for crimson gives the correct navy purchase in `r03`. The intent shopper instead always answers No about its shopping goal, even to that explicit atom question, and the scripted model reduces `No, crimson is a shade of red...` to false for the atom. That is not an ideal full-reply extraction. The wrong-buy trace is real and warrants plain questions plus conflict detection, but it does not prove a broken NOT evaluator. A contradictory full reply may require a bounded re-question or unknown result; guaranteed purchase is not a valid expectation for every scripted prefix answer. |
| S1-N3 cheapest hidden-need miss | **Partially supported: confirmed latent recall miss, unsupported known-hard-condition claim** | `e2e7` buys Wi-Fi-5 `r04` in plain and variant-facts cheapest worlds, after asking color and ports. No Wi-Fi requirement was supplied to S1 in that trace. `S1:1817` ranks by aggregate separation and alphabetical ties; its graph inspects more objective rivals before choosing questions. Improve objective-sensitive question value and tied-field coverage, without installing router-to-Wi-Fi rules or claiming that any bounded field ranking finds all unmentioned needs. `r09` proves the already-learned Wi-Fi condition is reinterpreted and `r07` is selected when enough questions are allowed. |
| S1-N4a mandatory fee churn | **Confirmed completion/liveness defect** | `r06`, current reply contract: total 480 with shipping fee 50 and budget 459 causes 30 steps/38 model calls, repeatedly inserting/removing `p1`; no successful order occurs. `S1:847/1060` retains a scoped total, `S1:1163` excludes the over-budget candidate while quoted, but `S1:1648` removal/addition clears quotes; `S1:2030` can then reacquire the same base-price candidate. Retain the disqualification/no-progress proof for the exact basket and relevant evidence scope, and schedule `p2`. A new genuine price/fee/quantity/voucher context may invalidate it; do not permanently blacklist a product. |
| S1-N4b asks price/SKU/stock | **Partially supported; blanket ban rejected** | `r06` visibly asks preference questions for `price` and `sku`, wasting two messages before correct recovery in price-rise/fee-without-total cases. `S1:670` with `attributes_path=[]` exposes offer metadata as candidate fields; `S1:1817` excludes literal `@price`, not the observed bound price field. Exclude fields already bound to identity, payable amount, stock and other transaction roles from optional hidden-preference probes. An actual request may legitimately ask for an exact SKU, price objective or stock quantity; do not prohibit those explicit requirements or necessary factual/counter-question answers. |
| S1-N5a acknowledgement-only message | **Partially supported, old-contract/model-robustness issue** | `r06` using `message -> {sent:true}` sends 21 messages in 24 steps. There is no actual shopper reply in that observation; treating acknowledgement as consent would be wrong. The current served contract returns the shopper reply in the observation, so this is not evidence that consent is unreachable under the current API. Independently bound unanswered follow-ups by their root proposition/source across replacement graph nodes. Never manufacture consent from a sent receipt or from the obsolete outer recording channel. |
| S1-N5b persistent null extraction | **Observed safe unresolved behavior; rejected as a reason to restore silent tolerance** | `r07` persistent observe/relation nulls stop with no escaped exception, whereas v1 sometimes purchased after implicitly ignoring them. A null events/values container is malformed model output and may hide a material fact. `S1:342` revalidates the repair. All one-shot null controls recover. Improve optional absence grammar/repair efficiency if useful, but do not reinterpret a source-bearing null as an empty obligation set solely to reproduce the old purchase. |
| S1-N5c normalized literal with quota | **Confirmed liveness cost** | `r05` normal spelling changes need an extra scoped confirmation, so the three-message task ends before approval. Share the semantic acceptance criteria with S0-N3, implemented through S1's transaction/proof nodes. Preserve unknown for real semantic changes. |
| S1-N5d raw operators/snake case | **Confirmed usability defect** | The operator sentence in S1-N2 is precisely the evidence. Render plain atomic comparisons and field display labels, bound to the exact proof key. Do not change the operator or drop an exclusion just to shorten the question. |

## Previous-status rows: what was and was not independently established

The new review sometimes groups old IDs. Each is addressed below. A status of
"supported" means confirmed for the stated fixture or code boundary; it is not a
universal completeness claim.

| Earlier ID / new status claim | Decision and evidence |
|---|---|
| C1 clause offsets partly fixed | **Partially supported.** `q06` context-target form buys; `procedure,targets:[]` fails. Empty targets do not establish an implemented obligation, and `decline` is not a published stable target. `S0:656`, `S1:470` publish existing IDs plus reserved targets. Rejection of an unbound obligation is correct. S0 still gives generic diagnostics for some invalid rows; add row/span/known targets. Missing a decision-bearing `?` is not automatically ignorable punctuation. Keep exact source coverage and actual no-fit proof. |
| C2 nulls mostly fixed | **Supported for stability/typed repair; residual permissiveness proposal rejected.** `r07` proves one-shot observe/relation null repair and no current escaped TypeError. `q06` persistent compile nulls stay unresolved. Independent one-shot opening_claims/conversions/clarifications/money_unit repairs all buy. The declared model contract requires an array/string when present. Clarify absence representation and retain bounded typed repair, not blind defaults. |
| H1 order errors within accepted scope | **Supported, with a reporting caveat.** `q09` preserves generic uncertainty and same-envelope lost-transport recovery. Its S1 `BUY w1` text for a generic error is merely the last attempted tool: `finished:false`, episode unresolved, no successful order proved. The definite-refusal world leaves contradictory old stock forever; both block an exact repeat and stop. A contract-correct independent physical stockout control buys `w2` in 10/11 steps. Further alternative recovery after an unchanged definite refusal is a separate scoped liveness opportunity, not permission to retry an unknown order. |
| H2 TF6 cart fixed | **Supported for tested current-contract tools.** `q02` buys in 7/8 steps; total-present and separate argumentless quote controls also finish. `r06` proves S0 cost-rise and declared-fee recovery. It also exposes S1-N4; “all carts are fixed” would be too broad. Historical `price_at_add` is not a future payable lock. |
| H3 tool-role recognition fixed | **Code-supported, no contrary new evidence.** Keep `S0:820` role/effect and terminal guards. The claimed six-verb/five-read counts were not separately recreated here. |
| H4 restoration fixed | **Supported in the stated reachability sense.** `r09` restores red and buys `w2`. S0 still generates an additional false condition from `Wait`, and S1 still uses internal/null change wording; the outcome does not prove optimal dialogue. Include both in N1/rendering repairs. |
| H5 ranking open | **Partially supported as recall risk.** `r08` A2 asks color/ports under either insertion order and buys latent-unwanted `r01`. Three indistinguishable-information fields and two optional questions cannot establish which latent preference matters universally. Deterministic order now removes insertion-order nondeterminism, not all ties or hidden-need misses. |
| H6 hedged add fixed | **Code-supported; exact carried-over probe not separately identified.** Preserve hard/soft strength, quoted conditional intent and atomic transaction checks at `S0:2334`. No new repair follows just from the grouped fixed label. |
| M1 recurrent events fixed | **Code-supported; exact carried-over probe not separately identified.** Preserve event identity and actual freshness ordering at `S0:1222`. A repeated notice and a fresh mutation remain distinct. |
| M2 references fixed | **Code-supported; exact carried-over probe not separately identified.** `S0:1195/1208` preserves exact reference/SKU acquisition. Parent-fact convenience must not overwrite this requirement. |
| M3 read progress fixed | **Supported in the published liveness fixture.** `q05` skips an unbindable first listing and buys `w2`; finite unresolved typed evidence must remain unknown rather than justify no-fit. |
| M4 fallback tiers open by decision | **Unchanged intended proof boundary.** `S0:738`, `S1:1113` require proof before advancing ordered tiers. Incomplete BM25 cannot prove the preferred tier absent. No new failing valid complete-enumeration fixture was provided here. |
| M5 enumeration wording fixed | **Supported for the published complete-scope control.** `q12` correctly declines with and without a required reason. Coverage must come from the actual exhaustive declaration and reconciled identities, not top-k search. |
| M6 timing open | **Partially supported as artificial-budget tradeoff.** `r08` adds 20 simulated seconds per model call; both finish with unasked fixture-latent need, while 30 seconds stops them. This is not a measurement of provider latency or loss of a received requirement. Preserve ending/approval reserve; improve when questions occur and amortize justified interpretation work. |
| Previous parent-field leak fixed | **Supported.** `q04b` does not buy the available blue SKU using parent display color. Keep this negative regression when fixing the case-sensitive shared-field declaration. |
| money_unit:null open | **Safe bounded typed rejection, not a new safety defect.** `q06` always returns invalid null; corrected empty no-budget unit buys. One-shot malformed-unit repair buys. Never invent money units or conversions when a real budget/charge needs them. |
| Decline reason fixed | **Supported.** `q12` supplies actual complete no-fit evidence and both schema forms decline. Preserve that proof before constructing the reason. |
| Previous literal NOT mismatch changed | **Supported with the N2 qualification.** Nonexact different spellings no longer silently prove inequality; the remaining question scope issue is separate. Exact opaque values retain their defined literal semantics. |
| S1-1 TF6 cart fixed | **Supported in `q02`.** Preserve the reachable graph order: candidate suitability, cart identity/mutation, current payable evidence, approval and refresh. N4 is a new adverse-cost progress problem. |
| S1-2 membership No fixed | **Supported in `q04`.** It records false membership and selects `w2`. S0's verbose No remains affected by N1. A membership No and an approval No must retain their own propositions. |
| S1-3 new-condition reinterpretation fixed | **Supported within the explicit learned-condition path.** `r09`, with enough messages to actually ask Wi-Fi, buys correct cheapest `r07`. `S1:1969` schedules semantic jobs. N3 is failure to ask that field within quota, not this already-learned-condition bug recurring. |
| S1-4 no budget fixed | **Supported in `q10`.** Known compatible price/unit can be used without a budget. Missing budget does not authorize unknown payable costs, mixed-unit guesses or fees being ignored. |
| S1-5 parent leakage fixed | **Supported in `q04b`; retain it.** See S0-N4 for the distinct case-sensitive actual guarantee issue. |
| S1-6a unbindable listing fixed | **Supported.** `q05` takes two bounded attempts at `w1`, then buys `w2`. |
| S1-6b repeated property nonanswers fixed | **Partially supported.** `q05` asks three distinct bounded messages and stops unresolved, not the old same-question churn. The acknowledgement-only root-key chain in N5 remains separate. |
| S1-6c transient search error fixed | **Supported.** `q05` retries the same definite failed read and buys with both same/empty refinement proposals. No authority for repeated mutations or new orders follows. |
| S1-6d long-title schema fit fixed | **Supported.** `q05` uses a short sufficient membership question under maxLength 200 and finishes. Preserve any essential qualifier when rendering a short form. |
| S1-7 proxy errors not reverified | **Resolved by independent controls: the earlier classification bug is fixed.** With accepted `Sure, go ahead.` rather than the confounded q07 approval, both complete after 400/429/503 and known-billed fenced output. 400/429 are rejection, 503 dispatch-uncertain, fenced output invalid JSON. Unknown billing suppresses optional Sonnet; explicit cost 0 on 429 permits one Sonnet reply call. Do not restore the mistaken “rejected means free” premise. |
| S1-8 strict compilation partly fixed | **Partially supported.** `q06` inactive scope null buys and diagnostics list typed rows, known targets and legal kinds. Repeated invalid compile nulls safely stop; independent one-shot repairs succeed. Normal valid input is not the same as a permanently malformed model output. Add optional-absence examples and precise remaining diagnostics without erasing obligations. |
| S1-9 No under NOT changed | **Supported.** `r03` literal answers are stored in both polarities and navy is bought. Ambiguous operator questions and inconsistent full-reply extraction are N2, not failure to record every No. |
| S1-10a not-blue change guarded | **Supported.** `q08b` obtains scoped confirmation; preserve the positive-value polarity/contrast guard. A later fresh explicit change confirmation is new authority, not inherently an unauthorized flip. |
| S1-10b numeral one fixed | **Supported by a corrected fixture.** The original `r09` handler still reads a nonexistent `args.quantity` after setting `finished=True`; its printed BUY is not a clean success. Our quantity-less schema/handler control finishes in four steps for both targets and agents with quantity 1 in the actual result. |
| S1-10c wording fixed/remaining | **Partially supported.** Some output is improved, but raw operators, field labels and change IDs remain visible; preserve identity while improving rendering. |
| S1-10d conditional approval preserved | **Partially supported.** The prior cue-based condition remains persistent, but N1 reproduces both neutral false positives and material bare-sentence omissions. Do not roll back the prior condition-preservation safety gate. |

## Assessment of the seven shared repair proposals in section 2.3

1. **Only consent/revision replies create obligations: rejected as a blanket rule.**
   A fact/preference answer or a declared actual shopper event can contain a new
   hard requirement. Context determines which proposition was answered, not
   whether actual sourced requirements exist. Classify answer, refusal, revision,
   neutral explanation and unresolved material statements separately in every
   authoritative channel.
2. **Only explicit conditional cue words: rejected.** The independent
   `Sure/Absolutely ... It must arrive by Friday.` controls already demonstrate
   the counterexample. Retain explicit new required clauses even without `if`.
   Equally, a cue can occur in a nonmaterial explanation; presence alone is not
   enough to invent a new requirement.
3. **No obligation if currently satisfied: partially accepted.** Represent the
   requirement as a real, scoped retained gate and prove it currently satisfied.
   Do not forget it. Under an original budget 100, new `under 40` remains a
   strict bound even if the current payable total is 30; a later total 45 must
   block. An in-stock condition depends on the exact SKU, quantity and fresh
   evidence, not a permanent success bit or implied reservation.
4. **Restatements need no duplicate obligation: accepted with grounding.** A
   correctly retained hard answer to an observed-property question accounts for
   its exact statement. Check field, item, value, operator, strength and source
   coverage; its neighboring unrepresented condition remains independent.
5. **Politeness, thanks, explanations neutral: accepted with scope.** Pure speech
   acts such as `please` and a causal explanation do not require withdrawal. An
   explanation that actually adds a requirement cannot be erased by that label.
   Do not solve this by ever-growing exact approval-phrase whitelists.
6. **Multiple resolution paths, no repeated question: partially accepted.**
   Binding an actual typed requirement, proving its retained gate, or receiving
   an explicit scoped withdrawal/revision can resolve it. A generic later Yes,
   an extractor's `conditions:[]`, or assent to an unrelated property cannot.
   Preserve finite attempts on the original obligation across replacement nodes.
   An approval No should immediately reject that exact offer, while separately
   retaining any genuine new instruction in the same reply; “No is never a
   condition” would lose `No, only buy blue instead`.
7. **Natural-reply corpus: accepted.** Use paired terse/natural and positive/
   negative controls, literal and intent answers, contradictory model outputs,
   and actual observation envelopes. These scripted paraphrases are not
   recordings of Mistral Small and do not establish their live frequency.

## Settled implementation packages

Priority reflects demonstrated impact, not measured race prevalence. No package
is implemented by this assessment. Preserve the frozen v1 bases, original
controls, all prior reviews/evidence and the independent source architectures.

| Package | S0 FSM implementation | S1 graph implementation | Required positive and negative acceptance cases |
|---|---|---|---|
| P0-A source-grounded dialogue and conditions | Replace arbitrary remainder/prefix tests in `residual_conditions`, `reply`, observed-property and nested-source handling with scoped source-clause accounting. Store material unresolved clauses independently of denials and approval, consume only source spans actually represented by a retained tuple, and keep bounded recovery by original obligation. | Add separate answer/refusal, transaction, material-condition and neutral-dialogue proof nodes. Condition dependencies remain after a budget transaction or replacement follow-up. Persist root obligation attempts and exact rejected selection separately from presentation nodes. | Every `r01/r02/e2e7` polite/chatty case must complete correctly within actual quotas when evidence permits. No/thanks must move off the rejected offer. Bare or cued arrival conditions after Yes/Sure/Absolutely, factual answers and declared shopper events must block without evidence; extra delivery after valid budget change survives. Actual scoped withdrawal plus fresh approval may complete; generic Yes may not erase it. Retained strict money/stock gates must invalidate on changed evidence. |
| P0-B proposition/polarity-safe questions | Give each value question an explicit atomic equality/relation proposition or an explicit full-condition proposition; encode which cache receives its truth. Apply `ne` and tree NOT exactly once. Render the proposition plainly rather than quoting a potentially negated clause as an atom. | Keep graph predicate truth separate from formula truth, but replace `color eq/ne ... before NOT` with plain, operator-specific language. Ground full reply to the asked proposition and retain unknown on contradicting explanation/model boolean. | NOT(eq), flat ne, nested/double NOT, AND/OR and both quote spans. Correct literal answers reject crimson and accept navy; an intent reply to a literal question must be interpreted consistently or re-asked, never silently cached as the wrong atom. Bare Yes to an unrelated question cannot settle another atom. Valid explicit exclusions and exact opaque-value distinctions continue working. |
| P1-C normalized source values | Add bounded presentation-equivalence evidence to positive-value source validation and residual ownership, retaining source quote and actual observed value separately. Preserve polarity/tuple and atomic changes. | Add the same behavioral contract through transaction proof validation and value-equivalence nodes, eliminating a redundant confirmation only when justified. | WiFi 6/Wi-Fi 6 and justified number-word presentation complete within three messages; Wi-Fi 5/6, red/not red, suffix variants, changed quantities and units remain distinct. A listing-only value with no actual source support is not admitted. No global domain alias table. |
| P1-D adverse-cart progress | Retain working price-rise/fee/quantity-less paths and exact refusal guards. Improve selection progress after a scoped definite no-order refusal when alternative evidence exists; never turn unknown purchase effects into a no-order claim. | Add exact-basket payable-rejection/no-progress nodes that survive our own cart removal and reject reinsertion of the same disqualified context. Select another known suitable basket, acquire current payable evidence and fresh approval. Reopen only on real relevant evidence changes, not mere refresh timestamps. | Fee+total 480/459 must not churn or buy p1; correct p2 completes under budgets. Fee without total remains unknown until resolved or another complete option exists. No-fee price-only and argumentless-quote positives continue. Definite physical refusal recovery remains correct; generic errors/lost effects never create a second order. |
| P1-E evidence-ranked, role-aware questions | Prioritize explicit hints/request relevance and decision-relevant observed distinctions, considering objective contenders and reserve. For unresolved ties, a short bounded question covering several observed fields can improve coverage; retain separate answers/no-preference states. | Classify identity/payable/stock bindings as transaction evidence, not optional preference fields; rank remaining field nodes by their effect on current best alternatives and uncertainty. Distinguish opening early questions from full-objective exploration. | Permuted field keys/irrelevant added fields do not change requirements. Add A2 and cheapest tasks with different hidden fields, not just Wi-Fi. Test bounded multi-field partial replies. Never spend approval/finishing reserve, relax an explicit hard constraint, infer latent truth from inventory, or claim universal hidden-need recall. Fake-clock tests report tradeoffs, not real latency. |
| P2-F shared declarations and diagnostics/rendering | Match the named field case-insensitively inside the actual exact affirmative invariant declaration. Add row/field/span diagnostics for invalid quotes/ledger rows; use readable field names and bounded factual recovery for unknown cart/receipt cases. | Same behavioral boundary through graph evidence, with root-key follow-up caps for acknowledgement-only replies. Maintain typed revalidation and current model-status/billing classifications. | Capitalized Brand actual guarantee succeeds; undeclared parent facts, negative/hedged declarations, child conflicts, parent stock/price never leak. Correct quoted source with lowercase query still buys. One-shot malformed outputs recover; persistent source-bearing nulls stop safely. `{sent:true}` never implies consent or triggers a long question chain. Current reply strings and declared nested shopper statements continue working. |

Run the new negative safety cases before relying on natural-reply completion
improvements, then test source and generated artifacts under the same contracts.
Rebuild from committed source inputs; retain current family filenames and
independent code/prompt designs. Keep approved OpenRouter roles, explicit pins,
thinking disabled, two Sonnet-attempt maximum, missing-billing gates and bounded
deadlines unchanged. Validate every generated UTF-8 source below 900,000 bytes,
preservation records, all 15 local candidate pairs and the broad offline suite.
Local structural metrics are not server duplicate clearance.

## Limits and feedback for Wesley

The neutral-reply, S0 whole-clause/atom mismatch, normalized-value liveness and
S1 fee-cart findings are actionable. The review's capitalization premise and
some printed BUY outcomes need the fixture corrections above. A scripted
prefix-only boolean is not always an ideal interpretation of the full shopper
reply, particularly when that reply explains the opposite atomic fact.

The live incidence and scores of all defects remain unmeasured. Stock freshness
cannot guarantee future availability; a real API guarantee is required for a
reservation or atomic quote lock. No evidence here justifies new product lookup
tables, weaker source checks, spending reserved required messages, extra active
families, changing approved models, or treating all missing hidden needs as
dropped explicit instructions.
