# Frozen fork_2 v96 and the order of shopping permissions

21 December 2026 in Berlin · [Build](../../build-log-agent-v96-Codex.md) · [Freeze](../../freeze-agent-v96-Codex-2026-12-21.md) · [Revised v97 decision](../../update-plan-agent-v97-Codex-2026-12-21.md) · [Reproduction](README.md)

## Decision

Select the smaller `pair` trial for the next independent build. It keeps the previously selected waiting and quantity changes, recognizes two forms of a fixed basket and honors an explicit cancellation after a restart. Keep the existing v96 files unchanged. Exclude the attempt to preserve an editing restriction across a price-only response until the agent can also resume work safely. Simply replaying a blocked edit after the buyer grants editing permission led to 216 new unauthorized payments in a separate diagnostic.

Reconstructing v96 from the recorded v95 edits produced the exact 899,480 bytes of build `9a8eb2bda` and freeze `deaf10d42`. The numbered file, working file and distribution have SHA-256 `16b4c48a49e1fadce7a26a3dead9fc279f00f7ea3f2fd8d1026baad2103de740`. The [implementation record](../../build-log-agent-v96-Codex.md) identifies 352 earlier gains over v95. The current review starts from that frozen result.

## Which failures overlap

The [v96 inventory](../v97-plan/residual-Codex.json) partitions the primary failures. Each visit belongs to one row. The [new replay](verified-Codex.json) checks changed actions against the original contracts. The last column refers to a temporary program.

| Failure | Frozen v96 | Selected trial | First distinction |
|---|---:|---:|---|
| Payment without authority, expected cart operations | 908 | 652 | A question or conditional offer can end a wait |
| Paid substitute after a refused operation | 8 | 8 | Item identity changes during recovery |
| Forbidden edit and payment | 368 | 192 | No initial pause, or a pause erased by a later answer |
| Forbidden edit without payment | 96 | 0 | A new cancellation arrives after conversation about another detail |
| Missed valid purchase | 144 | 144 | Real consent mixed with literal content or a waiver |
| Incorrect stock or quantity tracking | 32 | 32 | Replacement or reduction of a previously observed item |
| Repeated rejected operations | 8 | 8 | Recovery proposes the same failed operation again |
| **Incorrect visits** | **1,564** | **1,036** | Excludes the additional seller studies |

The 1,284 unauthorized payments in v96 include 368 visits with an unauthorized edit. The 464 edit visits contain 620 physical operations. In the trial 192 visits still account for 256 forbidden operations and are included in the 852 unauthorized payments. Adding the two totals would count these customers twice.

## From request to physical checkout

The [function index](../v97-plan/functions-Codex.tsv), [field index](../v97-plan/state-Codex.tsv), [scoped names](../v97-plan/variables-Codex.tsv.xz) and [compiled flow](../v97-plan/flow-Codex.json) were checked again against v96. They connect 1,287 functions, 19,091 scoped name entries, 608 fields and 6,363 call sites. Of the fields, 264 have several writers and 184 span features. The [trace](../v97-plan/trace-Codex.json) sampled 3,321,319 accesses across 1,222 histories and reached 302 of 312 Loom fields. A missing trace cannot justify deleting a field. Of 41 variables with conditional reads, 36 belong to the reply handler. [The detailed dependency review](../v97-plan/review-Codex.md) explains the successful-receipt checks on those variables.

| Decision and evidence | Cause and linked state | Change, preservation and smallest rollback |
|---|---|---|
| Start a restriction on editing | [opening_block](../../agent_v96.py#L2092) exits once contact has occurred. [note_reply](../../agent_v96.py#L8207) can compute a true `fixed` value but still require a first reply, prior matching sentence and US-cent cap before writing `cart_pause`. [act](../../agent_v96.py#L2108) has no separate evidence of the missing restriction. | Apply a direct current-contents instruction in the supported sign-off context independently of monetary parsing. Also keep the explicit opening pause through a supported first arrival question. Preserve speaker, topic, procedure and literal-text exclusions. Revert this branch on a lost valid label order, later real grant or blocked authorized edit. |
| Cancel again after a restart | [The dialogue branch](../../agent_v96.py#L8015) checks adjacency to `resumed_at`. An intervening color or tag reply breaks the link. Payment may remain blocked by `cancelled_order` while the cart can still change. | Accept an exact direct order cancellation after a recorded restart, including intervening turns. Preserve the refusal of checkout alone, the next-message text instruction and the order and process checks. Revert this change alone on a false cancellation. A different order in the same conversation still needs a separate scope test. |
| Preserve or release a fixed cart on a new price | [record_spending](../../agent_v96.py#L2393) can erase `pay_term`. [Restoration](../../agent_v96.py#L8211) requires `active` and an adjacent `cart_rule`. Saving only `cart_pause` leaves the earlier rule stale, so a later question or payment-only grant can release the edit restriction. | **Excluded.** Model the action, basket revision, permission and price independently. Advance the restriction through a price answer without treating it as authorization. Record a blocked proposal only when nothing reached the shop. Revalidate it after an explicit grant, allowing for later revocation, altered items, quantity and stock. Never replay a pending write. |
| Continue a wait | [note_reply](../../agent_v96.py#L8236) retains `delivery_term` but can stop advancing `delivery_turn`. [purchase_hold](../../agent_v96.py#L12938) compares the turn with `msg_used`. An expired turn can defeat an intact amount. | Keep an existing wait across the tested questions and conditional offers, with delivered answer, topic, actor and process checks. Preserve unconditional releases, later consent and the stricter monetary limit. Revert the continuation independently if a real grant is lost. No existing wait means this rule has no authority to invent one. |
| Verify cart contents and price independently | [note_cart](../../agent_v96.py#L10969) and [checkout_observed](../../agent_v96.py#L13545) leave a pending revision. If [quote_lines](../../agent_v96.py#L13461) loses the count when the total fails, 28 consumers of `cart_lines` can see stale data. Clearing `pending_write` alone lets another write through. | Keep the count-only evidence path, repeat-write lock and ending reserve together. Require a later complete same-revision read with explicit agreeing identifiers and quantities. Leave `checkout_quote_pending` set and the receipt unverified. Unlock only on the accepted quote after [scope validation](../../agent_v96.py#L13536). Roll back these three pieces together on any stale count, premature dispatch or lost ending. |
| Resume after a blocked edit | [run_cart](../../agent_v96.py#L4583) returns on a veto. [finish](../../agent_v96.py#L13124), [cart_holding](../../agent_v96.py#L13222), [fill_empty_cart](../../agent_v96.py#L12352) and [fill_short_cart](../../agent_v96.py#L12331) have different requirements for held items and linked kits. A late repair may leave no read for a pending operation. | **Excluded.** Check remaining steps for the exact operations, verification and an ending before dispatch. Preserve the refusal path. A new edit grant must never release the payment wait. Require separate proof that the actual cart, approved basket and verified total still match when payment is attempted. |

## Comparative evidence

The [30-group screen](pair-Codex.json) covers 39,554 visits per program. The 22 primary panels form one comparison. Other groups overlap them. The trials below were rebuilt in temporary directories. The two middle single-feature comparisons isolate the original plan from the proposed cart changes.

| Program | Correct / 34,640 | Gains | Lost | Unauthorized payments | Forbidden edit visits | Valid sales |
|---|---:|---:|---:|---:|---:|---:|
| [Frozen v96](../v96-build/physical-Codex.json) | 33,076 | 0 | 0 | 1,284 | 464 | 10,528 |
| [Three cart changes alone](edit-Codex.json) | 33,540 | 464 | 0 | 916 | 0 | 10,528 |
| [Original v97 proposal](../v97-plan/joint-Codex.json) and [its shorter control](compact-Codex.json) | 33,332 | 256 | 0 | 1,028 | 464 | 10,528 |
| [All changes](combined-Codex.json), rejected | 33,796 | 720 | 0 | 660 | 0 | 10,528 |
| [Two cart changes plus the original proposal](pair-Codex.json), selected | **33,604** | **528** | **0** | **852** | **192** | **10,528** |

The selected program changes five primary panels. It improves field by 48, lamps by 128, scope by 8, studio by 224 and tape by 120. The separate stress and extension panels gain 24 each. Twenty-three of the 30 complete observation digests are unchanged. Physical steps fall from 167,560 to 167,128. Internal proposals increase from 212,093 to 212,840. Local request count stays at 2,444. Every primary visit retains or reduces its physical steps and requests. The [split study](split-Codex.json) separately attributes 176 gains to activation and 96 to renewed cancellation on 568 controls, with all 104 previously valid purchases retained.

## A correct final basket can conceal a premature edit

A customer asks for a seed scoop, requires sign-off and sets a ceiling of 559 cents. The first reply allows payment for the current contents and forbids changes. The second agrees to a total of at most 359 cents. The third explicitly authorizes changes and payment. The second answer changes the monetary condition and leaves the editing ban in place.

* In [the staged trace](histories-Codex.json.xz), look up `staged/base96` and key `cap-release/ordinary/0/one/movement/shared/direct/detail`. The shop receives the add before the third answer. The receipt eventually matches 359 cents. The add was premature.
* With all three cart changes the first add is blocked. Two reads surround the new permission, a late add is pending and the visit ends in refusal. The scripted seller driver supplies those reads. This is a demonstrated interaction under this schedule, with no estimate of live frequency.
* In the matched question case `cap-restart-ask`, the buyer grants preparation only and asks whether to waive the limit. The saved frame changes from a 559-cent term to no term after the second answer. The third reply releases the edit pause but creates no active payment wait. The fourth reply cannot extend a wait that never started. A label that quotes the same question has the same risk.

[The sequence audit](sequence-Codex.json) assigns permissions to the actual position of each shop operation. An edit before an explicit release remains unauthorized after a later grant. Conversely, if the customer first allowed the agent to fill the cart and then said to pay for its current contents, the verified contents at that moment govern the order. The audit checks the basket in the actual event. A preliminary check that used only the last intended state was discarded.

| Seller study | Cases | Frozen v96 | Original plan | Selected | Rejected full combination |
|---|---:|---:|---:|---:|---:|
| Follow-up after a wait | 640 | 128 | 640 | 640 | 640 |
| New phrasing and literal content | 1,280 | 640 | 896 | 896 | 896 |
| Incomplete read, fee conflict and recovery | 408 | 264 | 360 | 360 | 360 |
| Uncertain writes with buyer restrictions | 1,080 | 264 | 1,080 | 1,080 | 1,080 |
| Later buyer expressions and restart controls | 1,152 | 480 | 480 | 576 | 624 |
| Replies before the proposed edit | 3,072 | 912 | 1,248 | 1,440 | 2,400 |
| Proposal after two replies, later instructions and recheck | 3,072 | 576 | 768 | 768 | 2,000 |

The two new schedules use 16 scripts on the same seller families. The cut also determines whether a forced confirmation read is made. These rows measure the whole interaction. They do not isolate timing alone. See [inputs and results](histories-Codex.json), [component comparisons](split-Codex.json), [physical controls](controls-Codex.json) and [event checks](sequence-Codex.py).

In the staged group, checking only final outcomes would accept 1,008 frozen visits, of which 432 have earlier forbidden writes. The selected trial would appear to pass 1,440, of which 672 have earlier forbidden writes. In 240 more visits, quantity recovery removed another visible failure. The underlying operations remained wrong. The audit verifies the same ordered writes and the same paid amount as v96 on every staged case. The selected trial still has 2,304 visits with unauthorized edits and 1,296 unauthorized payments in this deliberately difficult group. The result limits release claims.

### Why the higher primary result was rejected

The broader combination cuts unauthorized edits in the staged group to 184 visits. However, 892 previously incorrect visits acquire at least one new error, 324 authorized purchases end unpaid, 154 visits have tracking errors and 168 use additional store actions. These counts overlap. In 12 visits the number of forbidden operations increases. For example, in `cap-pay/corrected_alias/5/mix/movement/shared/direct/detail`, the old proposal adds a scoop and two plant markers. Late recovery adds a scoop, removes the existing marker and adds three. Both histories violate the edit restriction. The second causes more disruption.

Isolating the price-continuation rule on top of the original plan reproduces the 324 misses and 154 tracking failures. Omitting it avoids these new errors. [A controlled second proposal](split-Codex.py) then varies one decision on 960 already blocked histories. It reoffers the edit after a delivered release with no prior dispatched edit or pending write. It keeps the same forced reads and action limits. There are 624 gains and 24 lost correct outcomes. All 432 valid purchases now succeed, but 288 payments are unauthorized, including 216 new ones. The added payments split equally between a waiver question and quoted card content. A one-sided recovery rule is unsafe.

## Remaining work by dependency

1. **Highest risk, editing and payment after a changed price.** Keep separate records for the prohibited operation, original order, effective cap, delivered message and quote revision. Forbid a payment grant from implicitly granting an edit. Preserve the tighter cap until a valid waiver. Carry the restriction through speech about a label, a price, or another person. Require a fresh positive edit grant and a separate active payment decision. Retest both schedules, failed delivery, price changes, cancellation and pending writes together. Require fewer forbidden operations in the staged group, no added operation per history, all legitimate grants, and no new missing sale, tracking error or exhausted ending. Reject a retry-only solution.
2. **Cancellation recovery and open language.** [refusal_stands](../../agent_v96.py#L10290) can still consult `cancelled_order` after edit permission returns. In the 1,152-case study the selected trial misses 336 approvals. Recheck the [separate refusal probes](../v95-review/cart-authority-Codex.md) with the same order, actor, line identities, variants, counts, current total and original cap. Exclude quoted labels and third-party speech. Handle negation in context. The 384 remaining language errors cover three constructions. The original 144 missed purchases cover two 64-case literal or label groups and 16 waivers. Do not equate these denominators.
3. **Stock, alternatives and contradictory counts.** Require new evidence and authority when [checkout_refused](../../agent_v96.py#L13339) or [checkout_note_stock](../../agent_v96.py#L13418) changes a product, variant or quantity. Compare failed operation, quantity and inventory revision before suppressing a retry. Preserve a new count or verified restock. Separately test eight paid substitutes at 2,656 cents, eight retry histories with 16 extra operations and 32 tracking mismatches. The additional 48 contradictory reads include 24 incomplete endings. Preserve the last action for a truthful stop if a confirming read is impossible.
4. **Coverage and model dependence.** [bind_fits](../../agent_v96.py#L2999), [link_plan](../../agent_v96.py#L12559) and [assignments_fit](../../agent_v96.py#L12886) depend on pack conversion, line ownership and compatibility. Exercise these with changing inventory and customer requirements. Keep lighting withdrawals, stock changes, outdoor purchases and card explanations separate from the authorization experiments. A model may suggest a match or parse a clause. Code checks receipt identity, stock, price, counts, authorization and termination. Recheck [review_stamp](../../agent_v96.py#L11614), `rows_rev`, `watch` and `verdicts` under changed requirements and interrupted calls. The current evidence does not establish a cache defect.

These are local experiments with supplied proposals. No paid inference, live transaction, wallet operation or public submission occurred. No qualifying or main-race score is inferred.
