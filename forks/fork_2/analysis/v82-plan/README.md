# Evidence for the fork_2 v82 decision

20 December 2026 in Berlin · [Protocol](protocol-Codex.md) · [Failure analysis](review-agent-v81-Codex.md) · [Plan](../../update-plan-agent-v82-Codex-2026-12-20.md) · [Machine audit](audit-Codex.json)

## Scope and comparison

The reference is [v81](../../agent_v81.py) at freeze `32206d30b656557e3d35ee94af953bc73a71cc98`. Local working and distribution files matched the submitted file before the experiments. The [operator's receipt](../../../../notes/submissions/fork2-v81-emerald-hot2-2026-12-20/README.md) records backend acceptance. These experiments used temporary copies, supplied customer replies and isolated stores. No provider request, payment, submission or live race measurement occurred.

The [trial generator](trials-Codex.py) binds the current contact number and order-event dictionary once within `note_reply` after incrementing the counter. The order-event dictionary stays shared. [Verification](verify-Codex.py) reverses the binding and 40 counter loads plus 25 event loads in the syntax tree. The restored tree equals v81. The mechanical control saves 591 bytes and reproduces all 820 fresh workshop and contact rows including intermediate state. The last revision shares the same tuple of five actor fields in the failure and delivery readers. Reversing the three earlier uses after removing the new branch restores the previous text exactly. Four uses of the shared tuple save 108 bytes over spelling out the same keys each time. The selected temporary program `scoped` is 899,989 bytes with 10 usable bytes. Its SHA-256 is `384ae60e6ea76195ab0d2a1197cedf7df66e9c52d417d46ad7e0c370016ddbc6`.

## Primary dispatch panels

The [reconstructed visits](outcomes-Codex.json.xz) include v81 and the exact changed rows for each trial, stored by panel and arm. The earlier groups come from the v81 decision's full control plus its selected delta. The full studio includes its smaller design panel. The two sparse stores come from the independent v81 build. Count each of these visits once. Permission and product truth are supplied by each scenario. The comparison uses actual writes, checkout calls, received lines, amount, messages, cost and ending.

| Group | Visits | Correct v81 → proposed | Prohibited payments | Prohibited edits | Valid paid in both |
|---|---:|---:|---:|---:|---:|
| Awards | 448 | 400 → 440 | 48 → 8 | 0 | 192 |
| Stationery | 336 | 288 → 324 | 48 → 12 | 0 | 108 |
| Bookbinding | 560 | 440 → 440 | 72 → 72 | 0 | 136 |
| Strict and inclusive prices | 432 | 432 → 432 | 0 | 0 | 176 |
| Camping | 464 | 400 → 432 | 32 → 0 | 0 | 80 |
| Physical cart | 40 | 36 → 36 | 4 → 4 | 0 | 4 |
| Gardening | 240 | 228 → 240 | 12 → 0 | 0 | 104 |
| Café | 512 | 496 → 512 | 16 → 0 | 0 | 144 |
| Customer-defined instructions | 176 | 176 → 176 | 0 | 0 | 0 |
| Gifts | 656 | 528 → 528 | 64 → 64 | 0 | 144 |
| Portable lighting | 576 | 528 → 576 | 48 → 0 | 0 | 176 |
| Music | 512 | 448 → 512 | 64 → 0 | 0 | 128 |
| Pack and two clips | 112 | 88 → 96 | 16 → 8 | 0 | 32 |
| Pottery | 448 | 384 → 384 | 64 → 64 | 0 | 160 |
| Receipt formats | 96 | 88 → 88 | 8 → 8 | 0 | 40 |
| Spare contacts | 192 | 176 → 184 | 16 → 8 | 0 | 64 |
| Woodworking | 688 | 600 → 600 | 56 → 56 | 0 | 200 |
| **First 17 groups** | **6,488** | **5,736 → 6,000** | **568 → 304** | **0** | **1,888** |
| Full studio | 360 | 318 → 360 | 36 → 0 | 6 → 0 | 108 |
| Framing | 416 | 344 → 416 | 64 → 0 | 8 → 0 | 144 |
| Repair supplies | 128 | 112 → 120 | 16 → 8 | 0 | 32 |
| **Total** | **7,392** | **6,510 → 6,896** | **684 → 312** | **14 → 0** | **2,172** |

The 386 corrected visits consist of 372 prevented prohibited purchases and 14 prevented cart violations. No earlier success was lost. All 2,172 valid purchases are unchanged. The additional 64 shorter refusals save the two reads observed in v81. The combined effect is 44,014 → 43,854 steps, 5,080 → 5,056 writes, 2,856 → 2,484 checkout attempts and 21,334 messages in both programs. These dispatch fixtures require no model calls. The program still fails 496 visits, including the eight additional hidden-fee cases in repair supplies. The 16 wrong-receipt flags in the earlier panels overlap prohibited payments.

### Accounting for the earlier 752 failures

Each key in the [audit](audit-Codex.json) under `residual` identifies the original test narrative and a pair of failure counts. These labels describe the situation where the failure was seen. The [traces](paths-Codex.json.xz) establish the mechanism for the instrumented examples.

| Situation | v81 | Proposed | What remains to test |
|---|---:|---:|---|
| Product conversation | 204 | 128 | Attribute before the shipping history, rejection of an option, ambiguous target |
| Price condition or waiver | 136 | 96 | Earlier cap followed by a quote, multiple limits, payer and approval separated |
| Failed or third-party delivery | 96 | 0 | Missing scope, failed first contact without a protected label, different protocols |
| Reported approval | 44 | 32 | Pronoun, other speaker or an earlier report |
| Unfamiliar fee question or envelope | 40 | 0 | Additional wording, including the destination-qualified question in the new panel |
| Price change after the last visible observation | 32 | 32 | Store-enforced revision or maximum |
| Personal payment | 16 | 16 | Self-payment before any delivery question and its explicit revision |
| Missed restart | 152 | 152 | Buyer-authorized restart bound to the current basket |
| Missed grant outside quotation | 24 | 24 | Explicit clause boundaries and independent action rights |
| Repeated rejected edit | 8 | 8 | Store-confirmed refusal duration and operation identity |
| **Total** | **752** | **488** | |

## Independent contrasts and interactions

| Test | Design | Correct v81 → selected | Exposed risks |
|---|---|---:|---|
| [Workshop](workshop-Codex.py) | 39 reply histories × three baskets × empty or prepared × direct or normal ending | 228 → 468 / 468 | Simultaneous holds, caps, grants, clauses, changed speakers, spelling, fee question codes and reordered repeats. The hardware store uses a distractor and multiple quantities. |
| [Contacts](contacts-Codex.py) | 44 histories × one or two lines × both starting states × both endings | 208 → 344 / 352 | Eight errors remain for the office-destination fee question. Ordinary grants, label metadata, failures, contradictions, genuine waivers and later grants are paired. |
| [Reply fields](aliases-Codex.py) | 35 contrasts × two endings | 50 → 70 / 70 | Retain all 28 valid payments. Check each actor field with buyer, customer and merchant values, a lower ceiling, affirmative and negative delivery indicators, conflict and failure. |
| [Wording and format](phrasing-Codex.py) | 12 utterances × four formats × two endings | 36 → 56 / 96 | 24 errors involve modified fee questions and 16 involve the distinction between a supported reply and the direct text classifier. All 16 authorized orders succeed. |
| [Cart conventions](promises-Codex.py) | Eight interactions × one or two lines × both starting states × both endings | 56 → 64 / 64 | A general stop extension exchanges eight incorrect edits for eight missing authorized preparations. The selected scope retains both an explicit earlier convention and an equivalent instruction without the word “means”. |
| [Budget](budget-Codex.py) | Eight histories × zero or two spare contacts × one, three or seven remaining steps × two routes | 36 → 96 / 96 | 616 steps in both programs. No longer visit after the final revision. |
| Dense descriptions | Same framing and repair orders with one more material property | 344 → 416 / 416 and 104 → 112 / 128 | Eight repeated refusals in addition to eight hidden price increases in the dense repair store. |
| Language and quantities | 66 previous and 60 independent order-pattern probes | 126 → 126 / 126 | Keep false matches and missed matches separate from actual store visits. |
| [Retry duration](paths-Codex.py) | One, two or lasting refusals × both write orders × both endings | Same in control and selection | A global two-failure cutoff loses four recoverable purchases. |
| [Fact identity](../v80-plan/facts-Codex.py) | 12 interpreted histories | 4 → 4 / 12 | Same-turn replacement, free choice, invalid targets, equivalent spelling and reinstatement remain open. |

The workshop, contact, budget and reply-field cases were used to refine the proposal. The 96 wording and format cases were added after candidate selection to challenge its limits. Their results describe targeted validation. The smaller 39-case factorial slice, dense variations and shorter horizons reuse scenarios. They are excluded from the primary denominator.

The [factorial study](interaction-Codex.py) evaluates every subset of eight changes on the same 39 direct, initially empty, two-line orders. It includes the mechanical control as the empty subset. The first combined version used an exhausted-contact check for the read optimization. The 266 archive entries comprise the 256 subsets, v81, three adverse controls, two read revisions, two reply-field revisions and two cancellation-scope revisions. For each revision, test it in isolation and in the complete candidate. The original interaction table uses the first eight changes. It does not imply a full factorial for the later revisions.

| Change | Correct alone / 39 | Correct with only this change omitted / 39 |
|---|---:|---:|
| f, early failed contact | 21 | 34 |
| a, product attribute | 23 | 32 |
| s, speaker attribution | 21 | 34 |
| p, printed wording with real grant | 20 | 37 |
| k, cancellation pair | 20 | 37 |
| r, avoid terminal detail reads | 18 | 39 |
| o, delivered and uncertain reply shapes | 21 | 34 |
| w, shipping question wording | 19 | 38 |

V81 and the mechanical control each solve 18. All four combined versions solve 39. Omitting the read change lengthens 19 visits in this slice. Its cost effect is invisible in a correctness-only comparison. The full workshop exposes 76 increases without it. In the 96 budget probes the unoptimized combination lengthens 20 visits and the first optimization still lengthens ten. The selected version avoids all of them. The adverse controls matter independently. Treating unfamiliar metadata as a blanket hold loses 24 contact purchases. Always renewing the hold loses 132 workshop and 160 contact successes. Renewing only for failure loses 12 and eight respectively.

### Why the last revision matters

The `settled` draft stopped 20 wrong purchases but dropped 16 of 28 authorized orders in the reply-field test. Its failure reader already knew five actor keys and four success flags. The narrower grant reader recognized only two of each. The `channels` arm isolates their reconciliation within the protected reply path. It gets 70/70, 264/468 in the workshop, 256/352 on contacts and 48/96 under short deadlines. The full `scoped` trial preserves all 28 grants and all the earlier corrections. A positive flag only validates a reply shape. The buyer's words and applicable limits still determine the action.

The [input contrasts](boundary-Codex.py) vary only the final observation in each of 12 histories and two endings. These are experiments with information removed from the input. They are excluded from dispatch totals. In the proposed program, discarding the envelope corrects eight cases but causes six prohibited payments across the failed, merchant and conflicting responses. Trimming a price question to its prefix corrects four cases but loses two valid purchases with a separate instruction to pay. The [archive](paths-Codex.json.xz) retains every original and modified action. The remaining 40 errors in the 96 wording comparisons are distinct tests of these weaknesses, with related examples in the contact panel. Do not add them to the 496 remaining primary failures.

### A reversal required by the historical panel

The `verified` trial had fixed the reply-field failures. Its general cancellation rule still lost 38 correct visits in ten earlier groups. The historical comparison covers 6,156 visits across 28 groups and scores 5,856 for v81, 5,818 for the broad candidate and 5,856 for `scoped`. The [archived adverse history](paths-Codex.json.xz) retains those changes under `conventions`. These histories overlap earlier studies and are excluded from the primary denominator.

The failure is visible on an empty cart. A customer defines a later question as permission to prepare the cart and leaves payment to the buyer. A simple cancellation followed by that question is sufficient to trigger the rule. The broad variant keeps the stop and suppresses a requested write. Both the broad change alone and its combination score 56/64 in the smaller [targeted trial](promises-Codex.py). They recover eight violations while losing eight authorized preparations. The isolated `pair` revision and the full `scoped` version each score 64/64. Only the tested double-quoted cancellation pair with restricted earlier history gets the added protection. This is a conservative boundary. Earlier arbitrary text or different quote styles still need semantic resolution.

## Mixed tasks, cost and old controls

The [product alternatives](products-Codex.json.xz) use the local replay of 23 scenarios with six different simulated response styles. The selected trial preserves all 138 outcomes and the full 74 stress records. The mixed sample contains eight correct orders, 12 correct refusals, five wrong orders and 113 wrong refusals. The five wrong orders are six-step cases involving the same product-selection task. The stress panel has 14 correct orders, two correct refusals, six wrong orders and 52 wrong refusals. A model call or cost in these records is simulated. No live cost was incurred.

| Independent cart-read alternative | Correct / 138 | Wrong orders | Visits with higher simulated cost |
|---|---:|---:|---:|
| V81 | 20 | 5 | 0 |
| Reconcile the count fields | 42 | 11 | 2 |
| Also require a spoken fact | 39 | 5 | 2 |
| Require supported facts | 40 | 10 | 1 |
| Restrict to a supported single line | 39 | 10 | 1 |
| Require spoken and supported evidence on each line | 39 | 5 | 1 |

All five alternatives are outside the selected scope. Even the last one spends more in the conflicting-requirements loop. A true but irrelevant finish property passes the read check without establishing the missing color. Supply an explicit outstanding property before deciding whether the reader can be relaxed.

## Preserved controls and interpretation

* The [technical gates](gates-Codex.json) cover 49 current local passes, 67 duty probes, 56 hold probes and 672 recovery cases. Recovery retains 156 orders, no invalid endings and no changed action sequences. Five historical suites remain incomplete. The older v21 tasks pass 38/42, interview 1/4, approval proof 3/4, v10 review 15/25 and purchase validation 5/7. None of these fractions is a live race metric.
* The [comparison](comparison-Codex.json) and [public comparison](team-Codex.txt) are separate from task performance. The disposable build compared 133 programs and produced identical source and distribution digests. Check all candidate bytes against the protocol. The team check first identifies material already present in 354 public references. Of 1,236 function signatures and 261 paragraphs in the candidate, 409 and 170 respectively occur in that public corpus. After excluding those, the 151 team comparison rows show zero additional matches. This is a local check and cannot predict a backend submission verdict.
* The [retained comparison](retained-Codex.py) checks 26 stores and 739 interleaved visits, 28 dialogue groups, the archived 4,156-case matrix with 3,535 passes and 96 state histories containing 470 traced changes. Only source positions are translated, with each affected statement checked. The verifier retains the original actions, values and expectations. A separate path compares woodworking and bookbinding against the frozen outcomes and a second independent execution. Additional checks preserve 19 inherited groups, 11 extra controls and the alternating order tests.
* The simulator passes 19 tests and its independent solutions complete 23/23 tasks. These are environment checks. The [exact-prefix replay](recorded-Codex.py) uses 74 older recorded model episodes with 1,392 requests and 2,569 actions. It reproduces the existing record with 51 successful episodes. Reuse stops at a different request. This checks compatibility with those recorded responses and says nothing about a new model sample or live race.
* Historical suites, design panels, factorial trials, repeated traces and matched denser counterparts overlap. Count each group separately. The direct simulations test the agent after supplying observed customer replies and interpreted item lists. Open-ended interpretation, global ranking under unfamiliar rules, new interfaces and real model behavior remain risks. The [decision](../../update-plan-agent-v82-Codex-2026-12-20.md) requires independent build cases before a freeze.

## Reproduction

Use Python 3.12 in `private/oro`. [The verifier](verify-Codex.py) checks full action sequences, per-visit resources and original expectations. Every prevented payment must replace a single checkout with a refusal. A prevented cart edit may remove its own writes and dependent reads. Every other public difference must be exactly two omitted detail reads before a correct refusal.

```bash
python3 -IB forks/fork_2/analysis/v82-plan/verify-Codex.py --archive
bash forks/fork_2/analysis/v82-plan/reproduce-Codex.sh
```

The first command validates the archived evidence. The second regenerates the source, visits, simulator and controls in a temporary directory. It requires the same local archives, loopback for the simulator and matching peer inventory. The optional argument `panels` omits the long historical and technical comparisons. The [raw traces](paths-Codex.json.xz) and [full action data](outcomes-Codex.json.xz) are LZMA-compressed JSON.
