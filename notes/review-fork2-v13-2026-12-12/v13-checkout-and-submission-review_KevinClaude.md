# Frozen fork_2 v13 and the submission decision

December 12, 2026 · Prepared by Codex · The requested filename suffix is `_KevinClaude`.

**Keep v12 as the candidate for this window.** I would retain the recovery that corrects a known wrong purchase while gathering evidence on how often this miner loses a good order to that same rule. v13 wins the approved E2 comparison. Its strongest evidence is 27 reconstructed passing baskets that v12 declines on the first checkout and v13 orders intact. The harvest supplies those baskets from the whole field. I found no demonstrated instance on `train` v2 in race 51. On the fork itself I reproduced a new risk. v13 can buy the explicitly contradicted line on a retry while it still records a negative review and has an affordable verified alternative. Neither version has established a race-score advantage.

This is a preference between the frozen builds. I would document the remaining distinction between smoke and fixture coverage, then complete the operational checks in section 5 before staging either build. The submission decision stays with the user.

| Question from the [build log](../../forks/fork_2/build-log-agent-v13.md) | Finding |
| --- | --- |
| 1. Was the intended veto removed? | All three named actions are gone. The same test can still defeat recovery after a positive review. Repeated absolute cart writes can consume steps. The old automatic swap cycle has lost its producer. |
| 2. Does the judge support V1? | Yes under its selection rule. Its zero is defined by the intervention. The recorded −64 for v12 is sensitive to missing labels, remaining steps and which miner produced the basket. |
| 3. Is qualifying the limiting risk? | 26/30 has nine correct answers to spare under equal binary scoring at 0.55. A single familiar replica panel gives no calibrated probability for the next qualifier. |
| 4. Was the stop explained? | The basket 2 loss is real. Its trace shows a missed property, an accepted wrong item and a lost opportunity to reconsider. Neither an automatic correct swap nor a two-task cost of V1 follows. |
| 5. What would change the choice? | I would favor v13 if matched evidence on our own checkout states shows recurring false stops with more verified losses than verified corrections, robust to task concentration and unknown outcomes. |

I reviewed [the approved revision](../../forks/fork_2/update-plan-agent-v13-2026-12-12.md), the build at `61237d726`, the recordings at `647438258`, the [freeze](../../forks/fork_2/agent_v13.json) at `dd3beab29` and the questions through `8ac156d74`. I used the two frozen forks, local replica, saved model responses, synthetic stores and local public feedback. The public ancestor was read as code. No paid calls, practice-world execution, submission or edits to the miner and its records were made.

## 1. What a checkout now authorizes

[Rebuilding](scripts/compare_checks.py) from [v12](../../forks/fork_2/agent_v12.py) with [make_v1](../../forks/fork_2/analysis/e2-judge/make_v1.py) took 798,660 bytes to 790,681. [make_h](../../forks/fork_2/analysis/e2-judge/make_h.py) produced exactly 790,036 bytes. SHA-256 `e40decee0d44fadcb00ab5f0950e017828760bdecbab67c815e601f4037a2975` matches [v13](../../forks/fork_2/agent_v13.py), the working and distribution copies at inspection and both run66–67 artifacts. The combined delta deletes 115 lines and adds none. H removes an unused method and unread lane bookkeeping. Both scripts slice text at method boundaries. Keep the input hash and verify the resulting diff before reuse on another version.

The removed decisions are [the ordinary hold](../../forks/fork_2/agent_v12.py#L13743), [late checkout](../../forks/fork_2/agent_v12.py#L13635) and [the final swap](../../forks/fork_2/agent_v12.py#L12879). They bundled several reasons under one action. [`ruled_out`](../../forks/fork_2/agent_v13.py#L12044) mixes an unavailable line, uncertain field mapping, price evidence, explicit conflicts and a shelf-dependent missing key. Deleting their shared consumer changes the consequences of all of them.

### 1.1 High priority — an unresolved contradiction becomes purchasable

[Paired checkout probes](scripts/checkout_paths.py) exercise 24 cases on each build through the actual handlers. The store, requested black hoodie, stock, budget of 2,000, prices of 900 and 1,200 and model review are controlled. In the first row the cheap line says red both in its title and in its own color field. The dearer line explicitly says black. The negative review names the requirement and suggests the other listing. Both versions initially return the problem, store `False` and spend no store step. There are three steps left.

| Second action with the cart unchanged | v12 | v13 |
| --- | --- | --- |
| Repeat checkout after that rejection | Two cart writes, then buys black | Buys red, verdict still false |
| Force `finish` instead | Two cart writes, then buys black | Buys red, verdict still false |
| Either route with black only in the cheap title, rival explicitly red, same negative check | Declines | Buys the requested black line |

[`check_cart`](../../forks/fork_2/agent_v13.py#L11655) caches that it ran separately from what it decided. On a cache hit it returns an empty message. [`buy_holds`](../../forks/fork_2/agent_v13.py#L13640) consumes the message. An empty string can mean passed, skipped, unreadable or previously rejected. [`finish`](../../forks/fork_2/agent_v13.py#L12777) can send the order after its separate process gate without consulting this verdict. [`order_holds`](../../forks/fork_2/agent_v13.py#L12207) does consult it on a proposed recovery. v12 had the same ambiguity. Its separate veto corrected the first two paths in this fixture. V1 exposed that dependency.

**Repair and controls.** Separate the decision, reasons and evidence version from whether the user-facing advice has already been shown. Before dispatch on any route, verify concrete conflicts against the active request and the actual line. When a verified alternative fits, reserve the steps for the edits, receipt and any renewed approval. Reconcile a changed cart before sending. [The present key](../../forks/fork_2/agent_v13.py#L11550) contains sorted IDs and a version. Require invalidation on a changed quantity, quote, stock, ownership or requirement even if IDs stay constant. A blanket ban on a negative model answer fails the title-only control. Test a withdrawn need, a disproved objection, a stale alternative and too little room to complete the repair. Count wrong sends, lost good purchases and extra calls independently.

This is a synthetic regression. [The recorded checks](scripts/record_checks.py) were positive on the final ID sets of all four run66 misses and run67 basket 2. In run67 basket 1 the negative check was explicitly overruled, and in basket 3 a different cart later passed. These recordings do not establish the retry bug as the cause of the smoke losses.

### 1.2 Recovery still rejects a positively reviewed candidate

Keep the black title and only material and fit in the cheap line's attributes. A rival that declares red makes the shelf appear to support the color field. The cheap listing is ruled out. Removing only that rival field, or adding black to the cheap listing's own color field, clears this ruling. The evidence about the requested line did not change in the first control.

| Entry point with the title-only line and a red rival | v12 | v13 |
| --- | --- | --- |
| Direct checkout with three steps and a positive check | Declines | Orders black |
| Forced finish with the line in hand and 20 steps | Declines | Orders black |
| Refusal with it in hand, or empty-cart finish | Declines | Declines |
| Refusal with a confirmed lead and positive check | `review_bought_held`, declines | Same |
| Late cheaper replacement, positive check | No write | No write |

[`cart_sound`](../../forks/fork_2/agent_v13.py#L12131) can stop [`sound_end`](../../forks/fork_2/agent_v13.py#L12690) from converting a refusal to an order. [`complete_cart`](../../forks/fork_2/agent_v13.py#L12328) and [`late_swap`](../../forks/fork_2/agent_v13.py#L13360) still call [`plan_holds`](../../forks/fork_2/agent_v13.py#L12201), which rejects any surviving [ruled line](../../forks/fork_2/agent_v13.py#L12656). The latter test blocks the replacement, leaving the rest of the episode open. [Audit filtering](../../forks/fork_2/agent_v13.py#L12457) and [candidate pools](../../forks/fork_2/agent_v13.py#L11986) can remove options earlier. [`judged_cart_hold`](../../forks/fork_2/agent_v13.py#L4671) can instead discourage refusal when a second judgment favors buying.

The narrow deletion is complete. The description “ranking evidence” understates what remains. Share one classification across direct buy, decline recovery, replacement and finish. Keep unknown coverage separate from a stated contradiction. Check ownership and polarity before trusting a title, including accessory references, packs and negation. Require evidence for each mandatory point in autonomous recovery. Retain the positive and negative controls above so a wider recovery rule cannot silently relax the standard.

### 1.3 Re-carting and physical availability

With five steps left, attempt checkout of red, then request the same absolute quantity of one three times. v12 swaps it out and suppresses all three re-adds. v13 emits `near_hold`, leaves the original in place and executes all three writes, leaving two steps. Without the initial checkout both execute all three. Only `swap_ruled` populated the removed replacement map. A model can repeat requests because [the duplicate filter](../../forks/fork_2/agent_v13.py#L13501) exempts cart actions. The probe forces the requests and cannot measure natural repetition. Suppress a redundant absolute set only against a current confirmed receipt. Preserve additive calls, partial fills and real attempts to change quantities. Measure store calls and model turns separately.

[Replaying the previous contract cases](../review-fork2-v12-2026-12-12/scripts/inherited_checks.py) gave **one change in 26**. With an explicit numeric stock contract, two units requested at 20 each and a fresh quote of 40, stock zero now causes one rejected checkout instead of zero attempts. Stock two succeeds once in both. Stock one causes two rejections in both. [`buyable`](../../forks/fork_2/agent_v13.py#L3288) recognizes zero, but [`whole_cart`](../../forks/fork_2/agent_v13.py#L12832) defaults to true for a single item. Removing the finish check removes an incidental stock check. Validate the latest exact quantity when the schema defines one. A positive availability flag cannot establish that two units are available.

Other witnesses persist on both builds. A failed approval delivery still allows a buy, a 101-cent line can be bought against a 100-cent cap, a mandatory fee can move 90 to 105 without changing the computed 90, and a partial receipt for one can leave two assumed. Keep these separate from V1 regressions. [A3's reopening criteria](../../forks/fork_2/update-plan-agent-v13-2026-12-12.md#L179) call for race evidence. An offline rejected attempt is useful coverage and supplies no measured race loss.

## 2. What the field replay establishes

### 2.1 Arithmetic and selection

[Independent counts](scripts/field_counts.py) rebuilt all 7,008 placed orders from the local harvest. I joined the tracked [earlier replay](../review-fork2-v12-2026-12-12/evidence_KevinClaude/e2-veto/) to its clause evidence, then [reran both active arms](scripts/field_replay.py) on the saved held states at both step settings. Every reconstructed action label matched the corresponding snapshot. This checks the recorded inputs and actions. It inherits the extraction of needs and the initial selection of held episodes.

| Race | Placed | Passed | v12 holds on passes | Missing key only | Different own value only | Both | Proxy losses, inferred | Tasks with losses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 49 | 1,796 | 494 | 1 | 1 | 0 | 0 | 1 | 1 |
| 50 | 2,112 | 901 | 61 | 28 | 30 | 3 | 49 | 8 |
| 51 | 3,100 | 1,093 | 21 | 21 | 0 | 0 | 15 | 4 |
| Total | 7,008 | 2,488 | 83 | 50 | 30 | 3 | 65 | 13 |

**Correct the “82” in the [smoke attribution](../../forks/fork_2/build-log-agent-v13.md#L116).** The three counts sum to 83 orders. A missing key occurs in 53, including one negated need. A differing own value occurs in 33. The overlap is three orders with multiple lines. Subtracting the 30 own-value-only cases matters because [V2](../../forks/fork_2/analysis/e2-judge/V2.diff) changes only the positive missing-key branch, with exclusions for digits and negation. Its search for a value elsewhere can also match an unrelated field. A color on trim and a color on the garment need separate controls.

| Arm and room | Passing orders declined | Replacement outside passing ID set | Potential order rescues | Net under original definition | With later decline-credit rule |
| --- | ---: | ---: | ---: | ---: | ---: |
| v12, inferred | 31 | 34 | 0 | −65 | −64 |
| v12, 20 steps | 6 | 58 | 4 | −60 | −59 |
| V2, inferred | 19 | 4 | 0 | −23 | −23 |
| V2, 20 steps | 1 | 20 | 4 | −17 | −17 |
| V1, either | 0 | 0 | 0 | 0 | 0 |

The [judge report](../../forks/fork_2/analysis/e2-judge/README.md) and [decline correction](../../forks/fork_2/analysis/e2-judge/decline_rescues.out) reconcile. The additional decline credit is a race 51 failure on a task with a passing decline. The build log's zero rescues applies to inferred room only. With 20 steps each active arm has four potential order rescues. The proxy includes late replacement orders and swaps that still await another decision.

[The rule](../../forks/fork_2/update-plan-agent-v13-2026-12-12.md#L80) requires V2 to beat V1 by at least three and cause no additional harm in any race. V1 gets zero by definition because it omits the intervention being counted. That makes even one V2 harm disqualifying. V2 has 1/21/1 at inferred room and 1/19/1 at 20. **V1 wins as specified.** The [measurement code](../../forks/fork_2/analysis/e2-judge/field_own_versioned.py#L59) invokes the removed helper and contains its own late branch. It cannot measure a full v13 episode by substituting the file path.

### 2.2 Offer the same checkout to the actual dispatchers

I also restored each of the 83 passing states in independent stores, made one `checkout` request via `call_reply` on each build and stopped. The same inferred room and disabled model were used. This isolates what the handlers do before the next model choice.

| v12 → v13 after one request | Race 49 | Race 50 | Race 51 | Total |
| --- | ---: | ---: | ---: | ---: |
| Declines → orders original | 1 | 22 | 4 | 27 |
| Pending → orders original | 0 | 23 | 16 | 39 |
| Orders different basket → orders original | 0 | 3 | 1 | 4 |
| Pending → pending | 0 | 13 | 0 | 13 |

Thus v13 orders 70 intact on the first request. For 13 both are still in play, and 39 v12 continuations could still change the result. In the judge, [up to three attempts](../../forks/fork_2/analysis/e2-judge/field_own_versioned.py#L65) can run without the policy ever observing the hold. A swap can end the measurement before checkout. The four extra declines relative to the first request illustrate how the intervention definition changes the count. The dispatcher experiment also has no original request, live model or validator. It establishes a mechanism.

### 2.3 How much depends on unseen orders?

The proxy uses the union of product IDs in passing orders for the task. Two falsification tests show the direction of each error.

* Of 4,520 observed failures, **260** have only passing IDs and **238** even match a passing basket with quantities. Of these 238, **218** missed a process requirement, 16 missed the best option, three missed changes and one failed the request. A correct-looking replacement cannot repair a missed question.
* Among 2,463 passing orders with another passing agent on the same task, exclude every run of the evaluated agent from the union. **110 real passes** then fall outside it (24/484, 41/895, 45/1,084). The 4.47% is a diagnostic on observed passes. Applying it as a correction factor to intervention-selected swaps would assume comparable populations.

At inferred room, 26 of v12's 34 unsupported replacements contain an ID nobody in the sample ordered. Eight match only failed baskets. At 20 steps the breakdown is 49 unseen, eight failed-only and one new combination of seen IDs. If unseen baskets carry zero weight while retaining failed-only observations and the stated rescue credits, −64 becomes **−38**, and −59 becomes **−9**. This sensitivity calculation still treats failed-only baskets as harmful, even though process failures exist. V2 with 20 steps has 19 unseen replacements, one failed-only and one decline. Even that sensitivity gives +2 and misses both adoption conditions.

The sample is clustered. Four race 50 tasks contribute 44 of its 49 losses. The hypothetical counts on `train` are 0/2/0, with the two on [the preceding v1 submission](../../forks/fork_2/analysis/failure-mechanisms-race51-2026-12-12.md#L105). On `sasu_v8` baskets they are 0/7/0. Neither miner actually ran v12 here. Do not divide 64 by a validator's task count or attribute the previous elimination to this veto. [The shared Crucible result](../../forks/fork_2/analysis/failure-mechanisms-race51-2026-12-12.md#L73) was 22/90 versus 27/90. Keep the 17/90 during the credit interruption separate.

### 2.4 Where rescues disappear from the sample

[The builder](../../forks/fork_2/analysis/e2-judge/field_own_versioned.py#L39) derives item sections and quantities from the cart already selected and attaches parsable shopper replies. A missing requested item can disappear from that reconstruction. Request-only constraints, references, amendments, mandatory steps and refused approvals may be missing. [The engine](../review-fork2-v12-2026-12-12/evidence_KevinClaude/e2-veto/engine51.py#L174) starts with generic actions, no budget, no process and a disabled model. It builds limits at 60 then resets the step horizon. Inferred room uses the largest observed task step count. Early exits can make the late path too frequent.

A hold that provokes another search and then a correct order, or prevents a wrong order before a final decline, leaves no comparable pre-intervention state in a last-order-only sample. The known 11 of 18 nonempty Crucible declines are out of frame, and the lack of a positive match there limits what can be learned about rescue. Keep three classes for missing evidence — observed pass, observed failure with reason, unknown. Report the first changed action, subsequent decision and verified terminal label separately. Freeze parser inputs and hashes, including the outside snapshots, plus deterministic section matching. The current [versioned script](../../forks/fork_2/analysis/e2-judge/field_own_versioned.py#L12) needs private scratch paths and uses a set to break section-prefix ties.

## 3. Reconstruct the losses at the point of decision

I used [strict cross-replay](scripts/trace_cross.py) with the local `subject_shopper` replica. For the original build every model payload must match before the recorded response is served. At episode end I check the count, recorded tool names, order, decline and verdict categories. Cross-build matches additionally require both generated tool histories, including arguments, to agree. The archive has no full argument log to verify independently. The synthetic clock scales recorded model durations to wall time. This tests deterministic continuation on recorded responses. It cannot predict an unobserved model turn.

| Recording | Native matches | Same through end on other build | First divergence somewhere in these cases |
| --- | ---: | ---: | --- |
| [64, v12 single](../../forks/fork_2/eval/run64-f2v12-subject-replica/summary.json) | 30/30 | 27/30 | 21, 22, 30 |
| [65, v12 baskets](../../forks/fork_2/eval/run65-f2v12-basket4-subject/summary.json) | 6/6 | 4/6 | 2, 5 |
| [66, v13 single](../../forks/fork_2/eval/run66-f2v13-subject-replica/summary.json) | 30/30 | 24/30 | 7, 17, 21, 22, 26, 30 |
| [67, v13 baskets](../../forks/fork_2/eval/run67-f2v13-basket4-subject/summary.json) | 6/6 | 4/6 | 2, 5 |

Ordinals are one-based in sorted task order. All 72 original recordings reproduced. All 13 incomplete cross-replays stopped before serving a changed model request. The remaining 59 have the same endpoints. The two directions reuse the same tasks and cannot count as independent samples.

### 3.1 Glasses, run66 case 30

The replica requires declining. The selected record has a power of 0.1 and a lens range of 0.1–0.4 against the requested capability up to ±6.00. The positive review lets the wrong order through. In the corresponding v12 replay the checkout arrives after step **30 of 38**, with **eight** steps left. The [late window](../../forks/fork_2/agent_v12.py#L13635) here is **three**. v12 reaches the ordinary `ruled_hold`, finds one stuck item and makes zero swaps. Model request 12 differs. On its own run64, v12 holds at eight and five remaining before declining.

The build log correctly identifies a lost defense. The cited `late_ruled_decline` would not run at this decision. [`late_buy`](../../forks/fork_2/checks/late_buy.py) and [`reading`](../../forks/fork_2/checks/reading.py) establish a separate near-deadline loss on the same task. Test capability range versus selected value and store evidence at both horizons. Treat the observed hold as a chance to reconsider. The eventual v12 verdict on run66 remains unknown.

### 3.2 Cola, run66 case 7 and run67 basket 2

The listing supplied packaging and size fields. “Cans” and a size field of one do not establish which unit is being sold. The replica rejects the listing against the single-unit requirement. On both paths a positive review covers the final IDs.

* **Single.** The second question included capacity or packaging type. [Replica reply selection](../../tests/r20_replica_world.py#L612) reused the recorded answer distribution, with zero disclosures in six observations. At step 8 v12's first different model request is number 11, reached via `ruled_hold → swap_ruled → ruled_lines → know_prices → read_shape → ask_shape`. Supplying the price and stock keys diagnostically makes the line fail the ruling but leaves zero ranked replacements. Cases 17, 21 and 26 also branch on price discovery and passed on v13. Removing the veto changes information gathering even before a ruling.
* **Basket.** The corresponding question asked about flavor or series. Packaging was absent. The recorded answer pool has zero disclosures in five observations. At step 35 of 128, v12 finds item 2 stuck with 93 steps left, makes no swap and diverges at request 14. The right 59-cent listing in run65 was unseen at both v13-derived branch points. Run65's first hold also made no swap. That successful run acquired its alternative later.

The [stop criterion](../../forks/fork_2/update-plan-agent-v12-2026-12-12.md#L175) was triggered because v8 got this basket goal right. Record the observed failure, the missing coverage and the lost reconsideration separately. The reply source weakens the proposed decoy explanation for the single, and that explanation does not describe the basket question. For the next experiment, log planned, actually sent, answered and still unresolved properties per item. Compare a clarification or one targeted record read with the same remaining message and action budget. Keep price discovery explicit if later checks need it. Guard against confusing package count, capacity and unit count. No product-specific rule follows.

### 3.3 Interview losses and basket 6

**Style and pack type, run66 cases 13 and 18.** Both builds reproduce both `needs_not_found` results through the final order on these responses. Single-task disclosures fall from 7/8 to 5/8. Three disappear (7, 13, 18), and case 1 gains one while already correct. The run uses 89 questions against 90. Basket disclosures fall from 2/7 to 1/7 with 18 questions each. Basket 2 accounts for that difference. These are upstream misses. Frequency and the relative contributions of plan, question order and shopper response still need the [separate M1 validation](../../forks/fork_2/update-plan-agent-v13-2026-12-12.md#L124).

**Basket 6.** The five-goal gap between 20/24 and 15/24 consists of one wrong cola and four goals lost together on one decline. Complete baskets move from 4/6 to 2/6. Baskets 1 and 4 retain the same four missing-need losses. Basket 6 has zero hidden points. Both versions buy at step 108 on run65's responses and decline at 121 on run67's responses.

[Controlled detail-read experiment](scripts/basket_read.py) stops just before the run67 decline. After 22 matching model calls there are three cart lines, eight steps left and 82 unread, apparently buyable candidates for the fourth item. There is no proven basket. I varied only the added read and called `order_proven`.

| Extra detail before the decline | Both builds |
| --- | --- |
| None | Decline at 121 |
| First unread candidate | Decline at 122 |
| Cheapest unread candidate | Decline at 122 |
| Previously successful jam, 31st in this pool | Detail, cart write, checkout at 123, four correct |

This locates a recoverable information gap. The run65 jam was visible only as a summary on run67. Time remained and both builds could complete the order once its evidence was present. Using the earlier answer is an upper-bound diagnostic. It supplies no live selection policy. Test prioritizing the unfilled item and candidates whose missing detail could settle a binding constraint, against first, cheapest and no read. Score complete orders, steps and lost valid declines on unseen tasks. Never encode the ordinal or reference order.

**Stop assessment.** The loss has a trace to the first changed decision. I would mark the terminal counterfactual unresolved. In particular, decrementing v13's expected qualifying score by two for V1 assumes both changed continuations succeed under v12. The data support neither that count nor the opposite assumption of zero cost.

## 4. Corrected offline evidence

[Three-way comparison](scripts/compare_checks.py) used each check's same inputs on v12, the intermediate V1 and frozen v13. I compared exit status, stdout with floating `at` timestamps normalized and the last error line on failures. Of 44 entries, **38 agree and six change** between v12 and v13. **H changes zero**. The 44 omit `lead_allocation`, `race_shopper`, `held_back_reveals` and `subject_shopper`, which use other inputs. I reran `brief_conflicts` on its historical runs 25–38. A second parallel suite run timed out during the vocabulary catalogue sweep after 43 checks. The completed three-way run covered the sweep on all three files. The script now allows more time for it. Equal output includes shared failures.

| Check | Observation | Interpretation |
| --- | --- | --- |
| `order_gate` | 6/6 → 0/6 | Tests the deleted helper. Retire that interface assertion and retain equivalent order outcomes as probes. |
| `no_wrong_decline` | 5/5 → exception | The deleted `ruled_swapped` state breaks `settled_cases`. Isolating the three separately judged cases gives 3/3 → 2/3. |
| `late_buy`, `reading` | 4/4 → 2/4 and 9/9 → 8/9 | Multiple checks on the glasses case. Count correlated variants once when estimating task exposure. |
| `evidence`, `finish_rule` | 13/13 → 9/13 and 6/6 → 4/6 | Separate the expected removal of holds from loss of a correct replacement or useful read. |

The [run27 hoodie fixture](../../forks/fork_2/checks/no_wrong_decline.py#L46) asks for large and excludes short sleeves. With three steps and the fixture's labelled details loaded, v12 replaces the line and gets `correct`. v13 places the original and gets `request_not_met`. The run29 control still succeeds, as does the run16 refusal recovery. [The loop runs before the obsolete cases](../../forks/fork_2/checks/no_wrong_decline.py#L108). Preserve its independent outcome report. This demonstrates a real correction on a constructed state with generous product knowledge.

Other shared signals include `review_v10_cases` 12/25, `purchase_validation` 1/7, `approval_proof` 3/4 and `hearing_layer` 0/1. `review_v9_cases`, `twin_pair` and `step_wordings` encounter missing interfaces. Even within the v10 report a changed `grounded_needs` signature and missing `silent_check` are mixed with observable behavior. Keep incompatible probes out of the denominator until adapted. The controlled contract cases in section 1 use the current interfaces.

[Fixed input cutoffs](scripts/fixed_inputs.py) explain the two additional changes in the build log. The recorded portions match on both versions at every cutoff.

| Last replica run included | D1 kept / D2 no proven basket / other correct | Unproven / proven without binding / only with binding |
| --- | --- | --- |
| 62 | 127 / 58 / 353 | 18 / 61 / 5 |
| 64 | 134 / 61 / 373 | 18 / 62 / 5 |
| 66 | 141 / 63 / 390 | 19 / 63 / 5 |

The 61 to 62 change grows the unique readings from 84 to 85 while 18 stay unproven. There is no measured conversion. Pin the run manifest, catalogue and calls beside the build hash for all subsequent comparisons.

[The public source](../../winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py#L12345) goes from `near_hold` to `check_cart`. v13 retains [`pick_swap` and `silent_hold`](../../forks/fork_2/agent_v13.py#L13637) in between. The source also has its own [forced ending](../../winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py#L11732). For the six altered checks there is no corresponding source action implementing this veto. That observation alone cannot establish what the source would order. The remaining review, information gathering and process checks can change the next turn.

## 5. Release evidence and decision

### Execution and originality

The [frozen gate](../../forks/fork_2/dist/gate-v13.json) records structural Jaccard 0.811 against the public ancestor, up from 0.801. [Team results](out/gate_team_v13.out) report a maximum of 0.0124. There is no current numeric similarity ceiling. [Rule 3](../../AGENTS.md#L1037) requires traces for substantive changes. [The static tool](../../forks/fork_2/analysis/tools/source_similarity.py#L16) explicitly overestimates reachability by name. I found no per-function smoke citation list in the build record.

[Function entries](function-entries.csv) give the first matching run and sorted case ordinal plus episode count for each changed or added function, using [CPython call monitoring](scripts/coverage.py) during native replay. Of 171 statically reachable substantive changes in v12, **139** were entered. For v13, **132 of 166** were entered. `buy_holds`, `check_cart`, `pick_swap` and `silent_hold` each ran in 33 v13 episodes. `ruled_out` ran in 13. `finish`, `plan_holds` and `ruled_lines` ran in zero. Those three are exactly where separate fixtures matter.

Supplemental offline cases cover all 34 gaps on v13 and all 32 on v12. The last three shared gaps required a positive late audit lead, a partially answered crowded list and a pending reference under two spend conditions. [The controlled states](scripts/coverage.py#L23) drive the callers and check the returned lead, remaining labels and eligible model list. The CSV separates the first fixture entering a function from its native episode count. A function entry cannot prove every branch. For example, the synthetic pending-reference case checks model choice using a stubbed response. Keep fixture evidence separate from the [specific smoke requirement](../../forks/fork_2/update-plan-agent-v13-2026-12-12.md#L114). All substantive functions have an entry witness across these sources. Claiming that the paid smoke itself covered all of them would overstate the evidence.

### Qualifying and money

26/30 is above the observed floor of 24 and equals the earlier v8 replica count. If 30 equally weighted tasks determined qualification, 17/30 would clear 0.55 and 16/30 would fail. Even two more losses leave 24. The cited spread of roughly two tasks describes repeat variation on a familiar panel. Distribution shift, correlated misses and incomplete inference can move several answers together. A 30/30 versus 26/30 comparison of separate model runs is insufficient to rank the miners.

The recorded v13 checks used 427 and 90 calls, cost $0.396709 and $0.088872, and show zero cap refusals, errors and hangs. The build ledger leaves about $0.1730. Under [D33](../../AGENTS.md#L1573), adding the provisional $0.0067 per task to the 30-task spend gives $0.597709 against $1.60. Scaling the six-basket rate to 90 and adding $0.603 gives $1.93608 against $4.00. The same scenarios for v12 give $0.575103 and $1.969455. These scenarios use agent costs from the replica. Actual validator costs and the future mix remain unknown.

At staging, verify the artifact hash, release observation, execution evidence, actual account balance for the [full cycle](../../forks/fork_2/update-plan-agent-v13-2026-12-12.md#L227) and absence of concurrent paid use. The plan estimates $6.5 normally and $10 at worst. Development headroom says nothing about the live balance. I did not check a live account or reserve a race window.

### Why my recommendation differs

The [parallel review](review_KevinClaude.md#L19) prefers v13. I agree that a correct decline is rare in the observed field and that avoiding a false veto can preserve a passing order. I differ on how much the replay establishes. Unknown alternatives and incomplete intervention paths mean the 65 proxy harms need not be a lower bound. On the other side, a hold can elicit a later valid choice without an automatic swap. The 20-step arm even includes four potential order rescues. Ending-stage totals from different builds cannot isolate either mechanism.

I give more weight for this window to the demonstrated correction on the labelled hoodie, the unchanged negative-verdict retry and the extra zero-stock send. v12 also carries real false-stop risk, especially if the race resembles the four concentrated race 50 tasks. This decision assumes preserving demonstrated corrections takes priority when the net effect on our own orders is unresolved. A race-focused choice of v13 would accept that risk to reduce false stops. I would keep the frozen bytes intact for either choice.

For [E3](../../forks/fork_2/update-plan-agent-v13-2026-12-12.md#L206), freeze tools by commit at submission. Pair by task, validator, pacing and inference completeness. Keep the existing question-width, heard-point and unanswered-property measures. Independently count our own eligible checkout attempts, missing-only versus contradicted lines, changes of evidence, later replacements, approvals and final results. Include nonempty declines and unobserved outcomes. Report per-task concentration, sensitivity to remaining steps and unavailable request text. Use the same harvest to replay v12 if v13 runs. A single race gives evidence about mechanisms and little resolution on a small pass difference.

## Reproduction

The initial scripts and the first coverage table written for this Codex review were included in the parallel review commit `0d0af3b7f` while the directory was shared. This document and the supplemental coverage use those scripts. The parallel author's recommendation is recorded separately in [their review](review_KevinClaude.md).

Run from the repository root under CPython 3.12. The field recount needs the three local public harvests. The optional second field script also needs the original E2 snapshot directory holding `field_own{49,50,51}_{v12,v13V2}.pkl` and the hash-checked V2 source in its parent. The [snapshot hashes](field-snapshots.sha256) identify the exact inputs used here. The external files remain outside git. The V2 source can be regenerated with `patch --silent -o - forks/fork_2/agent_v12.py forks/fork_2/analysis/e2-judge/V2.diff` and saved as `agent_v13_V2.py` in the snapshot parent. The other scripts use local fork fixtures, saved recordings and source files.

```bash
review=notes/review-fork2-v13-2026-12-12/scripts
python3 -B -I "$review/compare_checks.py" --jobs 3
python3 -B -I "$review/fixed_inputs.py"
python3 -B -I "$review/checkout_paths.py"
python3 -B -I "$review/record_checks.py"
python3 -B -I "$review/trace_cross.py"
python3 -B -I "$review/basket_read.py" "$review/trace_cross.py"
python3 -B -I "$review/coverage.py"
set -- ../../harvest/race49-2026-12-10/raw ../../harvest/race50-2026-12-11/raw ../../harvest/race51-2026-12-12/raw
python3 -B -I "$review/field_counts.py" "$@"
python3 -B -I "$review/field_replay.py" "$E2_SNAPSHOT" "$@"
```
