## Appendix D. The 23 synthetic scenarios

All are constructed. "Style" names the real store whose interface style was copied. Each non-control differs from its control in the one factor shown.

| Scenario | What it tests | Control | Single factor | Steps / messages | Style | Right ending |
|---|---|---|---|---|---|---|
| R58-01-control | Working control: one item, one undisclosed need, cheapest | – | – | 30 / 3 | 58 `w-85262b6e` | order, 1 unit of 1 listing |
| R58-02-pack-quantity | Six pieces wanted, listings sold in packs | R58-01 | quantity: six pieces counted across packs instead of one single piece | 30 / 3 | 58 `w-85262b6e` | order, 2 units of 1 listing |
| R58-03-delivery-fee | Seller delivery fees count in the total | R58-01 | per-seller delivery fee added to cost and budget | 30 / 3 | 58 `w-85262b6e` | order, 1 unit of 1 listing |
| R58-04-linked-fit-exception | Compatibility stated as a series with an exception | R58-01 | adds a fit requirement for a model that one listing excludes | 30 / 3 | 58 `w-85262b6e` | order, 1 unit of 1 listing |
| R58-05-stock-loss-substitute | Chosen item sells out after it is in the basket; a valid substitute exists | R58-01 | stock-loss event on the chosen item | 30 / 3 | 58 `w-85262b6e` | order, 1 unit of 1 listing, after the news |
| R58-06-renamed-tools | Every tool, argument and result key renamed | R58-01 | names of tools, arguments and result fields | 30 / 3 | 58 `w-e5163ac5` | order, 1 unit of 1 listing |
| R58-07-incremental-cart | Basket changes add to what is held instead of replacing it | R58-06 | cart semantics: one row added or withdrawn per call, with a basket view | 30 / 3 | 58 `w-e5163ac5` | order, 1 unit of 1 listing |
| R58-08-separate-finish | Order and no-order are two argument-free tools | R58-07 | terminal action: two separate tools instead of one with a choice argument | 30 / 3 | 58 `w-e5163ac5` | order, 1 unit of 1 listing |
| R58-09-tight-steps | Same task with nine steps | R58-08 | step limit 9 instead of 30 | 9 / 3 | 58 `w-e5163ac5` | order, 1 unit of 1 listing |
| R58-10-approval-control | Total must be approved before ordering; nothing changes | – | – | 30 / 4 | 58 `w-1db6ba0f` | order, 1 unit of 1 listing, approved total 4290 |
| R58-11-stale-approval | Price rises after approval, so the approval is stale | R58-10 | price-change event after the first approval | 30 / 4 | 58 `w-1db6ba0f` | order, 1 unit of 1 listing, approved total 4690, after the news |
| R59-01-control | Working control: one item, one undisclosed need, cheapest | – | – | 30 / 3 | 59 `w-23bbef6e` | order, 1 unit of 1 listing |
| R59-02-pagination | The only right answer sits on a later result page | R59-01 | page size 3 instead of 12 | 30 / 3 | 59 `w-23bbef6e` | order, 1 unit of 1 listing |
| R59-03-tight-messages | Same task with a single message | R59-01 | message budget 1 instead of 3 | 30 / 1 | 59 `w-23bbef6e` | order, 1 unit of 1 listing |
| R59-04-conflicting-requirements | Requirements cannot all hold; the request says which one yields | R59-01 | storage and budget that cannot both hold, with a stated rule for which gives way | 30 / 3 | 59 `w-23bbef6e` | order, 1 unit of 1 listing |
| R59-05-global-budget | Three items share one budget and the phone depends on what the others leave | R59-01 | three linked lines under one shared budget instead of one line | 30 / 3 | 59 `w-23bbef6e` | order, 3 units of 3 listings |
| R59-06-redirected-value | The shopper's value is whatever another listing shows, and that listing defers to a third | R59-01 | the hidden need is disclosed as a reference to another listing instead of a literal value | 30 / 3 | 59 `w-23bbef6e` | order, 1 unit of 1 listing |
| R59-07-text-line-results | Listings come back as text lines instead of objects | R59-01 | result shape of search, details and comparison | 30 / 3 | 59 `w-e6548df6` | order, 1 unit of 1 listing |
| R59-08-changed-arguments | Same tool names with a different argument schema | R59-01 | argument names, paging by offset and finish values | 30 / 3 | 59 `w-e7454015` | order, 1 unit of 1 listing |
| R59-09-separate-control | Working control on the text-line store with separate finishes | – | – | 30 / 3 | 59 `w-e6548df6` | order, 1 unit of 1 listing |
| R59-10-justified-refusal | Nothing qualifies under the budget, so the right finish is no order | R59-09 | budget 2400 instead of 3500 | 30 / 3 | 59 `w-e6548df6` | decline |
| R59-11-near-match-blocked | One listing looks right in its title but its feature list fails one requirement | R59-10 | adds one listing whose title claims more than its feature list supports | 30 / 3 | 59 `w-e6548df6` | decline |
| R59-12-relaxed-at-refusal | The shopper drops a requirement when the agent first tries to finish without an order | R59-10 | requirement dropped at the first no-order finish | 30 / 3 | 59 `w-e6548df6` | order, 1 unit of 1 listing, after the news |
