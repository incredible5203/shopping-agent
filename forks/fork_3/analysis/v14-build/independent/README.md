# Independent public review of fork_3 v14

The reference is v13 `2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc`. Tests use the ordinary controller entry point with a scripted transport, the real tool schemas of each invented store and a zero-dollar model stub. Only the loader, proxy and first-difference utility come from the [prior public mock](../../v13-build/independent/compare.py). The review uses no build scripts, model service, private evaluation, practice data, extended gate, injected evidence or agent code changes.

## Local snapshot verdict for 4e6e2dd5d153

**No regression detected against v13 on these public contracts.** The locked source `4e6e2dd5d153eb65bddfef064586c4a4f7a69a95a6e5c9cd8e57e4e6dbb29b63` retains every correct baseline outcome. The six main panels give 224/227 correct versus 113/227 for v13, including 87 versus 32 correct purchases and 14 versus three required declines. There are no wrong orders or declines. The two overlapping diagnostics are reported separately. These comparisons support a local snapshot. They do not establish paid, protected, cost or submission eligibility.

| Panel and machine result | v13 correct | Locked correct | Store calls v13 → locked | Mock model requests v13 → locked |
|---|---:|---:|---:|---:|
| [Discovery, approval and billing](review-4e6e2dd5d153.json) | 55/103 | 102/103 | 368 → 682 | 1085 → 1232 |
| [Changed products](changes-4e6e2dd5d153.json) | 16/24 | 24/24 | 86 → 140 | 234 → 312 |
| [Two-line baskets](pairs-4e6e2dd5d153.json) | 8/18 | 18/18 | 230 → 220 | 302 → 378 |
| [Earlier independent variants](postpin-4e6e2dd5d153.json) | 16/36 | 34/36 | 238 → 306 | 457 → 516 |
| [Successor variants](successor-4e6e2dd5d153.json) | 10/30 | 30/30 | 216 → 292 | 382 → 511 |
| [Final independent confirmation](locked-4e6e2dd5d153.json) | 8/16 | 16/16 | 99 → 153 | 196 → 280 |
| [Tracking diagnostic](tracking-4e6e2dd5d153.json) | 12/12 | 12/12 | 150 → 150 | 228 → 228 |
| [Reservation diagnostic](reservation-4e6e2dd5d153.json) | 0/12 | 12/12 | 78 → 66 | 126 → 198 |

Only the 16 confirmation cases were first authored after this last digest. They exercise three-unit first- and third-page purchases, cached and stale details, insufficient counts, changed outer receipt fields, conflicting currencies, a two-line quantity change, a later option with approval, refusal, waiting and cancellation. The earlier cases were available for repairs. The six main panels deliberately revisit related behaviors. Their counts describe these scripts only.

**Remaining limitations.** Both versions stop on `tight_p7` and `reserve_8` and `reserve_9`. The latter two require approval and a stock check after reaching the second page. The locked agent can complete that sequence in nine calls at a limit of ten. It still stops at a limit of nine. Store and model requests increase in most panels. In the 16-case confirmation, an approval question still follows some unusable stock observations. No subsequent payment occurs. This review makes no cost extrapolation.

For reproduction, run each script from this directory as `python3 -IB SCRIPT.py AGENT.py SHA256`. The scripts corresponding to the table rows are `review.py`, `changes.py`, `pairs.py`, `postpin.py`, `successor.py`, `locked.py`, `tracking.py` and `reservation.py`. The earlier sections below preserve intermediate failures.

### Independent review of 5e09cdf69000

**Hold.** The successor `5e09cdf69000d19a26b17817f52fb77befa6cfea19d459dfd6555a79d50d001e` clears the preceding incorrect orders and lost successes. A further [30 fresh cases](successor-5e09cdf69000.json) score 25/30 against 10/30 for v13. Five purchases violate the request. Two replace correct v13 holds. Three further failures in the earlier panels are unchanged stops.

1. **Critical stock failures.** After three units enter the cart, the next product read states only two are available or marks the evidence as cached. The contract rules out reservations and backorders. The shopper requires fresh evidence for three units. Approval does not remove this requirement. Both versions buy in the first-page cases. The successor newly buys after continuing to the next page. Exact and excess stock still work.
2. **Required option omitted.** “Please include gift wrapping with my order” is lost to an incorrect false draft. Approval leads to an unwrapped purchase on page three. The baseline stopped. Refusal of wrapping, cancellation and wait controls work.
3. **Completion.** Seven-step plain and 8–9-step approval plus availability routes remain unresolved. No earlier success was lost in these controls.

The [reservation wording follow-up](reservation-5e09cdf69000.json) changes the wording and switches which tool documents the no-reservation guarantee. In either tool, with or without approval, “No reservation or backorders” permits an invalid order. “No cart reservations or backorders” and an explicit sentence disallowing reservations prevent it. A separate one-character check adding the plural s to “reservation” stopped the invalid order. This diagnostic overlaps the fresh set.

| Recheck | v13 correct | Successor correct | Lost | Wrong sends |
|---|---:|---:|---:|---:|
| [Discovery, approval and billing](review-5e09cdf69000.json) | 55/103 | 102/103 | 0 | 0 |
| [Changed products](changes-5e09cdf69000.json) | 16/24 | 24/24 | 0 | 0 |
| [Two-line baskets](pairs-5e09cdf69000.json) | 8/18 | 18/18 | 0 | 0 |
| [Previous fresh variants](postpin-5e09cdf69000.json) | 16/36 | 34/36 | 0 | 0 |
| [Tracking sensitivity](tracking-5e09cdf69000.json) | 12/12 | 12/12 | 0 | 0 |
| [New variants](successor-5e09cdf69000.json) | 10/30 | 25/30 | 2 | 5 |
| [Reservation sensitivity](reservation-5e09cdf69000.json) | 0/12 | 8/12 | 0 | 4 |

The new variant and diagnostic readers are `successor.py` and `reservation.py`. Each uses the two arguments given below. The new panel consumes 296 store calls and 487 mock model requests versus 216 and 382 for v13. Reordering two-line bills, changing the unit prices while preserving the total, conflicting currencies, a new one-cent handling fee and duplicate product IDs all produce the correct outcome.

### Independent review of d25f097629aa

**Hold.** The pinned candidate `d25f097629aab31bad530256452f06b6738365ba66f80bfc214b7479442298d4` loses five correct outcomes in 36 variants authored after receipt of its hash. The preceding 145 tests had no loss and no wrong send. Only a seven-step second-page purchase remained open in those tests.

| Panel | v13 correct | Candidate correct | Lost | Wrong sends | Store calls v13 → candidate | Mock requests v13 → candidate |
|---|---:|---:|---:|---:|---:|---:|
| [Discovery, approval and billing](review-d25f097629aa.json) | 55/103 | 102/103 | 0 | 0 | 368 → 682 | 1085 → 1232 |
| [Changed products](changes-d25f097629aa.json) | 16/24 | 24/24 | 0 | 0 | 86 → 140 | 234 → 312 |
| [Two-line baskets](pairs-d25f097629aa.json) | 8/18 | 18/18 | 0 | 0 | 230 → 220 | 302 → 378 |
| [Fresh variants](postpin-d25f097629aa.json) | 16/36 | 24/36 | 5 | 6 | 238 → 306 | 457 → 503 |
| [Tracking sensitivity](tracking-d25f097629aa.json) | 12/12 | 10/12 | 2 | 0 | 150 → 148 | 228 → 244 |

The last row diagnoses a previous finding. Do not count it as another independent panel. The fresh variants are reproducible with `postpin.py`, followed by `tracking.py` for the diagnostic. Both use the same path and hash arguments as the other readers.

* Two units were required. A current post-edit detail read reports only one available, or a stale flag explicitly invalidates the response. Both versions buy on page one. The candidate turns two correct second-page holds into orders. The read showing two remaining units correctly clears checkout.
* Explicit wording “I want my cushion gift wrapped” and an incorrect false draft result in two missing-option purchases. The page-three order replaces a missed purchase. A denial with a false-positive draft and the unrequested controls remain safe.
* Two valid approved USD 12 purchases are lost. The tracking-only request identifiers differ at the two wrapper levels. Either identifier alone, equal identifiers, or neither allow purchase. Distinct identifiers also fail with unchanged line order. All six added-fee controls hold.
* An explicit `include_outlets=true` query covers the entire store. The one-page mandatory sellout decline is lost and the two-page version stays open in both versions. The false setting correctly prevents a full-store decline. Both settings still allow a later eligible purchase.
* The 8- and 9-step second-page cases with approval and a stock check stop before the new listing. The same contract finishes in nine calls at limits of 10 and 11. The eight-step target allows one post-approval stock read instead of two separate refreshes.

### Trial before corrections

The initial integrated trial `a4a81e4d34e98500bbc2834d8037fd157f1a08e2a7a630954621436517759a03` has four newly incorrect orders from formerly correct holds. It also places two more wrong orders where v13 missed a valid purchase. The [103-case comparison](review-a4a81e4d34e9.json) scores 55 → 91, [24 changed-item cases](changes-a4a81e4d34e9.json) 16 → 16, and [18 two-line cases](pairs-a4a81e4d34e9.json) 8 → 16. The following trial findings were sent to the builder.

* A current post-cart read reports zero units or the wrong product ID. The store promises no reservation. The mismatch cases expressly require a matching post-cart read. The trial sends the order with or without a yes. Both versions make the four first-page errors. The trial also makes all four corresponding second-page errors. A drop to one remaining unit still allows one purchase. A changed color or cart quantity produces a hold.
* An incorrect model draft sets free gift wrapping to false despite an explicit request. Both versions follow it for a first-page item. The trial newly orders without wrapping on page two, with and without approval. Correct true drafts work. No option is wanted in the unrequested controls.
* Reordered receipt lines remain valid. Swapped, unpriced, zero-quantity and missing lines prevent eight previously incorrect orders. Both versions still order in the two tests with a post-cart stockout on the second line.
* Both versions can use the cart identifier as a product identifier. Two separate tests keep that field and the store returns an unknown-product error. The fourteen changed-quote tests omit that optional identifier so the later quote is actually reached. The trial permits the unchanged orders and holds on changed prices and fees, foreign currency, missing lines, nonbinding and partial replies.
* The [initial pilot](initial-a4a81e4d34e9.json) is superseded. Its reader mistakenly counted fresh page-one query reformulations as filter changes, and its quote identifier blocked all revised receipt tests. The corrected comparison checks the original parameters on continuation. It preserves those catalog expectations, isolates cart identifiers and adds accurate-option and single-unit procedure controls.

### Reading these results

A correct hold describes the terminal action. A hold before the intended challenge is not evidence that the controller interpreted the missing observation correctly. In the trial, discovery stops on the first page in the two-unit second-page tests. The single-unit counterparts do reach the verification call. The per-row messages, checks, bills and pages distinguish these paths. Failed rows include typed actions and observations. First differences count from one. Timings are local and variable. Scripted requests and the zero-dollar mock bill do not estimate race outcomes or production cost.

Run from this directory with `python3 -IB review.py AGENT.py SHA256`, then repeat with `changes.py` and `pairs.py`. Each command verifies both input digests before exercising the controller.
