# fork_4 v95 · Two separately requested products

22 December 2026 · [Decision](../../update-plan-agent-v95-2026-12-22.md) · [Frozen source](../../agent_v95.py) · [Manifest](out/verified.json) · [Replay](replay.md) · [Line and variable map](../v95-race61/out/added-sites.csv)

Local archive only. Keep release on hold. Visits ran through the real entry point with synthetic inferences and simulated shop responses. No remote evaluation, qualification, payment or submission took place. A matching basket describes the observed order request under the fixture rules. It does not certify price optimality, compatibility, a charge or a justified exit.

## Identity and change

| Input | Revision or result |
| --- | --- |
| [v94 control](../../agent_v94.py) | `3ac2223566a6057f211d1305d06586f794230d3a` · 899,923 bytes · `22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da` |
| [Race 61 decision](../v95-race61/out/verified.json) | `049a9c83b2f47c7ac05df92ff05c95b19a5fe1af` · Z |
| [Working source](../../agent.py) | `7801f11b85c864dd8ab527e916bb8464d78cc4d9` · 899,583 bytes · `e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603` |
| [Distribution](../../dist/agent.py) | Same bytes. 416 more bytes fit below 900,000. [Source](out/origin-source.json), [distribution](out/origin-distribution.json), [build](out/gate.json) and [freeze](../../dist/gate-v95.json) are separate checks. Source covered 229 paths and distribution covered 230. The extra path was the newly archived fork_2 v111, already present under its working and distribution names. Both scans covered the same 214 distinct hashes without unexplained matches. |

The change removes 1,703 eligible spaces. The generator verifies the syntax and the executable code of the spacing control including constants, closures and exceptions. The two behavioral edits are coupled. [Request.merge_twins](../../agent_v95.py#L2612) checks the complete direct two-product clause when it would collapse the second item. It keeps both objects and records `separate_pair` only on that instance. [Runtime.act](../../agent_v95.py#L1982) checks the active basket at an actual order. Each numbered item needs exactly one unused matching identifier. Title, quantity, stock, freshness, all active properties and agreement between the listing and any detail must hold. An extra identifier fails. Passing this check continues through the old consent, basket, price, procedure and payment rules. Other requests, removals and exits keep their original dispatch policy.

The [physical replay](out/selection.json) reproduces the [entire inventory](../v95-race61/out/inventory.json) independently on each path. The [site](../v95-race61/out/compare-sites.csv.xz), [symbol](../v95-race61/out/compare-symbols.csv.xz) and [scope](../v95-race61/out/compare-scopes.csv) joins retain 110,831, 31,990 and 2,354 old entries, adding 226, 56 and 5 respectively. The 80 classes and 1,441 named definitions remain. The added nested scopes belong to the two changed methods. The [source](out/steps-source.csv.xz) and [distribution](out/steps-distribution.csv.xz) line traces each record 4,129 events, covering all 15 inserted lines. The order of set iteration can differ. Scenario, scope and line counts and [visible paths](out/probe.json) match. The probe injects changed state just before order for quantity, extra row, detail conflict, stale, truncated and affirmative property controls. Its branch evidence supplements the end-to-end panels.

## Per-path results

| Offline visits | Matching requests v94 → v95 | Wrong requests v94 → v95 | v95 held | Edits each | Model calls v94 → v95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [160 original](../v95-race61/out/coherent-visits.csv) | 92 → 128 | 24 → 0 | 32 | 208 | 1,208 → 1,168 |
| [88 changed requirements](../v95-race61/out/coherent-stress.csv) | 0 → 36 | 24 → 0 | 52 | 136 | 872 → 736 |
| [96 changed stores](../v95-race61/out/coherent-shops.csv) | 0 → 20 | 0 → 0 | 76 | 192 | 1,152 → 896 |
| [192 fresh](out/outcomes.csv) | 48 → 72 | 36 → 0 | 120 | 300 | 1,800 → 1,660 |

All 536 visits closed on each path without customer contact. The same 852 cart writes occurred on each version. The 32 original holds split equally between early checkout and missing listings. The 52 stress holds include four occurrences of each of the 13 failing case and shape combinations. The 76 changed-store holds include nested structures, contrary evidence, switched names, stock and freshness. A hold is counted even when withholding is appropriate. The [fresh trace](out/fresh.csv.xz) keeps first-read objects, mapping, per-action inputs, rows, cart, active needs, links, blocked reasons, actual calls, responses and prompt hashes. It covers four new products and partners, different tools, currencies and order wording, reversed results, short budgets and early requests. All 48 duplicate, alternative and revocation controls preserve a basket. For the other 144 visits the marker was present in every case. The remaining 120 holds include 16 with a harmless nested property and eight premature orders on otherwise valid pairs. These fixtures became development data on inspection.

Both paths match [40 ownership cases](../v95-race61/out/coherent-preserve.csv), [684 proposal records](../v95-race61/out/coherent-proposal-summary.csv), [12 retained groups](../v95-race61/out/retained-Z.json) and [632 budget visits](../v95-race61/out/coherent-budget.json), including 28 reversed arrivals. The latter still include 364 unsupported transmissions, 32 uncertain and eight unfinished. They use a separate grading rule. The retained checks include earlier success and known-failure records. The verifier checks exact results against the selected trial. It makes no claim to have rerun every historical experiment.

## Remaining risk and rollback

Thirty-six second-line writes in the fresh panel already had a wrong title, a contrary property or zero stock. Thirty-six more had a boolean stock, a partial flag or a conflicting title key. The checkout block runs too late to prevent them. A retained compatibility edge alone proves no fit. An unextracted property is absent from `needs_now`. Nested facts, unfamiliar names, alternative quantities, conditional approval, budget suffixes, retries and later revisions all require independent evidence. The [eight dependency findings](../v95-race61/dependencies.md) remain applicable. Revert both behavioral changes together if a valid request is lost, a new unauthorized effect appears, or resources regress without explanation. The spacing-only control can be checked separately. No offline count estimates live latency, spend, qualifying score or main-race rank.
