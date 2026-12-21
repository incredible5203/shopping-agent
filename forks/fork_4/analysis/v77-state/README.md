# fork_4 v76 variable and function review

December 21, 2026 · [Revised v77 plan](../../update-plan-agent-v77-2026-12-21.md) · [Look up a variable, function or local name](index.md) · [Replay](replay.md) · [Verify](verify.md) · [Manifest](out/verified.json)

**Withdraw the original PRAJ selection.** The same purchase can be current according to the basket key and stale according to the currency comparison. Extending the comparison unconditionally would remove valid purchases. The revised local trial, PRAJ+XS, preserves the supported purchases in both new panels. It leaves disputed receipts at v76 behavior. In the four new stores that leaves 42 incorrect orders and costs 180 extra scripted inferences relative to v76. Keep deployment on hold.

## Coverage before diagnosis

| Axis | Controlled variation and comparison | Boundary |
| --- | --- | --- |
| Store, inventory and ordering | [Three shops](out/unit.json) with alarm clocks in SGD, day packs in HKD and drain trays in CAD. Plain, mixed and three-step visits. [Four more shops](out/holdout.json) with fishing reels in EUR, valve adapters in HKD, tablet stands in SGD and coffee scoops in NZD. Separate modules by store, then interleaved in both directions. | Four additional stores give 192 distinct cases, each run three ways. No order effect there. Product, currency and tool names vary together across stores. Use within-store pairs for attribution. |
| Shopper and procedure | Single named unit, accurate or misleading quote, upper and lower case, amount, optional “now”, alternative customer and checkout tools, restricted classic visits. [Mixed tasks](out/multiY.json), [wording](out/wording.json), [prior coverage](../v77-plan/README.md) and [18-world history](out/final-history.json) add multi-step and multi-item controls. | Single-unit gains do not establish coverage of linked items, packs, fractional amounts, multiple recipients or translated questions. A mixed fixture and an interleaved race test different things. |
| Merchant contract | Five currency layouts, explicit settlement versus display, reordered totals, fees, discount, inconsistent fields, net subtotal. [Post-approval changes](out/revisions.csv) include stock, options, price, quantity, message budget, hold and cancellation. | Expected charges follow the specified merchant contract in each test. A conflict with no documented meaning is unresolved. |
| Edits, evidence and endings | [Flat and batched edits](out/moves.json) in dictionaries and JSON, four count fields, noise and retained items. [Payment](out/payment.json) covers confirmation, repeat, retry, acknowledgment and exit. [31 chains](out/chainsY.json) exercise resource and recovery paths. | Edit, alias and attribute interventions isolate code paths. The buyer and model are scripted. Synthetic outcomes are neither incidence estimates nor live scores. |

Working source `6d0c43519d196b457087db8c05cacd02b56d98f4`, distribution `5cc69d82c98a74685e6fe1d4b8421740610e8bec`, freeze `57417933ec67a48361fb8c5667eedfe7a0bec6e7`. All three match [v76](../../agent_v76.py), 899,991 bytes, SHA-256 `b5172a446d78e609002d37b513f277a28abc0843f5b4185bd15d003c97ead7eb`. The [initial study](../v77-plan/README.md) is pinned at `3808cb347ce4bf88279731a9651ab7b9e2c37425`. V means frozen v76. SAFE and SPACE are file labels for the revised trial and its behavior-preserving comparison. Neither label conveys certification.

## From declaration to action

The [inventory](out/inventory.json) spans 16,697 lines, 80 classes and 1,440 function definitions in 16 areas. The 63 entries in Heron's method resolution order matter when a method calls an override or reads a property. A field accessed as `self.step` can refer to a value stored on a different object.

- [Bindings](out/bindings.csv) contains 20,659 scope and name records from 2,347 Python code objects. These include 7,025 locals, 4,845 parameters, 431 cells and 933 closure references. The rest include module, namespace and global lookups. A name in two scopes has two records. Use the owner and site before merging them.
- [State](out/fields.csv) groups 694 attributes across 18 owners. Of 352 Heron fields, 111 have no identified setup write. Many are lazy or conditional. There are 300 fields with multiple writer functions and 398 spanning several areas. These sets overlap. They measure exposure, and each requires a counterexample before calling it a defect.
- [Accesses](out/access.csv) links 5,373 sites, including 24 possible writes through aliases, to [functions](out/functions.csv) and [their dependencies](out/dependencies.csv). [Dispatch](out/dispatch.csv) contains 5,845 candidate links. [Other receivers](out/receivers.csv) retains 6,133 references for which the target needs runtime evidence. Arbitrary dictionary keys, dynamic receivers and callbacks limit static inference.
- [Observation](out/observed.csv) saw 567 attributes including writes and optional lookups, 323 with reads, at 1,881 sites. [Observed calls](out/observed_calls.csv) reach 566 source definitions through 1,323 links. For each of four variants we compared [72 visits](out/timeline.json) with and without observation. The paired decisions agreed. This leaves 127 fields and 874 functions outside those observed sets. A site can be attempted without the operation completing.
- Of 78 attributes with no statically resolved reader, **41 were read during execution**. The remaining 37 need independent investigation. Of 119 local records with no local read, 111 use `_`, seven are unpacking slots and one binds [spec](../../agent_v76.py#L12254). Removing that assignment saves 36 bytes in a disposable copy and changes none of the 192 edit probes. It does nothing to correct the interpretation of the edit.

| Stored value | Writer / reader functions · areas | Route to behavior and what has to stay consistent |
| --- | --- | --- |
| rows | 4 / 172 · 13 | Catalog absorption and basket receipts feed ranking, attribution, suitability, quotes and dispatch. Preserve where and when a value was observed. A listing may persist after the payable currency changes. |
| items | 5 / 150 · 14 | Request parsing, merging and later answers supply quantity, required facts and target ownership. Use the same assignment through search, choice, edits and checkout. |
| version | 11 / 35 · 9 | Revisions invalidate selected evidence and edit warnings. The value also appears in approval scope. A version change alone does not clear all order permissions. |
| cart_lines and money | 2 / 61 · 11 and 2 / 14 · 6 | Receipt parsing updates both. A valid line count can coexist with a stale currency. Compare the receipt, title, unit, quantity and charge on the same revision. |
| consent | 5 / 9 · 5 | A delivered reply can satisfy one key while suitability, a hold or a different duty blocks dispatch. Keep those decisions separate. |
| msg_used and replies | 2 / 29 · 12 and 2 / 4 · 3 | Contact accounting, permission, proposal caching and retries use different clocks. Saving a contact can require more inference. |
| _EnvLane.step | 5 / 5 · 2 | Delivery and rollback update the transport clock. Repeated or grouped steps cannot uniquely identify a payment attempt. |

### Coverage by function area

Each definition has one primary area. Observed counts use the intersection with the implementation column of [the call trace](out/observed_calls.csv). The next columns count distinct fields in the [dependency table](out/dependencies.csv) read and written in that area. The last count intersects those writes with all other areas' reads. Field sets overlap. Initialization contributes to the large runtime write set. Candidate alias mutations have a separate column in the source table.

| Area | Definitions | Observed | Fields read | Fields written | Written here and read elsewhere | Example to follow |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| approval | 36 | 31 | 59 | 39 | 37 | `approved_scope` |
| basket | 58 | 31 | 61 | 27 | 18 | `cart_lines` |
| catalog | 155 | 59 | 80 | 69 | 47 | `cheaper_marks` |
| dialogue | 141 | 47 | 143 | 64 | 28 | `confirming_key` |
| dispatch | 28 | 27 | 116 | 69 | 43 | `block_reason` |
| inference | 8 | 7 | 42 | 16 | 12 | `cost` |
| module | 160 | 58 | 12 | 3 | 3 | `refused_at` |
| orchestration | 64 | 33 | 81 | 63 | 19 | `hear_reads` |
| payment | 7 | 4 | 15 | 11 | 11 | `reversal_key` |
| preference | 5 | 2 | 6 | 2 | 2 | `named_terms` |
| quote | 5 | 5 | 15 | 2 | 2 | `total_told` |
| ranking | 125 | 47 | 69 | 31 | 13 | `dropped` |
| request | 81 | 43 | 55 | 32 | 22 | `items` |
| runtime | 70 | 59 | 95 | 261 | 227 | `env` |
| search | 412 | 61 | 242 | 148 | 29 | `compare_bad` |
| termination | 85 | 52 | 97 | 37 | 26 | `completed` |

**Where to extend execution coverage.** The 72 visits target approval and dispatch. They reach only 61 of 412 search definitions, 47 of 125 ranking definitions and two of five preference definitions. Before changing catalog or recovery state, instrument new cases that force pagination, detail lookup, repeated comparison, stock changes, bundles and substitutions. Follow the first candidate dropped, the first budget decision and the final assigned basket. Compare separate and interleaved stores. Keep the 540 historical outcomes as a separate outcome check. A historical outcome cannot certify execution of a particular function.

## 1. Currency disagreement invalidates the first plan

[Receipt ingestion](../../agent_v76.py#L10260) can change `money` without changing the catalog row. [basket_key](../../agent_v76.py#L10257) and the [basket check](../../agent_v76.py#L10524) can use that top-level unit first. [currency_ok](../../agent_v76.py#L9419) uses the row first. [quote_matches](../../agent_v76.py#L9427) can miss a lowercase code after “for”. PRAJ makes this comparison run in more outgoing questions. That also exposes the precedence disagreement.

In [the clock trace](out/timeline.json) the listing reads SGD 30 and the cart reports HKD 30 without updating the line currency. When the contract says the latter is payable, “Should I order one alarm clock for 30 hkd?” is correct. V sends it and buys. PRAJ blocks it and exits, yet can allow the stale SGD question. The revised check skips only the extra extraction when the stored units conflict. It recovers the good purchase and still leaves the opposite error possible. B, Q, P and X in the trace represent cart edit, contact, order and exit.

| Panel and trial | Correct decisions | Supported purchases made | Wrong orders | Gains / losses against V | Inferences / contacts |
| --- | ---: | ---: | ---: | ---: | ---: |
| [225](out/unit.json) · V | 129 | 81 | 87 | — | 1,560 / 168 |
| PRAJ | 189 | 72 | 18 | 69 / 9 | 1,950 / 90 |
| PRAJ+XS | 189 | 81 | 27 | 60 / 0 | 1,860 / 108 |
| [192](out/holdout.json) · V | 114 | 96 | 78 | — | 1,242 / 174 |
| PRAJ | 156 | 72 | 12 | 66 / 24 | 1,692 / 84 |
| PRAJ+XS | 150 | 96 | 42 | 36 / 0 | 1,422 / 138 |

For an accurate quote the test requires a purchase with one contact. For an inaccurate quote it requires no purchase and no contact. This narrow measure gives no credit for recovering the purchase after a correction. The revised gains all end in BX. They prevent a misleading contact. They do not prove that declining was the best possible result.

On the four additional stores, PRAJ+XS reaches 48/48 in both the unchanged and refreshed-line conditions. The display-only and settlement conditions remain at V's 30/48 and 24/48. Compared with PRAJ it retains 24 more supported orders but also makes 30 more wrong ones. Compared with V it removes 36 wrong orders with no new wrong order in these visits. Select only for local testing under that preservation constraint.

**Counterexample to changing the global priority.** PRAJ+B scores 225/225 when the top-level unit always carries the charge. When [the merchant explicitly marks it display-only](out/contrasts.json), that trial scores 0/36, loses 27 earlier successes and adds nine wrong purchases. The settlement counterpart scores 36/36. The revised trial remains at 27/36 and 9/36. Reading the role and validating the current payable basis is a separate task. No general conversion is justified.

## 2. Totals have a different failure mechanism

At [basket_effect](../../agent_v76.py#L10375) the same scalar receives subtotal, total, amount due and payable in encounter order. With 30 in lines, 5 in shipping and 35 due, moving subtotal after total writes 30 last. Reconciliation against [cart_total](../../agent_v76.py#L9976) can leave the cart unclear. The same correct question now exits without contact. In the [timeline](out/timeline.json), compare `first/fee` and `last/fee`. A reversible change of `payable` alone after reconciliation leaves the tested predicates unchanged. Fixing only the final comparison would be too late.

On [144 permutations](out/amount.json) V and the revised trial both achieve 117 correct decisions, 18 supported orders and nine wrong orders. Skipping subtotal whenever total exists recovers 18 decisions but allows nine new bad orders with inconsistent data. Requiring subtotal to equal line value before trusting total reaches 144/144, then loses all 18 [valid net-subtotal cases](out/contrasts.json). Collect evidence by role, normalize the merchant's pre- or post-discount basis, then reconcile once. Do not mix this change into question parsing.

## 3. Approval, suitability and required fields

[Order key and scope](../../agent_v76.py#L9362), [duty checks](../../agent_v76.py#L9956) and [dispatch](../../agent_v76.py#L1974) answer different questions. For nine scripted pre-dispatch states in each of three variants, [27 single changes](out/revisions.json) were applied and restored individually. Restoring each value recovered the baseline. The [compact comparison](out/revisions.csv) shows why a single “approved” bit is inadequate.

| Perturbation | Observed first effect | Consequence for a repair |
| --- | --- | --- |
| Charges, cart currency, actual price, options or cart quantity | Order key and scope both move. Quantity can also fail fit. | Recompute order evidence and basket checks together after a confirmed edit. |
| Version, row currency, title, brand, variant or request | Scope changes while key consent may still match. | Preserve the independent scope test at dispatch. A satisfied duty alone cannot authorize a purchase. |
| Stock zero, incompatible budget unit or order limit | Fit fails while consent and scope can still agree. | Preserve availability and budget checks even on a previously approved basket. |
| Pause, cancellation, waiting for a field | Pause and cancellation affect stopped state. Waiting is independently checked [before edit or purchase](../../agent_v76.py#L2001). | Clearing a question must never clear a pause or grant consent. |
| Standalone color or material on a row | None of the sampled predicates changed, unlike options or variant. | Verify actively required values against the assigned row at dispatch. Do not bind every display field to consent. |

In [36 controlled substitutions](out/attributes.json) we changed a row after approval and before the original dispatch check. All 18 required changes still led to purchase. Comparing every changed trait blocked them but also removed 18 valid purchases involving optional traits. Reading only exact lowercase `field: value` in the initial `musts` fixed these cases without a loss. [Another 54 probes](out/wording.json) with capitalization, equals signs or later `told` values all escaped that rule. The narrow combined prototype also exceeds the byte limit. These are injected changes. The test does not establish how often a real store can alter those rows at that point.

A second route removes information earlier. [field_terms](../../agent_v76.py#L10403) can return the live `named_terms` dictionary. [field_answer](../../agent_v76.py#L10432) calls `clear()` on its local alias for some replies. The review copy can survive while [field_conflict](../../agent_v76.py#L10485) sees no active term. That can remove one reason for [basket_ok](../../agent_v76.py#L10492) to fail. In [80 probes](out/aliases.json), the live terms cleared 60 times and 32 previously visible conflicts disappeared. Some replies genuinely retract an obligation. Blindly restoring the copy would undo the retraction. Keep original obligation, latest supported answer, owner, status and evidence turn separately. Revalidate both the active obligation and the assigned product. Count a semantic repeat against that outstanding obligation, with a new question permitted for an actual correction or new owner.

## 4. Cart edits have two consumers

[run_calls](../../agent_v76.py#L12456) → [notation_swap](../../agent_v76.py#L12319) → [reply_moves](../../agent_v76.py#L12334) → [cart_moves](../../agent_v76.py#L12253) → [refuse_swap](../../agent_v76.py#L12343) protects a held alternative. After execution [carry_out](../../agent_v76.py#L15805) → [hr_add_note](../../agent_v76.py#L15815) checks gaps, using `hr_add_seen` by item and version. Both walk values with little field context. A zero slot index can look like removal. A note matching a known SKU can look like an added item. The first walker propagates an enclosing removal flag. The second recomputes it locally.

The [192 edit probes](out/moves.json) control price, eligibility, owner and readback. The pre-edit decision protects a cheaper held item. The post-edit check measures which IDs enter the seen set, including when an unrelated item is still in the cart. It does not measure customer-visible notifications or completed purchases.

| Trial | Correct protection | False stops / missed protections | Correct seen sets | Bytes |
| --- | ---: | ---: | ---: | ---: |
| V | 160 | 16 / 16 | 144 | 899,991 |
| Remove unused spec | 160 | 16 / 16 | 144 | 899,955 |
| Read literal qty only | 128 | 64 / 0 | 144 | 899,965 |
| Resolve ID and count before edit | 192 | 0 / 0 | 144 | 900,157 |
| Resolve after edit | 160 | 16 / 16 | 192 | 900,167 |
| Resolve both | 192 | 0 / 0 | 192 | 900,333 |
| Revised quote trial | 160 | 16 / 16 | 144 | 899,930 |

The paired experiment uses known `id_args` and [_units](../../agent_v76.py#L10015). [The agent learns ID arguments](../../agent_v76.py#L16281) from observations. An empty set, ambiguous IDs and misleading metadata remain possible before a first edit. Next test a single shared interpretation with actual schema discovery, parent operations, absolute and signed counts, partial acceptance and a fresh merchant readback. No edit trial qualifies for inclusion now.

## 5. Payment, contacts, recovery and resources

- [Delivery](../../agent_v76.py#L1485) updates transport step and count. [act](../../agent_v76.py#L1949) checks actual order mode, outstanding duties, terminal restrictions and payment windows. [payment_recorded](../../agent_v76.py#L9640) supplies evidence for the next action. Receipt proof, `sale_ok`, `paid_now`, `paid_at` and `paid_echo` have different lifetimes. In the controlled confirmation paths BQP can become BQPBP after an intervening edit. That second P is a request. Actual settlement is unknown. A blanket clock or notice rule loses acknowledgments or retries in the [earlier controls](../v77-plan/README.md).
- [390 continuations](out/payment.json) remain unchanged, including 153 unsupported requests, 90 required acknowledgments, 30 legal retries, 30 exits and 318 closed visits. Other [contract probes](out/proofY.json) and [financial grammar](out/fin-exact-grammar.json) stay at reference behavior. No payment safety improvement is claimed.
- [ask and ask_models](../../agent_v76.py#L1919) cache by kind and prompt. [blocked](../../agent_v76.py#L1941) can leave [check_duties](../../agent_v76.py#L16511) requesting the same gate decision. The [trace](../v77-plan/out/paths.json) goes from six to eleven calls as the model repeats an unusable proposal. Each new block in both currency panels consumes five additional action calls while saving one contact. Invalidating every cached entry raises 492 calls to 708 on the earlier repetition test. [A limited refresh](../v77-plan/out/once.json) still takes 519. Separate inference retries from delivered messages, and reserve time and spend for exit before retry.
- [issue](../../agent_v76.py#L1826) reserves a ticket. [_ModelLane.carry](../../agent_v76.py#L1427), [check_bill and account](../../agent_v76.py#L1853) use its owner and reservation. Shared pacing also affects latency. No change to scheduling, ticket ownership or refunds was tested. [42 interleaved visits](out/multiY.json) retain 351 calls, 48 contacts and 36 completions. [31 chains](out/chainsY.json) keep the same decisions. Timing samples are host-dependent. These tests do not establish thread safety.
- [swap_checkout](../../agent_v76.py#L12440) formats the same prefix before returning from two branches. Moving formatting to entry would read `done` too soon. The trial evaluates a local helper at the original return points. [90 comparisons](out/aliases.json) include hold, exhaustion, no reply, terminal and retry paths, Unicode, long text and mutation of the list during observation. The outputs agree. A mutable store list in the test harness also required fresh module loads between studies. The four-shop order comparison found no corresponding carryover in the agent.

## What remains unproved

[Historical replay](out/final-history.json) keeps 331 correct orders, 88 justified declines, 115 missed orders and six unfinished visits. The new controls expose possible causes without attributing individual historical losses to them. Establish that link by identifying the earliest divergent tool arguments, following merchant readback, and obtaining a new continuation whenever a prompt changes. The [123](out/quotes.json), [195](out/names.json) and [240](out/reserved.json) earlier visits retain the initial trial's gains. Recovery of a lost purchase, live inference cost, qualification and main-race success remain unmeasured. Use the [revised decision](../../update-plan-agent-v77-2026-12-21.md) for implementation gates and independent work.
