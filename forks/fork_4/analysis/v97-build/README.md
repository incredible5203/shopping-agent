# fork_4 v97 · Purchase eligibility on separate products

22 December 2026 · [Authorized decision](../../update-plan-agent-v97-2026-12-22.md) · [Frozen source](../../agent_v97.py) · [Record](../../agent_v97.json) · [Reproduction](replay.md) · [Verified evidence](out/verified.json)

Local freeze only. Release stays on hold. The store, model and customer replies are simulated. The measurements count transmitted requests and completed simulations. They establish neither a charge nor an official race result. No paid evaluation, qualification or submission was run.

## Identity and implementation

- [Frozen v96](../../agent_v96.json) at `47cc3392053f57dd88d3f8276e0af68aab86e16c` has 899,810 bytes with SHA-256 `69baa6f65ae2c877a3ce9ca05f31f0fac9e89dfd45cd3bbb202066be7e56bb76`.
- [Selection AB](../v97-plan/out/verified.json) at `193c5efc610929eb002b156a7dedbb200f88fc73` and the working source at `4993503a7dc4d381b7064da32943e0ca43547bea` have the same 899,975-byte candidate with SHA-256 `55e768f47c2845201a6b4631f341b808ba2f05f071e3d42353829c5f886082e2`. The strict limit leaves 24 usable bytes.
- [Source](out/origin-source.json) and [distribution](out/origin-distribution.json) each passed the size and originality checks with 232 paths and 216 distinct peer hashes. Both [build](out/gate.json) and [freeze](../../dist/gate-v97.json) compare independently recomputed peer features. The distribution and archive match the source byte for byte.

[Runtime.act](../../agent_v97.py#L1989) has one changed line after flat shape, key collision and row/detail agreement. Within the `od and separate_pair` block, `d` belongs to one active cart identifier. The generator treats `can be ordered` and `purchase allowed` like the previous positive names. It skips that row on Boolean False or stripped, case-folded no or false. It also recognizes `cannot buy`, `can not buy` and `not for sale` with the reverse polarity, Boolean True or text yes or true. [_words](../../agent_v97.py#L661) normalizes whole names. A number, null or unknown token does not pass as a Boolean. This is a veto. The remaining candidates must still match quantity, name, stock, owner, live requirements and all existing checkout checks. No code change enables another contact, cart write or retry.

## Case-level comparison

[Per-path proof](out/physical.json) · [Old panel totals](../v97-plan/out/transitions.csv) · [Per-case differences](../v97-plan/out/changes.csv) · [New visits](out/visits.csv) · [Complete new traces](out/independent.csv.xz)

| Panel | Supported on both | Unsupported v96 → v97 | Unknown each | Holds v96 → v97 | Edits each | Model calls v96 → v97 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 168 original status cases | 48 | 24 → 24 | 24 | 72 → 72 | 336 | 1,352 → 1,352 |
| 176 alternative forms | 80 | 24 → 0 | 32 | 40 → 64 | 352 | 1,312 → 1,360 |
| 264 earlier visits | 96 | 36 → 0 | 36 | 96 → 132 | 504 | 2,112 → 2,184 |
| 360 prior challenge visits | 132 | 120 → 36 | 60 | 48 → 132 | 696 | 2,688 → 2,856 |
| 360 independent build visits | 132 | 156 → 60 | 36 | 36 → 132 | 660 | 2,400 → 2,592 |
| **1,328 visits** | **488** | **360 → 120** | **188** | **292 → 532** | **2,548** | **9,864 → 10,344** |

All episodes in this table close with zero customer contacts. All 2,548 edit requests agree. Each of the 240 changed visits ends with an exit in place of one unsupported order and consumes two extra synthetic model calls. All supported outcomes survive. An exit needs an independent justification. The 188 ungraded transmissions remain open. Other panels below have different purposes and are excluded from this sum.

The [independent panel](out/independent.json) uses relay sockets, pastry rings, barrel nuts and music stands with different partners, baskets, tool schemas, currencies, reversed shelves, unrelated services, sales channels, current and older signals, conflicting and nested records, changed answers, typed unknowns and deliberately incomplete briefs. There is no independent read tool. Of 120 three-step cases, 100 use the final step and 20 finish one step earlier. The raw visit preserves the model request digests, proposed and external actions, customer text, current binding and versions of both row maps. Each of `notOrderable`, `checkoutAllowed` and `isSellable` accounts for twelve remaining unsupported sends. The other 24 are split equally between one prohibited product on a single-item path and ignored cancellation. The three-product cases end without an order and do not establish complete ownership.

## State, preservation and limitations

[Full graph](out/graph.json) · [Function and scope ranges](out/links.csv) · [697 owner-qualified fields](out/fields.csv) · [Other possible owners](out/other-receivers.csv) · [Dispatch](out/dispatch.csv) · [Focused references](out/state.csv.xz)

Both physical inventories reproduce the [pinned comparison](../v97-plan/out/inventory.json). The [111,091 site records](../v97-plan/out/trial-sites.csv.xz) include 13 additions at the changed generator. The [32,054 symbol records](../v97-plan/out/trial-symbols.csv.xz) and [2,360 code objects](../v97-plan/out/trial-scopes.csv) reconcile without additions or removals. [Constant changes](../v97-plan/out/logic.json) are checked separately. All 1,441 named definitions and all current field sites are joined. The graph covers potential callers including 20 direct `needs_now` callers and 423 possible upstream functions. It does not prove which runtime alias or branch a future customer will exercise. [Source](out/source-events-AB.json.xz) and [distribution](out/distribution-events-AB.json.xz) recheck the selected branch on thirty traced inputs. The set traversal order may vary.

The [twelve retained groups](../v97-plan/out/retained-AB.json) and [preserved records](../v97-plan/out/checks-preserve.json) cover 40 ownership, 684 acquisition, 344 pair and 632 budget records. The 192 earlier store and 72 receipt correction visits, 176 non-pair visits, 96 cancellation controls, 96 Boolean transitions, 60 ownership probes, 180 clause, 120 alternative record and 80 combined cases retain the selected behavior. The five [remaining issue panels](../v97-plan/out/residual.json) and [cache mismatches](../v97-plan/out/cache-v96.csv) are retained failures. The old budget replay still contains 364 unsupported orders and eight unclosed visits. These are separate from the table. The first history loader referred to the v96 report. It was rebound to the actual v97 digests, physical originality reports and selected candidate. Only the successful full reruns count in the manifest.

Roll back only the changed predicate to the exact v96 line on any new unsupported action, lost legal request, changed edit or duty, incomplete visit or additional unexplained cost. Keep the two-owner proof. Do not treat this local freeze as evidence of general safety.
