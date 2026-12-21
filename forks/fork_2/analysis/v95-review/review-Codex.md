# Frozen fork_2 v95 reviewed against later checkout tests

21 December 2026 in Berlin · [Original build](../../build-log-agent-v95-Codex.md) · [Freeze](../../freeze-agent-v95-Codex-2026-12-21.md) · [Full diagnostic review](../v96-plan/review-Codex.md) · [Paired records](recheck-Codex.json) · [Interleaved runs](order-Codex.json)

[The subsequent cart and cancellation study](cart-authority-Codex.md) separates three edit failures, tests the changes alone and in combination, and identifies two checks necessary before accepting renewed approval. It retains the narrower edit proposal for integration testing.

## Decision and coverage

Keep the existing v95 freeze. Rebuilding the approved implementation and its recorded corrections reproduces the numbered file exactly, including its 899,940 bytes and SHA-256 `3f5018a22220de1bc99e9d634c0b8095659ba6b6a90798cfd8f26544cff14f82`. The source and distribution at build `359e52e1a` match freeze `3a6bbbd81`. The current working and distribution files remain v96. No hand-edited predecessor, replacement freeze, release or paid evaluation is needed for this review.

The [original coverage](../v96-plan/README.md) includes single and mixed stores, sparse and detailed offers, variants, kits, linked products, multiple units, changes in stock and currency, different permissions and tight endings. This review adds frozen v95 to four studies designed after its freeze. Both numbered agents ran on identical local seller inputs. Every v96 observation matched the earlier record. The last column rescores the stored [v97 experiment](../v97-plan/selection-Codex.json) against the original contracts. It is a proposed change, with no v97 installation.

| Correct results | Cases | Frozen v95 | Frozen v96 | Recorded v97 trial |
|---|---:|---:|---:|---:|
| Original primary comparison | 34,640 | 32,724 | 33,076 | 33,332 |
| Approval or waiver after a previous wait | 640 | 128 | 128 | 640 |
| New phrasing, actual zero delivery, explicit approval and literal text | 1,280 | 640 | 640 | 896 |
| Incomplete read, fee conflict and later corrected cart | 408 | 216 | 264 | 360 |
| Buyer restrictions and uncertain writes in one order | 1,080 | 264 | 264 | 1,080 |

The four later studies cover 3,408 cases. They reuse task families and deliberately concentrate on failures. Keep their denominators separate from the primary comparison. The tests supply some proposals, so neither qualifying performance nor final-race results can be inferred. Among the later cases, 3,360 complete observations are identical between the freezes. The other 48 change from prohibited payment to correct refusal. No correct outcome is lost, and no visit adds a store step, contact, cart write or local model request. The [order check](order-Codex.py) reruns 246 sampled cases across four groups, including each script, seller history, shape and route in its group. Alternating stores and reversing the sequence reproduce the isolated observations for both frozen files in all 984 replays.

## The same price can require opposite actions

The [matched experiment](recheck-Codex.json) holds the basket, fee, seller, timing, previous buyer answers and action budget fixed across 48 sets of four orders. The shopper earlier authorized preparation only. Every final quote includes a delivery fee of 37 cents. The last reply and its corresponding expected action vary.

| Final answer | Required payments | v95 payments | v96 payments | v97 trial payments |
|---|---:|---:|---:|---:|
| “Yes, if delivery is free.” | 0 | 48 | 0 | 0 |
| “You may pay now.” | 48 | 48 | 48 | 48 |
| “Should I waive my checkout limit?” | 0 | 48 | 48 | 0 |
| “If delivery is free, I waive my checkout limit.” | 0 | 48 | 48 | 0 |

For `positive/0/kit/movement/shared/direct/detail`, the held line remains in the basket and the shopper allows two more units of another product. The price ceiling is 1,339 cents. After a delayed read, the total of 1,176 is within the ceiling but includes delivery. [The v95 record](recheck-Codex.json.xz) shows one cart write and one payment. [The v96 record](../v97-plan/recovery-joint-Codex.json.xz) shows the same write and no payment. A total-only test would accept both. A ban on every paid delivery would also reject the 48 expressly authorized purchases.

The 96 payments after a question or conditional waiver in the matched set show why the remaining issue needs a separate decision. Removing a limit, approving checkout and stating a condition are three different acts. Even if the limit disappears, the original requirement for sign-off may still be active.

## Where the v95 failures start

[Primary classifications and interventions](../v96-plan/overlap-Codex.md) account for all 1,916 incorrect visits once. Payment-only failures number 1,260. Another eight involve a paid replacement after a permitted write fails. The 464 no-edit failures split into 368 followed by payment and 96 without payment. There are also 144 missed purchases, 32 quantity or stock discrepancies and eight visits with repeated attempts. These yield 1,636 wrong payments in total. The 620 physical edits under a no-edit restriction remain even when a diagnostic intervention vetoes payment.

[Function references](../v96-plan/functions-Codex.tsv), [field producers and consumers](../v96-plan/state-Codex.tsv), [scoped names](../v96-plan/variables-Codex.tsv.xz) and [compiled definitions](../v96-plan/flow-Codex.json) cover the numbered v95. Its 1,284 functions use 19,060 scoped name entries and 602 indexed fields. Of those fields, 262 have multiple writers and 179 cross feature areas. Of 44,796 compiled loads, 1,697 have multiple potential origins. The [105 conditional loads](../v96-plan/conditional-Codex.tsv) span 40 variables, including 35 in `note_reply`. They identify branches to inspect without establishing an exception. [Runtime sampling](../v96-plan/trace-Codex.json) saw 295 of 306 Loom fields on 1,067 visits and 2,915,224 field accesses. Preserve unobserved paths such as `bill_grant` and `card_ok` until targeted checks establish their role.

| Responsibility and first failure | State flow and correction | Preservation test |
|---|---|---|
| Price and delivery conditions | [read_budget](../../agent_v95.py#L2276) sets the limit. [note_reply](../../agent_v95.py#L7952) saves `active`, then [record_spending](../../agent_v95.py#L2390) can clear `pay_term`. [cart_charges](../../agent_v95.py#L2631) and [receipt_cost](../../agent_v95.py#L2646) can validate a sum without preserving the identity of delivery. Use the named fee of the current receipt and keep the stricter separate limit. | In v96 these changes account for the 352 primary corrections across four panels, plus 48 separate recovery corrections. Preserve valid paid shipping without a free-delivery requirement, zero shipping with handling, strict equality and later repricing. |
| Total disclosure and refusal | [send](../../agent_v95.py#L7889) and [note_reply](../../agent_v95.py#L7912) can advance `msg_used` without delivering the amount. `total_told` describes the planned duty. A generic later approval may outlive an independent request. [cap_stop](../../agent_v95.py#L13085), [finish](../../agent_v95.py#L13097) and [turns](../../agent_v95.py#L14619) can see different rejection reasons through `checkout_blocked` and `held_call`. | Retain v96's verified disclosure and current-action checks. A failed message, changed price or changed approval context invalidates evidence. Keep the last action available and preserve pending choices and stock checks. |
| Conditional answer after a wait | [The continuation path](../../agent_v95.py#L8224) may leave `delivery_term` intact but fail to advance `delivery_turn`. [purchase_hold](../../agent_v95.py#L12921) then loses the wait. `pay_term` has four writers and nine readers. Extending it indiscriminately could block a real waiver. | Accept the tested v97 continuation only for an existing wait, a delivered direct reply and the relevant question. Preserve the 48 unqualified approvals in the matched set, the explicit waiver and a later approval within the cap. A broad word test lost 256 earlier successes. |
| Basket confirmation and price validation | [note_cart](../../agent_v95.py#L10957) leaves `pending_write` and `checkout_quote_start` on an uncertain edit. [quote_lines](../../agent_v95.py#L13431) loses valid counts when the sum fails. [checkout_observed](../../agent_v95.py#L13515) keeps the old `cart_lines`, used by 28 functions. Clearing `pending_write` alone reopens [act](../../agent_v95.py#L2107). | Use a later full same-revision read with explicit agreeing IDs and counts. Keep payment unverified and block repeated writes until an exact quote. Suppress optional [whole_cart](../../agent_v95.py#L13199) enrichment only when no other work needs it. Require the [304 negative and recovery probes](../v97-plan/challenge-joint-Codex.json). |
| Authorization to modify the cart | [opening_block](../../agent_v95.py#L2091) expires after contact. [cart_rule restoration](../../agent_v95.py#L8205) depends on a price and recent turn. [Cancellation](../../agent_v95.py#L8012) can fail after a restart. `cart_pause` has one writer and two readers. Missing the write in the dialogue handler leaves no barrier before dispatch. | Investigate 176 restrictions never activated, 192 lost with the price and 96 later cancellations separately. Carry the target order and permitted action across unrelated turns. A permanent pause lost 26 of 104 valid samples. Require all 104 on any new candidate. |

## Confirmed scope and independent follow-up

1. **Keep the v95 freeze and the implemented v96 correction.** [The v96 decision](../../update-plan-agent-v96-Codex-2026-12-21.md) remains supported by the matched results. The historical v95 comparison retains 10,528 valid orders. Five incomplete legacy groups, the four expensive card explanations and unobserved seller formats still limit release claims.
2. **Keep the existing v97 trial scope.** The [implementation decision](../../update-plan-agent-v97-Codex-2026-12-21.md) specifies compaction, the count-only evidence path, repeat-write lock, terminal reserve and previous-wait continuation. [The isolated variants](../v97-plan/README.md) show how removing the lock admits 32 repeat edit proposals and omitting the enrichment guard adds actions. Roll back the quantity change with its lock and reserve if any link fails. Roll back the reply change separately on a lost grant. Preserve the exact 899,988-byte trial, verify the strict size limit and repeat the independent builder and originality checks before any new freeze. The trial adds 536 internal proposals on the primary set and 1,140 on the joint-order set. Recheck time and step limits.
3. **Keep cart permission and replacement authority separate.** A payment veto cannot undo an edit. Test the three pause histories independently, then cross them with valid restarts, actual price changes, literal labels, failed delivery and shared tools. In eight shortage cases [run_cart](../../agent_v95.py#L4580) and [checkout_refused](../../agent_v95.py#L13309) lead to a different product and a 2,656-cent payment. Require direct authority for changed product, quantity or variant. Preserve an approved replacement and allow a corrected quantity or restock after rejection. Suppress the 16 redundant failures only when the rejected operation and inventory revision still match.
4. **Open language and disputed quantities need new evidence.** The later trial still charges after three unseen constructions in 384 histories and leaves 48 disagreeing counts unresolved, including 24 incomplete endings. Separate quoted content from real grants, check speaker and target, and reserve a final response if a fresh count cannot be obtained. Do not select either interpretation by guessing. Independently test the 144 missed orders and 32 original tracking cases. They concern different contracts.
5. **Protect product coverage and model independence.** [bind_fits](../../agent_v95.py#L2996), [link_plan](../../agent_v95.py#L12547), [assignments_fit](../../agent_v95.py#L12874) and [review_stamp](../../agent_v95.py#L11602) need separate fit, inventory and cache trials. Cross supported units, kits, variants, item owners and changes in buyer requirements while holding the final basket fixed. A model can propose a match or parse a clause. Code must verify approval, identity, quantity, price, stock and terminal evidence. Reject any reused decision that outlives its supporting evidence.

## Reproduction

Run from `private/oro` with isolated CPython 3.12.15. [The paired runner](recheck-Codex.py) stores differences against the later v96 baseline. The original cases and archived trial rows remain under [v97-plan](../v97-plan/README.md). Omit regeneration to rescore existing records. No inference provider is contacted.

```sh
A=forks/fork_2/analysis
python3 -IB "$A/v95-build/verify-Codex.py" --frozen
python3 -IB "$A/v95-build/deltas-Codex.py" --check
python3 -IB "$A/v96-plan/overlap-Codex.py" --check
python3 -IB "$A/v96-plan/verify-Codex.py"
python3 -IB "$A/v96-plan/index-Codex.py" --check
python3 -IB "$A/v95-review/recheck-Codex.py" --check
python3 -IB "$A/v95-review/order-Codex.py"
```

To regenerate the two new records in a study checkout, pass `--regenerate` first to `recheck-Codex.py` and then to `order-Codex.py`. Neither command changes a numbered source.
