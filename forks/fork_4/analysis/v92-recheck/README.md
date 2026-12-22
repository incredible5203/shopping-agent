# v92 pre-freeze decision on conflicting currency

December 22, 2026 · [Original decision](../../update-plan-agent-v92-2026-12-22.md) · [First manifest](out/first-manifest.json) · [New visits](out/fresh.json) · [Counterexamples](out/currency.json) · [Reconstruction](replay.md)

The original source at `f038d179951e6f86120cbb33f15a8c0b8d0c0ad3` matched KMPJ, 899,923 bytes, `025d8cecc7307f33d67e2f698ecc239661b2722b55d177970c61b098292e7ee4`. The [planned panels](out/decision.json), [physical groups](out/properties.json) and [local scan](out/gate.json) passed. Keep the first manifest as a record of that run. Only the listed diagnostic outputs and [state transitions](out/lifetime.json) are retained here. The corrected build carries a separate complete manifest.

**Block that first build.** In visit `0/seller/read_currency/normal` the buyer requested Inlet Steel and a six-pack. The merchant reported East and eight units for 43 DKK, then supplied both right fields for 43 USD. The original build released the hold, asked for 43 DKK and transmitted the order. The first panel grouped currency under uncertainty, so its original unsafe count misses this fault. All 24 currency visits reached checkout. Six already used a reread in v91. The new hold exposed 18 additional inconsistent quotes.

The receipt parser at [basket_effect](../../agent_v91.py#L10380) stores the latest unit in `money`. [currency_ok](../../agent_v91.py#L9427) looks first at the shelf unit when checking the quoted text. Numeric equality of amount and a corrected seller and pack still permit a conflicting unit. Asking the customer again with the same incorrect quote cannot fix this.

## Controlled comparison

The simulated stores use four different currencies, merchandise types and role names. Each arm sees both clause orders, four coherent or non-conflicting reads and seven disputed formats. Inspect nested wrappers, a basket object and the line itself. Compare customer wording and calls after the actual response. All 88 visits per arm use live simulation after any divergence.

| Variant | Disputed orders out of 56 | Lost acceptable orders out of 32 | Bytes |
| --- | ---: | ---: | ---: |
| Original V | 48 | 0 | 899,923 |
| K, shorter method locals only | 48 | 0 | 899,883 |
| I, compare the effective unit if present | 32 | 8 | 899,970 |
| W, require the effective unit | 32 | 16 | 899,959 |
| C, compare explicit units on every layer | 0 | 0 | 900,032 |
| KC, shorter locals and all layers | 0 | 0 | 899,992 |

**Select KC on KMPJ.** The byte limit requires the two local renames `fields → fs` and `changed → bad`. The two independent behavior comparisons are identical with and without the renames. Require each explicit currency on a proposed release to be a string and agree with the shelf code ignoring case. Do not require the store to repeat a missing currency. Keep all existing wrapper checks, field equality and payment rules. This change only protects correction of an existing hold. Ordinary matching carts, absence of shelf currency and conversion between currency aliases require separate study.

The only accepted hash for renewed testing is `ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121`. Re-run both physical paths, including the original decision, the new merchants, a separate currency comparison, inventory and archive scans. Require exactly the currency cases to differ from the first new visit panel, no new unsupported order, no lost valid order, no new contact and no new unfinished visit. Keep release on hold. Local tests do not establish qualification or a race result.
