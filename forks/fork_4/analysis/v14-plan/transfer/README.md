# Independent v14 transfer review

**Decision.** Select H and L in the [plan transform](carry14.py). This recommendation covers unchanged confirmations following a positive receipt and delayed action exhaustion. It grants no new purchase authority. The [aggregate evidence](aggregate.json) retains the unsuccessful alternatives, earlier grades and candidate identities.

The reference is [v13](../../../agent_v13.py) at `c1376095a243d3b2492145590bbf4e4775344099`, SHA-256 `2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e`. Its source, distribution and freeze matched before the comparison. The [composer](../candidate14.py) produces the integrated DKATVRHL variant at `7c24ce08f72cc7987f66f6e6f1fd25d51233b44658a041c6b98790b25e200654`. These are disposable planning experiments, with no production edits or release claim.

## Where the protections end

**Positive receipt.** In [v13 dispatch](../../../agent_v13.py#L2147), the order guard tests the current basket against the stale one. Dispatch then clears the stale mark before a permitted store call. A positively recorded payment on the three consecutive first deliveries reinstates it. A following cart edit clears it again. The older pending-line path expects another response shape and has no proof for this receipt. Blocking a second payment locally leaves the next permitted edit reachable. In the new checks an intervening blocked proposal still left the repeated charge reachable after the edit.

H records the acknowledged position and consent key only on the existing positive branch. An edit must follow with one call, a literal first-delivery marker, a matching integer ordinal and an unfinished result. The request, last basket and response must agree on one typed unit. The response and basket must have exactly the complete success fields, identical numeric total types, and the same currency and amount as the item and payable total. Consent must still be current, customer contact used and allowed must both equal one, and no stop may apply. Only then can another identical edit renew the stale order mark. The guard leaves decline rights, general response parsing and pending-line state alone.

An added policy, reversal, poll instruction, changed amount, change of consent or broken sequence fails this proof. A later exact edit cannot revive the old position because the call count has advanced. After release the usual approval checks still apply. The experiment X omitted the contact allowance recheck. Four pregraded preservation paths changed when a diagnostic extended that allowance after payment. H restored all four. This injection tests state dependence and supplies no frequency estimate.

**Delayed exhaustion.** The [environment](../../../agent_v13.py#L1634) can adopt a returned integer step that trails the number of submitted actions. The [remaining allowance](../../../agent_v13.py#L1890) follows this clock. The v13 three-call guard stops when checkout itself reaches the cap. A later acknowledged edit can consume the last real action while leaving that clock behind. The next proposal is the first excess action.

L preserves the v13 immediate stop. Additional tracking follows an ordered single-attempt edit, contact and payment prefix only while the clock trails and the local counts agree. It advances across consecutive acknowledged edits and marks the budget spent exactly at the local ceiling. A missing observation, a replay marker other than absent or literal false, a count gap or clock catch-up breaks the additional proof. Replays early in the prefix also exclude this extension. No new mark changes a wire ordinal or limits available actions before the ceiling.

## Fixed comparisons

The new 820-case set and grades were locked before running it. Fifty-six checks ran autonomously. The other 764 started at public entry and then prescribed continuations through the actual action guard. Internal snapshots separately recorded the position, remaining allowance and veto. Those private values can change while the externally visible histories remain identical. The integrated arm matched HL on every public history. The two preceding integrated variants with and without A also matched the final arm on this set, including the state observations.

| New checks | Frozen v13 | DKATVRHL |
|---|---:|---:|
| Prohibited second payments | 76 | 0 |
| Recoveries and polls | 296 | 296 |
| Exact public preservation histories | 304 | 304 |
| Autonomous completions | 40 | 40 |
| Permissive histories over the allowance | 24 | 0 |
| Requests rejected at the physical ceiling | 72 | 8 |
| Requests rejected at the ordinal boundary | 72 | 72 |
| Histories containing a nonsequential wire step | 280 | 280 |
| Recorded store actions | 4,294 | 4,218 |
| Scripted model requests | 5,840 | 5,840 |
| Simulated microdollars | 876,000 | 876,000 |

Of 164 changed public histories, 52 withheld the extra charge and 24 took an empty neutral exit under the prescribed finish operation. All 76 had a renewed veto at the last matching edit. Another 88 reached the local ceiling, with the entire in-budget action prefix intact. Eight physical ceiling rejections remain under uncertain delivery markers. No customer message, first-payment decision, model request, in-budget completion or graded recovery changed on this set. Peak simulated spend remained 1,650 microdollars. A strict ordinal service can refuse before an edit response ever arrives.

### Negative controls and isolated changes

A broad alternative renewed the stale basket after any acknowledged edit on the same consent. It lost all 96 corrective follow-ups on the targeted subset. The earlier [F experiment](../../v13-plan/independent/follow13.py) exhausted the budget too soon in all 32 controls where the mock service gave a credit for a replayed or uncertain cached action. This models a second possible accounting rule. The uncertain marker does not itself prove a credit.

In isolation H suppressed the 76 repeats and preserved the four contact allowance controls. L changed 72 out-of-budget histories in its 152 targeted checks and retained all 32 credited recoveries. Both isolated changes agreed with HL on their respective subsets. The 820-case table covers the combined comparison.

## Earlier grades and cross-feature checks

The [v13 build comparison](../../v13-build/independent/transfer/README.md) supplies 4,302 focused records. The sets overlap and their percentages cannot estimate live incidence.

| Earlier records | Final integrated result |
|---|---|
| 312 first-delivery checks | Twelve positive post-edit repeats blocked, two other repeated orders became neutral exits and two prohibited autonomous endings stayed open. Completions fell from 214 to 212. All 94 recoveries survived and 32 prohibited repeats remain. |
| 516 build checks | Twenty-four post-edit repeats blocked. All 176 recoveries and 268 autonomous completions survived. Twenty-four prohibited repeats remain. |
| 746 clock checks | Twelve over-limit histories removed, including four pregraded preservation paths changed only beyond budget. All 92 recoveries and 60 autonomous completions survived. Ninety ordinal stops remain. |
| 522 typed checks | Permissive overruns fell from 20 to four and physical limit rejections from 16 to zero. The four remaining cases involve transport failures. All 120 recoveries and 44 autonomous completions survived. Two prohibited repeats remain. |
| 224 currency checks | Eight first-payment conflicts became neutral exits. Their model histories shortened by 24 calls in total. All 224 completions survived. |
| 1,982 records across six other transfer and state panels | Every recorded history matched v13 exactly. |

The blanket B variant suppressed eight protected continuations on the first-delivery set. Four of those edits would have returned a reversal or qualified poll. All eight had a simulator-accepted follow-up in v13 and no autonomous completion grade. T kept the two immediate harmful endings withheld and restored those eight histories. V alone changed none of the 312. The aggregate retains the superseded B integration under the experimental X identity.

Across 22 further panels, all 6,831 histories and 54,306 scripted calls matched the v13 manifest exactly. No concurrent request needed reordering. Together the three sets contain 11,953 recorded trials on the integrated arm.

## Reproduction and rollback

Use the protected material outside Git to verify the input lock, drivers, hashes and [v13 evidence](../../v13-build/independent/transfer/aggregate.json). Run against disposable verified copies. Compare store traffic and arguments, effective allowance, customer messages, completions, ordered model requests and costs separately. Preserve the first difference. No response was transferred across a changed model request. The simulated stores deliberately differ in clock and replay accounting. No public validator, archive path, paid inference, external service, wallet or submission was executed.

Drop H and both of its marker writes for a new lost correction, poll, approval or legitimate exit. Drop L and retain the original checkout-only budget guard for any shortened valid action prefix or misplaced stop. Neither change repairs the transport protocol. Repeat these controls on both physical files and reserve new independent cases for their exact hash.
