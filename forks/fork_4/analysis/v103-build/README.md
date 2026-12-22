# fork_4 v103 local build and decision

22 December 2026 · [Revised contract](../v103-reassessment/decision.md) · [Replay](replay.md) · [Verification](out/verified.json) · [Source changes](out/edits.csv) · [Keyed comparison](out/ledger.csv.xz)

**Local archive only. Release stays on hold.** The 16 main panels preserve all 1,218 previously supported orders. The two additional panels preserve all 144. Three previously unsupported transmissions persist on the extra panels. The wider review also reproduces unknown product evidence, ambiguous reply handling and stale decisions. No live evaluation, submission or remote action took place.

## Scope and identity

Start with v102 at `9988e4f09a9a236132ded74baea2993e556e3a6b`, 899,969 bytes, SHA-256 `a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f`. Source `12224f7d309f125b435245e35d27b84507d29298` produced a harmful three-line interaction. Keep it as a counterexample. Source `01155148b2da5855557d0142860e6d39924ba6b9` corrects the missing owner and checks the complete list. Final source and distribution are both 898,698 bytes, SHA-256 `9879171805dbeca15fe5c73e040236a91158f7d58301624b11b61f06c59b4d44`. The strict limit permits 1,301 more bytes. Only suite indentation beyond four spaces was shortened, protecting multiline strings and comparing complete syntax trees. The formatting-only control is 889,230 bytes. A discarded annotation-removal experiment matched 116 additional structures and never entered source. No executable packing, renamed features or altered comparison rules.

The [source](out/origin-source.json) and [distribution](out/origin-distribution.json) scans each compare 238 snapshots, 222 distinct hashes. Both report zero unexplained matches. The [first all-public check](out/gate.json) compares 548 artifacts. The independently computed second report becomes the [archive gate](../../dist/gate-v103.json). These are local checks only.

## Start with the request and follow the effects

| Stage | Source and shared state | Scope, risk and rollback |
| --- | --- | --- |
| Initialization | `agent_main → Runtime.__init__ → read_tools`, then all nine state initializers | Reject conflicting duplicate tool definitions before batching or dispatch. Identical definitions remain usable. Unrecognized operation semantics still need contract work. |
| Demand | `Loom.run → Request.read_request → read_items → merge_twins → needs_now` | Align a whole positive sequence of simple line-specific key/value clauses to the model draft. Retain the distinct quantified list and restore a missing trailing line. Preserve the existing strict pair marker. Keep kits, alternatives, edits and quoted wishes outside this repair. Roll back the literal repair separately from the list check. |
| Procedure | `read_request, bind_fits, message_evidence, approval_scope, order_key, act` | Keep cancellation and no-edit language distinct from cart preparation and a required fresh decision. Expand the quote scope to seller, offer and named attributes. A mismatch consumes authorization persistently. Only matching approval can reopen a required gate. Free-form procedure scope remains incomplete. |
| Store | `CatalogRows.absorb.walk → rows, full, unavailable, word_cache, unit_cache` | Exclude specific display and inverse flags from generic stock changes. Invalidate key and unit caches on changed existing details. The other fit, verdict, page and read caches have different keys. Retain these as independent findings. |
| Selection and draft | `cart_moves → HxDeadPage.act → HwLedger.act → Runtime.act → invalid_line` | Check supported increases before sending. Separate edit permissions from purchase permissions, quantities from deltas and single-owner hard facts from multi-line matching. Inspect each list entry first. Missing evidence, repeated identities in a batch and nonstandard cart verbs are still risky. |
| Amounts | `CartLines.basket_effect → cart_total → basket_ok` | Hold conflicting finals, recognizable foreign fee currencies and estimates. A later subtotal cannot replace the final. Severe ambiguity remains around nested money, decimal punctuation and mismatched product updates. |
| Finalization | `finish, bare_finish, act, basket_ok, _EnvLane.call` | Recheck named line coverage, quantity and sales restrictions separately. Mark a pending write before dispatch. A current, nonterminal, unreplayed, strictly typed rejection with no acceptance or charge and permission to retry reopens the same operation once. Charge uncertainty persists through reads, substitutions and failed actions. Blocking a duplicate does not establish a successful exit. |

## Comparative evidence

| Controlled input | v102 | v103 |
| --- | ---: | ---: |
| Supported order sends in 3,128 main visits | 1,218 | 1,270 |
| Unsupported sends in those visits | 330 | 0 |
| Ungraded sends in those visits | 334 | 334 |
| Held, including six labeled positive holds in v103 | 1,246 | 1,524 |
| Simulated model calls | 21,712 | 22,018 |
| Cart writes | 4,868 | 4,832 |
| Additional 384 visits, supported / unsupported / unknown / held | 144 / 36 / 36 / 168 | 144 / 3 / 36 / 201 |
| Additional calls / writes | 1,792 / 312 | 1,816 / 303 |
| Complete exact requirement matches | 20 / 40 | 40 / 40 |
| Correct independently labeled draft line counts | 32 / 48 | 48 / 48 |
| Repeated orders without a valid retry in 36 complete scripted episodes | 21 | 0 |
| Positive retry opportunities retained | 3 / 3 | 3 / 3 |
| Second sends in 176 separate envelope probes | 157 | 0 |
| Sends across intervening activity given an existing hold, stale snapshot or recorded payment | 23 | 0 |

All 18 paired physical groups closed under their simulated contracts. They contain no contacts. Their counts cannot establish customer-dialogue quality. [History](out/checkout-history.csv) includes valid retry receipts. The 176 [envelope probes](out/wire-orders.csv.xz) include an invitation to try again without typed no-charge evidence. The two tests have different denominators. [Authorization probes](out/authorization.csv) intercept a proposed call by raising before receipt. A second attempt therefore also tests the pending latch. The [fresh set](out/fresh.csv) uses 21 histories × three new product/currency pairs and records exact calls. All 63 pass on source and distribution. The [66 entry traces](out/front.csv) preserve the already-finished no-op and deliberately broken missing-response control, including its recorded exceptions. All inspected examples are development data.

The [transition accounting](out/movement.csv) explains the net 306 additional main calls. The 330 newly stopped orders use 644 extra proposals. The 52 recovered sends save 298 calls and other held visits save 40. Every previously supported and ungraded record in both groups is unchanged. The extra 24 calls in the two additional groups occur among newly stopped attempts. Treat this as a cost to reduce. The inherited six timing probes passed on [source](out/time-source.json) and [distribution](out/time-distribution.json) in three alternating rounds per file. They cover local processing only. No dollar or race-score extrapolation is justified.

### Reject harmful combinations

[Arms](out/arms.json) · [Totals](out/totals.csv) · [Each panel](out/panel.csv) · [Exact changed fields](out/changes.jsonl.xz) · [Inventory per intervention](out/mapping.json)

P protects payment attempts, G binds approval, R recovers literal owners and D interprets explicit procedure text. S separates display changes and availability, B checks sale restrictions and C checks positive cart changes. A adds duplicate tool and outstanding edit checks. J adds title and price checks, M separates money roles, K refreshes the two local caches, H extends directions and quantities, F checks missing price and estimates. N binds the entire explicitly enumerated list. The titles are experimental labels only. The replay defines each transformation precisely.

* B alone removes 290 unsupported sends at 580 additional proposals. S alone recovers 52 supported sends but leaves 322 unsupported. C alone removes 16 writes while leaving all 330 unsupported sends. One decision cannot stand in for all three.
* PGRDSBC leaves 20 unsupported sends and creates none. Adding J appears to tighten the guard yet introduces 12. The first wrong state is `merge_twins` collapsing three products on one shelf. With the new title check the next edit fails. A partial cart can look complete to the old order check. The first committed candidate still has these 12 exposures. N keeps the three owners and independently demands complete cart coverage. The final paired comparison removes all 12 and preserves supported sends. Removing only the final check would reopen the same risk.
* A preliminary broader approval experiment referenced a local before assignment on non-approval messages. That run was discarded, the check was reordered, then the wire and intervention tests were repeated. The earliest unpaired profiling pass could not compare several historic groups and two instrumented loaders changed the compiled source location. The paired pass uses the verified candidate filename as a secondary identity and reruns the affected groups. No incomplete group contributes to acceptance.

### Trace coverage and remaining limits

[Definitions and paths](out/flow.csv.xz) · [Class order](out/classes.csv) · [Method selection](out/dispatch.csv) · [Calls](out/call-sites.csv.xz) · [Scope](out/trial-scopes.csv.xz) · [Symbols](out/trial-symbols.csv.xz) · [Sites](out/trial-sites.csv.xz) · [Bindings](out/bindings.csv.xz) · [Fields](out/ownership.csv.xz) · [Accesses](out/access.csv.xz) · [Execution](out/exercised.csv.xz)

The physical file has 16,880 lines, 80 classes, 1,443 function definitions, 50 overridden method names, 2,376 lexical scopes, 32,305 symbol entries and 112,152 source sites. The [scope](out/map-scopes.csv), [symbol](out/map-symbols.csv.xz) and [site](out/map-sites.csv.xz) maps account for both sides including nine removed sites. Thirteen changed definitions include a nested function and its enclosing method. 618 definitions were seen across the entry and paired profiles. 825 remain static-only. The 15,735 call sites include 10,375 without an explicit local target, including external calls and dynamic dispatch. A candidate route is not proof of execution. A fresh task does not instantiate every field. The 706 receiver records include properties and inferred aliases. The older alias and indirection columns are historical hints. The direct access file carries current locations.

The three additional unsupported transmissions use a decimal in the product name before a direct prohibition. Six supported substitutions remain held. Unsupported or unknown cart shapes, stale data and model-claim grounding still require work. A main panel with zero labeled unsupported transmissions cannot clear those risks.
