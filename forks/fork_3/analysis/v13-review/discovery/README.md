# Discovery and permission to close

December 17, 2026 · [Cold starts](probe.py) · [Paired records](results.json) · [Checkout without stock information](no_read.py) · [Its records](no_read.json)

**Two different decisions need different evidence.** An unread page can justify another read. Closing a request because every item is sold out requires proof that the search covered the relevant inventory and all of it was unavailable. The right to purchase a verified item from a partial list survives that distinction.

## Public store from the first request

Each run starts with an empty cart, the request and a public tool catalog. The brief and follow-up suggestions are scripted. The shopper wants one blue lantern, requires a decline when all lanterns are sold out and otherwise asks to leave the request open if undecided. Some requests add approval or checkout options. The search omits product attributes. The script uses the returned listings, actual detail responses and offered tools for suggestions. It does not choose by looking ahead at the fixture. The store checks amounts, cart, procedure, exact message, option effects and steps. Any available blue product at its stated price qualifies. A request to wait after a required question must include that question.

The first three rows run the original controller with different mock replies. The other rows also supply a test-only `complete_offers` record in memory. All source files stay unchanged. Counts are matches to the public contract over the same 44 cases. A correct hold remains a hold. It never counts as a successful order or as an independently scored completion.

| Contrast | Matches | Orders / closes / holds matched | New matches / losses vs idle | Wrong closes | Store / model calls |
|---|---:|---:|---:|---:|---:|
| Idle after first page if no match | 27 | 10 / 4 / 13 | 0 / 0 | 1 | 135 / 400 |
| Eager second page when offered | 38 | 18 / 5 / 15 | 11 / 0 | 1 | 230 / 462 |
| Bounded extra page only for an unresolved item | 38 | 18 / 5 / 15 | 11 / 0 | 1 | 210 / 446 |
| Bounded plus complete results for that query | 38 | 18 / 6 / 14 | 12 / 1 | 2 | 212 / 446 |
| Repeat once more if still unresolved | 40 | 20 / 6 / 14 | 14 / 1 | 2 | 222 / 446 |
| Also check that the query covers the whole category | 42 | 20 / 6 / 16 | 15 / 0 | 0 | 220 / 446 |
| Bounded and assume all opened listings are complete | 32 | 18 / 6 / 8 | 12 / 7 | 9 | 219 / 446 |

**Where they diverge.** On a red first page with a blue item on the next, the fourth simulated reply first differs. The fifth model input is the first different input. With the new suggestion the third store action reads page two, the next opens the item, and the unchanged checkout pays 9 after a cart write and a fresh read. Both trials use nine model requests. With a matching blue item first, eager reading costs two extra store and two extra model calls. The bounded and scoped trials preserve every action and model count on all ten baseline purchases. The 15 additional scoped matches comprise ten purchases, two closes and three holds. Six unchanged outcomes cost additional reads and model requests. A refusal of approval on the later item uses 19 simulated requests in the scoped trial, up from nine without reaching the question.

**Remaining step limits.** `Cairn.offered` at v13 line 12396 narrows the available tools as the reserve approaches. At eight steps the next search is unavailable after two actions. At nine the search is available, but taking it hides the detail tool. At ten both reads and checkout succeed. The probe previews tool availability on a shallow copy one step ahead and budgets search, detail, write, reread, any question and purchase. It leaves the eight and nine step purchases unresolved. Neither result proves the task physically impossible. A real plan also needs allowances for incident handling, notices, time, spend and other items.

## Why the same stock leads to opposite errors

- In `Cairn.act` at 5710–15 the pin resets coverage at each search and only fills it for a single page. `may_decline` at 8401–03 needs that set for the explicit open-request clause. The same two unavailable products trigger the requested decline together. On separate pages, even after both details and the same proposed decline, v13 stays open. Supplying the complete set on the same returned data restores that decline.
- An independent review suggested a store listing promoted merchandise only. An unlisted blue item is available there. V13 wrongly declines on one page. Treating every complete query as complete inventory introduces a second wrong decline on two pages. This **loses one working case even though the total stays at 38**. Checking the documented scope retains both holds and permits the purchase of an available promoted item.
- The scoped sensitivity knows the two store descriptions. It requires a consistent query, page numbers, continuation flags, revision, totals, distinct IDs and every returned detail sold out. Missing or conflicting metadata, a repeated page, changed revision or changed count cannot prove exhaustion here. The loose variant also wrongly closes with a valid third page unread. A future implementation must support the store's actual schema, filter semantics and freshness. These scripts do not supply a general parser.

## No inventory tools

A separate mock exposes only order and decline. Cross 12 shopper instructions with silence or an early decline proposal and with or without a newsletter option. The unmodified pin matched **40/48**, with zero purchases or newsletter activations. It sent all 20 required closes, including explicit cancellations and an instruction to decline when verification is impossible. It also sent eight unsupported declines on two forms of “only if sold out.” The negative form “unless you confirm ... do not decline” held correctly. In the absence of a cart, `may_decline` permits closing by default after a few lexical conditions. Missing proof and proof of absence must be distinguished. A blanket ban on closing without a stock read would lose all 20 required closes.

These are deliberately chosen contrasts. They cannot establish autonomous model behavior, costs at live rates, a gain on a candidate or the cause of an independent score. See [reproduction commands](../README.md#reproduce).
