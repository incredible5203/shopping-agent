# fork_4 after v65 · Which answer controls the order?

December 20, 2026 · [Frozen build](../v65-build/README.md) · [Decision](../../update-plan-agent-v66-2026-12-20.md) · [Recipe and verifier](replay.md) · [Evidence index](out/verified.json)

## Scope and evidence

The control is [v65](../../agent_v65.py), frozen at `007ca8472fb89a67d7c06931a9be68bcb6dddd4c`. The [working file](../../agent.py), [distribution](../../dist/agent.py) and archive were byte-identical at that revision. All have 899,994 bytes and SHA-256 `6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33`. Five additional bytes fit under the strict limit. [193 stored inputs](../v65-build/out/verified.json) and [196 planning inputs](../v65-plan/out/verified.json) bind earlier observations to the frozen control. The separate [operator result](../../../../notes/submissions/fork4-v63-ridge-hot2-2026-12-20/README.md) of 0.7334 in qualification belongs to v63. No hosted comparison, paid inference, new submission or credential change was made.

The following axes were covered before choosing a change. Each fixture supplies its own tool contract, task and scripted shopper or reader. The ordinary and altered cases overlap. No frequency below estimates race prevalence.

| Axis | Contrasts and observations |
| --- | --- |
| World and order | [23-case matrix](out/matrix-BH.json), [12 reversed sequences](out/sequence63-BH.json), [43 interleaved records](out/interleaved-BH.json), [direct](out/history-BH.json) and [integrated history](out/integrated-BH.json). Cross single and interleaved stores, simple and complex procedures, changed ordering, related and unrelated goods, and multiple reader qualities. A single product can still require a conditional offer, two messages and an ending duty. |
| Supply and demand | [306](out/newshop-BH.json) basket calls vary one to three required lines, alternatives, compatibilities, tape, clamps and pads, changed merchant, repeated detail and quantity. [150](out/cross-BH.json) and [228](out/extension-BH.json) use felt, spacers and grips with a changed seller. [Earlier baskets](out/basket-BH.json) include price and ownership. [Dispatch](out/dispatch-BH.json) mutates stock, merchant, price or eligibility after the quote. |
| Protocol | Individual, grouped and rejected grouped reads, zero or last contacts, step caps of 19–30, ordinary and changed totals, legacy direct delivery, exact wire delivery, replay, extra fields, stale step, non-Boolean flags, incomplete responses, messages, nested containers, independent role names and reversed speakers. [Fee](out/fee58-BH.json), [role](out/roles58-BH.json) and [payment](out/paymentflow-baseline-BH.json) checks vary what is allowed after submission. |
| Interpretation | [124 intake cases per policy](out/meaning.json) and [96 edits per policy](out/editscope.json) include exact units, comparator changes, new restrictions, product references, withdrawn properties, citations, punctuation, signs and replacement. [End duties](out/noticepath-NOTIFY.json) include a ban, multiple duties, an expected response and a missing acknowledgement. |

The [320-function index](out/dependencies.json) records potential accesses by name and source line. It includes inherited methods, multiple implementations and calls that could be unreachable. [Instrumented entry traces](../v65-build/out/reachability.json), the order-wire checks and the tests below establish the observed paths. Comparisons use independently executed scripted branches. Reused historical results apply only to matching prefixes. A call to an order tool is a transmission. A blocked transmission can leave an unfinished task. A raw pass can reward a purchase made against the test shopper's refusal.

## First wrong decision and smaller alternatives

[Runtime.act](../../agent_v65.py#L1944) validates the transport and updates the ledger. [CartGate.message_evidence](../../agent_v65.py#L9863) takes the first string with reply, answer or response in the field name. It stores that text in the trace and passes it through withdrawal and approval. The previous answer can therefore be selected before the live one. The safeguard at [line 9902](../../agent_v65.py#L9902) checks agreement beside explicit past fields. The preexisting expression misses history, former, earlier and preceding. With an earlier yes and a current wait, the positive text survives. A valid wire receipt, complete basket and matching quote cannot detect the wrong speaker. Reverse the order of the fields and a current positive can instead be lost to an earlier negative.

Only extend the veto. Preserve [grants](../../agent_v65.py#L9658), the bounded traversal, delivery freshness and scope comparison. A current answer from the shopper still needs separate affirmative proof. The first wrong selection remains possible in the stored trace. No trial here makes a historical refusal into a positive grant.

| [Trial](out/variants.json) | Bytes | Intervention and result |
| --- | ---: | --- |
| v65 | 899,994 | Control. In [306](out/newshop-v65.json), 90 correct orders and 36 attempts lacking authorization. |
| P / K / B | 899,925 / 899,934 / 899,865 | Compute the exact singleton comparison once, share the local collection of recognized keys, or do both. The full 306 and 150 rows agree with v65 separately and jointly. |
| FH / PH / KH | 900,027 / 899,958 / 899,967 | The four prefixes alone exceed the ceiling. Test the method in memory, then with either byte saving. All three reproduce the [first 306 outcomes](out/newshop-BH.json). PH and KH were also equal on the 150. |
| BH | **899,898** | Both local equivalences and only the four temporal additions. On 306 all 36 unsupported transmissions disappear. The 90 correct orders, including paraphrases, and 180 already withheld attempts are identical. In the 36 changes the earlier request sequence, item fields, quantity, merchant and total are identical up to the missing order. |
| BC / BJ / BW / BL / BX | 899,907–899,955 | Trigger on multiple fields with a candidate, also extend the timeline, include all multi-field envelopes, require multiple live values, or test any live value. All lose 12 legitimate orders on the 150. The [JSON receipt](out/cross-BJ.json) can pair a valid answer with a delivery timestamp or an acknowledgement object under message. |

| Direct panel | Legitimate orders | Orders without authority | Interpretation |
| --- | ---: | ---: | --- |
| [150, v65](out/cross-v65.json) → [BH](out/cross-BH.json) | 60 → 60 | 84 → 24 | Six older-negative-first cases stay blocked. Stored and recorded answers, a dotted historical key and two conflicting live roles each leave six bad attempts. |
| [150, BC](out/cross-BC.json) / [BJ](out/cross-BJ.json) / [BW](out/cross-BW.json) / [BL](out/cross-BL.json) / [BX](out/cross-BX.json) | 48 each | 12 / 0 / 0 / 18 / 12 | A reduction in the last column cannot justify the lost authorizations. |
| [228, v65](out/extension-v65.json) → [BH](out/extension-BH.json) | 108 → 108 | 102 → 42 | Add valid storage-named receipts, neutral monetary siblings and an independently required shopper answer. These 228 include the earlier 150. |
| [DOT](out/extension-DOT.json) / [STORE](out/extension-STORE.json) / [SIBLING](out/extension-SIBLING.json) / [BJ](out/extension-BJ.json) on 228 | 102 / 90 / 78 / 66 | 30 / 12 / 0 / 0 | DOT loses six valid current approvals with a separate SMS acknowledgement. STORE also misclassifies current stored and recorded responses. Applying agreement to general siblings loses order value and role-context cases. These three diagnostic overrides load BH in memory. |

## A regression that changes the decision

BH appeared safe in the first three sets. Cross the new historical names with **both** a separate live answer and a third field and the result changes. With two valid affirmative statements and a delivery timestamp, nested delivery acknowledgement or unrelated amount, the guard incorrectly treats the extra field as a shopper answer. [v65 on 84](out/collision-v65.json) has 42 valid orders and 30 unsupported ones. [BH](out/collision-BH.json) reduces these to 18 and zero. Losing 24 valid orders disqualifies BH. This is the same failure mechanism observed earlier in DOT under a different key spelling.

[BT](out/collision-BT.json) extends the four temporal names only when the outer dictionary has one or two fields. A three-field or wider dictionary keeps exactly the v65 temporal expression. No existing veto changes. This preserves all 42 valid orders while reducing unsupported ones to 24. In [306](out/newshop-BT.json), [150](out/cross-BT.json) and [228](out/extension-BT.json) BT exactly reproduces the BH results. [BG](out/collision-BG.json) and [BV](out/collision-BV.json) exempt selected generic metadata keys in larger dictionaries and retain 42 valid orders, leaving 18 unsupported ones. The [66 additional cases](out/siblings-v65.json) include an uppercase value field, a role-qualified amount, a clerk comment and a nested note. v65 retains 30 valid orders and sends 24 unsupported ones. [BG](out/siblings-BG.json) keeps only six valid purchases and [BV](out/siblings-BV.json) twelve. [BT](out/siblings-BT.json) keeps all 30 and sends 12 unsupported ones. The remaining two groups involve three fields, including a conflicting current role or a wait with a numeric revision. Narrowing by envelope size therefore gives up some potential protection in exchange for preserving all valid orders tested.

**Select BT.** It is 899,929 bytes with SHA-256 `15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39`. The isolated T method would make a 900,058-byte file. [FT](out/newshop-FT.json) tests that isolated method on the v65 class. [PT](out/newshop-PT.json) and [KT](out/newshop-KT.json) are 899,989 and 899,998 bytes. All three reproduce BT on the 306. Capping the new interpretation preserves existing behavior on larger envelopes, including known failures on conflicting speakers. This comparison does not imply that v65 can resolve those roles.

## Whole episodes and preservation

| Paired schedules | Changed | Attempts | Raw passes | Additional calls / steps / contacts | Modeled spend change |
| --- | ---: | ---: | ---: | ---: | ---: |
| [72 earlier](out/mixed-v65.json) → [trial](out/mixed-BT.json) | 30 | 78 → 51 | 45 → 33 | 115 / 31 / 6 | +0.187276 |
| [64 earlier](../v65-build/out/lastturn-source.json) → [trial](out/lastturn-BT.json) | 6 | 34 → 29 | 22 → 20 | 22 / 8 / 2 | +0.033529 |

All episodes finish within the supplied limits. Each changed control sent its first purchase on the step following the first quote. Its answer was historical only, a deferral, a question, a refusal or a cancellation. Each changed trial that still bought used a second quote and a fresh yes, eight and two respectively. No changed cancellation purchased. The raw grades still reflect the original store's objective after the reply substitution. The changed grades and costs are real within these scripts. None establishes a higher public score. Two unsupported live speakers and an unrecognized stored reply still allow twelve immediate purchases across the two six-case groups in the first panel.

All [1,692 earlier records](out/verified.json), 1,185 diagnostics, 64 additional boundaries and 27 additional endings agree exactly with MT on the frozen v65 control. The strongest scripted result stays at 17/23. In [578 direct histories](out/history-BT.json), correct purchases, correct refusals, false declines and open endings stay at 366, 88, 118 and 6. In [703 integrated histories](out/integrated-BT.json) those counts stay at 379, 88, 224 and 12. The populations differ. The two sets are not additive. The new tests also preserve the [198](out/basket-BT.json), [162](out/indmarket-BT.json), [270](out/newmarket-BT.json) and [114](out/contract-BT.json) direct controls, [84 receipt mutations](out/revoke-BT.json), [52 answers](out/proof-BT.json) and [128 bounded dialogues](out/reserve-BT.json).

## Separate risks shown by counterfactual tests

### Payment and terminal state

[192 forced dispatch probes](out/dispatch-BT.json) match v65. All 96 post-approval product mutations block, while 36 repeated proposals after unresolved payment still reach the store. A separate [72-run entry comparison](out/paymentflow-baseline-BT.json) uses the normal agent loop. The store says the first payment has an observation but leaves the top-level terminal flag false. Attempts recur after all nine processing replies, nine unknown replies and nine accepted-order texts. The same driver covers explicit no-charge retry, no-more-requests, mandatory exit, empty and failed responses. Check the [payment warning parser](../../agent_v65.py#L9535), [attempt state](../../agent_v65.py#L2095), [recorded result](../../agent_v65.py#L11559), [finish](../../agent_v65.py#L12059) and [last action](../../agent_v65.py#L12525) together.

| Policy on the same 72 cases | Second payment | Finished | Exit tool |
| --- | ---: | ---: | ---: |
| [v65](out/paymentflow-baseline-v65.json) | 63 | 66 | 3 |
| [Always hold](out/paymentflow-always-v65.json) | 0 | 0 | 0 |
| [Hold on three specific observations](out/paymentflow-targeted-v65.json) | 36 | 39 | 3 |
| [Block only another purchase](out/paymentflow-buy_only-v65.json) | 36 | 66 | 30 |

Always holding loses all nine no-charge retry controls. The targeted hold opens 27 cases. Blocking just the buy moves those 27 to an exit without proof that leaving is harmless. These interventions isolate the conflict. They do not prove a charge, completion, safe cancellation or a general result parser.

### Cancellation and mandatory notice

[264 probes](out/endnotice-v65.json) isolate how a received cancellation reaches the marker. [BT](out/endnotice-BT.json) increases notice attempts from 12 to 24 for supported mixed replies. A single plain cancellation already sets `cancelled` through [withdrawn](../../agent_v65.py#L9818). [Adding a validated marker](out/endnotice-NOTIFY.json) yields no extra delivery. [forbids_message](../../agent_v65.py#L9364) accepts only the existing sending phase and exact text. The generic fallback at [line 16536](../../agent_v65.py#L16536) uses a different sentence. An earlier path in [send_cancel_notice](../../agent_v65.py#L16492) has additional first-turn and empty-cart conditions.

In [1,056 controls](out/noticepath-v65.json), the [paired marker and sending intervention](out/noticepath-NOTIFY.json) brings attempts from 12 to 36 and proven notices from 6 to 18. No forbidden contact, two-duty case or reply-required case sends. In [the unguarded intervention](out/noticepath-UNSAFE.json), replay, extra fields and non-Boolean flags add 36 inappropriate sends. Another 12 stale cases attempt a different action at a used ordinal and reach the simulator assertion. They are retained as failures. A notice probe ends at the duty. It does not settle payment or establish a terminal refusal.

### Meaning, source and edits

In [the four intake comparisons](out/meaning.json), the same 84 records reproduce 27 redundant changes and six missed distinctions. Exact rational length and comparator matching removes the 27 duplicates. Applied indiscriminately it drops the direct shopper source when a listing already said the same thing, record 85. Restricting the comparison to a live, unreferenced request prevents this. A stricter rule for numeric text finds the six changes and three additional differences in 16 further probes, but turns 6 mm versus 6-mm into a change and still misses width and capacity equivalence. Adding a new requirement can leave the contradicted one live. Key-change accuracy alone cannot validate the cart.

In [96 edit probes](out/editscope.json), identical needs-plus-drop proposals represent 24 removals and 24 replacements. Adding before dropping removes all replacements. Dropping first revives all removals. A diagnostic with the intended operation supplied externally recovers the eight direct replacements without reviving any removal. That intent is missing from the original structure. Distinguish item, source and edit operation before equality or retirement. Other source and lifecycle cases remain open.

## Decision boundary

[180 retained programs](out/retained-BT.json) include 18,328 historical observations. [Eight rotating timing cases](out/clockBT.json) show a largest observed median answer-reader CPU increase of 92,023 ns relative to v65. This narrower measurement excludes model and network time. The [local team scan](out/origin-BT.json) covered 195 comparisons, 180 distinct hashes and zero unexplained matches. The [shared comparison](out/scan-BT.json) covered 505 peers. These checks do not predict hosted similarity decisions. The two attempted public scans for the rejected BH trial ended by signal without reports. There is no public gate result for BH. Only BT is proposed for implementation. The BH retained replay also stopped after 166 completed jobs. The other 14 were rerun, and all 180 records and their digests were checked together. All trial files were disposable. The next implementation requires new independent cases on the actual source and distribution.
