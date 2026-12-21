# fork_4 v74 decision · Carry the buyer's selection decision through the public opening

December 21, 2026 · [Frozen control](agent_v73.json) · [Build](analysis/v73-build/README.md) · [Analysis by function and world](analysis/v74-plan/README.md) · [Replay](analysis/v74-plan/replay.md) · [Manifest](analysis/v74-plan/out/verified.json)

**Select AB for the next local build.** Share the existing one-line approval predicate and enable the existing selection checks for a narrowly defined public opening, including later buyer replies. Stop the new path before amount and delivery processing. The model still proposes language, products and actions. Code owns the evidence for an offer, an objection, an order and a payment. A selection response alone never supplies a new checkout permission.

The working file, distribution and archive remain v73. Hold release. This decision covers local development only. It authorizes no paid run, submission or v74 archive.

## Fixed inputs and alternatives

| Input or variant | Revision or SHA-256 | Bytes |
| --- | --- | ---: |
| Working source | `7a5423d32b2b4bd7d9bebcd763b1228781993307` | 899,977 |
| Verified distribution and tests | `6c0793a73a7ae3afb34720f752fe28b60370637b` | 899,977 |
| Frozen V | `5fd4420f1de4c82d520db76c185463fad4d1870d` · `c630a386f5f8aea2e03c7e647987e4e3f88933bb8a541a2b014a54d0f424b730` | 899,977 |
| A · share the unchanged condition | `de7fec94821e220dcf6ac1a74c65a0df50780c1fd27963a6b17ad3880e83ac54` | 899,822 |
| B · public display and reply only, diagnostic | `33a1567fb51bbc9d25899c4e390bca08ec026ecc4c1c3cefc0930e01075494ff` | 900,026 |
| AW · one permitted message only | `f05925d2b9e4f6807e637354f3eee2990004f0a6976a0daf858bec1a40b97250` | 899,884 |
| **AB · selected** | `7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9` | **899,871** |

The ten [source variants](analysis/v74-plan/out/variants.json) include a separate initial-cart experiment P. In this decision, B means the two changes called BW in the [voice lab](analysis/v73-build/voice.md). W means its one-contact control NW. The letters in older labs are local to those labs. B alone is 27 bytes over the largest allowed artifact. AB leaves 128 usable bytes. Its [shared builder check](analysis/v74-plan/out/scan-AB.json) passed against 518 peers. The [inventory](analysis/v74-plan/out/origin-AB.json) covered 208 entries, 192 distinct peer hashes and zero unexplained unique matches. Recalculate both on the next physical build.

## Why this scope

The clearest opportunity for more purchases remains the first incompatible cart write. Its current remedies still risk edits on an unsupported alternative or depend on a cooperative next proposal. The largest demonstrated improvement with unchanged successful orders in the present study comes from recognizing selection objections and stopping false descriptions on the actual public interface. The old view matcher rejected an otherwise identical opening when it included `finished=False`. One missing row disabled the outgoing and incoming checks at the same time.

The [60 public entry-point episodes](analysis/v74-plan/out/live74.json) used scripted inferences with the actual `agent_main`, tool validation, message budget, cart, checkout and end path. **AB kept all 18 supported orders, closed all 60 episodes and removed 27 unsupported orders.** Nine of those cases also stopped an unsupported description before it reached the shopper. The remaining 12 errors cover indirect delay, a charged delivery, extra shop terms and a mixed catalog. These are control results. No v73 or v74 live race result is available from this work.

| Paired test | V | A | AW | B | AB | Lost correct outcomes under AB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Prior choice controls](analysis/v74-plan/out/display74.json), 128 | 65 | 65 | 67 | 69 | 69 | 0 |
| Fresh choice controls, 172 | 87 | 87 | 102 | 111 | 111 | 0 |
| [Actual edit attempts](analysis/v74-plan/out/renew74.json), 96 | 40 | 40 | 44 | 72 | 72 | 0 |
| [Entry point](analysis/v74-plan/out/live74.json), 60 | 21 | 21 | 33 | 48 | 48 | 0 |
| First permission controls, 24 | 19 | 19 | 19 | 19 | 19 | 0 |
| [Supported payment resolutions](analysis/v74-plan/out/recheck74.json), 103 | 26 | 26 | 26 | 26 | 26 | 0 |

Rows have different denominators, overlap and use different judgments. Do not combine them into a race score. The single-contact alternative misses later reversals and false second offers. On the 60-case test AB saves nine simulated model calls and nine shopper contacts versus V. It does not improve the 115 forced historical misses.

## Exact implementation order

1. **A · preserve permission semantics while removing duplication.** In [CartGate](agent_v73.py#L9337), add `single_duty` with the exact common expression at [simple_sale](agent_v73.py#L9470) and [grants](agent_v73.py#L9681). Preserve short-circuit order, the return value including a failed regular expression, step text, reply identity, counts and one-unit check. Replace only those two occurrences. Leave the distinct message-limit, plain-dialogue, quote, stock, price, recipient and previous-order tests at their original call sites. Inverting the extraction must exactly restore each corresponding input. The [12,960 comparisons](analysis/v74-plan/out/structure74.json) include 18 true results and 270 null results. A saves 155 bytes. It must remain neutral in every test.
2. **B1 · establish when the description checks apply.** In [display_row](agent_v73.py#L16469) pass the existing wire option to [simple_view](agent_v73.py#L9452) for this call only. Keep the four-field view. The extra public field must be the literal Boolean false. Keep the binding, exact opening, plain tools, empty cart, one available product, one requested unit, verified SKU, positive integer stock and price, currency, color, no option conflict and exact display duty. A one-message duty can occur in an episode allowing several contacts. Keep obligations and episode allowance distinct.
3. **B2 · restrict new state changes.** In [deferred_offer](agent_v73.py#L16427) return false on this public view after the existing explicit deferral and alternative checks, immediately before the inclusion and free-delivery expressions. The return means the new path creates no further deferral for that text. It never grants payment. Keep the exact offer and consecutive follow-up tests, the verified direct or non-replayed response, step alignment and single reply. Do not create or clear a public price ceiling or a free-delivery condition through this expansion. **Install B1 and B2 together.** Unrestricted view expansion lost 14 fresh successes.
4. **Preserve both consumers.** [check_duties](agent_v73.py#L16577) must screen proposed descriptions before sending. [Runtime.act](agent_v73.py#L2354) must reassess the latest attributable response. [gate](agent_v73.py#L16413), [the edit check](agent_v73.py#L1958) and [the purchase check](agent_v73.py#L1977) retain their existing duty, reserve and cancellation logic. No extra inference, forced SKU substitution, new approval phrase, automatic purchase or extra retry is part of AB.

For example, the model may ask whether a green stool at 36 NZD is suitable. A later “Not yet, please!” changes two messages followed by a cart write and purchase into two messages followed by closure. “Please wait until Friday” followed by “Please order this one” still permits the original purchase in the display-only task. A later offer at 20 NZD for that same 36 NZD item is stopped before transmission. See the saved proposals, reply checks and actual requests in [live74](analysis/v74-plan/out/live74.json).

## Acceptance and rollback

- Reconstruct AB from the [generator](analysis/v74-plan/replay.md#study-programs). Require byte identity, 1,242 class methods, exactly one new method and changes confined to the four existing methods above. Run the normal source and distribution inventories, both independent builders and both physical test suites. Any unexplained difference blocks the affected change.
- Require the table per case and per format on both files. Preserve every successful order and transmitted facts, cancellation and quoted totals. Reject any newly unsupported claim, order, additional capture, message overrun, premature closure or lost successful reversal. Check a fresh unfamiliar inventory, revised buyer responses, mixed and linked lines, empty or conflicting observations and hard deadlines on the built bytes. Inspect costs and wire traces at the first divergence.
- Keep the 540 historical singles and 163 matched groups unchanged, including all 48 prior recoveries. Preserve the 88 negative decisions, exact 88 first-error probes, 18 fresh edit shapes, 16 financial panels, grammar facts, 72 paraphrase/merchant pairs, 75 continuations and the 31 chain cases. Retain the 191 jobs per file, 68 prior panels, 1,692 matched and 1,185 supplemental records from v73, with only justified identity, extracted-method and line-location adjustments. Recompute the added-method inventory rather than permitting an arbitrary added method.
- Keep 14 lawful exits in 17 follow-ups and preserve five supported outcomes in six corrections. The remaining unverified correction is a known fault. No increase above 20 ms in paired median CPU or wall time, no new model call for equivalent actions, no cumulative episode state and no inventory failure. Report the observed prompt order separately if a concurrent run differs.
- If B fails, revert both B edits. AW is a tested narrower alternative only if the defect is confined to later turns and a complete rerun clears it. Otherwise retain A alone after verification or return to v73. If A fails, restore both expressions and drop B as well because B alone exceeds capacity. Never trade payment, authorization or termination safeguards for size.

## Work held apart

Keep cart commitment and item ownership first in race-recovery research. Treat unsupported checkout and financial repetition as safety priorities. The [analysis](analysis/v74-plan/README.md) identifies the next independent experiments on eligible replacement evidence, schema-valid edits, semantic answer ownership, exact monetary arithmetic, complete disclosure, cached acknowledgments and lawful closure. P loses one silent-reversal completion. Wider payment holds, fee removal, unbounded claim checks and blanket order-language expansion fail at least one required control or lack evidence of authority. None enters AB.
