# When the cart sits inside a response

December 17, 2026 · [Offline store and tests](check.py) · [Results and sample calls](results.json)

**Resolve the scope of the whole receipt before deciding whether a quote exists.** In this public mock, adding only a tracking ID beside a valid cart prevents a $9 order. Removing a redundant total can cause the same reader to send a $9.02 order under a $9 cap. A fix that discards outer fields also loses real restrictions.

## Paired observations

The test starts with two selected mugs and a confirmed cart. It crosses 98 deliberately chosen responses or sequences with direct purchase, a proposed tool batch and native finish. Each row below counts each case once. All three routes agreed on dispatch and the terms observed at the payment call. Each of four arms ran 294 routes.

| Reader | Eligible purchases sent / 29 | Also had the right payable / 29 | Prohibited purchases sent / 69 |
|---|---:|---:|---:|
| Pinned v9 | 29 | 23 | 59 |
| Pinned v13 | 16 | 14 | 12 |
| V13 with only the inner cart | 28 | 28 | 11 |
| V13 with the declared outer terms retained | 29 | 29 | 0 |

V13 suppressed 51 prohibited purchases that v9 sent and introduced four others. Nine of its 13 lost eligible purchases had the right v9 payable. V9 skips first-order bill validation before a refusal at lines 9256–61. Its zero in the full-terms column in JSON reflects the absence of a recorded receipt revision. The comparison of amounts uses the actual dispatch boundary, even when the earlier preview differed.

## What changed the decision

- **Presence of a total.** V13 unwraps only a single dictionary child at lines 9494–96. With a sibling, the line table is no longer at the level inspected at 9523–26. A nested total still triggers billing. Direct traces for 11 lost first orders returned at 9575 because the quantity reader saw lines that the price reader missed. Two unchanged approved orders returned at 9569 because the new cart ID and revision were also inside the wrapper. An incomplete invoice blocks payment at 9853–65.
- **Unit price alone.** With no separate charge or total, the nested line price, currency and validity flags can all escape detection. All 12 prohibited v13 dispatches returned at 9549. Eight first orders used the catalog despite a higher price, stale evidence, a nonbinding receipt or foreign currency. Four more kept an approved revision 3 after a higher or stale revision 4. In the higher-price pair, $9.02 still fits the $10 cap. The one available message had approved $9. The old signature still agrees with the old receipt at 8380–87 and 8490–98.
- **A second source of terms.** Discarding outer fields loses one valid order with an external fee and permits 11 prohibited purchases, including conflicting totals, a second cart, pending fees and a stale flag. The diagnostic renderer keeps outer terms, reconciles equal typed duplicates and marks conflicts unresolved. It changes only the input to the existing bill reader in memory. Every other reader receives the original store response. It has no budget, verdict or case identifier. Its two field paths are specific to this declared mock contract.

## Proposed guard

For a future change, locate a unique, documented cart and apply relevant evidence along its path before testing for a bill. Retain the newest observed revision even on a failed parse. Keep quantity, ownership, price, approval and dispatch tied to that same evidence. Withhold on ambiguity. Preserve price-only stores that never promise a quote. Test independently renamed containers, newer invalid then older valid quotes, multiple SKUs and cart writes before extending the rule.

Require all 29 positive cases with the expected amount, fee, revision and approval on every route, and zero prohibited purchases. The diagnostic renderer met those checks with no extra cart reads or scripted requests on any paired route, at most four store steps and one message. No production reader was built. These fixtures leave search, checkout refusals, authority to decline, autonomous model behavior, spend and the frequency or source of losses on other tests unmeasured.

## Reproduce

From the workspace root with Python 3.12 and the original local checkouts in place, the reader verifies both source hashes. The mock accepts only the four declared store operations. All model replies are scripted.

```bash
set -euo pipefail
D=private/oro/forks/fork_3/analysis/v13-review/receipts
python3 -IB "$D/check.py" | cmp - "$D/results.json"
```

For a future compatible checkout, append the checkout path and its SHA-256 to the Python command and omit the comparison pipe. The extra arm uses the supplied reader unchanged and exits nonzero on any unmet case. As a negative control the v13 pin produced 31 discrepancies, including missing or old revisions on otherwise eligible orders.
