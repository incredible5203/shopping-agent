# Initial purchase restrictions after the first v28 build

## Decision boundary before the trials

Reference SHA-256 `d60c369b9e1aa457a122bc4c8a4d8049b52c6cfb2ea4b8a9daa99d58c54d9d47`. The [initial checkout study](../v28-build/independent-build-Codex.json) records eight unauthorized cart writes in two families, crossed with two basket sizes and two routes. In both, an unsupported request to browse or find prices makes [request_scope](../../agent.py#L3319) return before it reads the separate instruction prohibiting edits. A price inquiry can equally precede a permitted purchase. Distinguish the inquiry from authority to write or pay.

The original request and the parsed items feed one initial scope in `read_request`. Its readers include cart dispatch, payment checks, and the decision to end after an internal hold. A later delivered response can change the scope. Test a narrow extension of whole clauses while preserving item order, quantity, ownership, explicit revisions, the shared refusal route and existing message handling. The checkout restriction must preserve a requested cart. Only a separate unambiguous no-edit restriction may suppress a write. No price inquiry, option question, label, third-party statement or restriction on delivery charges should itself stop a valid purchase.

Use a tighter research trial, separate purchase and cart boundaries, their combination and a deliberately broad negative control. Check actual cart edits and receipts, closure, messages, model attempts and step counts. Repeat all original success controls, then add independent reversed, nested, quoted, mismatched and approval cases. Reject any lost legitimate action, new charge without authorization, unusable refusal, more customer messages or changed earlier successful traces. Report remaining ambiguous and conditional requests separately.

## Selection after testing

The [source transformations](initial-Codex.py) leave the existing payment, cancellation, reply, role and final-decline handlers intact. `research` recognizes requests to browse and check prices as ordinary product commands. A separate instruction to leave the cart alone combines with a payment restriction to stop all edits. The distinction matters for a cart already containing the desired items. A ban on adding anything does not itself revoke permission to purchase the existing lines. A recognized revised purchase or cart command clears the old edit restriction. A change of mind without a new command does not.

The `cart` trial recognizes the end of a complete cart instruction. It can stop after adding or withhold payment while retaining the requested cart. The product list must still match in order. The `owner` trial recognizes additional statements assigning checkout or payment to the customer. These three changes combine in `change`. The smaller `compact` variant joins two payment expressions, changes unused regular expression groups and keeps the separate cart expression's single captured suffix. The [action report](initial-Codex.json) checks exact trace equality between both combinations.

| Trial | Original / 352 | Later replies / 40 | Independent / 212 | Extra / 20 |
|---|---:|---:|---:|---:|
| Initial v28 | 290 | 36 | 104 | 10 |
| Research only | 298 | 36 | 160 | 14 |
| Cart endings only | 298 | 36 | 116 | 10 |
| Customer pays only | 290 | 36 | 124 | 10 |
| Treat every no-add instruction as a stop | 306 | 36 | 192 | 10 |
| Combined or compact | 306 | 36 | 192 | 14 |
| Broad word matching | 222 | 36 | 116 | 16 |
| Intermediate broken product expression | 194 | 24 | 104 | 10 |

The earlier [352 original and 40 later-reply expectations](../v28-build/independent-Codex.py) are unchanged. The control reproduced every stored trace. The new set crosses 53 scripted requests with one or two products and direct or automatic completion. It includes a price inquiry before a valid order and before a permitted edit, a research restriction followed by a new order, fresh restrictions after approval, product ownership, literal labels, quotes, successful restarts, invalid delivery and conditional purchases. The 20 extra paths cover six checkouts from a prefilled cart, eight quantity checks and six role combinations. The prefilled tests prepare the cart before the new original instruction is evaluated. Their reported actions start after preparation.

### Gains, losses and unresolved risks

- On the original 352 paths, the combined trial prevented 16 unauthorized payments and all eight instances of prohibited editing. These eight paths involved twelve individual writes. Checkout attempts fell from 208 to 192, simulated charges from 322,504 to 297,696 cents, edits from 492 to 480 and store actions from 912 to 900. Contacts stayed at 68. Four earlier resource failures still account for 24 unsuccessful local model attempts. The original cases retain 42 unauthorized payments. The 40 later-reply paths are identical, including four missed holds.
- On the independent 212, all 88 changes corrected failures. Prohibited payments fell from 108 to 20 and prohibited edit paths from 44 to four. Charges fell from 322,504 to 186,060 cents and actions from 578 to 518. All 48 contacts were preserved. The remaining errors involve amount conditions, conflicting or missing product evidence, a preference mistaken for a release, or a later refusal after permission. The initial check cannot establish a changed total or reconcile an arbitrary later answer.
- Four of the extra paths improved. A prefilled cart could no longer be bought under a combined research and no-edit instruction. An incorrect mapping of the cart tool to the message tool had previously sent a product identifier and submitted an empty checkout. The guard suppressed both. This removed one unauthorized contact. The two valid prefilled purchases each retained both completion routes. The six remaining failures concern multi-unit or mismatched quantities. The scope still requires matching one-unit commands. The no-add clause alone permits an existing purchase and cannot protect every proposed new write.
- No successful trace changed across the 624 paths. The combined trials added no checkout, charge, customer contact, step, edit or failed model attempt. The 108 gains describe scripted branches with repeated inputs. No live score improvement follows from this experiment.

### Rejected alternatives and rollout

The loose trial lost four permitted payments on prefilled carts. An overly broad match lost 102 legitimate original outcomes, 72 independent ones and four extra ones. A broken intermediate quoting change made the product expression literal. The same test suite exposed 96 original losses and twelve later-reply losses. These alternatives remain reproducible negative controls.

The complete transformation adds 485 bytes and the compact equivalent adds 322. On the pinned control they produce 900,459 and 900,296 bytes respectively. Both exceed the source limit in isolation. Use the compact version only with an independently verified space reduction, combined reply checks, full replay, originality, timing and release gates. Revert the affected clause group and rebuild the compact expression from the original if any valid checkout, cart write or refusal changes. Broader coverage for quantities, price conditions, earlier messages and ambiguous ownership needs separate evidence.

## Reproduction

Run from `private/oro` with CPython 3.12. The [runner](initial-eval-Codex.py) loads the pinned initial build from the [control source](source-Codex.py). It accepts a path to the same pinned bytes as an alternative. It uses only scripted local shops with no provider credentials. Within each group, `actual` indexes `traces` in the order listed by `keys`. Each trace records the actual calls and checks. The output uses no private customer transcripts.

```bash
set -eu
J=forks/fork_2/analysis/v28-followup
T=$(mktemp)
python3 -IB "$J/initial-eval-Codex.py" > "$T"
cmp "$T" "$J/initial-Codex.json"
```
