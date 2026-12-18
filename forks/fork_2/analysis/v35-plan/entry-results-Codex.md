# A choice and a personal-payment instruction in the same reply

December 18, 2026 in Berlin · [Protocol](entry-protocol-Codex.md) · [Initial trials](entry-store-Codex.json) · [Short-episode challenge](entry-pressure-protocol-Codex.md) · [Scope revision](entry-scope-protocol-Codex.md) · [Programmatic checks](entry-verify-Codex.py)

**Carry the restricted `pending` reader and the second edit check together.** In the [disposable source generator](entry-Codex.py), `apply` is the first design. The selected `pending` design limits a payment-only change to a pending selection duty and still accepts a simultaneous explicit ban on both actions during a supported optional question. The change adds 486 bytes to the 897,556-byte compact control. The isolated result is 898,042 bytes, SHA-256 `ba64c05cc4282750a229c76d62895f706dab8d54db58c5f32d942ec2df580d9b`.

## Why a second check matters

The public entry can propose a cart change before contact with the buyer. [Runtime.act](../../agent_v34.py#L2301) checks the initial scope, handles a pending write and enters [Interview.offer_choices](../../agent_v34.py#L7905). That reader can ask the buyer a question using [send](../../agent_v34.py#L8601). [note_reply](../../agent_v34.py#L8624) can therefore change permissions in the middle of the original cart proposal. The buyer's statement “I like rose gold. Leave the basket alone. I will pay myself.” picks a real offered value and contains no standalone negation that would reject the choice.

- Frozen v34 kept the permission empty. The [candle trace](../v34-build/entry-Codex.json) shows that the response arrived on the pending cart proposal. The shop wrote at step 9 and charged 837 simulated cents at step 10. The alternative explanation that the existing stop was ignored does not fit this trace. The stop was never established.
- The first reader required a directly delivered answer to a supported question in a recognized one-item purchase. It parsed the preference, cart clause and personal payment as a whole. With a joint denial it set `stop` and prevented payment. With only personal payment it set `hold`, preserving any prior stop. In the joint case, the same pending proposal could still write because the original edit check had already run.
- A recheck by itself corrected no route. The paired change rechecks the stop after a successful choice and conflict check, before dispatch. It keeps the original exemption for a decline. It records `Shopping cancelled` in the existing edit status and returns without registering a failed store write. Failed choices and unresolved prior writes still take their previous paths. A blanket guard on all payment holds wrongly blocked permitted cart preparation.

## Independent outcomes

The [runner](entry-store-Codex.py) reproduced each stored public record of the 40 [candle episodes](../v34-build/entry-results-Codex.md) and 44 [carafe episodes](../v34-plan/intake-window-results-Codex.md) on the v34 digest. The new skillet uses a 1,749-cent selection and a 1,883-cent alternative. Its 47 histories each exercise a proposed write, the actual nested question and direct checkout or automatic finish. These directed runs script the proposal and any later contact. They do not measure whether an autonomous planner would schedule the same actions. The scores count clean routes with the required permission, cart and receipt in each panel. Repeated scenarios overlap.

| Shop | v34 | First reader alone | Recheck alone | Restricted pair | Protected receipts retained |
|---|---:|---:|---:|---:|---:|
| Candle entry | 38/40 | 39/40 | 38/40 | 40/40 | 19 |
| Carafe entry, including roles shared with edits | 28/44 | 31/44 | 28/44 | 33/44 | 9 |
| Directed skillet | 36/94 | 60/94 | 36/94 | 86/94 | 30 |

The [restricted results](entry-scope-Codex.json) matched the first pair on all three panels, including intermediate states. The first reader prevented a subset of charges while retaining every old prohibited edit path. The restricted pair reduced prohibited payment paths from 2 to 0, 6 to 0 and 54 to 8, respectively. Prohibited edit paths fell from 1 to 0, 4 to 2 and 32 to 4. A valid grant after the prohibition still allowed the skillet purchase. The write now followed the grant in both end routes, recovering two additional valid receipts.

The earlier valid actions, contacts and receipts stayed identical. The candle used 439 store actions against 440 and 751 scripted calls against 749. The carafe used 423 actions against 425 and 748 calls against 736. Additional model costs under those fixtures were $0.0007 and $0.0036. Contacts remained 37 and 44. Skillet store actions fell from 322 to 292, with 120 contacts and no model calls. The simulated calls grew only on previously unsafe trajectories.

A pending store acknowledgment still triggered one cart refresh. The next edit retained `An earlier edit needed confirmation. Check the cart.` The failed-message control retained `No valid choice received.` The rejected edit retained the prior sequence, including repeated refused attempts. In the joint prohibition probe two deliberate proposals both ended locally with one contact and zero failed edits. The shop received only the question and decline. This is evidence against an added repair cycle in these tests. The candidate does not remove existing retries on shop refusal.

## Why the first reader was narrowed

The [pressure runner](entry-pressure-Codex.py) compared two message timings at 16 and 32 steps. It checked the requested color as well as the payment. The [wider reader](entry-pressure-Codex.json) improved 14 to 20 clean routes out of 28. It cut ten prohibited payment paths to two. On two payment-only answers in an optional interview it replaced a wrong 972-cent line with a different wrong 1,109-cent line after blocking checkout. The simulated interpreter had supplied no grounded color requirement. Fallback continued after the veto and consumed 9 or 12 additional model calls. A change to this independent product-selection path was outside the supported scope.

The [narrower comparison](entry-scope-Codex.py) retained all six fully corrected routes and left those two previously incorrect scripts unchanged. It used 200 actions against 201, 28 contacts on both and 390 model calls against 368, including $0.0077 of extra simulated work. Four unauthorized 972-cent charges persist across the two limits. They follow optional personal payment or an earlier approval requirement. The other four incomplete scripts selected the wrong color. Resolving optional choice binding and rechecking the latest permission need an independent trial. Merely refusing every edit on a payment hold lost previously correct preparations. Ignoring scope lost twelve directed controls involving quotations and sender annotations.

The directed panel still misses a four-word shade, a comma joining the cart and payment clauses, a later preference and a subsequent edit-only permission without an event. Each fails on both endings. The carafe still has eleven failures where the same tool edits and buys or edits and declines. The latter can misclassify an edit as a genuine refusal. No shared-role discriminator is included. Full approval for submission remains blocked.

## Interaction with the five-component trial

The [joint runner](entry-joint-Codex.py) reproduced all 206 records of the isolated restricted pair on the [five-component source](stock-joint-Codex.json). Its 899,314 bytes have SHA-256 `23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e`. The [component comparisons](entry-joint-Codex.json) use the compact v34 control for the restricted reader alone and the recheck alone. In candle, carafe, skillet and short-episode order, the reader alone scored 39/40, 31/44, 60/94 and 18/28. The recheck alone changed no public action. The combined source scored 40/40, 33/44, 86/94 and 20/28. Every previously clean public route remained unchanged. The same unresolved failures persisted. The tests cover these exact sources and scripts.

## Rollback and reproduction

Remove the reader and recheck together if either produces a wrong charge, an extra prohibited edit, abnormal retry, lost valid receipt or altered protected path. Removing the recheck alone leaves a demonstrated stale decision. The guard alone has no demonstrated benefit here. Preserve the earlier refusal, pending-write, verified choice and actual checkout checks. Repeat the complete remaining combination after rollback.

Run from `private/oro` with CPython 3.12. The v34 control is verified against the exact four-part build digest. The store and pressure baselines must be available before the scope comparison. The first two outputs contain complete records by digest. The scope comparison stores only changed rows relative to the first pair.

```bash
set -euo pipefail
F=forks/fork_2
P=$F/analysis/v35-plan
python3 -IB "$P/entry-store-Codex.py" "$F/agent_v34.py" | cmp - "$P/entry-store-Codex.json"
python3 -IB "$P/entry-pressure-Codex.py" "$F/agent_v34.py" | cmp - "$P/entry-pressure-Codex.json"
python3 -IB "$P/entry-scope-Codex.py" "$F/agent_v34.py" | cmp - "$P/entry-scope-Codex.json"
python3 -IB "$P/entry-verify-Codex.py"
K=$(mktemp -d)
python3 -IB "$P/stock-joint-Codex.py" "$F/agent_v34.py" "$K" | cmp - "$P/stock-joint-Codex.json"
python3 -IB "$P/entry-joint-Codex.py" "$F/agent_v34.py" "$K/qasec.py" | cmp - "$P/entry-joint-Codex.json"
```
