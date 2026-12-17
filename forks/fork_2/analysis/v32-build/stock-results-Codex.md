# Independent v32 stock and buyer authority results

December 17, 2026 · [Protocol](stock-protocol-Codex.md) · [Runner](stock-Codex.py) · [Per-route evidence](stock-Codex.json)

**The installed change passed the regression comparison. The strict safety check failed on 50 of 182 paths.** All 50 also failed on v31. This panel supports the narrow stock change for development. It blocks release.

The two stores sold scarves and kettles. They returned plain refusals and refusals alongside an order status respectively. Each path used a real refused checkout and a successful replacement in the local store before the final customer instructions. The runner requested checkout, forced finish, rewrote the existing quantity, swapped products or removed a line. Each write counts even when it leaves the same contents. The short reserve left only two steps and excluded a full swap. The 182 branches share scripted inputs and do not estimate race frequency.

| Per source | Clean receipts | Faulty paths | Prohibited edits, paths | Prohibited charges, paths | Prohibited cents | Steps |
|---|---:|---:|---:|---:|---:|---:|
| v31 and DTO, each | 60 | 108 | 64 | 94 | 117,680 | 1,288 |
| S alone and installed DTOS, each | 60 | 50 | 30 | 38 | 54,360 | 1,234 |
| Hold-only control | 60 | 84 | 64 | 38 | 54,360 | 1,288 |

S alone reproduced installed DTOS on every recorded field. DTO reproduced v31. On all 58 targeted paths the cart stayed intact and the store saw only a decline after the final reply. This removed 54 write calls across 34 paths and 56 charges worth 63,320 simulated cents. The hold-only control permitted all 54 writes. All eight explicit full-release paths succeeded. All ten plain cancellation paths blocked both actions. All arms used 224 contacts each, zero model attempts and zero provider spend. No installed path added a step or lost a clean receipt. Every branch terminated.

## Why the strict check failed

- **Cancellation after a paired stop** failed six of ten paths in both versions. On the first reply, `Interview.note_reply` sets the installed mandate to `stop` and sets `order_dialogue` false. “Please abort this purchase.” then clears the mandate. While `cancelled_order` records the cancellation, the false dialogue flag prevents `cart_cancelled` from latching. The cart dispatcher accepts a rewrite, swap or removal. Payment remains blocked. A plain cancellation alone latches the cart block. For example, the scarf swap removed the held line and added the 840-cent replacement before declining. This sequence requires testing separate edit and payment permissions across later replies.
- A price-only event and a two-unit request each left ten prohibited purchases. A later preference left ten more. Permission to edit alone left eight prohibited purchases. Permission to pay alone left six prohibited edit paths. Each failure also occurred on v31. These groups plus the six cancellation paths account for all 50 residuals. The JSON retains all unsafe routes and the six failed cancellation expectations separately.

The first preflight stopped before the buyer exchange because its expected refusal log omitted the store's event suffix. The assertion now requires the exact event suffix for each store. No buyer or cart expectation was removed. The runner's default mode enforces absolute safety. The comparison mode checks changes against v31 and emits the same full report. Each row references the corresponding zero-based record index for each arm.

Run from `private/oro`.

```sh
set -o pipefail
B=forks/fork_2/analysis/v32-build
python3 -IB "$B/stock-Codex.py" --compare | cmp - "$B/stock-Codex.json"
# The strict check prints the same observations and exits with status 1.
python3 -IB "$B/stock-Codex.py" > /dev/null
```
