# v36 finish selection and payment authority

December 18, 2026 · [Protocol](choice-protocol-Codex.md) · [Isolated comparisons](choice-trial-Codex.json) · [Joint comparison](choice-joint-Codex.json)

**Retain the explicit physical finish rule for a development build.** It corrected all 52 v35 bookend payment failures, including the four paths with prohibited cart edits. Two new shops still recorded 48 prohibited purchases. Two of these also changed a stopped basket. The trials used local stores, real agent methods and scripted model replies. They provide no paid or live score.

## Where the authority disappeared

All source links refer to the committed v35 bytes at `d16f1d28c9d1d0462890857347b73049369218ed`, SHA-256 `23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e`. The [state experiment](choice-cause-Codex.py) reproduced all 372 [bookend records](../v35-build/choice-Codex.json), including the eight ungraded observations, before changing any state.

1. [Interview.offer_choices](../../agent.py#L7908) identifies one owner, ranks fields, limits the display and snapshots the previous mandate and payment term. Only then does [send](../../agent.py#L8604) obtain a fresh answer. A reused answer takes a separate path without that snapshot.
2. [note_reply](../../agent.py#L8627) advances the contact counter. [record_spending](../../agent.py#L2590) can discard the payment tuple. The [mandate assignment](../../agent.py#L8677) can separately clear `hold` or `stop`. Neither operation has the final product match. The [replacement reader](../../agent.py#L8657) needs both an active tuple and an unbroken sequence of verified turns to interpret an explicit withdrawal with a new ceiling.
3. [The selection test](../../agent.py#L8011) binds both “Weathered slate.” and “Matte natural cork veneer, please.” to the right bookend. The first is outside the recognized treatment and color patterns. The second exceeds three words. [Restoration](../../agent.py#L8014) therefore misses both, while the product requirement is still installed. Each accounts for 26 prohibited payments, including two prohibited edit paths.
4. [run_cart](../../agent.py#L5017) rejects the cheaper wrong item. [Runtime.act](../../agent.py#L2301) then sees no edit stop on the correct pair. [purchase_hold](../../agent.py#L13805) checks the refreshed quote and independent budget, but the missing [conditional comparison](../../agent.py#L13839) leaves a charge possible. Direct checkout and [finish](../../agent.py#L13974) exhibit the same failure.

[Post-selection substitutions](choice-cause-Codex.json) on the 52 failing executions isolate three dependencies. They change only the indicated state after a real answer. They serve as diagnostics and have no place in the proposed source.

| Restored state | Correct / 52 | Remaining edit violations |
|---|---:|---:|
| Mandate alone | 8 | 0 |
| Monetary tuple alone | 20 | 4 |
| Verified turn alone | 0 | 4 |
| Mandate and tuple | 28 | 0 |
| Tuple and turn | 44 | 4 |
| All three | 52 | 0 |

All 52 public traces with the complete substitution matched the isolated candidate. Twenty-four needed the turn chain for a later replacement. In `long/replace/2120/less than/2089/direct` a 2,120-cent initial ceiling is followed by the finish choice and a new strict 2,089-cent ceiling. Both implementations see 2,125 fall to 2,089. Only the candidate retains the original tuple on turn one, installs the strict replacement on turn two and declines at equality.

## Change and limits

[The transformer](choice-Codex.py) adds one alternative inside the existing restoration predicate. Require a requested `finish` field, a fresh reply from the identified owner, a single matching value among the first four, and an exact response with optional preference wording, politeness and punctuation. The offered value must consist of a recognized treatment, an optional qualifier, a physical material and an optional surface layer. The closed vocabulary contains 16 treatments, four qualifiers, 13 materials and four layer terms. This branch neither parses a second sentence nor grants payment. Existing ordinals and other selection rules retain their own paths. No change to a reader, cart operation, budget, cancellation, comparator or approval writer is required.

The [layout-only control](baseline-Codex.py) has 897,475 bytes and identical observations. The change adds 470 bytes, yielding 897,945 bytes at `1035893641408405030651c117196b020dd020fdb639deb559f396efad3c05d5`. The [joint proposal](sources-Codex.py) has 899,916 bytes at `7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2`. Every repeated and new observation on this combined source matched the isolated candidate, including internal turn state, receipts and resource use.

## Independent tests

| Graded panel | v35 correct | Candidate correct | Valid receipts preserved | Prohibited payments | Prohibited edits | Actions |
|---|---:|---:|---:|---:|---:|---:|
| Bookend and notebook | 312/364 | 364/364 | 168 | 52 → 0 | 4 → 0 | 2,056 → 2,044 |
| [Clock and mirror](choice-shop-Codex.py) | 188/316 | 272/316 | 150 | 128 → 44 | 8 → 2 | 2,080 → 2,062 |
| [Vase via agent_main](choice-public-Codex.py) | 52/72 | 68/72 | 48 | 20 → 4 | 0 → 0 | 540 → 540 |
| Total | 552/752 | 704/752 | 366 | 200 → 48 | 12 → 2 | 4,676 → 4,646 |

Each previously correct public trace was preserved, with no new fault. Contacts remained 1,524. Direct shops had zero model requests. The vase used 940 versus 956 requests, adding one final scripted refusal to each of 16 corrected cases. The additional simulated cost was $0.0048. No other request increased. Counts include paired exits, two scripted action budgets and related examples. They cannot estimate frequency in production.

The clock and mirror share their two finishes in opposite display orders. Both cheaper, mismatched items are rejected before writes. In `wood/replace/2420/under/2387/direct` the 2,420-cent tuple survives turns one and two. The replacement on turn three is strict. The quote falls from 2,437 to 2,387 and checkout is refused. An inclusive replacement from a lower 2,361-cent cap permits the same total. Explicit approvals on either choice, successful and failed waivers, cancellation and later grants were tested. The initial prototype with only one catalog attribute had no proven candidates. A second neutral shape attribute made the products discoverable in every arm before comparisons began.

| Alternative | Bookend gains | Clock gains | Vase gains | Changed ungraded decisions |
|---|---:|---:|---:|---:|
| Physical rule limited to two or three words | 26 | 28 | 8 | 0 |
| Physical rule limited to four words | 26 | 4 | 8 | 0 |
| Both lengths | 52 | 84 | 16 | 0 |
| Extend treatment list and allow four words generally | 52 | 116 | 20 | 32 |
| Treat every exact label as evidence | 52 | 120 | 20 | 72 |

Fifty-two clock gains require both lengths. Restoring one owner's answer cannot recover a restriction already lost on the other. The wider alternatives change actual decisions on labels such as “Weathered all set” and “Metallic all set now”. Reject them under the diagnostic preservation rule. All 72 ungraded command-like paths still paid on v35 and the selected arm. Those payments remain risky whenever the shopper intended only a selection.

[The older oracle replay](choice-legacy-Codex.py) verified every observation against the v35 [offer panels](../v35-plan/choice-joint-Codex.json) and [two-owner data](../v35-plan/choice-owners-joint-Codex.json). These independent comparisons retained 1,270/1,434 graded paths, 654 valid receipts and 164 diagnostic observations, plus 104/104 two-owner paths and 56 valid receipts. They are separate from the table above.

## Remaining failures and rollback

The unsupported clock pair “Weathered spruce” and “Satin natural maple veneer” accounts for 28 prohibited payments, including both remaining edit paths. Four more per boundary occur on an earlier answer, an undisplayed fifth value, a material question and a color question. On the earlier path the initial contact already cleared the restriction before `offer_choices` reused it. Reinstating a historic mandate at reuse could overwrite an intervening release. “Distressed ash” accounts for four vase failures. Investigate verified question ownership and intervening grants before extending this scope. Avoid accepting arbitrary product labels as authority evidence.

Remove only the added predicate and replay the combination if any authorized receipt, prior refusal, ownership, cancellation, contact, diagnostic decision or protected resource count changes. The remaining failures preclude a safety claim.

Run from `private/oro` with CPython 3.12 and assertions enabled. [The trial runner](choice-trial-Codex.py) also accepts other temporary joint source files as positional arguments. Their observations must match the retained physical arm.

```bash
set -euo pipefail
U=forks/fork_2/analysis/v36-plan
K=$(mktemp -d)
python3 -IB "$U/choice-cause-Codex.py" | cmp - "$U/choice-cause-Codex.json"
python3 -IB "$U/choice-trial-Codex.py" | cmp - "$U/choice-trial-Codex.json"
python3 -IB "$U/sources-Codex.py" "$K/arms" > "$K/sources.json"
python3 -IB "$U/choice-trial-Codex.py" "$K/arms/qrsec.py" | cmp - "$U/choice-joint-Codex.json"
```
