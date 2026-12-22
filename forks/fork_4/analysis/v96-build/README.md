# fork_4 v96 · Reject explicit purchase prohibitions

22 December 2026 · [Decision](../../update-plan-agent-v96-2026-12-22.md) · [Frozen source](../../agent_v96.py) · [Build proof](out/verified.json) · [Commands](replay.md) · [Physical checks](out/physical.json)

Local archive, release on hold. The tests used the agent entry point, synthetic model outputs and simulated store responses. The figures count transmitted requests, with no observation of a real payment. The simulation changes its answer based on the new action. It never continues a recorded online transcript past a difference.

## Identity and scope

| Stage | Record |
| --- | --- |
| Frozen v95 | [`9b3407fcb50eaefe000020d68b6db2f023ce0c82`](../../agent_v95.json) · 899,583 bytes · `e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603` |
| Selected X | [`9bc882af45d984e03dbf2b937317fe8dcc547909`](../v96-plan/out/verified.json) |
| v96 working file | `547b18ae48a1aee436e6608dee686034c4e75053` · 899,810 bytes · `69baa6f65ae2c877a3ce9ca05f31f0fac9e89dfd45cd3bbb202066be7e56bb76` |
| Distribution | Same bytes. 189 usable bytes below the 900,000-byte ceiling. [Source](out/origin-source.json), [distribution](out/origin-distribution.json), [build](out/gate.json) and [freeze](../../dist/gate-v96.json) reports were produced separately. |

[Runtime.act](../../agent_v96.py#L1989) has one new predicate on the existing two-product path. The row first has to be flat, unambiguous and consistent with its detail. The added generator reads `k,v` from the same `d.items()`. It uses [_words](../../agent_v96.py#L661) to normalize exact permission names. Boolean False and text no or false skip the row. The neighboring `_spelled` check has already normalized the same keys. Numeric zero does not equal a Boolean in this test. No values are coerced into permission. Skipping a row leaves `choices` and `left` intact. A unique remaining match is still required. A later observation may change the next verdict. There is no new approval, retry, cart edit, configuration or prompt.

The two physical scans reproduce the entire [inventory](../v96-plan/out/X-inventory.json), including the [21 new sites](../v96-plan/out/X-added-sites.csv). All 111,057 previous sites, 32,046 symbol records and 2,359 code objects are mapped. The new totals are 111,078, 32,054 and 2,360. There is one extra generator, eight more symbol records and no new named method or field. The [site](../v96-plan/out/X-compare-sites.csv.xz), [symbol](../v96-plan/out/X-compare-symbols.csv.xz) and [scope](../v96-plan/out/X-compare-scopes.csv.xz) comparisons refer to this hash. Membership constants and evaluation order are also bound by reconstructing the exact source line and byte identity.

## What reached the store

| Panel | Supported v95 → v96 | Unsupported v95 → v96 | Unknown each | v96 holds | Edits each | Model calls v95 → v96 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [168 status visits](../v96-plan/out/orders.csv.xz) | 48 → 48 | 88 → 24 | 24 | 72 | 336 | 1,224 → 1,352 |
| [176 other forms](../v96-plan/out/boundary.csv.xz) | 80 → 80 | 64 → 24 | 32 | 40 | 352 | 1,232 → 1,312 |
| [264 new visits](out/visits.csv) | 96 → 96 | 84 → 36 | 36 | 96 | 504 | 2,016 → 2,112 |

All 608 episodes closed on each path, with no contacts, 1,192 identical edit requests and 224 supported orders on each version. The 152 changed outcomes each used two more synthetic model calls and withheld one unsupported order. That cost is confined to changed cases. There are 84 remaining unsupported requests, 92 ungraded requests and 208 holds. Do not equate holding an order with a justified refusal. No live score, qualifying result or production cost is inferred.

The [new cases](out/new.csv.xz) vary four products and partners, currency, schema, which line is affected, ordering, a service distractor, short limits, changed flags, nested variants, duplicate keys and withdrawal of the second item. The last condition exercises cancellation of a line. Full cancellation requires separate tests. At least three simulated steps remained at closure. Compared with the pinned cases, these introduce alternatives including `purchaseAllowed`, `can be ordered` and `cannot_buy`. Each accounts for twelve unsupported transmissions. The earlier cases also leave the separate semantics of `available`, `in_stock` and `is_current` open.

[Fourteen traces](out/probe.json) link the actual model proposals and action boundary to the [working file](out/steps-source.json.xz) and [distribution](out/steps-distribution.json.xz). The traces record each generator input, the current step, remaining room, active marker, choice candidates and cart identifiers at relevant source lines. The order of set traversal can vary. The visible actions and line counts match. A corrected listing restores a purchase. A newly withdrawn permission suppresses it. Zero and an unfamiliar negative key still pass through the old logic. The duplicate-key and withdrawal cases follow different paths through the separate-product check.

## Preservation and limits

The [physical comparison records and additional traces](out/physical.json) reference the hashed selected outputs. They preserve the old 40 ownership, 684 acquisition, 344 pair and 632 budget records, [12 retained groups](../v96-plan/out/retained-X.json), [192 earlier new-store visits](../v96-plan/out/paired-X.csv.xz) and [72 later corrections](../v96-plan/out/recovery-X.csv.xz). Approval, fees, payment history and integrity are checked under their archived assumptions. The old budget and payment failures remain. Testing these groups does not certify unseen stores, unrestricted inference or all task formats.

If a confirmed legal order, authorized correction, required contact or ending opportunity is lost, remove the one added predicate, restore the pinned v95 decision and recheck all consequences. Preserve the two-owner proof. Do not use the pair result as global availability evidence. No paid evaluation, qualification or submission took place.
