# fork_5 · Frozen v5 review and v6 decision · 18 December 2026

**Approve a bounded checkout and terminal-contract update for development. Keep release on hold.** Build evidence for explicit shopper properties first. Bind those properties to a unique product line using the original store keys. Require a real approval exchange for the current acceptable cart. Enable additional terminal contracts only after those checks pass together. Keep discovery, ranking, replacement, dialogue scheduling, current-offer scheduling and payment retry policy separate.

The working agent, distribution and [version file](agent_v5.py) remain at v5. This decision creates no v6 build, freeze, paid run or submission. All alternatives exist in the [offline laboratory](analysis/v6-plan/README.md). The [protocol](analysis/v6-plan/protocol.md) specifies competing explanations and rejection criteria. Section 5 sets the order, limits and rollback.

## 1. Control and measured failures

[Version record](agent_v5.json) · [freeze checks](analysis/v5/checks.json) · [paid experiment](../../notes/race52-57-simulation-Codex/README-Codex.md) · [results](../../notes/race52-57-simulation-Codex/results-Codex.md) · [reconciled observations](analysis/v6-plan/paid.json) · [one row per task](analysis/v6-plan/paid.csv)

The build at `e06a49a4c5a6b610617bcf89f940683a4f4c9988` and freeze at `affe745c606b7edd88b121c19c3b5df689879a2b` agree on 821,091 bytes and SHA-256 `b0ec388ab84ecdeeb64386d80e57acf8da4c7717783bd5697dc2c95c91615b5d`. The later panel at `a95c669828184c0b7ff6ea017612021aeda59179` pins that exact file. The historical freeze record predates the evaluation and stays immutable.

All three frozen agents faced the same 540 locally reconstructed tasks across 18 store families. The original task prompts and private grading rules were unavailable. The shopper and shop were simulated. Only inference used a paid provider. The full audit reconciled 1,620 runs and 27,669 calls, including both settled batches. The compact evidence matched the local logs. The recorded actions, reply reconstruction, status, charge and task-level score are observable. The paid model prompts, outputs, inferred roles, private state and intermediate grades are unavailable. All changed-request experiments below use fresh scripted responses or isolated predicate checks.

| Population | Measurement | Interpretation |
| --- | --- | --- |
| All v5 | 129/540 (23.89%). 89 correct orders and 40 correct declines. | 411 failures partition exactly into 270 unfinished, 104 false declines and 37 wrong purchases. |
| Race-derived subsets 52 through 57 | 21, 22, 21, 17, 26, 22 passes, each out of 90. | Other agents achieved 276/540 and 360/540 in the same experiment. Official scores and projected improvements remain unknown. |
| Compound terminal descriptions | 0/270. Every episode made two model requests and zero shop actions. | 540 calls cost $0.257295100. This complete stop precedes search, contact, cart and payment. |
| Short terminal descriptions | 129/270 (47.78%). Every episode acted. | 4,357 calls cost $4.740273650. These are different tasks from the other half. |
| Runtime | 4,897 calls, 6,864 shop actions and $4.997568750. Peak reported charge $0.035589695. | No non-200 response, unreported cost or reported agent error. Two invalid page tokens and three invalid detail identifiers occurred across three tasks. One affected task still passed. |

The pilot contained six v5 episodes, all retained. Wording assignment changed after those failures. Each family then contributed 15 tasks of each wording, with equal counts across modes. The split is exploratory. Its frequency in future stores is unknown. A score difference between these halves cannot measure a causal effect. Reopening the blocked stores will likely increase cost and expose additional downstream errors.

### Short descriptions, 45 assignments per mode

| Mode | Correct | False decline | Wrong order | Same path in the controls |
| --- | ---: | ---: | ---: | --- |
| Specified property | 32 | 1 | 12 | 32 successful baskets show that exact evidence and a valid order can coexist. |
| Multiple items or units | 30 | 3 | 12 | Allocation and repeated edits need separate tests from choosing a product. |
| Ask for a property | 27 | 10 | 8 | Disclosure occurred in 44. Eight of the ten false declines ended with a product-correct basket. |
| Approve | 0 | 45 | 0 | The store retained consent in 42. Of these 34 baskets met the product and price rules. |
| Ask and approve | 0 | 45 | 0 | Disclosure in 36, final consent in 30, product-correct and approved in 20. |
| Unaffordable minimum | 40 | 0 | 5 | All five wrong purchases chose ineligible offers. The cheapest eligible combination exceeded the cap. |

## 2. Causal chain and decision boundaries

The [static index](analysis/v6-plan/dependencies.json) maps 1,112 named functions and 509 state keys. Method references can overcount dynamic dispatch and omit indirect callers. [Entrypoint traces](analysis/v6-plan/stress.json), [paired records](analysis/v6-plan/paired.csv) and [fixed-input projections](analysis/v6-plan/projection.csv) test the paths that matter. Line numbers refer to the unmodified v5 file.

### 2.1 Terminal descriptions can stop all subsequent work

[`Loom.run`](agent_v5.py#L14387) calls [`Request.read_request`](agent_v5.py#L2443), which filters the brief against schemas, then calls [`split_ends`](agent_v5.py#L2479). The first classifier skips any tool with properties, including a refusal with an optional explanation. The second, `terminal_signal`, requires every nonempty name and description to fit a short expression. A purchase described as converting a bag into an order followed by chat closure and a decline described as ending with no order both fail. If both assigned names enter `unassigned_end`, the run returns before opening. The initial brief and prohibition calls explain how two requests can precede this point. Their actual paid contents remain unknown.

With roles fixed, all 540 cases stop under the compound descriptions and all 540 proceed under the short descriptions. Swapping the two inferred roles exposes a second failure. The optional refusal schema leaves incomplete recovery under the short form. In the trial, under both assignments and both descriptions all 540 pairs resolve correctly. The independent `exit/swapped` control reaches `put → pay` and `exit/decline` reaches `put → leave`. Giving arbitrary labels a pass loses 12 previous expectations, including preview, wrong effect, duplicate and fee cases.

**T** recognizes a whole action with a strictly bounded optional lifecycle suffix. Require two distinct assigned names, one compatible action per side, compatible name semantics, no required fields and no unrecognized parameters. Permit a single optional textual reason on the refusal side. Repair an inversion only with safe argument binding. Keep preview, contradictory, conditional, duplicate, opaque and shared-tool processing separate. Preserve the existing schema, argument and pending checks. A one-sided brief can still use a legacy path, illustrated by `exit/alone`. The pair mechanism supplies no proof for that case.

### 2.2 Eligibility is lost between product inspection and commitment

[Line evidence](analysis/v6-plan/fields.csv) · [visibility and rewrites](analysis/v6-plan/timeline.csv) · [timing counts](analysis/v6-plan/timing.json)

- The 37 wrong purchases contained 39 incorrect lines. All 39 selected details had been opened before the first write. The required key was absent on 28, and 11 values differed. Eight requirements came from shopper replies. A bare color and a list containing that color differ under an exact requirement. So do `60 gb` and `60gb`. Stock and selected quantity do not explain these 39 lines.
- In 38 of the 39, the minimum eligible alternative had already appeared in a detail response before the first write. In 38, the wrong item was cheaper than the eligible minimum. Those statistics describe overlapping sets. All lines and any required disclosure were available before the first write in 36 of the 37 episodes, and in all 89 successful orders. The missing interface in `t-7579c75f8b` is a genuine coverage gap. Visibility does not show that the model retained or understood an observation.
- Five failed episodes had a product-correct cart at an earlier edit. Two later ordered a conflicting basket (`t-5d6b51a548` and `t-cbddcbd354`), and three declined (`t-5df9f992e8`, `t-908f68a6fb` and `t-48f0fa57e4`). A permanent lock could also preserve a stale price, withdrawn consent or an incomplete requirement. Keep recovery separate from vetoing a bad purchase.

[`Runtime.act`](agent_v5.py#L2110) normalizes replies through [`Request.unspelled`](agent_v5.py#L2232). `_restore` reconstructs records. `_fold_twins → _folded_keys → _words` can coalesce punctuation variants and `_join_twins` can concatenate different values. [`CatalogRows.absorb`](agent_v5.py#L3082) merges observations into `rows` and caches richer records in `full`. `_fact_block` needs multiple scalar entries. Completeness of this cache cannot establish the exact spelling requested by the shopper.

`rank_pool → judge_rows`, `states_needs`, `states_value` and `stated_fit` handle broader relevance, partial values and alternatives. [`check_cart`](agent_v5.py#L12210) can skip review for credit, time, a duplicate check or missing evidence. Only a usable negative verdict vetoes through `verdicts[check_key]`. [`basket_issue`](agent_v5.py#L10524) checks quantity, category allocation, compatibility, stock and money. A uniquely assigned line can pass without an exact field check. All 37 wrong paid baskets pass this conditional v5 projection when unrecorded grades are absent. The exact model error or first private ranking decision cannot be recovered.

**E and F travel together.** Parse only an explicit affirmative named-shelf requirement with a quoted exact key and value, or a requested key bound to a delivered answer for that same category. Keep unresolved, conflicting and unsupported replies on hold. Compare original key spelling and a single string value using case folding and outer whitespace only. Retain the source fields separately from search normalization. Use identified original opening records after ID discovery and incoming detail records before folding. Invalidate order evidence on a changed bound property or changed selected record, even on a return to the original value. Recheck at both the order gate and dispatch. A negative verdict still vetoes. Never use titles, grades, approximate aliases or absence of a conflict as positive proof.

The first normalized-only design blocks two known successes (`t-1d03b261b3` and `t-fce9693f57`). An illustration is `light effects` followed by `light_effects` with identical values. The latter key disappears during folding. The raw path restores the two successes. The permissive missing-or-partial alternative clears 31 of 37 wrong orders. The final fixed-basket projection keeps 89/89 correct orders and holds all 37 wrong orders. The 40 correct declines have empty carts. For the 104 false declines the final projection clears 71, holds 23 on exact evidence and holds 10 on unresolved disclosure. A clear basket alone grants no permission.

### 2.3 A brand can outrank the real category

[`category_key → better_key`](agent_v5.py#L3131) ranks enum overlap, number of distinct values, coverage and mean length. A shared brand can outrank explicit aisle names. `basket_issue` distrusts brand, currency and vendor but consults only a short list of replacement category labels. In the fixed projections `t-6167f97a13`, `t-09b48292f5` and `t-6449da98d3` all choose brand and hold otherwise correct carts. The same mechanism occurs with just two drives of a shared brand in `t-6a4a3ac6a1`. These are reproduced pathways, with the original inferred category keys unknown.

**C** extends only this local allocation fallback to a unique explicit aisle or department matching the visible shelf, with distinct shelves and one line per shelf. Keep the existing per-shelf totals, quantity flow, compatibility and stock tests. Changing the global classifier would also change search, key tables, interviews, ownership and replacement. The 17 direct attribution checks permit the two existing ownership controls and two explicit alternatives. Reversed quantities, missing labels, conflicts and excess cost remain blocked.

### 2.4 Asking, receiving and proving permission fail independently

[`read_limits`](agent_v5.py#L2283) imports the brief and calls `explicit_duties → keep_messages`. A natural instruction to ask for approval of the ready cart can be omitted from the brief and escape the fallback. The absence of an order duty can make `gate` return immediately. A different failure occurs when the duty is present. [`gate`](agent_v5.py#L10942) checks holds, contact rules and the basket, then `gate_step → gate_message → say_once → Interview.send` issues the message. [`keep_receipt`](agent_v5.py#L10796) requires current identity, delivery, a qualifying question, a positive answer and consistent quoted terms. `prove_duties` still needs the actual evidence line and a matching current claim.

Of 90 required approvals, 72 had store consent after the last write. For all 72 the original questions fail `consent_question` in the fixed-brief test. All 72 two-clause positive replies fail `affirmative` independently. The optional quote check passes only 23. Long recaps can mix quantities, identifiers, item prices and totals. No internal receipt or claim was retained. The shopper simulator also accepts broad approval vocabulary and set consent in six episodes outside approval modes. Its flag cannot authorize dispatch.

54 of these 72 baskets were product-correct. The other 18 contained 16 missing fields and two unequal values. Every one of those 18 already had a minimum eligible alternative visible before the first write. Of the 18 cases without store consent, eight baskets were product-correct, nine failed line criteria and one failed line count. Some still lacked mandatory disclosure. The remaining 14 false declines outside approval modes split into ten product-correct and four mismatched carts. Three of the total 72 product-correct false declines exhibit the brand path above. These sets overlap and must never be summed as separate recoverable wins.

- **D** binds a narrowly stated unconditional cart-approval instruction when the brief omits it. Respect withdrawals, conditional cases, explicit prohibitions and contact limits. Preserve a required message before optional questions.
- **Q** permits one fresh, direct approval question for a verified current basket and a single uncomplicated duty when the proposed recap fails the grammar. Preserve the original question if already valid. Keep amount, item-name, mixed, forbidden, qualified and ambiguous instructions outside the shortcut. Quoted shelf names such as “Solid State Drives” are data. The word “State” there is unrelated to a request to state a total.
- **A** recognizes two fully matched affirmative clauses with a direct order instruction. Preserve delivery, cancellation, hold, quote, current signature and explicit proof checks. A prefix like “yes” followed by a qualification, denial, question or partial instruction is insufficient. Neither prior text nor store consent is replayed as approval of a new message.

In isolation 64 of the 72 original message shapes qualify for fresh wording, including 48 product-correct and 16 conflicting carts. Eight are outside the wording boundary. This predicate precedes an independent check of eligibility for this count. No recovery rate follows. A complete new exchange is required. Reactive changes go through `gate_change`, `revise_total` and the new binding invalidation. `order_signature` includes version, cart revision, prices, total, unit, duties, needs and budget. A positive token from an old signature cannot be restored by a later edit.

## 3. Shared state and separate work

| Area and affected functions | Remaining cause and evidence | Decision |
| --- | --- | --- |
| Interview · `msgs_free`, `keep_messages`, `interview`, `question_rounds`, `ask_next`, `spare_message`, `late_question`, `duty_keeps_message` | 253/270 active episodes used all three contacts, including 88 correct orders and all 40 correct declines. Of 90 required fields 80 were disclosed, 73 on contact one. Nine combined cases stopped with two contacts and no disclosure. Two disclosed on contact three. A reserved message does not guarantee a useful exchange. | Bind an explicitly required field and protect approval. Defer a general scheduler. In the [capacity experiment](analysis/v6-plan/contacts.csv), two slots suffice for field then approval in all 90 combined fixtures. One optional question first exhausts two slots. Two optional questions exhaust three. Test waivers, revisions and ambiguous fields with fresh interviews before changing priority globally. |
| Search, inspection and revisions · `page_tools`, `facts_tool`, `see`, `value_search`, `reread_offers`, `note_offer_change`, `replacements`, `set_cart` | Search cannot prove an unseen value. An invalid cursor or guessed identifier wastes steps. A known good cart can be lost after a model rewrite. Two wrong lines across all dispositions never showed a valid alternative. | Separate a schema-checked cursor/ID experiment from a later re-selection study. Record evidence at first feasible cart and before each edit, plus remaining steps, cost, stock and changed instructions. Keep existing comparison and repair behavior. |
| Approval and ending conflicts · `stated_total`, `revise_total`, `decline_notice`, `recover_notice`, `gate('end')` | Embedded per-item limits, compound revisions, unfamiliar currency formats, contact exceptions, multilingual replies and obligations to give a reason remain incomplete. A payment contact ban can interfere with a decline notice. | Preserve v5's cap, cancellation and signature rules. Test each additional clause family independently with contrary and withdrawn versions. Never substitute a short question for a required disclosure. |
| Cart freshness · `read_basket`, `note_cart`, `offer_matches`, `refresh_before_pay` | An unsupported current-offer schema, reservation ambiguity, a hidden stock change or fewer remaining steps than lines can bypass a refresh. Explicit negative reads clear prior evidence, but missing observations are different. | Keep existing checks. Pair live and sold variants at identical tight deadlines with and without a valid reservation. Blanket abstention previously lost verified live purchases. |
| Payment and ending · `order_basket`, `place_order`, `ending_gate`, `finish`, `last_resort`, `decline_now`, `purchase_refused`, `end_episode` | Five callers use `order_basket` and four use `place_order`. With few steps some skip the interactive gate. `Runtime.act` has 20 static callers. A pending action can legally leave a run open. In the original 184 cases, 23 stay open and nine repeat after supported refusal. The earlier 222-case set contains 64 open cases. | Preserve dispatch checks before and after refresh, including fallback. Retain uncertainty until explicit refusal or settlement. No automatic retry, invented refusal, second notice or attempt to resolve opaque shared tools. |
| Resources · `request_quote`, `ask`, `judges`, `tail`, `gate_retry` | The two longest paid episodes reached step 55. All 13 episodes with at least 40 model calls declined incorrectly. Longer runs may reflect harder tasks. This does not establish a spend cutoff as the cause. | Retain request reservations, unknown exposure and the 48,855-microdollar limit. Monitor contact and ending reserves after the newly reachable code runs. No change to models, prices or retries. |

## 4. Controlled comparisons

[Source variants](analysis/v6-plan/trial6.py) · [per-task decisions](analysis/v6-plan/branches.csv) · [capability totals](analysis/v6-plan/branches.json) · [independent stores](analysis/v6-plan/controls6.py) · [all outcomes](analysis/v6-plan/stress.json)

The branch harness supplies one least-cost eligible proposal per task, including 90 above budget, and one in-stock conflicting proposal in 539 tasks. Only the harness sees grading labels. Stores generate new responses. A failed gate causes the harness to request a decline. This isolates an existing choice, with no attempt to measure autonomous search or predict a paid score.

| Variant | Correct orders on 540 eligible proposals | Correct declines on those 540 | Wrong purchases on 539 conflicts | Unfinished across both groups |
| --- | ---: | ---: | ---: | ---: |
| v5 | 134 | 45 | 158 | 540 |
| T alone | 269 | 90 | 311 | 0 |
| E + Q + A | 209 | 45 | 0 | 540 |
| T + Q + A | 443 | 90 | 471 | 0 |
| T + E + Q + A | 418 | 90 | 0 | 0 |
| Add raw evidence and duty handling | 449 | 90 | 0 | 0 |
| Add local attribution, selected | 450 | 90 | 0 | 0 |

The selected arm also declines all 539 conflicting proposals. In 90 this is the correct final answer. **449 are still false declines** because a different affordable product exists. The test deliberately withholds repair. No paid win estimate or guarantee of recovering those orders is justified. T alone and T with approval handling expose additional wrong orders and are rejected as standalone updates.

The [independent entrypoint comparison](analysis/v6-plan/paired.csv) uses 36 distinct in-memory sources including v5 and rejected alternatives. It tests an unrelated product, tool contracts, field names, currency, quantities and varied shopper language. Explanations for unfinished results are explicit in the expectations. Twelve deliberate open outcomes remain. These checks do not reward guessing a terminal action.

| Capability | v5 expected behaviors | Selected | Main counterexample |
| --- | ---: | ---: | --- |
| Product evidence | 7/19 | 19/19 | Missing, mismatched, conflicting, loosely equivalent and title-only values must hold. |
| Permission receipts | 26/30 | 30/30 | The permissive prefix accepts an incomplete directive. |
| Terminal roles | 15/20 | 20/20 | Arbitrary fallback loses 12 previous expectations. |
| Omitted duties | 5/10 | 10/10 | A successful order without asking is a failure where permission is required. |
| Joint cases | 0/10 | 10/10 | Previously unreachable paths need both valid purchases and safe declines. |
| Combined | 53/89 | 89/89 | 36 gains and zero lost expectations. The 89 include 28 orders, 49 declines and 12 deliberate holds. |

T alone meets 66 expectations, E 65, Q 54, A 55, Q+A 58, D 57, T+E 78, and T+E+Q+A 84. C adds two independently verified attribution cases. The raw record path changes six of 29 direct revision controls from blocked to permitted relative to normalized evidence. Only the verified, repeated, same-record, last-contact and deliberately renewed variants pay. A changed record that returns to the original value loses prior receipt and quoted total. The [pair log](analysis/v6-plan/paired.csv) identifies 35 cases with a changed model request. Every response is generated for the actual request. A veto can also change the final action without a further model request.

Costs rise as the agent reaches more of the store. Across the 89, steps rise from 155 to 191, contacts from 27 to 35, model calls from 497 to 583 and simulated spend from 497,000 to 583,000 microdollars. Peak spend stays 9,000. There is no repeated terminal attempt. The [preservation check](analysis/v6-plan/preserve.json) matches 469 earlier store records, 184 v5 planned stores, 27 additional controls, 12 alternate stores, 15 budget revisions, eight grant paths and the public client and response checks. Original results, including the unresolved ones, remain in their own denominators.

## 5. Implementation order and release gates

The highest likely main-race impact comes from entering a shop safely, followed by selecting a conforming product and obtaining valid permission. Their prevalence outside this constructed panel is unknown. Implementation begins with downstream safety because opening new paths increases exposure to every later mistake.

| Step | Required tests before combining | Smallest rollback |
| --- | --- | --- |
| 1 · E + F | Keep 89 correct paid basket projections. Block 37 wrong ones. Preserve exact original keys, pending reply, denied delivery, new evidence, unchanged evidence and return-to-old-value controls. The 29 direct checks allow exactly six payments. | Withdraw an unsupported clause or record family. Keep each binding, its raw evidence, invalidation and veto together. Disable new purchase-enabling paths if that protection is lost. |
| 2 · C | Four supported ownership outcomes out of 17. Preserve all existing category and quantity checks. Recover the three conditional brand holds without changing `category_key` globally. | Remove the extra alias family from the local fallback. |
| 3 · D, then Q + A | Preserve bans, explicit withdrawal, total and name requirements, real post-edit approval, matching claims and cancellation. Require all 30 receipt and ten duty expectations. A new question always needs a new response. | Withdraw only the unsupported wording or question constructor. Retain mandatory duty and prior receipt checks. Roll back the expansion if qualification is ambiguous. |
| 4 · T last | Resolve both role assignments and both descriptions on all 540 inputs. Preserve renamed, conflicting, required-argument and duplicate controls. No incorrect payment on 539 supplied conflicts. | Disable only expanded pair recognition. Keep the original refusal and pending-operation guards. |
| 5 · Integration | Reproduce 89/89 independent expectations, all 17 and 29 direct decisions, 450 authorized purchases and 90 necessary declines on externally supplied minimum baskets. Match all preservation records. Require no lost known success, unauthorized action, extra terminal attempt or charge breach. | Remove the smallest failing addition with its dependencies. Retain v5 as the frozen control. |

The [static trial](analysis/v6-plan/comparison.json) measures 832,240 UTF-8 bytes, 11,149 above v5, with 67,759 usable bytes left below the exclusive 900,000 ceiling. All 1,118 named functions are reachable under the static analysis. Fifteen methods differ. No new normalized function or prompt matches were found against the 452 distinct peer digests in the v5 inventory. This evidence cannot certify independent origin or release eligibility. The original MAGIC lineage remains material. Rebuild and recheck the actual artifact, working/distribution equality, identity and security gates, changed-method execution, current peers and model contract before freezing a successor.

**Release remains held.** No new scoring claim follows from fixed proposals, synthetic approvals or local microdollar costs. Demand separate evidence for autonomous discovery, repair, contact and timing behavior, unresolved payment and live-store variation before release. See the [reproduction guide](analysis/v6-plan/README.md).
