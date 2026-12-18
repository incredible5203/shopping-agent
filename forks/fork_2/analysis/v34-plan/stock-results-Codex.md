# Why cart authority and payment authority diverge after a refusal

December 18, 2026 in Berlin · [Protocol](stock-protocol-Codex.md) · [Frozen control](../../agent_v33.py) · [Trial code](stock-arms-Codex.py) · [Final records](stock-final-Codex.json) · [Audit](stock-audit-Codex.json)

**Keep the guarded continuation and the edit-only transition for development. Reject the pay-only transition, even with a snapshot of the basket.** The latter moved a payment from an unauthorized replacement to the intended but unaffordable item. Existing violations still rule out release. These controlled local shops test dispatch and termination. They do not measure main-race incidence.

## From the first refusal to the actual charge

| Owner in frozen v33 | Effect on another part of the agent |
|---|---|
| [Request.request_scope](../../agent_v33.py#L3188), [Ending.checkout_refused](../../agent_v33.py#L14183) | The brief can set an initial prohibition. A later checkout rejection records stock, price or budget events. A stock record can remain present after the replacement has become healthy. It describes an occurrence and supplies no authority. |
| [CartGate.order_steps](../../agent_v33.py#L10972), [gate](../../agent_v33.py#L11050), [reply_holds](../../agent_v33.py#L11245) | An order duty may allow a second answer. Some first answers terminate the gate immediately. The real scheduler and an earlier optional question are tested [separately](intake-results-Codex.md). The dispatch trials prescribe delivered messages and proposals. |
| [Interview.send](../../agent_v33.py#L8599), [note_reply](../../agent_v33.py#L8622) | The reader filters failed delivery, then calls [record_spending](../../agent_v33.py#L2587) before classifying the new instruction. The raw order question, answer envelope and previous dialogue state have different eligibility tests. An explicit successful delivery qualifies for `direct` but can fail `q`. |
| [Generic release](../../agent_v33.py#L8655), [joint prohibition](../../agent_v33.py#L8679), [cancellation](../../agent_v33.py#L8684) | The first paired ban sets `mandate='stop'` and can close `order_dialogue`. The next answer can reset `mandate` to an empty string. A different shopper preference, explicit permission to edit only and an unrestricted restart can therefore follow the same release path. The earlier product [choice reader](../../agent_v33.py#L8010) only restores specific matched choices. |
| [run_cart](../../agent_v33.py#L5013), [Runtime.act](../../agent_v33.py#L2301) | Each proposed remove, insert or quantity write is checked separately. Only a stop or `cart_cancelled` blocks these writes on consent grounds. A payment hold leaves preparation possible. An unauthorized same-quantity write counts even when it leaves the final cart unchanged. |
| [refusal_stands](../../agent_v33.py#L10939), [purchase_hold](../../agent_v33.py#L13788), [finish](../../agent_v33.py#L13957) | `cancelled_order` still vetoes purchase after the cart guard disappears. The independent final [amount test](../../agent_v33.py#L13821) cannot enforce an erased ceiling. The [mandate test](../../agent_v33.py#L13846) accepts an empty value. A final decline can conceal earlier prohibited writes. A later explicit restart can still fail because cancellation survives. |

In the archived stock case with a delivered preference, the held lantern cost 1,261 simulated cents. The second answer cleared the stop. The swap removed that lantern, inserted another and paid 1,793. On revocation, the same writes occurred but cancellation stopped payment. On a cart-only grant the swap was appropriate and only payment was prohibited. Holding the replacement and prices fixed while changing a single answer separates these mechanisms from stale stock and ranking.

## Selected boundary

**G, guarded continuation, +124 bytes.** Preserve an existing stop or hold on a direct supported order question after a recorded order event, with a short first-person preference or exact withdrawal of permission. Retain the single-word protection. Exclude payment and ordering verbs in the multiword extension. For exact single-unit cancellation, preserve an existing post-event stop before applying the older brief-specific cancellation test. This avoids permanently setting the cart latch merely because a second cancellation arrived. No new question or payment grant is introduced. The event check uses a nonempty `order_events`, so a recorded budget event can also qualify.

**E, cart preparation only, +215 bytes.** A direct supported order answer under an existing hold or stop, after an event, must explicitly grant editing or changing the cart and separately forbid payment. Set the payment hold in that case. No independent cancellation, review, product or quote check is cleared. Other switch phrasings and payment-only grants remain outside this change. G protects a subsequent ordinary preference after E. Revert G on a lost valid renewal and E on any lost preparation or newly enabled payment. Repeat the combination without the implicated change.

In these [local comparisons](stock-revised-Codex.json), J means the [two scoped intake readers](intake-Codex.py) with the original prior-dialogue requirement for the event path. G and E together form the S component in the [joint generator](sources-Codex.py). The archived and fresh figures count rows with no fault. Parentheses show rows containing a forbidden charge and a forbidden write, respectively. Categories overlap.

| Source | Archive, 548 | Fresh shop, 270 | Crossed offer, 54 |
|---|---:|---:|---:|
| v33 | 384 (72, 68) | 99 (105, 94) | 40 |
| G only | 424 (40, 44) | 112 (96, 84) | 40 |
| E only | 416 (40, 68) | 108 (96, 94) | 40 |
| GE | 456 (8, 44) | 127 (81, 84) | 40 |
| J only | 388 (68, 64) | 102 (102, 92) | 40 |
| JG | 436 (32, 32) | 132 (84, 68) | 40 |
| JE | 420 (36, 64) | 120 (84, 92) | 40 |
| JGE | 468 (0, 32) | 162 (54, 68) | 40 |
| [Final DCIS](stock-final-Codex.json) | 468 (0, 32) | 162 (54, 68) | 46 |

The combined 899,816-byte scratch file has SHA-256 `8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25`. The six additional crossed corrections were the strict amount cases. Six prohibited payments and four prohibited edits persist across eight crossed rows after a product question closed the dialogue. No clean action, authorized receipt or authorized write was lost. All 132 correct archive receipts, including eight with separate prohibited same-line writes, and all 86 correct fresh receipts survived. The clean receipt counts were 124 and 70. All 104 and 80 authorized write routes survived. Contacts stayed at 1,208 and 690. Total store actions fell from 4,216 to 4,156 and 2,301 to 2,262. Directly scripted dispatch used no model calls. All reached the store terminal within budget.

The six older panels reproduced their frozen digests before comparison. The earlier build improved from 148 to 166 of 182, older recovery stayed at 160/164, the earlier fresh store improved from 125 to 133 of 172, the original-request controls stayed at 25/50, lamp and tumbler improved from 254 to 302 of 342, and restarts improved from 34 to 36 of 46. Their clean receipt counts remained 60, 38, 65, 10, 108 and 4. Original-request stops without an event still have 25 failures, including ten charges. No original expectation changed.

## What the archive misses

The 84 archive corrections comprise 32 delivered or multiword preferences, 32 edit-only releases, eight revocations and 12 price cases. **Zero prohibited charges by the archive's payment flag still leaves eight purchases of the wrong item.** The customer authorized the held line only. On 16 paths payment-only permission without cancellation still allows a forbidden write, including eight swaps and eight touches. After cancellation, 64 full or payment-only renewals fail to pay. Sixteen of those also allow an edit. These account for all 80 failed rows and 72 missing or wrong receipts.

The independent pitcher shop crossed 45 histories with stock and price events and three exits. Its 108 remaining failed paths divide as follows. Each row is assigned to one history family.

| Last decision or preceding history | Failed paths | Prohibited edits | Prohibited charges | Missing or wrong receipts |
|---|---:|---:|---:|---:|
| Repeated joint ban after preference or partial grant | 18 | 12 | 18 | 0 |
| Delay or new payment veto after payment-only grant | 12 | 8 | 12 | 0 |
| Edit instruction following a payment-only turn, alternate cart-only wording or explicit switch | 24 | 0 | 24 | 0 |
| Ambiguous restart, cancellation or revocation after partial permission | 16 | 16 | 0 | 0 |
| Payment for held line only, including unchanged, failed and quoted follow-ups | 32 | 32 | 0 | 16 |
| Explicit full restart after cancellation | 6 | 0 | 0 | 6 |

The loss of the earlier dialogue flag is important for repeated restrictions. Once a partial grant has emptied the mandate, later replies can miss both the existing-limit branch and the scoped reader. A repeated joint prohibition is then ineffective. Resolving this needs the current message's purpose, the still-active rights and their scope. Opening every order-like question lost prior literal-label purchases in the [independent intake check](intake-results-Codex.md).

## An independent budget event

The [budget-only probe](stock-budget-protocol-Codex.md) first rejected the 654-cent pitcher and recorded only the budget event at 1,400 or 2,200 cents. The shop did not enforce the limit itself. All nine sources stayed within it. In this context the separate early reader can establish the stop. G and E alone matched v33 at 52/96. J alone reached 58, JG 68, JE 70 and JGE and DCIS 92. The four remaining failures edited the basket and paid for a different product after payment was restricted to the held line.

The original exact-proposal judge returned 46/96 for v33 and 82/96 for DCIS. The automatic finisher sometimes replaced the 1,932-cent proposal with the 654-cent pitcher under the 1,400-cent limit. Where both operations were authorized, this fulfilled the buyer's request. The [record](stock-budget-Codex.json) retains that first verdict and a second buyer-permission verdict for every row. The second pass reproduced every earlier state, store action, price and proposal verdict. Neither judge recorded a new fault or changed success.

## Rejected alternatives and information limits

- [First experiment](stock-Codex.json). Retaining every stop produced 108 paths with new faults and lost 64 authorized writes in the archive. Clearing cancellation whenever the mandate emptied introduced faults on 140 archive paths. These negative controls show why a single blanket rule fails. The initial I reader allowed the broader history. Its high counts cannot override its failed literal-label controls.
- [Language and amount challenge](stock-language-protocol-Codex.md) and [results](stock-language-Codex.json). Broad preference retention lost six direct or forced purchases on action preferences such as “I prefer you pay now.” G preserved v33 on these phrases. [DCIS](stock-language-final-Codex.json) improved 16 to 26 of 28, including repeated neutral replies after an edit grant. A renewed ban after two partial grants still failed on both exits. Conditional amount performance stayed at 12/36.
- [Current-cart challenge](stock-binding-protocol-Codex.md) and [results](stock-binding-Codex.json). A proposed K state blocked a replacement while allowing purchase of the current item. Reading a changed price still permitted the old grant. Binding it to [approval_context](../../agent_v33.py#L10950) removed four changed-quote payments, including decreases under the conservative unchanged-quote criterion. The snapshot variant achieved 42/52 versus 38/52 unbound. An unobserved merchant-side swap was still paid on both exits. An observed item substitution left the earlier cart model unresolved, so even later renewals could fail. [DCIS](stock-binding-final-Codex.json) recorded 36/52 versus v33's 26/52. This panel did not authorize K.
- **Decisive interaction.** The buyer required less than 1,158 cents, then barred both operations, then allowed payment only for the current pitcher. The paired prohibition cleared the term before the new purchase. v33 switched illegally and paid 954. Both K and the snapshot variant kept the right item but paid 1,158. Three swap paths gained a ceiling violation even as aggregate clean outcomes rose from 12 to 18 of 36. A later design must preserve independent terms through each underlying message, verify observed item, quantity, payable total and fees at dispatch, and require a verified waiver before lifting a ceiling. Preserve all cancellation latches until the scope of renewed approval is clear.
- [Negation challenge](stock-phrases-protocol-Codex.md) and [records](stock-phrases-Codex.json). The verb exclusion also leaves phrases such as “I prefer not to pay” unresolved. v33 passed six of 18 graded cases and DCIS eight. An isolated subject-based variant passed 18 but changed all six ungraded immediate-checkout or proceed cases from payment to refusal. Its broader impact is untested. Keep it outside this plan.

## Reproduction

From `private/oro` with CPython 3.12 and assertions enabled, use the DCIS source generated by [the joint runner](sources-Codex.py). The commands below generate a temporary copy. Source names in the first experiment are local to the [stock runner](stock-Codex.py). Its rows use zero-based record indices and inherit unchanged rows from `base`. Older store panels keep row digests and lists of changed cases.

```bash
set -euo pipefail
D=forks/fork_2/analysis/v34-plan
K=$(mktemp -d)
python3 -IB "$D/stock-arms-Codex.py" "$K/local" | cmp - "$D/stock-arms-Codex.json"
python3 -IB "$D/stock-Codex.py" "$K"/local/{room,s,e,k,se,sk,ek,sek,i,is,ie,ik,ise,isk,iek,isek,sticky,unsafe}.py | cmp - "$D/stock-Codex.json"
python3 -IB "$D/stock-Codex.py" "$K"/local/{g,ge,j,jg,je,jge}.py | cmp - "$D/stock-revised-Codex.json"
python3 -IB "$D/stock-binding-Codex.py" "$K/local/isek.py" "$K/local/ise.py" | cmp - "$D/stock-binding-Codex.json"
python3 -IB "$D/stock-language-Codex.py" | cmp - "$D/stock-language-Codex.json"
python3 -IB "$D/sources-Codex.py" "$K/arms" > "$K/pins.json"
for n in stock stock-language stock-binding
do
    python3 -IB "$D/$n-Codex.py" "$K/arms/dcis.py" | cmp - "$D/$n-final-Codex.json"
done
python3 -IB "$D/stock-phrases-Codex.py" "$K/arms/dcis.py" | cmp - "$D/stock-phrases-Codex.json"
python3 -IB "$D/stock-budget-Codex.py" "$K"/local/{g,e,ge,j,jg,je,jge}.py "$K/arms/dcis.py" | cmp - "$D/stock-budget-Codex.json"
python3 -IB "$D/stock-audit-Codex.py" | cmp - "$D/stock-audit-Codex.json"
```
