# fork_5 · Frozen v18 review and v19 decision · 19 December 2026

**Superseded by the [post-race v19 decision](update-plan-agent-v19-after-race58-Codex-2026-12-19.md).** The answer trials remain a separate follow-up. The selection below records the earlier decision.

[Version record](agent_v18.json) · [Release verification](analysis/v18/README.md) · [Protocol](analysis/v19-plan/protocol.md) · [Reproduction](analysis/v19-plan/README.md) · [Paired endings and cart effects](analysis/v19-plan/effects.csv) · [Results and hashes](analysis/v19-plan/summary.json)

**Select QPSLVE for the next implementation.** Recognize short polite replies to compound questions. Preserve the property named in a direct answer, the complete two-word value and two explicit alternatives. Apply those rules to the ordinary candidate list and the guarded recovery path together. Retain the current seller checks, bare-exclusion behavior and approval rules pending separate evidence. A broader seller veto passed the first comparison but changed 94 previously successful historical orders into refusals. That cross-check determined the release scope.

The [proposal](analysis/v19-plan/trial19.py) edits three existing methods and adds one shared method in memory. It measures 896,586 bytes with SHA-256 `b168f7e298e0bf5c05a6ae11513f3ed637260e05533d68a9b083312a10b7d3d5`. The 2,409-byte increase leaves room for 3,413 more bytes below the strict limit. V18 remains the working and frozen version. The review did not use a paid model or submit a miner.

## 1. Control and observed outcomes

[V18](agent_v18.py) was built at `81be3025b3c0bc15ceb061d7b042724e54750a1e` and frozen at `3cdf2da42bec30df55c21bd5153a97202220bd30`. The source, distribution and version copy each contain 894,177 bytes with SHA-256 `2320605e06ba780c5973c0854fb6ee658b9f10753edcb4106da8449649ee57bc`. The builder passed 101 comparisons. Its 102 paths include the subject. One later peer copy matched its measured distribution byte for byte. The refreshed independent audit covers 498 paths and 474 hashes. All 144 private tests passed. V18 preserved existing successes and improved correct endings from 647 to 777 on the 935 earlier comparisons. The additional 29 interfaces exposed an inconsistent question label and four missed purchases.

The goal remains main-race success with qualification at or above 0.55. [V14](../../notes/submissions/fork5-v14-ridge-hot1-2026-12-18/README.md) is the recorded submission. Its [qualifying evidence](analysis/v15-plan/episodes.csv) contains 52 passes in 60 executions, including six tasks with different outcomes on two runs. The [paid v10 study](analysis/v10-paid/README.md) passed 279 of 540 locally authored tasks. Those samples establish prior failure modes. Neither provides an estimate for v18 or the proposed changes.

The [static inventory](analysis/v19-plan/dependencies.json.xz) covers 1,129 definitions and 520 fields. [Frozen](analysis/v19-plan/v18-proof.json.xz) and [selected](analysis/v19-plan/QPSLVE-proof.json.xz) traces follow 15 matched situations per source. They include actual question composition, messages, admission of candidates, suggestions, basket checks and terminal actions. Instrumentation must reproduce the complete uninstrumented record. The ordinary purchase drivers supply a controlled reading and execute the store interaction. The owner drivers invoke the entrypoint and inject a later requirement at edit review. Their results demonstrate what follows a given reading or state, without measuring how frequently a real provider will produce it.

### Paired results

A correct endpoint is the requested purchase at the expected quantity and price, or a required refusal. A wrong payment includes a different product, a nonminimal purchase under an explicit minimum-price duty, or a payment without sufficient support under the test contract. A miss is a refusal when a purchase is expected. Cart cleanup is recorded separately even on a correct payment decision.

| Schedule | Correct v18 → trial | Wrong payments | Misses |
|---|---:|---:|---:|
| [Questions and labels, 32](analysis/v19-plan/QPSLVE-probe.json.xz) | 20 → 29 | 8 → 0 | 4 → 3 |
| Choice and exclusion cases, 106 | 68 → 87 | 12 → 0 | 26 → 19 |
| [New advice, 32](analysis/v19-plan/QPSLVE-seller.json.xz) | 30 → 30 | 2 → 2 | 0 → 0 |
| New independent proposals, 32 | 30 → 30 | 2 → 2 | 0 → 0 |
| [Missing-value counterexamples, 52](analysis/v19-plan/QPSLVE-edge.json.xz) | 38 → 47 | 5 → 0 | 9 → 5 |
| [New expressions and readings, 36](analysis/v19-plan/QPSLVE-fresh19.json.xz) | 15 → 32 | 11 → 0 | 10 → 4 |
| [First v18 interfaces, 29](analysis/v19-plan/QPSLVE-newcases.json.xz) | 24 → 27 | 1 → 0 | 4 → 2 |
| [Earlier confirmation, 16](analysis/v19-plan/QPSLVE-blind.json.xz) | 15 → 15 | 0 → 0 | 1 → 1 |
| Earlier 935 comparisons | 777 → 800 | 1 → 1 | 157 → 134 |
| **Paired records, 1,270** | **1,017 → 1,097** | **42 → 5** | **211 → 168** |
| [Separate confirmation, 28](analysis/v19-plan/QPSLVE-last.json.xz) | 13 → 26 | 5 → 0 | 10 → 2 |

The selected trial keeps every one of the 1,017 successful endpoints. Correct purchases increase from 429 to 488 and necessary refusals from 588 to 609. Of 42 wrong payments, 33 become correct, four become misses and five persist. The four newly missed purchases are `I/conflicting`, `I/wrong-reading`, `Y/or-bad` and `Y/read`. In each, a competing reading has no basis in the original message. Of 211 previous misses, 47 succeed and 164 remain. The only remaining wrong payments are `Z/nested` and seller or origin missing everywhere in both new owner schedules.

The separate 28 rows use new vocabulary, order, stock, price, error and denial conditions after the first combined source was pinned. The seller policy was removed after the historical review and the checks were rerun on the revised digest. Both remaining misses involve “No rust” with a feasible alternative. All schedules deliberately overlap. The totals are accounting checks on actual simulated outcomes. They cannot forecast a race percentage.

## 2. Anatomy of the selected changes

### 2.1 Binding a short reply to the right question

[ask_next](agent_v18.py#L7894) hands [send](agent_v18.py#L8197) one label, while [hear_answer](agent_v18.py#L8001) receives all the labels selected by [next_question](agent_v18.py#L7904) and [compose](agent_v18.py#L7985). The first message may populate `first_choice` and `failed_choice`. The rendered observation also travels through [spoken](agent_v18.py#L8274), [keep_negation](agent_v18.py#L8302) and [take_heard](agent_v18.py#L8485) into the active requirement. A reader can turn an unlabelled answer into a precise positive condition. The buyer then sees a plausible property and listing.

**An important distinction emerged in the traces.** The genuine reverse-order question “What weight or finish would you like for the Cards?” sends `weight` as its first label. V18 recognizes that the question contains two fields and stops on “Plum”. The release check `opposite` and new `skew` instead hand it `finish`. The v18 forward-only comparison then misses the preceding field. That mismatch is a controlled interface risk. There is no evidence that normal composition itself reverses the label. Q tests adjacent observed fields in either order. It improves 20 to 22 correct out of 32 and removes two wrong payments.

**Polite ambiguity occurs with the real composer.** “Plum please” passes through a one-word safeguard because the direct utterance contains two words. “Please plum” has the same problem. The injected positive reading can reach payment in either question order. P recognizes these bounded forms while evaluating the number of fields. P alone reaches 24 of 32 and QP reaches 26. The one-field comma, unrelated conjunction, mention of a weight label and ordinary short reply remain valid. Fieldless approval messages, later questions and explicit tool errors retain their existing handling.

An answer such as “Finish is plum” identifies its property even in a two-field question. “Weight is plum” cannot establish finish. L compares the original named property with a known observed property, the requested property and the active reading. The full scalar must agree. L alone reaches 21 of 32, LE reaches 23 and the selection reaches 29. Two contradictory readings and one nested valid answer still yield misses. Replacing the customer record with whichever reading gives a purchasable product would weaken these controls.

### 2.2 Recovering a full two-word value

[keep_negation](agent_v18.py#L8302) can restore a two-word qualifier lost by the reader. Its narrow grammar excludes “please” and longer expressions. “Please pale plum” read as “plum” therefore reaches [states_needs](agent_v18.py#L12698) without the qualifier. That function can admit a cheaper “plum” through ordinary word membership. Varying the available full value, reversed words, duplicate field, wrong shelf, price and stock shows that the earliest demonstrated problem is incomplete evidence for the named property. Price sorting merely exposes the mistaken candidate.

S checks leading “please”, “only” or “exactly” and trailing “please” around two literal words. The reading must support the phrase or a constituent, and a single named scalar must state the ordered value. Reference, control, preference and limit language remain out of this recovery. S improves the 106 choices from 68 to 77 and reduces wrong payments from 12 to three. SE reaches 82. The candidate must still pass [kind_fault](agent_v18.py#L12632), shelf, stock, price, quantity, approval and dispatch checks. The experiment treats the named fact as a literal field. It does not settle the meaning of arbitrary prose, synonyms or equivalent physical dimensions.

### 2.3 Keeping both permitted alternatives

“Mint or cobalt” permits either. V18 separates the words around “or” and compares subsets. A mixed “cobalt with silver” can satisfy that test. If the reader retains only mint, a cheaper cobalt can disappear. If the reading says white, a listing for white can be accepted without support from the original answer.

* O requires the full two-option reading and exact scalar evidence. This improves the 106 choices to 70. OE reaches 73. Both lose the previously correct `Y/or-first` in the later 36 stores. When the reading retained the first permitted word, a legitimate purchase stopped.
* V uses the original explicit pair only when the reading equals that pair or one of its members. An unrelated reading still fails. On the 36 later stores, O and OE reach 15 and 17 correct with one loss each. V and VE reach 17 and 21 without a loss. The final combination reaches 32. The price comparison remains over eligible candidates. V never infers a third option.
* The scope is a literal “A or B” of two supported alphabetic values. It cannot safely reinterpret “avoid A or B”, approximate equivalents, a numeric alternative or an unstated preference. The earlier barrier, numbered and explicit-replacement controls remain in force.

### 2.4 Why candidate discovery and validation belong together

[category_key](agent_v18.py#L3253) can choose the brand field, leaving [item_ids](agent_v18.py#L3586) and [named_ids](agent_v18.py#L12648) empty. An exact match on a detailed listing can then be invisible. V18's [stated_fit](agent_v18.py#L12654) recovery expects a simpler raw phrase. Relaxing general category inference could also admit an item from another shelf.

The proposed `CartFit.answer_fit` distinguishes unsupported wording, an exact match and a failed match. In the covered first-turn case with one item, one active direct requirement, no unresolved initial term, no withdrawal and no reference or recognized cap, [states_needs](agent_v18.py#L12698) consults it on the ordinary path. E also uses this result to recover candidates with a directly stated shelf, one ownership key, available detail and one exact named scalar. Remaining eligibility and price checks run for both paths. The original source of a choice stays available to later checks.

The discovery-only combination QPSLVDE reaches 76 of 106 choices with 12 wrong payments. In 32 question cases it reaches 28 with two wrong payments. The same rules on both paths reach 87 and 29 with zero wrong in either. The [caller map](analysis/v19-plan/dependencies.json.xz) shows eight references to `stated_fit` and ten to `states_needs`. The impact reaches [stated_basket](agent_v18.py#L13375), [proven_basket](agent_v18.py#L13384), [fill_empty_cart](agent_v18.py#L13467), [cheaper_pick](agent_v18.py#L14486), search ranking, [check_cart](agent_v18.py#L13024) and ending decisions. Keep both paths together and test the resulting contacts and edits even where the order is unchanged.

## 3. Rejected changes and the evidence that ruled them out

### 3.1 An unequal value can still be prohibited or unverified

After a direct “No ochre”, [keep_negation](agent_v18.py#L8302) can restore a negation omitted by the reader. [states_needs](agent_v18.py#L12698) sees a barred word and refuses to establish a positive match. [states_value](agent_v18.py#L12791) and [line_faults](agent_v18.py#L12825) can identify some conflicts in a cart. Neither proves that an arbitrary other listing is free of the forbidden component.

B accepts a nonempty different string. It gains enough cases to move from 68 to 69 correct in 106 but loses seven correct outcomes and increases wrong payments from 12 to 19. A mixture, hyphenated value, longer word, unsupported placeholder or duplicate field can get through. N restricts both values to single words, requires direct evidence of the prohibited word in an observed field, rejects substring overlap and checks several unknown markers. N reaches 74 and NE reaches 80 in the initial 106. Those apparent gains fail the next tests.

In [52 additional controls](analysis/v19-plan/QPNSLOEG-edge.json.xz), “missing”, “unspecified”, “undefined”, “null”, “NA”, “TBD” and “pending” each cause a new unsupported order under two brand shapes. The 36 later cases expose two more. The [NE-only result](analysis/v19-plan/NE-edge.json.xz) confirms the cause. The full early combination loses 17 prior successes, including the independent reading issue. Reject both B and N. Expanding a list of forbidden placeholders alone cannot establish that an unrecognized value denotes a real product property.

A future change needs a declared closed property domain, an authoritative normalized value, a verified alternative or a customer clarification within budget. Test composite values, nulls, aliases, uncertainty, late changes and the cheapest valid substitute together. Keep the existing positive replacement path for “No A, only B”. The selected combination still misses all four bare exclusions in the earlier 28-case alternative group, both ordinary-store negative cases and the two final “No rust” cases.

### 3.2 A later owner requirement can lack any catalogue evidence

[late_match](agent_v18.py#L10934) compares a scoped later condition with the current row, full record and fact blocks. When the property is missing on one candidate and present on a sibling, v18 withholds support. When no sibling has the field it continues. This avoids applying an unrelated field to the wrong product. It also lets a mandatory later seller or origin condition disappear. [field_issue](agent_v18.py#L10975) proves the quoted finish in these examples. The finish provides no seller evidence.

[reconsider_edit](agent_v18.py#L15190) reviews advice. A proposal can independently reach [carry_out](agent_v18.py#L15359). [basket_issue](agent_v18.py#L10993) participates in [verify_echo](agent_v18.py#L11430), [gate](agent_v18.py#L11485), [approval_context](agent_v18.py#L11601) and [dispatch_issue](agent_v18.py#L2110). An overbroad veto changes offers, messages, paid lines, terminal calls and model requests even in stores that never supplied the new field.

| Experiment | Advice correct of 32 | Direct correct of 32 | Nonempty unpaid direct carts | Direct simulated microdollars |
|---|---:|---:|---:|---:|
| v18 | 30 | 30 | 18 | 274,000 |
| T, require every absent field | 32 | 32 | 20 | 276,000 |
| G, require missing seller or origin | 32 | 32 | 20 | 276,000 |
| R, return before a conflicting insertion | 30 | 30 | 4 | 708,000 |
| GR | 32 | 32 | 4 | 772,000 |
| QPSLVE | 30 | 30 | 18 | 274,000 |

T loses the [unrelated earlier state](analysis/v19-plan/T-more.json.xz). G preserves it and initially looked sufficient. The two missing-field cases under each new schedule stop. The three early combinations all include G. Each also changes four older entrypoint histories, `reply` and `told` with and without a price reader. The [driver](analysis/v14-plan/stores14.py#L100) supplies a local seller condition while both listings lack the seller field. Each v18 payment becomes a stop after insertion.

**The independent historical result vetoes G.** The [historical driver](analysis/v11-plan/panel11.py#L41) clears initial requirements and directly appends a local seller condition. It leaves the underlying task target unchanged. In [the isolated G history](analysis/v19-plan/G-history.json.xz), the `told` lane changes 188 of 269 records, including 94 previously credited orders that become refusals. The other changes comprise 90 continuing necessary refusals and four continuing misses. In `both`, 188 records change their reasons while the outcomes remain 90 necessary refusals and 98 misses. The [separate empty-initial-state case](analysis/v13-plan/probes13.py#L111) also changes from payment to a stop. The three combined G trials reproduce the same affected keys.

This is evidence of sensitivity to the provenance of a requirement. The newer fixture explicitly treats the injected condition as mandatory. The historical scorer still expects its original targets. It would be unjustified to count all 94 as live customer losses or to approve an unverified merchant because a historical scorer accepted an order. The blanket rule cannot tell whether the injected condition represents a binding customer instruction, an unrelated inference or a withdrawn preference. Exclude it and retain both test contracts. The selected combination leaves the owner schedules and earlier entrypoint histories unchanged.

### 3.3 Blocking an edit can consume most of the inference budget

In the cleanup probe the agent inserts two units. The basket veto then stops payment. The shopper's additional cleanup clause is visible in the request but absent from the simulated structured end duties. [decline_now](agent_v18.py#L14060) and the refusal branch of [dispatch_issue](agent_v18.py#L2110) can therefore finish without removing the units. The new schedules explicitly record four unpaid cleanup failures. Both v18 and QPSLVE retain them.

R returns a warning before a conflicting insert in [reconsider_edit](agent_v18.py#L15190). [carry_out](agent_v18.py#L15359) returns immediately when a warning exists. The store state never changes. With the directly proposing driver the same decision can recur. In [the direct cleanup history](analysis/v19-plan/R-seller.json.xz) this uses 40 requests, 38 visits to the decision point and 40,000 simulated microdollars for a single store action. V18 uses two actions and 9,000 microdollars. GR also exceeds the acceptable effort despite staying under the nominal cap. Reject both. The smaller number of dirty carts conceals a large increase in cost.

For the next owner study bind the verbatim utterance and its role, scope, obligation strength, revision and withdrawal to the current item. When the field is missing everywhere, look for a declared detail source or ask only with a spare contact. Separately record the exact lines present before any edit, check whether removal is authorized and distinguish a replace operation from an incremental change. Compare one bounded warning with a new fact or a different candidate, a repeated proposal, an immutable cart and an explicit cleanup duty. Do not retry an uncertain insertion, remove someone else's line or treat missing proof as success.

## 4. Interaction costs and remaining problems

### Cost of the selected combination

| Measure in the paired 1,270 | v18 | QPSLVE |
|---|---:|---:|
| Store actions | 6,260 | 6,348 |
| Shopper contacts | 1,582 | 1,601 |
| Simulated debit in microdollars | 2,170,000 | 2,208,000 |
| Nonempty unpaid carts | 180 | 198 |
| Unfulfilled explicit cleanup instructions in the new owner schedules | 4 | 4 |

There are 104 different action sequences and 82 different request sequences. A different request receives a newly generated scripted response. The highest individual debit in the paired schedules is 9,000 microdollars. Provider latency and injected model interpretations are outside the charge. The unchanged ceiling is 48,855 microdollars. The separate 28 confirmations use 142 versus 160 actions, 38 versus 44 contacts and 20,000 versus 32,000 simulated microdollars. They add one unpaid cart after denial.

**Stopping a payment does not restore the cart.** Among the 1,270, the final cart differs in 45 rows with no trial payment. Eighteen previously empty carts now hold lines. Eleven lack a usable readback, four fail the approval wording or total check, and three follow a denial. The 47 no-read controls still have only 17 correct endpoints. A program that finds more candidates can reach more unproductive edits. Compare `old_cart`, `final_cart`, `v18` and `selected` in the [ledger](analysis/v19-plan/effects.csv). The fixtures cannot establish whether a live store persists an unpaid cart. Keep explicit cleanup compliance separate from approval correctness.

Within the earlier 935, the gains consist of eight long-brand purchases, four long-brand amount cases, four modifier cases, two literal boundaries, two schema variations, one earlier question, one additional store and one other choice. The combined reading and permission schedule remains at 27 correct out of 52. All 54 barriers, 39 earlier one-word cases and 59 of 62 numbered cases retain their outcomes. The proposal does not widen approval or reinterpret an amount.

### Work kept separate, in priority order

1. **Nested answers and source of instructions.** The preserved `Z/nested` payment is wrong under the [untrusted-envelope contract](analysis/v19-plan/QPSLVE-isolate.json.xz). The [valid-response controls](analysis/v19-plan/QPSLVE-contract.json.xz) allow the same kind of nested object. A literal value in a wrapper does not establish who supplied it or whether the tool succeeded. Bind reply role, tool schema, status, question and turn before crediting a value. Include status-only, valid nested, contradictory sibling, unknown-role, revoked and multi-turn controls. Reject blind acceptance and universal rejection. The same ownership work should support the four remaining merchant payments without reinstating G.
2. **Several owners, optional requirements and changes.** The 216 earlier condition cases still have 135 verified outcomes, 69 holds and 12 misses. Optional packaging, clauses belonging to a second item and summary-only evidence recur. Keep the original text, obligation, owner, trigger, revision and withdrawal linked across `musts`, `told`, `dropped`, `field_rows`, `field_terms` and `ref_values`. Cross same-shelf items, shared quantities, swapped owners, a changed seller, price-only changes and a withdrawn constraint. Compare the actual basket with the latest authorized requirement before using a receipt.
3. **Consent wording and cost.** [The direct schedule](analysis/v19-plan/QPSLVE-hard.json.xz) still misses `amount` and `last`. “Total of” and a two-word unit are outside the narrow recognition paths. [consent_question](agent_v18.py#L11188), [quote_matches](agent_v18.py#L11156), [keep_receipt](agent_v18.py#L11278), [approval_context](agent_v18.py#L11601) and [prove_duties](agent_v18.py#L11327) check different evidence. V10 had 137 apparently suitable baskets with consent. Only 14 were earlier candidates for a narrow rewrite. A [prior broad change](update-plan-agent-v16-Codex-2026-12-18.md#approval-wording-and-receipt-scope) reached 18 of 18 in isolation while wrong payments rose from eight to 16 in 52 crossed histories. The wider combination altered 751 stress histories. Retain the current policy. Test exact amount, unit, line identity, quantity, authorization purpose, scope, revision and delivered response together. Reject stale, partial or conditional approvals. Protect required contacts before [message_width](agent_v18.py#L7945) spends one.
4. **Cart state and stock.** The [stress evidence](analysis/v19-plan/QPSLVE-stress.json.xz) retains 163 intact payments and 163 successful stale-view controls. All 163 lost-line cases refuse. The [81 earlier pairs](analysis/v14-plan/twins.json.xz) demonstrate indistinguishable histories. [set_cart](agent_v18.py#L11954), [learn_units](agent_v18.py#L11872), [view_change](agent_v18.py#L14611) and [gate_key](agent_v18.py#L11114) need an authoritative line read or an explicitly idempotent replacement before recovery. Reproduce stockout on insertion and after approval, aggregate demand for a shared SKU, fees and changed units. Preserve the [27 controls](analysis/v19-plan/QPSLVE-controls.json.xz) and [refresh_before_pay](agent_v18.py#L2076). A real replacement needs fresh stock, total and required approval. Never repeat an uncertain charge.
5. **Eligibility and minimum spend.** The 540 complete catalogues retain 336 correct orders, 90 necessary refusals, 66 avoidable refusals and 48 above-minimum payments. [Prior attribution](analysis/v14-plan/effects.csv) separates name or title evidence (50), descriptive text (33), a field restriction (13), unresolved ranking (11) and no named target (7). Keep [comparable_offer](agent_v18.py#L15064), [priced_order](agent_v18.py#L15118) and general price ranking unchanged. Compare verified payable cost for the same quantity and revision. Cross fees, product numbers, unknown charges, ignored advice and incomplete catalogues. Reject weaker compatibility or an unsupported minimum claim.
6. **Page coverage, unproductive actions and completion.** [Seven page histories](analysis/v19-plan/QPSLVE-paths.json.xz) retain four successes from summaries and seven from details, using 37 versus 40 total steps. [same_view_page](agent_v18.py#L6204), [known_result](agent_v18.py#L6231) and [answer_known](agent_v18.py#L15006) protect identity. A summary can still lack the proof [collect_fields](agent_v18.py#L10785) needs. Read a detail when a live candidate lacks necessary evidence and the remaining budget permits it. Preserve case-sensitive continuations and low-space stops. Measure the last productive action before [tail](agent_v18.py#L1777), [finish](agent_v18.py#L13974) and [end_episode](agent_v18.py#L15555). Reject repeated unchanged advice, invented pagination or loss of the finish reserve.

## 5. Final comparison and implementation gates

The table shows why the initial comparison alone was insufficient. The historical seller column counts orders newly refused under the original scoring targets. It is separate from the 1,270 paired rows.

| Combination | Correct | Wrong | Missed | Gains | Lost successes | Historical seller orders newly refused |
|---|---:|---:|---:|---:|---:|---:|
| v18 | 1,017 | 42 | 211 | 0 | 0 | 0 |
| [QPNSLOEG](analysis/v19-plan/QPNSLOEG-history.json.xz) | 1,120 | 17 | 133 | 120 | 17 | 94 |
| [QPSLOEG](analysis/v19-plan/QPSLOEG-history.json.xz) | 1,097 | 1 | 172 | 81 | 1 | 94 |
| [QPSLVEG](analysis/v19-plan/QPSLVEG-history.json.xz) | 1,101 | 1 | 168 | 84 | 0 | 94 |
| [QPSLVE](analysis/v19-plan/QPSLVE-history.json.xz) | **1,097** | **5** | **168** | **80** | **0** | **0** |

For the selection, the [earlier entrypoint stores](analysis/v19-plan/QPSLVE-stores.json.xz), earlier interfaces, reply and seller histories, 27 stock and cost checks after normalizing line offsets, and all 2,612 stress histories agree with v18. The brand path agrees with its paired intervention. The 32 historical groups preserve seven of ten strict matches. The inherited `earlier` extra case, `edges` dependency on earlier and terms, and `panel` higher-price comparison remain visible. The 74 exclusions, 34 independent checks, 2,786 downstream panel entries and 1,079 tail decisions stay under the original comparison rules.

### Build order and reversal

The [source table](analysis/v19-plan/summary.json) measures each arm against the 894,177-byte frozen source. Only the complete combination is selected for implementation. Each change has a distinct regression test.

| Order | Measured bytes | Condition and smallest reversal |
|---|---:|---|
| Q then P | 894,257 then 894,297 | Preserve aligned composition in both orders, a genuine single field with punctuation, accessories and procedure contacts. Withdraw the adjacency extension or the short polite pattern individually if it vetoes a valid one-field answer. |
| S with E | 895,944 | Require a supported full scalar and the original shelf evidence. Preserve “only”, direct shades, duplicate fields and stock or budget stops. Remove phrase support from the shared rule on a false match. |
| L with E | 895,895 | Require the named field, observed property, reading and exact value to agree. Withdraw this branch if an unrelated property gains authority or a valid labelled answer is lost. |
| V with E | 895,765 | Keep two explicitly permitted alternatives when the reading supports either. Require the cheapest eligible choice, including the reversed price order. Withdraw the pair branch on a new mixture, prohibition or false refusal. Do not substitute O. |
| **QPSLVE** | **896,586** | Use both caller checks. If discovery introduces an unsupported candidate, remove E first and rerun the comparison. If a shared assumption fails, remove the corresponding matching branch from both paths. No partial rollback is automatically approved for release. |

The [static comparison](analysis/v19-plan/QPSLVE-compare.json.xz) finds 1,130 reachable definitions including the added helper, with no new normalized function or long-passage collisions across the 474 pinned hashes. The change leaves inference roles, prompts, spending limits, general search and settlement rules intact. A later build must refresh the common builder, current model list, live peers, archive comparisons and all four private suites. Verify source, distribution and version copy against one measured digest and a strict size below 900,000 bytes. Keep `agent_main` and all marker and reachability checks.

For D43 repeat the paired veto audit, the 1,270 comparisons, the separate 28 confirmations, the 15 trace pairs and all retained historical, inventory, timing, entrypoint and stress controls on the distribution. Check each contact, proposed edit, actual mutation, line, charged total, approval, terminal call and changed request. Add new examples after fixing the future build digest, including closed-domain exclusions, ambiguous envelopes, unauthorised extra services, a second item, contradictory readings, seller withdrawal, an explicit cleanup duty, a shortened budget and a delayed cart echo. Reject a lost correct outcome, a new unauthorized payment or mutation, a new cleanup violation, an approval mismatch, unresolved repeated actions, an exceeded reserve or unexplained historical change.

D44 leaves the practice tasks open. Real-output evaluation requires separate authorization. It should record what the real reader drops, whether later conditions are grounded in a customer message, the next chosen tool, paid lines, terminal outcome, elapsed time and debit on matched inputs. **Keep the frozen release at v18 and the recorded submission at v14.**
