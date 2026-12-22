# Dependency audit of fork_4 v94 against the eight train findings

22 December 2026 · [Evidence and experiments](README.md) · [Decision](../../update-plan-agent-v95-2026-12-22.md) · [Common rule](../../../../AGENTS.md#trace-functions-and-variables-for-every-update) · [Reproduction](replay.md)

All eight risks have a corresponding mechanism in fork_4. Several are conditional on what the model supplied, on which method invoked a helper, or on which observation was last. A public outcome cannot identify a private intermediate variable.

## Scope, names and provenance

The comparison uses the [train path inventory](../../../fork_2/analysis/v111-plan/race61/paths-Codex.tsv) at `4ed615d02a29a1a3c0cadcbd81a8d6d09e684cc6`. The [name crosswalk](out/crosswalk.csv) maps 107/149 entries to at least one same-name definition. Forty-two have no same-name match. Matching names establish no behavioral equivalence. The following sections give the functional replacements, including mixins that intercept calls. The [focused method table](out/dependency-methods.csv) follows 248 definitions, [3,701 local bindings](out/dependency-locals.csv), [97 state variables](out/dependency-state.csv) and [2,281 access sites](out/dependency-sites.csv). These are overlapping subsets of the entire source.

| Whole-source view | What it establishes |
| --- | --- |
| [Version pins](out/inventory.json), [scope inventory](out/all-scopes.csv), [symbol operations](out/all-symbols.csv.xz) | 80 classes, 1,441 named function scopes, 2,354 code objects and 31,990 scope/symbol records. Symbol records also cover attribute names and references. The earlier [20,741 lexical bindings](../v94-build/out/bindings.csv) include 4,857 parameters, 435 cells and 949 closure entries. The counts measure different things. |
| [All sites](out/all-sites.csv.xz), [item and alias sites](out/item-sites.csv), [field ownership](../v95-plan/out/resolved.csv) | 110,831 syntax records include targets, assignments and their source expressions, indexed keys, defaults, calls, dictionary and keyword entries, mutations, result paths and dynamic lookups. Source lines and byte offsets disambiguate repeated expressions. The 696-field audit resolves known shared writers. A computed key still requires its runtime value. |
| [Dispatch](../v94-build/out/dispatch.csv), [observed calls](../v94-build/out/observed_calls.csv), [all function paths](../v95-plan/out/function-paths.csv) | 5,854 static dispatch entries and 1,325 observed caller/implementation pairs. The former includes references and properties. The latter is a lower bound from historical exercises. |
| [Scope match](out/compare-scopes.csv), [symbol match](out/compare-symbols.csv.xz), [site match](out/compare-sites.csv.xz) | Each old row maps to a unique new row by scope, mapped source location, operation and expression as applicable. Comprehension coordinates are normalized before matching. Old sites lost 0. Z adds five code objects, 56 symbol entries and 226 sites. |
| [Trial scopes](out/trial-scopes.csv), [trial symbols](out/trial-symbols.csv.xz), [trial sites](out/trial-sites.csv.xz), [added operations and test references](out/added-sites.csv) | Removing the inserted lines and parsing recovers v94's AST exactly. The trial changes only `Request.merge_twins` and `Runtime.act`. No source was renamed. The inventory includes inner scopes and statically unresolved operations. |

### How one missing field spreads

[Direct scopes](out/needs.csv) · [Transitive call graph](out/upstream.csv) · [Mutation sites](out/item-sites.csv)

With the same AST rule there are 42 direct `needs_now()` calling scopes in train v110 and 19 in each of v83 and v94. The reverse graph reaches 423 other scopes, including those 19, with 14 edges on the longest shortest path. This graph includes branches that cannot all execute in one visit. A further 64 v94 scopes read a same-named `musts`, `told` or `dropped` attribute without calling `needs_now`. Check each receiver. `SearchStore.told` tracks search calls, `CartFill.dropped` holds cart state, and `_HeNeedView` can be a temporary view. Conflating them with `Item.told` or `Item.dropped` produces a false mutation history.

[Request.needs_now](../../agent_v94.py#L2973) traverses the current item numbering and emits each string in `musts + told` whose exact spelling is absent from `dropped`. [_requested](../../agent_v94.py#L1610) repeats this logic for a single item. Changing just one accessor leaves the other path divergent.

| Reader group | All direct callers and consequence |
| --- | --- |
| State and constraints | `Runtime.live_needs`, `Request.need_codes`, `state_mark`, `price_cap` and `forbidden_values` affect summaries, rechecks, price filters and linked exclusions. |
| Catalog and search | `CatalogNotes.evidence`, `SearchRank.row_needs`, `unstated_need`, `near_need`, `SearchOpening.widen_singly`, `SearchQuery.value_words` and `floor_values` affect query expansion and filtering. |
| Fit and decision | `CartFit.page_rule_faults`, `Loom.same_stated`, `HrProof.hr_line_report`, `HrNotice.hr_snapshot`, `hr_recheckout`, `HxBelowFit.hx_below_fit` and `HrStated.hr_key_states` affect ranking, checking and reapproval. |

The lifecycle starts at [Item](../../agent_v94.py#L1083). `read_budget` can remove a redundant price, `join_pointer` replaces linked text, `set_aside` moves a need, `promote_wishes` strengthens one, and `HrBriefWords.hr_brief_words` rewrites an indexed entry. `CatalogNotes.change_needs`, `CartGate.amend`, `HeDropMap.he_drop_map`, `HrTidy.take_heard`, `hr_fresh_need`, `hr_take_changes` and `hr_regroup` append, restore, drop and rewrite values. An edit to one list can change both eligibility and the approval snapshot. Tests must compare the item number, active property, operator, value, source and revision before and after each mutation, including a paraphrase and a withdrawal.

## 1. Incomplete requirements and a second reading that can remove good information

[Reading experiment](out/reading.csv) · [First read](../../agent_v94.py#L2613) · [Items](../../agent_v94.py#L2580) · [Limits](../../agent_v94.py#L2542)

`ask_brief` gets a model brief and separately reads forbids. `reread_brief` checks missing items or buy role and duplicate normalized shelves. There is no equivalent general `brief_conflicts` check here. With a valid item and buy role, missing matte, an explicit but incorrect glossy, and steel with the finish omitted all used just the first brief on each of four products. Missing role and missing items recovered on a second proposal. A valid but weaker second proposal for a repeated shelf replaced the first one wholesale. The original owner and finish disappeared. A structured preference in `wishes` became a hard `musts` value in all four probes. The quoted-field path in `CartLines.field_terms` has narrower grammar and a separate store of named terms.

`read_items → items_of_brief → merge_twins → promote_wishes → bind_fits` can lose a line even with correct model output. In [one concrete pair](out/owners.csv) plug and cable share a shelf and quantity. Their non-overlapping properties do not conflict by exact key. The cable vanishes, and its size binds to the plug. The two-number `became` map now points to one number. `bind_fits` drops the self-edge, `lookups` can fall back to item one and `promote_wishes` sees a single item. Distinct names, same shelf and quantity also merged when one property used color and the other colour. Different quantities and opposing literal values preserved separation.

**Repair.** Reconcile each explicit source span against the proposed item before merging. Track hard, preferred, explicitly free, conditional, unresolved, revised and withdrawn independently. Preserve matched fields when a second proposal drops them. Treat new inconsistent facts as unresolved. Keep quoted examples, seller, money, authorization and deadlines out of this recovery. Preserve an explicit separate owner through the entire transaction. The tested Z subset and its remaining gates are in the plan.

## 2. Spending the opportunity to ask without obtaining an answer

[Dispatch](../../agent_v94.py#L7219) · [Completion](../../agent_v94.py#L7152) · [Wide questions](../../agent_v94.py#L12868) · [Follow-up](../../agent_v94.py#L15645) · [320 controlled transitions](out/interpreted.csv)

`plan_lanes → lanes_in_order → HrLanes.set_lanes` establishes `plan_order, lanes, lane_used, lane_spent, lane_found`. `choice_fields` looks for one owner and a literal planned label. `next_ask` can add unused optional properties to a mandatory field. `fit_ask` can shrink a question. A failed fit marks the first label used and blocked even without a send. `send` and `finish_ask` separately control actual cost and response processing.

For an optional singleton an unclear answer added `finish` to `lane_used` and the next proposal was material. For the optional short pair both labels were consumed. On a recognized required reply, one unclear answer left `field_done` empty and the next choice retried finish. After the second, `choice_ready` still returned false while `next_ask` skipped the exhausted label and proposed material. In an ask-only duty with `reply=False`, one attempt suffices by contract. A matched value or explicit unrestricted reply completed the required label. A crowded pair can select one follow-up through `hr_pair_rest`. A response classified as unclear can take the short-list completion branch instead. The repeated second transition in the probe is forced to inspect limits.

**Repair.** Maintain attempts, delivery, understanding, resolved value and procedural completion separately by owner and property. Honor explicit grouping, keep unresolved subjects after a split and allow one genuinely different rephrase only within remaining contact and finish reserves. Never spend an approval contact on it. If two attempts fail, retain unknown status and follow the legal fallback. Avoid global single-question mode, which lost 92 acquisition successes in the [controlled ablation](out/proposal-summary.csv).

## 3. Product structure, identity and stale eligibility

[Real record counts](out/catalog.json) · [Category breakdown](out/categories.csv) · [Alert ledger](out/catalog-alerts.csv) · [Layout probes](out/formats.csv) · [Summary](out/formats.json)

`Runtime.act` checks named fields on the raw observation before `Request.unspelled → _restore → _flat_blocks → _fold_twins`. `CatalogRows.absorb` then updates `rows[ident]`. Promotion to `full` depends on [_fact_block](../../agent_v94.py#L1008), which chooses the largest qualifying dictionary with at least two scalar fields. An existing `full` entry can also receive a partial update without requalification. A skipped singleton can remain visible in `rows`. A larger shipping or reviews dictionary can win by size. On a one-row sample `category_key` even preferred SKU in three fixtures and title in the fourth. It ranks schema labels, number of values, presence and mean length. A provisional profile can therefore be wrong before ranking starts.

Eight real records missed the selector, five with nonempty values. In an artificial quoted mismatch on the first nonempty named property of 1,925 records, v94 detected four. D added the exact `item_attributes` namespace and detected 1,921 while losing four brand cases. This isolates a particular contradiction check. It measures neither all extraction nor real purchase failures. On 24 controlled layouts, four product classes, two value polarities and three contexts, 384 of 576 rows per arm have a clean grade. V classified 16 contrary cases and 72 unknowns as met. The one-scalar shortcut raised unknown-as-met to 88. D raised correct holds from 24 to 56 and false or unsupported holds from 32 to 72. The product-scoped comparison proved 56 matches and 56 conflicts, leaving 80 determinate cases unresolved and preserving all 192 unknowns.

**Repair.** Preserve path, product and variant identifier, seller, revision, raw scalar, unit and source role before flattening. Require live identity and completeness to transfer a value to an active line. Distinguish an unavailable key, an empty option, a numeric zero, a Boolean and an unknown unit. Discover discriminating fields across a few relevant items per category, revise on new evidence, and degrade to mixed or unknown. Never infer eligibility from the global popularity of a field.

## 4. A name collision can remove a different property

[Collisions](out/collisions.csv) · [Current merger](out/aliases.csv) · [Strict ablation](out/strict-aliases.csv) · [Key selection](../../agent_v94.py#L3123)

`key_table` suppresses a second normalized name with `done`, keeps `per, plain, values` and uses the module-level `_FIRST_SPELLING` populated by `_join_twins`. `table_of` filters and limits displayed properties. `twins` can merge two related names because two samples agree, a majority agrees for a subset, or disjoint rows share one value. This differs from a lookup of the original evidence. There is no identical `said_as` path in v94. Among real records, 102 products had value differences after key normalization and basic trimming, 73 remained after eliminating whitespace differences. These are review candidates rather than proved contradictions.

Input and output voltage stayed distinct when values differed. Matching values hid one field in 12/12 coincidence probes. A majority hid a difference in all 12 subset probes. Disjoint samples hid another 12. Disabling fuzzy merges preserved both fields in these 36 cases and kept 12 normalized aliases single. The trial does not measure additional questions or table truncation. After a prior join, two fresh instances in the same module each exposed one property instead of two on identical raw rows. The [cold and warm cases](out/aliases.csv) show leakage through `_FIRST_SPELLING`. Real cross-episode persistence depends on process reuse.

**Repair.** Keep raw key identity and merge only compatible names within the same semantic axis and scope. Direction, minimum versus maximum, package versus product and variant are distinguishing evidence. Keep alias history per instance and per revision. Test interleaved agents and same-name values. Do not clear global state from one agent while another agent may use it.

## 5. Buyer ownership, changes and polarity

[Attribution paths](out/attribution.csv) · [Answer transitions](out/interpreted.csv) · [Owner index](../../agent_v94.py#L3241) · [Grounding](../../agent_v94.py#L13185) · [Changes](../../agent_v94.py#L13761)

`HeRelRef.hear → HeDropMap.hear → HrTidy.hear` can exit on a quiet answer. `HxAnchor.take_heard` narrows multiple plain entries in a particular single-reply case. A lone erroneous entry can pass directly to `HrTidy.take_heard`. That method sets `accepted` before all cleanup is finished. `finish_ask` checks legal item range, then joins accepted keys to live facts. Invalid indices 0 and 7 were filtered. An in-range wrong second item received the first item's finish. A proposed positive matte from “do not get matte” or an unclear reply could mark the field complete. A proposed lower bound for an upper-bound reply survived. A changed value could coexist with old red, and a drop aimed at the wrong line removed green. These tests inject a faulty interpretation after the model stage. Auxiliary model judgments are disabled to exercise the fallback.

The 54 add/drop cases keep the customer explicitly referring to the sheet. The guarded answer path rejected twelve malformed updates, applied four to the sheet and two to the wrong second item. Direct `take_heard` and `CatalogNotes.change_needs` each applied fourteen to item one and four to item two. `entry_item` clamps indices. The clamp avoids an exception but cannot prove ownership. The same malformed input therefore has different effects by caller.

**Repair.** Validate owner and evidence at every mutation boundary, including catalog notices and `CartGate.amend`. A valid index must agree with the source, speaker and subject. Require a clear reversal before superseding an active value. Resolve a drop on one owner and one property. Recompute `field_done, accepted, version, checked_at` and approval scope after the accepted change. A repeated paraphrase should leave the live state unchanged.

## 6. Units, signs, exclusions and ranking

[All quantities](out/measurements.csv) · [Bound check](../../agent_v94.py#L719) · [Parsing](../../agent_v94.py#L830) · [Verdict](../../agent_v94.py#L14427)

`_amounts` and `_limits` parse numbers. `_prefix_apart`, `_same_amount`, `_hr_same_amount` and `_near_within` can lose direction, normalize across prefixes with a tolerance, reuse identical digits or treat a strict endpoint as inclusive. `HwFacet.hr_need_verdict → HrProof.hr_need_verdict` also uses textual evidence. `hr_line_report`, `hr_rank`, `hr_sound_cart`, `states_value` and `line_faults` consume different forms. In a 32 MB versus at most 0.032 GB case the verdict was unknown. The initial need remained rankable while the same buyer-supplied need did not. The verdict called 35 mm under 35 mm met, treated 200 MB/s as 200 MB, accepted 1,000 kg versus 1 g and missed 30.48 cm versus 12 inches. One good comparison cannot certify all consumers.

For both initial and buyer origins, 48 examples produced 12 correct, 15 wrong, 11 abstentions on known values and ten overclaims on indeterminate ones. The strict decimal fixture comparator agreed on 48/48 using explicitly defined unit families. The five linked numeric exclusions all yielded unknown on the normal property path, appropriate in only one. `ref_values` can supply a value but the numeric `HR_NOT` branch abstains. `forbidden_values → states_value` can catch literal 16 GB while missing equivalent 16,000 MB. The 72-visit typed experiment in the [race review](README.md) shows why equality alone cannot repair this.

**Repair.** Preserve the raw unit case, dimension, scale, sign, strictness, interval, count basis and polarity. Convert only within proven dimensions. Resolve alternatives and references before evaluating exclusion. Return met, contradicted or unknown consistently. Never change currency arithmetic or shared search-number logic to fix a product bound. Keep ranking exploratory and require proof at order time.

## 7. A real cache invalidation defect

[Cache cases](out/cache.csv) · [Refresh cost](out/cache-work.csv) · [Combined visits](out/overlay.json) · [Inventory writer](../../agent_v94.py#L3052) · [Follow caches](../../agent_v94.py#L8296) · [Text cache](../../agent_v94.py#L13580)

`absorb` changes values at the same identifier and increments `rows_rev`. Category and title memoization already consult that revision. `Follow.record_words` and `unit_sizes` key only on `len(full)`. `HrTidy.hr_cache` uses name, key, both collection lengths and step. Replacing an existing row within one step can leave all three stale. A later step alone repairs only the latter. The old gauge of 5 mm persisted after the table showed a length of 2 m. The fresh `unit_up('mm')` returned m while cached lookup returned nothing. That changes the vocabulary used in `amount_word`, `value_word`, link matching and amount interpretation. The test compares cached values against a fresh computation on the same accepted data. Fresh computation does not certify the freshness of the underlying listing.

Four product types, inferred versus controlled category and 14 ingestion cases give 112 observations per arm. Eight direct mutations per arm bypass ingestion and are reported separately. K here denotes revision keys for both Follow caches, H a revision in `hr_cache`, D a conditional revision bump, I explicit invalidation on a changed row and F selective invalidation based on the fact block. These letters are local to the cache experiment.

| Arm | Mismatches / 112 | Consequence |
| --- | ---: | --- |
| v94 | 60 | All eight next-step changes and all eight same-count replacements failed. |
| K or H separately | 37 or 48 | Independent caches still disagree. |
| KH | 0 | Both Follow caches rebuild even after an unrelated observation. |
| KHD | 0 | Changes the meaning of the shared revision for unrelated consumers. |
| I | 0 | Price changes rebuild product units and terms unnecessarily. |
| F | 0 | Invalidates Follow only on a changed selected fact block and clears text memoization on any changed row. |

At 120 products and twelve price-only refreshes, the two full Follow scans visited 2,880 records with I and zero with F. F still visited 2,880 on real content changes. This measures scanning work, without a wall-time claim. All arms failed all eight bypass mutations. Never rely on this patch for opaque alias writes. The combined ZF experiment had the same complete 96-visit records as Z. Direct mutable references, shared nested dictionaries, source updates that arrive stale, memoized owner changes, equal values of different types and CPU limits remain gates. Keep F independent until verified on those paths.

## 8. An unsupported line can enter the cart before validation

[Proposal and order comparison](out/wire.csv.xz) · [Cart observations](out/coherent-stress.csv) · [Layout stress](out/coherent-shops.csv) · [Dispatch](../../agent_v94.py#L1954) · [Receipt processing](../../agent_v94.py#L10268)

`HxDeadPage.act → HwLedger.act → Runtime.act` checks choice duties before an edit. `cart_tool` and the actual action arguments select the write. `basket_effect` later consumes the returned cart and updates quantities, money, observations, holds and uncertainty. `basket_ok` and `choice_ready`, alongside `CartGate`, `HrCore.gate` and `check_duties`, protect later actions. There is no universal first-write proof that each active product attribute belongs to the proposed SKU. The train methods `note_cart, review_facts, purchase_hold` cannot be treated as direct v94 call sites.

In the 88-visit stress test, wrong-title and disallowed-color cases could reach both cart writes before a terminal exit. Z removed the newly unsupported purchases caused by separation alone. All 536 recorded cart writes across three panels matched v94 in arguments and observations. This proves the guard did not prevent the earlier bad writes. Verify item evidence before edits independently, distinguishing addition from a permitted removal, reduction, correction and approved substitution. If uncertain, re-read only with a legal tool and sufficient reserve. A hold cannot justify a refusal or authorize another charge. Preserve the [pre-existing payment, attribution, currency and completion risks](../v95-plan/README.md#payment-finality-depends-on-how-checkout-was-reached).

## Limits of the review

The inventory reconciles every statically enumerated scope, symbol and site for the two specific inputs. It does not prove every dynamically selected key, caller, model answer or live interleaving safe. The most important unresolved transitions are an incomplete or revised item owner, the moment a row becomes authoritative, and cart writes that precede confirmation. Recheck all three on the actual build with independent inputs. A missing trace is never evidence of dead code.
