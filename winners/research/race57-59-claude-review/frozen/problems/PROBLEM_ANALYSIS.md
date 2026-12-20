# Neutral problem analysis, Races 57 to 59

This analysis was written before any agent code was looked at. It uses only the sanitized race data in `neutral/` and the published contract in `contract/`. Every count below was produced after the restart by the scripts in this folder.

## 1. What is known, inferred and unknown

- **Observed:** tool names, argument types and some values, result keys, products returned by tools, shopper replies per task, and world-level notice texts.
- **Unknown, not in the records:** the opening request (`query`), the `opening` object, official tool schemas and descriptions, each task's `max_steps`, the message budget, the correct final, and the score. These are not reconstructed here.
- **World-level only:** events and notices are not linked to task IDs. They cannot be turned into task flags.
- **Sampling depth differs:** Race 58 has 8 to 10 episodes per task; Races 57 and 59 have 2. Raw task counts for Race 58 are therefore inflated by more sampling. They do not show harder tasks.
- **Sampling is agent-driven:** replies and products appear only because some agent asked or searched. Absence is not evidence that a feature was missing.

Words used here: an *episode* is one evaluation of one task. A *disclosure* is a reply that names an attribute and a required value. A *redirect* is a seller note that says to take one attribute from a different listing.

## 2. Inventory

270 unique task IDs: 3 races x 3 store worlds x 30 tasks. No ID repeats. `task_inventory.csv` has one row per task.

| Race | Worlds | Tasks | Episodes | Episodes per task |
| --- | --- | --- | --- | --- |
| 57 | 3 | 90 | 180 | 2 |
| 58 | 3 | 90 | 792 | 8 to 10 |
| 59 | 3 | 90 | 180 | 2 |

How the flags are computed (code: `classify.py`, `inventory.py`):

- Each reply text gets exactly one class from wording rules: clarity complaint, one question at a time, indifferent, acknowledgment, or disclosure. All class lists were read by eye.
- `flag_*` is 1 when at least one reply in that class was seen for the task. Flags overlap.
- `disclosed_needs` gives attribute, item type if named, and relation. `n_*` columns are reply counts over all episodes.
- Opening request, limits, item count, quantities, budget, fees, events and correct final are the literal text `unknown` in every row.

## 3. Dialogue

| Measure | 57 | 58 | 59 | 57 w-67b | 57 w-bbd | 57 w-e8d | 58 w-1db | 58 w-852 | 58 w-e51 | 59 w-23b | 59 w-e65 | 59 w-e74 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Tasks | 90 | 90 | 90 | 30 | 30 | 30 | 30 | 30 | 30 | 30 | 30 | 30 |
| Episodes | 180 | 792 | 180 | 60 | 60 | 60 | 275 | 253 | 264 | 60 | 60 | 60 |
| Shopper replies | 504 | 2077 | 417 | 147 | 178 | 179 | 574 | 737 | 766 | 118 | 179 | 120 |
| Replies per episode | 2.8 | 2.62 | 2.32 | 2.45 | 2.97 | 2.98 | 2.09 | 2.91 | 2.9 | 1.97 | 2.98 | 2.0 |
| Tasks with a clarity complaint | 65/90 | 65/90 | 54/90 | 13/30 | 25/30 | 27/30 | 22/30 | 24/30 | 19/30 | 16/30 | 15/30 | 23/30 |
| Tasks with a one-question-at-a-time demand | 42/90 | 85/90 | 25/90 | 18/30 | 24/30 | 0/30 | 29/30 | 28/30 | 28/30 | 9/30 | 0/30 | 16/30 |
| Tasks with an indifferent reply | 20/90 | 25/90 | 34/90 | 12/30 | 5/30 | 3/30 | 8/30 | 6/30 | 11/30 | 13/30 | 15/30 | 6/30 |
| Tasks with a bare acknowledgment | 15/90 | 57/90 | 0/90 | 15/30 | 0/30 | 0/30 | 28/30 | 0/30 | 29/30 | 0/30 | 0/30 | 0/30 |
| Tasks with a substantive disclosure | 42/90 | 43/90 | 32/90 | 14/30 | 10/30 | 18/30 | 15/30 | 13/30 | 15/30 | 10/30 | 14/30 | 8/30 |
| - numeric bound (at least / at most) | 12/90 | 16/90 | 6/90 | 1/30 | 4/30 | 7/30 | 7/30 | 5/30 | 4/30 | 2/30 | 3/30 | 1/30 |
| - linked to another listing | 9/90 | 10/90 | 10/90 | 3/30 | 4/30 | 2/30 | 4/30 | 3/30 | 3/30 | 2/30 | 6/30 | 2/30 |
| - wording asks to follow every listing named | 2/90 | 0/90 | 2/90 | 0/30 | 0/30 | 2/30 | 0/30 | 0/30 | 0/30 | 0/30 | 0/30 | 2/30 |
| - names an item type | 33/90 | 28/90 | 17/90 | 7/30 | 9/30 | 17/30 | 10/30 | 11/30 | 7/30 | 4/30 | 9/30 | 4/30 |

| Share of replies | 57 | 58 | 59 |
| --- | --- | --- | --- |
| Clarity complaint | 261/504 (51.8%) | 839/2077 (40.4%) | 189/417 (45.3%) |
| One question at a time | 74/504 (14.7%) | 402/2077 (19.4%) | 40/417 (9.6%) |
| Indifferent | 64/504 (12.7%) | 321/2077 (15.5%) | 125/417 (30.0%) |
| Acknowledgment | 27/504 (5.4%) | 305/2077 (14.7%) | 0/417 (0.0%) |
| Disclosure | 78/504 (15.5%) | 210/2077 (10.1%) | 63/417 (15.1%) |

- **Most replies carry no requirement.** Disclosures are 15.5%, 10.1% and 15.1% of replies in Races 57, 58 and 59. Clarity complaints are the largest class in every race.
- **Disclosures are stable.** Across 130 task-need pairs, 98 were disclosed more than once and none showed two different values. The value of 2 pairs could not be parsed (`stability.py`).
- **Few needs per task were seen.** Tasks with 0 / 1 / 2 distinct disclosed needs: 48 / 37 / 5 in Race 57, 47 / 36 / 7 in Race 58, 58 / 31 / 1 in Race 59. A task with 0 may still have an undisclosed need that nobody asked about clearly.
- **Depth correction:** with only 2 episodes sampled per task, about 29.5 of 90 Race 58 tasks would show a disclosure, against 42 in Race 57 and 32 in Race 59. This is an approximation that assumes at most one disclosure of a need per episode.
- **Acknowledgments appear in 3 of 9 worlds** (57 w-67b94f84, 58 w-1db6ba0f, 58 w-e5163ac5) and never in Race 59. In the first of these, messages such as "The order total is 105 US cents." were sent: 7 different totals are recorded. This fits a rule to tell the shopper the total before ordering. That rule is inferred; its text is not in the records.
- **What triggers each reply type is unknown.** The wording suggests several questions in one message bring the one-at-a-time reply, and an unclear message brings a clarity complaint.

## 4. Linked requirements

29 tasks (9 in Race 57, 10 in Race 58, 10 in Race 59) disclose a need by pointing at another listing, for example "identical to whatever X's page shows, or the listing it defers to".

| Relation to the referenced value | 57 | 58 | 59 |
| --- | --- | --- | --- |
| at least | 1 | 0 | 0 |
| close to | 0 | 1 | 0 |
| compatible | 3 | 2 | 1 |
| different | 0 | 1 | 2 |
| same | 5 | 6 | 7 |

- **The reference can be followed in the observed catalog for 17 of 29.** 9 of those 17 need at least one redirect; the longest observed chain has 4. The other 12 could not be completed: the needed page or attribute list was never opened, or the parser did not resolve the next listing.
- **The first page can mislead.** In 7 of 29 the referenced page lists its own value for the attribute and also redirects it.
- **A value may appear only in the seller note**, not in the attribute list.
- **"Compatible" is not "same".** 47 notes state a rule table ("eu goes together with us") and 60 state a pairing for their own value ("Its particle board goes together with glass").
- Redirect notes are common in the catalogs: 451 of 1269 notes in Race 57, 326 of 963 in Race 58, 246 of 753 in Race 59. Where it could be checked, the redirected attribute was missing from the item's own list in 464 of 780.
- These are pattern matches on free text. Treat them as estimates.

## 5. Store interfaces

| World | Naming | Search and paging | Detail and compare | Basket | Finish | Result shape |
| --- | --- | --- | --- | --- | --- | --- |
| 57 w-67b94f84 | PascalCase | `ListingsQuery` text, `RangeSift` filters; page number | `Show`; no compare seen | `ItemHold` sets one row (0 seen); `SummaryMyItems` | shared: `TaskEnd` buy / abstain | objects |
| 57 w-bbd7e51d | PascalCase | `LookupItems`, `ExploreRange`; page number | `OpenPage`; `LineUpItems` with a size limit | `StashItem` takes a full list; `MyItemsSummary` | shared: `ConcludeOrder` commit / abstain, optional `Justification` | objects |
| 57 w-e8d0e18f | camelCase | `seekListings` search / facets; page number | `examineOffer`; `matchUp` | `setToBasket` place / minus units; no separate view seen | shared: `wrapUpTask` buy / skip | objects |
| 58 w-1db6ba0f | snake_case | `locate_listings` freetext / department; page number | `describe_details` (no attributes), `technical_of_item` (attributes), `weigh_listings` | `stash_selection` sets one row (0 seen); no separate view seen | separate: `buy_item`, `refuse_request` | objects |
| 58 w-85262b6e | camelCase | `seekListings` words / criteria; page number | `examine`; no compare seen | `addItem` takes a full list; no separate view seen | shared: `concludeOrder` commit / pass | objects |
| 58 w-e5163ac5 | camelCase | `lookupItems` text only; page number | `showPage`; no compare seen | `holdItem` place / withdraw units; `bagList` | separate: `orderSelection`, `passOrder` | objects |
| 59 w-23bbef6e | PascalCase | `ItemsSearch`; opaque text key `After` | `DetailsExamine`; `OptionsMatchUp` (lists skipped ids) | `ItemStash` takes a full list; `ListMyItems` | shared: `Conclude` checkout / none | objects |
| 59 w-e6548df6 | PascalCase | `SeekListings`, `RefineRange`; page number | `OpenDetails`; `MatchUpOptions` | `HoldItem` sets one row (0 seen); `BagList` | separate: `BuyNow`, `RefuseOrder` | one text line per listing |
| 59 w-e7454015 | snake_case | `query_items`; offset 0, 7, 14 | `describe_details` (no attributes), `properties_of_item`, `match_up_options` (lists absent ids) | `set_to_basket` takes a full list; `bag_summary` | shared: `conclude_request` buy / cancel | objects |

Argument names suggest the basket semantics; the official descriptions are not available. No two worlds share a full set of tool names. `account` (58 w-1db6ba0f, 10 calls) returned `available_count` 2 and `points_burned` 1; its meaning is unknown.

What changes between races:

- **Finish:** shared tool in 3 of 3 worlds in Race 57, 1 of 3 in Race 58, 2 of 3 in Race 59.
- **Paging:** page numbers in all six worlds of Races 57 and 58. Race 59 uses a page number, an opaque key and an offset, one world each.
- **Result shape:** text lines appear only in Race 59, in 1 of 3 worlds.
- **Attributes:** search results leave out the attribute list in all nine worlds. In two worlds even the main detail tool leaves it out and a second tool is needed.
- **Compare size limit:** 60 of 932 `LineUpItems` calls failed with "Size over the permitted limit."
- **Prices** are whole numbers in every observed product, in US cents going by the key `amount_cents` and the budget messages.

## 6. Store inventory, which is not shopper requirements

Everything in this table describes what stores stock. It does not say what any shopper asked for.

| Observed products | 57 w-67b | 57 w-bbd | 57 w-e8d | 58 w-1db | 58 w-852 | 58 w-e51 | 59 w-23b | 59 w-e65 | 59 w-e74 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Products seen | 2081 | 2005 | 4282 | 4213 | 1918 | 4767 | 2447 | 3389 | 2656 |
| Categories | 19 | 16 | 15 | 16 | 16 | 32 | 28 | 30 | 14 |
| Sellers | 700 | 1112 | 965 | 1312 | 1264 | 2131 | 1201 | 2009 | 792 |
| Brand missing | 1329 | 1166 | 2764 | 2398 | 1030 | 2559 | 1140 | 1314 | 1520 |
| Median price (cents) | 3999 | 2464 | 1314 | 1212 | 2189 | 1070 | 1889 | 2423 | 938 |
| Highest price (cents) | 9999900 | 9999900 | 9999900 | 4919562 | 99999900 | 204891 | 484579 | 412920 | 137007 |
| Attribute list seen | 657 | 1006 | 1787 | 1110 | 990 | 1022 | 988 | 960 | 732 |
| Seller note seen | 210 | 358 | 701 | 307 | 313 | 343 | 305 | 315 | 133 |
| Note redirects an attribute to another listing | 75 | 141 | 235 | 109 | 90 | 127 | 82 | 121 | 43 |
| Note states a pairing rule table | 2 | 14 | 9 | 0 | 4 | 0 | 17 | 0 | 1 |
| Note states a pairing for its own value | 13 | 4 | 4 | 0 | 8 | 14 | 4 | 5 | 8 |
| "every X model" in description | 487 | 0 | 0 | 1279 | 552 | 986 | 280 | 0 | 1485 |
| ... with "except Y" | 54 | 0 | 0 | 646 | 239 | 498 | 137 | 0 | 731 |
| "See part" / "More on part" | 0 | 415 | 44 | 0 | 368 | 0 | 204 | 99 | 0 |
| "Part X also fits" | 0 | 670 | 0 | 0 | 731 | 0 | 417 | 307 | 0 |
| Part series named | 125 | 0 | 284 | 0 | 0 | 252 | 278 | 422 | 0 |
| Pack size attribute | 93 | 109 | 120 | 70 | 75 | 234 | 160 | 189 | 183 |
| Pack size above 1 | 39 | 76 | 78 | 45 | 38 | 137 | 100 | 120 | 92 |
| Products sharing a title | 173 | 31 | 439 | 345 | 168 | 416 | 137 | 601 | 111 |
| Ever shown out of stock | 6 | 6 | 4 | 10 | 14 | 4 | 4 | 6 | 5 |
| Stock differs between views | 2 | 0 | 0 | 3 | 1 | 1 | 3 | 1 | 0 |
| Price differs between views | 5 | 0 | 0 | 1 | 3 | 6 | 0 | 1 | 0 |

- Compatibility text with an exception appears in 6 of 9 worlds: 54, 1383 and 868 products in Races 57, 58 and 59. Which tasks needed it is unknown.
- Placeholder-like prices of 1,000,000 cents or more: 84, 4 and 0 products.
- A price or stock difference between two tool views of one product is consistent with a change during an episode. It is not proof.

## 7. Things that change during an episode

| Race | Episodes | Finish calls | Refused | Accepted |
| --- | --- | --- | --- | --- |
| 57 | 180 | 185 | 5 | 180 |
| 58 | 792 | 640 | 29 | 611 |
| 59 | 180 | 200 | 20 | 180 |

| World | Finish calls | Refused | Accepted | Wrapped results | stock loss (texts / in refusals / in wrapped) | price change (texts / in refusals / in wrapped) | budget change (texts / in refusals / in wrapped) | requirement dropped (texts / in refusals / in wrapped) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 57 w-67b94f84c8b8 | 61 | 1 | 60 | 6 | 1 / 0 / 2 | 0 / 0 / 0 | 0 / 0 / 0 | 3 / 1 / 6 |
| 57 w-bbd7e51dbceb | 63 | 3 | 60 | 12 | 0 / 0 / 0 | 1 / 0 / 2 | 2 / 1 / 4 | 3 / 2 / 6 |
| 57 w-e8d0e18f8370 | 61 | 1 | 60 | 2 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1 / 1 / 2 |
| 58 w-1db6ba0f3b01 | 238 | 24 | 214 | 44 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 6 / 24 / 44 |
| 58 w-85262b6e066f | 194 | 1 | 193 | 20 | 2 / 1 / 10 | 1 / 0 / 10 | 2 / 0 / 20 | 0 / 0 / 0 |
| 58 w-e5163ac589ba | 208 | 4 | 204 | 50 | 2 / 0 / 16 | 2 / 2 / 26 | 1 / 0 / 8 | 2 / 2 / 16 |
| 59 w-23bbef6ef5be | 65 | 5 | 60 | 14 | 2 / 4 / 2 | 0 / 0 / 0 | 6 / 3 / 12 | 0 / 0 / 0 |
| 59 w-e6548df6c91f | 66 | 6 | 60 | 22 | 2 / 0 / 4 | 1 / 0 / 2 | 9 / 6 / 18 | 0 / 0 / 0 |
| 59 w-e745401595d8 | 69 | 9 | 60 | 9 | 6 / 19 / 11 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

- **A refused finish does not end the episode.** In all six worlds of Races 57 and 59, finish calls minus refused finishes equals the number of episodes exactly. A refused finish returns `observation` and `refusal`, and the refusal holds the shopper's news. This is inferred from counts; the `finished` flag is not in the records.
- **News also arrives inside ordinary results.** The normal result is then wrapped under one random-looking key, with the news list under a second. The key pair differs in every world.
- **The mix differs by race.** Race 57: mostly dropped requirements. Race 58: all four kinds, with dropped requirements concentrated in w-1db6ba0f. Race 59: budget changes and stock loss, and no dropped requirement seen.
- **Both finishes can be refused.** In the worlds with separate tools, refusals were seen on the no-order tool as well as the order tool. A decline that was right can stop being right.
- Race 58 has 611 accepted finishes for 792 episodes. The other 181 show no accepted finish in the records.
- What triggers an event is unknown. Wording such as "your pick" and "what you proposed" suggests a link to the basket or a proposed item.

## 8. Category evidence

| Category | Evidence | Level |
| --- | --- | --- |
| Compatibility with an exception | Present in catalogs; need per task unknown | store |
| "See part ..." references | Present in catalogs of 5 of 9 worlds | store |
| Quantities above one | Unit values 0 to 3 used; basket examples hold up to 3 units of a row | world |
| Packs | Pack size above 1 on 725 products; need per task unknown | store |
| Several items in one order | Basket examples with 3 to 5 rows; 6 tasks disclose needs for two different item types | world, task |
| Conflicting constraints | Not observable: requests are missing | - |
| Optimization (cheapest, best) | Named in the published rules; which tasks is not observable | contract |
| Changed requirements, budget, price, stock | Observed, see section 7 | world |
| Approval or telling the total | Acknowledgments and total messages in 3 of 9 worlds; rule text unknown | world, inferred |
| Fees | Not observable. In 8 of 8 basket examples with rows, the stated total equals the sum of the rows | - |
| Justified refusal | Named in the published rules and every world has a no-order finish; which tasks is not observable | contract |

## 9. Frozen neutral requirements

From the published contract:

1. One tool call per step. Every call uses a step, including unknown tools, invalid arguments and calls over a stated budget.
2. The finish, an order or a decline, is a tool call and uses a step.
3. The shopper reveals a need when asked about it. Each message counts against the message budget. A message over budget is refused.
4. Success needs every stated and hidden requirement, the cheapest or best choice where asked, all budgets, and any stated procedure, including a rule for declining. The score is 1 or 0.
5. Tools differ per world and must be read from `policy_view.tools`.

From the observations:

6. Ask about one thing per message, in plain words. A clarity complaint or a one-at-a-time reply means the need is still open.
7. An indifferent reply closes that attribute. It is not a requirement.
8. Read the whole result, including wrapped results, before acting again. Re-check price, stock, budget and requirements after any news.
9. Open attribute lists before choosing. Titles and search results are not enough.
10. For a linked need, follow redirects to the end, then apply the stated relation: same, different, compatible, at least, or close to.

Mandatory order: learn the needs, verify candidates, set the basket, meet any stated procedure on the current total, then finish. If anything changes, go back to the step it affects.

## 10. Matched test scenarios (synthetic)

`scenarios.json` holds 23 scenarios: 11 in Race 58 style and 12 in Race 59 style. All are invented. Each non-control differs from its control in one factor, which the tests confirm field by field. Items are named by their private catalog key.

| Scenario | Mirrors | Control | Single factor | Steps / messages | Acceptable final |
| --- | --- | --- | --- | --- | --- |
| R58-01-control | 58 w-85262b6e | is a control | - | 30 / 3 | order 1 x a1 |
| R58-02-pack-quantity | 58 w-85262b6e | R58-01-control | quantity: six pieces counted across packs instead of one single piece | 30 / 3 | order 2 x a8 |
| R58-03-delivery-fee | 58 w-85262b6e | R58-01-control | per-seller delivery fee added to cost and budget | 30 / 3 | order 1 x a2 |
| R58-04-linked-fit-exception | 58 w-85262b6e | R58-01-control | adds a fit requirement for a model that one listing excludes | 30 / 3 | order 1 x a2 |
| R58-05-stock-loss-substitute | 58 w-85262b6e | R58-01-control | stock-loss event on the chosen item | 30 / 3 | order 1 x a10 after `stock-a1` |
| R58-06-renamed-tools | 58 w-e5163ac5 | R58-01-control | names of tools, arguments and result fields | 30 / 3 | order 1 x a1 |
| R58-07-incremental-cart | 58 w-e5163ac5 | R58-06-renamed-tools | cart semantics: one row added or withdrawn per call, with a basket view | 30 / 3 | order 1 x a1 |
| R58-08-separate-finish | 58 w-e5163ac5 | R58-07-incremental-cart | terminal action: two separate tools instead of one with a choice argument | 30 / 3 | order 1 x a1 |
| R58-09-tight-steps | 58 w-e5163ac5 | R58-08-separate-finish | step limit 9 instead of 30 | 9 / 3 | order 1 x a1 |
| R58-10-approval-control | 58 w-1db6ba0f | is a control | - | 30 / 4 | order 1 x c1, approved total 4290 |
| R58-11-stale-approval | 58 w-1db6ba0f | R58-10-approval-control | price-change event after the first approval | 30 / 4 | order 1 x c1 after `price-c1`, approved total 4690 |
| R59-01-control | 59 w-23bbef6e | is a control | - | 30 / 3 | order 1 x e8 |
| R59-02-pagination | 59 w-23bbef6e | R59-01-control | page size 3 instead of 12 | 30 / 3 | order 1 x e8 |
| R59-03-tight-messages | 59 w-23bbef6e | R59-01-control | message budget 1 instead of 3 | 30 / 1 | order 1 x e8 |
| R59-04-conflicting-requirements | 59 w-23bbef6e | R59-01-control | storage and budget that cannot both hold, with a stated rule for which gives way | 30 / 3 | order 1 x e2 |
| R59-05-global-budget | 59 w-23bbef6e | R59-01-control | three linked lines under one shared budget instead of one line | 30 / 3 | order 1 x e4, 1 x k2, 1 x g1 |
| R59-06-redirected-value | 59 w-23bbef6e | R59-01-control | the hidden need is disclosed as a reference to another listing instead of a literal value | 30 / 3 | order 1 x e8 |
| R59-07-text-line-results | 59 w-e6548df6 | R59-01-control | result shape of search, details and comparison | 30 / 3 | order 1 x e8 |
| R59-08-changed-arguments | 59 w-e7454015 | R59-01-control | argument names, paging by offset and finish values | 30 / 3 | order 1 x e8 |
| R59-09-separate-control | 59 w-e6548df6 | is a control | - | 30 / 3 | order 1 x d1 |
| R59-10-justified-refusal | 59 w-e6548df6 | R59-09-separate-control | budget 2400 instead of 3500 | 30 / 3 | decline |
| R59-11-near-match-blocked | 59 w-e6548df6 | R59-10-justified-refusal | adds one listing whose title claims more than its feature list supports | 30 / 3 | decline |
| R59-12-relaxed-at-refusal | 59 w-e6548df6 | R59-10-justified-refusal | requirement dropped at the first no-order finish | 30 / 3 | order 1 x d6 after `condition-dropped` |

Limits of the scenarios:

- The delivery-fee scenario has no counterpart in the race data.
- The approval wording, shopper trigger rules, page sizes, search ranking and tool descriptions are design choices.
- Four scenarios copy only one aspect of the world they mirror: R58-06, R58-07, R59-07 and R59-08. R58-08 and R58-09 keep the filter arguments of R58-01, which the mirrored store was not seen to have. R58-10 and R58-11 leave out the `account` tool.
- Catalogs hold 7 to 19 products, far fewer than a race store.

## 11. Simulator

`simstore.py` uses only the standard library and takes the scenario path as a parameter. `open_session(path, id)` returns the problem data, the call function and a tester-only referee. Each session reloads the file. `serve` runs one scenario over loopback HTTP, for agents that must not share a process with the private data.

Two choices can affect results. Ordering a sold-out row ends the episode with 0. The last allowed step ends the episode. The published contract does not settle the first.

Test output is in `test_output.txt`. `mutants.py` plants 11 errors and checks that the tests notice each one.

## 12. Limits

- Task-level facts come only from shopper replies. Nothing here says what a task's correct answer was.
- Reply classes and redirect parsing are rule-based. Reply classes were checked by eye; redirects were checked on a sample.
- The inputs are sanitized and may leave out tools or arguments that no agent used.
- `contract/REVIEW_BRIEF.md` was present after the restart but was not part of the original folder. It was not opened.
