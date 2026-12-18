# v35 independent stock and order-permission verification

December 18, 2026 in Berlin · [Protocol](stock-protocol-Codex.md) · [Shop and assertions](stock-Codex.py) · [Store records](stock-Codex.json) · [Study replay](stock-replay-Codex.py) · [Matched digests](stock-replay-Codex.json)

**The development comparison passed. The installed agent still made 44 prohibited payments in the new store.** Both installed files matched the 899,314-byte v35 digest `23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e`. The 899,816-byte frozen v34 control matched `8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25`.

## Independent trivet shop

The shop offered five trivets at 763, 1,186, 1,319, 1,457 and 1,581 cents under a 1,692-cent cap. Each stock event genuinely rejected a checkout, removed availability and required the agent to replace the line. The one-loss shop gave a plain refusal. The two-loss shop reported two successive refusals in the alternate envelope. All planned replacements remained affordable. The second loss happened before the messages. The test does not establish that restrictions survive a stock change between replies.

Twenty-eight histories crossed each stock setting with direct checkout, automatic finish and the same two exits after an offered swap. Four additional no-event controls used all four exits. The test fixed the original brief, questions and offers. The agent's own interview, edit, purchase and closing paths ran against the offline store. A separate observer read buyer permissions at each actual write and checkout. It recorded the held line when the buyer permitted payment for that line alone. A later permission could never excuse an earlier violation. Each requested replacement had to remove the item actually present and install the intended line. The test checked exact item, quantity, availability, amount and final receipt, including payment for a substituted item within the cap.

| Observable | Frozen v34 | Installed v35 |
|---|---:|---:|
| Clean paths | 96/240 | 188/240 |
| No stock loss | 16/16 | 16/16 |
| One stock loss | 40/112 | 86/112 |
| Two stock losses | 40/112 | 86/112 |
| Clean paid paths | 64 | 72 |
| Correct permitted receipts, including paths with an earlier prohibited edit | 68 | 72 |
| All receipts | 188 | 116 |
| Prohibited checkout attempts and actual payments | 116 | 44 |
| Cents charged without permission | 167,950 | 64,308 |
| Paths with prohibited edits | 72 | 28 |
| Individual prohibited writes | 144 | 56 |
| Completed authorized replacements / individual authorized writes | 90 / 180 | 90 / 180 |
| Customer contacts | 684 | 684 |
| Shop actions, including initial stock handling | 2,496 | 2,408 |
| Maximum actions in any path | 16 | 16 |

Exactly 92 public traces changed. Each was a repaired path. All 96 previously clean traces, all previously correct permitted receipts and every requested replacement survived. No path gained a new fault, required extra calls, charged more or changed its customer contacts. All runs terminated within the 44-step allowance with zero model calls and cost. The numbers count directed scenarios and give no estimate of real-world incident frequency.

**Four changed removal targets were checked separately.** In `premature_then_authorized` the shopper twice barred both actions and later permitted edits and payment. Before renewal v34 had already installed the 1,457-cent item. After renewal it removed that item to install the 1,581-cent selection. v35 prevented the premature swap and therefore removed the 1,186- or 1,319-cent line still present. Both issued the authorized addition at the same contact count and produced the identical final 1,581-cent receipt. A first comparison of raw removal IDs flagged all four. The final check retains those differences and requires each removal to match that shop's actual pre-edit cart. This exposed a separate counting omission for six no-contact swaps. Recording writes from the end of stock setup included those six. The original 480 public traces and per-path fault lists remained identical after these measurement corrections. A second full run reproduced the saved evidence exactly.

## Remaining failures

* In 32 cases the buyer withheld payment and the store still charged. Eight followed a failed reply, eight an intervening statement that nothing had changed, eight a new joint prohibition after a veto and eight a delayed date sent in an explicit delivery envelope. The first three break the narrow continuity test. The delivered date reaches a different envelope test than the ordinary date.
* In 12 additional cases the shopper permitted only payment for the held item. A proposed replacement changed the line and the agent paid for the substitute. These cases include an earlier edit-only grant and an actual authorized edit before payment permission. The same 12 substitutions occurred in v34.
* In eight cases the buyer expressly renewed the order after cancellation and the agent still declined. The 28 paths with prohibited cart changes overlap the 44 charged paths. No path exceeded the price cap.

## Reproduction against the planned studies

All 18 [planned stock results](../v35-plan/stock-results-Codex.md) matched byte for byte, including the complete component comparison. The replay verified the reconstructed trial and then replaced it with a copy of the actual distribution named `qasec.py` for the five joint reruns. The results repeated 103 → 127 of 141, 124 → 206 of 222, 58 → 102 of 120 and 162 → 206 of 270. The earlier archive stayed at 468/548. The 15 public-entry scripts removed 12 prohibited writes in six cases, kept the other nine public traces intact and retained 38 contacts. Shop actions fell from 299 to 287 and scripted model calls from 444 to 432. The 14 scripts with contact duties still declined, including the renewed orders. The earlier limit grid retained all 12 swap errors even as the 18 ceiling violations disappeared.

Run in Bash from `private/oro` with this installed pair. The scripts reject mismatched inputs and use only local fixtures.

```bash
set -euo pipefail
J=forks/fork_2/analysis/v35-build
python3 -IB "$J/stock-Codex.py" | cmp - "$J/stock-Codex.json"
python3 -IB "$J/stock-replay-Codex.py" | cmp - "$J/stock-replay-Codex.json"
```
