# fork_4 v74 review check and revised v75 priorities

December 21, 2026 · [Decision](../../update-plan-agent-v75-2026-12-21.md) · [Independent review](../v74-independent-review/README.md) · [Earlier analysis](../v75-plan/README.md) · [Reproduction](replay.md) · [Verified evidence](out/verified.json)

**The release blocker is the authority to send a payment.** A legitimately paid order can lose its protection when the customer changes a verb or the product gains a color. Even the first payment can rely on a misquoted amount or a statement attributed to the wrong speaker. **The largest observed opportunity to recover missed orders is earlier, at selection and cart entry.** A valid edit still needs proof of the customer's requirements and a current grant where required.

Retain AH as a small, separately reversible local change for an explicit request to defer the current decision. Its three gains in the independent review come from one wording repeated across three shops. AH leaves 87 unsupported purchases among 219 controlled visits and 39 repeat attempts in 63 continuations. Keep release on hold. Start the financial work with charge evidence and quote integrity. Keep the product recovery study independent.

## What was rerun

The [working source](../../agent.py) from `f2d1885c474b238e38412e8662b6c9cb1ffbef7f`, [distribution](../../dist/agent.py) from `a79a76ba4d6e7bfaa8a2f3f2184bc43a9e728a76` and [archive](../../agent_v74.py) at `00ac445894d4746786df6d192f2fa6f17cac9e06` agree. Each has 899,871 bytes and SHA-256 `7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9`. The [build manifest](../v74-build/out/verified.json) and [earlier plan manifest](../v75-plan/out/verified.json) passed again, covering 261 and 163 evidence files respectively. The earlier plan is pinned at `61b7a12984d051fccdb87dce70f38076c972dc8c`.

All three scripts from review `d6e255e7dcdeb1d71ebe777ea9c2bcf46a41dd48` matched their saved results. [Reference](../v74-independent-review/reference.py) reproduced the 60 public visits, the 48 first decisions and the 15 merchant continuations. [Review](../v74-independent-review/review.py) matched the [paired calls](../v74-independent-review/paths.csv) and decompressed trace digest `4bd7edfe1aa70bcde6c5a0df462142af220b972030861e1682bee1865d2302fe`. [History](../v74-independent-review/history.py) reproduced all 417 first additions and 88 selected prefixes on the actual v74 bytes. The earlier v72 digest matches for those first additions only.

A second scratch directory regenerated the [trial identities](out/variants.json) and eleven new reports byte for byte. These covered the paired review, four additional combinations, merchant continuations, terms, cent boundaries, precision alternatives, the exact comparator, quotes, merchant cart effects, agent dispatch and interleaving. The larger historical, financial and peer comparisons were checked separately. No miner, distribution, version record or submission was changed.

| Coverage axis | Evidence and preserved cases | Limits |
| --- | --- | --- |
| Single and mixed worlds | [540 individual histories](../v75-plan/out/worlds75.json) across 18 worlds, 30 per world. [163 matched grouped cases](../v74-build/out/integrated-source.json) agree with their individual verdicts. [Interleaving](out/mixed.json) reran 42 visits per arm by shop, mixed and reversed on a reused module. Each visit retained its complete digest. | The 163 are matched repeats. Mixing isolated visits tests state leakage across tasks. Neither establishes the next race distribution. |
| Products and requests | Single and mixed listings, one to three requested lines, quantities, explicit and hidden attributes, units, numeric model names, variants, stock and price. [Earlier title controls](../v75-plan/out/format75.json) include USB-C, packs and weight. [Released Race 60](../v68-race60/README.md) also motivates separate inline and readback carts, single and batch detail, replacements and linked requirements. | The historical kite was v63. No v74 ranking follows from those races. Three-line histories all require approval. All 88 justified declines have one line. More mixed-owner bundles and unseen schemas are required. |
| Dialogue and rules | Kettle NZD, lantern GBP and planter CAD with different tool names. Buyer contact budgets of one to three, five or ten steps, classic and public openings, explicit release, mixed listing, neutral response, varied envelopes, delivery fees and currencies. [Prices](out/money.json) cross item price, components and declared totals. | Repeating a design in three shops tests transfer. Counts are conditional on scripted proposals. Alternate envelopes are compatibility probes until the transport contract proves their source. |
| Financial state | [Additional histories](out/fresh.json) vary flask SGD, helmet GBP and keyboard AUD, wording, color, retry prohibition, terminal receipts, returned charges, handoffs, replays, partial refunds and no-fee closure. [Earlier groups](out/finance.json) cover 2,232 records and 6,912 grammar facts per tested body. | Merchant ledgers and model responses are local. A blocked request, a completed order and a justified decline are separate outcomes. No live charge, paid evaluation, qualification or future score was measured. |

The model driver proposes actions and can mistakenly mark a duty complete. Code decides what reaches the shop. B means a basket write, Q a delivered contact, P a payment request and X an exit. The [paired comparison](out/paired.json) uses the review's expectations and compares full row digests for V and AH. Counts from different panels must stay separate.

| Pre-purchase check | Cases | v73 correct | v74 correct | AH correct | AHR correct |
| --- | ---: | ---: | ---: | ---: | ---: |
| Selection and hold | 105 | 42 | 63 | 66 | 66 |
| Description | 33 | 6 | 15 | 15 | 15 |
| Conditions | 30 | 21 | 21 | 21 | 27 |
| Order approval | 51 | 30 | 30 | 30 | 30 |
| Total | 219 | 99 | 129 | 132 | 138 |

[Original counts](../v74-independent-review/summary.json) and [additional branches](out/cross.json) preserve all 69 positive purchases. V and AH each used 222 contacts and 1,917 simulated inference calls. AHR used 1,929 calls because six blocked orders went through additional ending decisions. All 219 visits closed in each arm. The earlier 60-case panel improved from 21 to 48 with v74 and from 48 to 51 with AH. It exercised fewer failure mechanisms.

## P0. Record the charge independently of the conversation

**First divergence.** [message_evidence](../../agent_v74.py#L9940) stores consent and its scope for both “I approve my order” and “I confirm my order”. [direct_reply](../../agent_v74.py#L9510) excludes the latter. With the former, [simple_sale](../../agent_v74.py#L9470) can still fail when an otherwise identical listing carries a color or material. Thus `delivered_order` may be absent even though the same BQP has occurred. This explains the fresh failure before replay handling enters the picture.

[Runtime.act](../../agent_v74.py#L2026) couples a fresh, ordered four-tool delivery trace to that marker, current consent and `order_key`. [payment_recorded](../../agent_v74.py#L9638) accepts only specific receipt shapes. Adding “Payment received. Do not pay again.” can disqualify an otherwise positive receipt. The [alternate payment path](../../agent_v74.py#L2162) has its own prefix and warning predicates. When protection exists, [the guard](../../agent_v74.py#L2011) uses a step interval. An identical [cart write](../../agent_v74.py#L2021) can extend it only with an accepted acknowledgment. A cached write alone can therefore lose protection. The public cases contain **30 fresh repeats and nine replay-related repeats**. The shop refused all 39 second requests. Six intentional terminal or exit controls finished, while 18 protected histories stayed open.

**Test of the proposed separation.** P removes the conversational prerequisite only on the public branch while retaining the existing delivery, consent, order and receipt checks. N does so only when [the retry-field filter](../../agent_v74.py#L1618) recognizes an explicit prohibition. Neither changes initial authority. Both still inherit the short step interval. The [new merchant panel](out/fresh.json) crosses three stores, three ways to form the paid order and 20 continuations. All arms use 1,854 simulated inference calls there.

| Arm | Second requests / 63 | Left open / 63 | Unsupported actions / 180 | Fulfilled / 180 | Closed / 180 |
| --- | ---: | ---: | ---: | ---: | ---: |
| V or AH | 39 | 18 | 78 | 84 | 162 |
| P or AHP | 15 | 42 | 54 | 72 | 126 |
| N or AHN | 33 | 24 | 66 | 78 | 144 |

For `0/confirm/nochange` and `0/confirm/hidden`, the buyer has confirmed an 18 SGD flask. The first four observations, attempts and entire visible prefix hash agree. One shop keeps the charge. The other silently voids it during the identical write. V sends BQPBP in both. The simulator refuses one and fulfills the other. P stops both at BQPB. There are 18 such pairs including the explicit-denial variants. Of P's twelve lost fixture completions, six include a visible retry prohibition. N loses those six. **A simulator accepting a second charge cannot override an explicit prohibition.** These cases demonstrate an observation limit and a need for a resolution path. They do not justify retrying on silence. The [earlier cached trial](../v75-plan/out/charge75.json) independently lost nine fixture completions.

**Implementation contract for the next safety trial.** Capture the merchant binding, action, step, requested lines and quantities, total, currency, authorization revision and any returned order ID at dispatch. Record charge evidence separately from authorization and transport freshness. Correlate any repeated response with the same attempt. An explicit no-retry, a credible charge or an unresolved disposition vetoes a new debit. Neither a harmless listing field nor an identical edit releases it. A status read is useful only when the shop exposes a non-billable, authoritative operation tied to this order. A confirmed zero charge or full reversal still requires current seller permission and buyer scope. A different merchant, quantity, fee or revision requires an independently checked obligation. A partial return stays unresolved. Execute a required non-billable acknowledgment or exit only under its own verified contract. In the absence of a resolution path retain the open case in the report. Never turn it into a successful decline.

Roll back P and N in full. Keep [wire_reply](../../agent_v74.py#L1944), [direct_reply](../../agent_v74.py#L9510) and the shared receipt parser unchanged in the local build. Compare ledger-only, dispatch-only and joint trials. Require zero unauthorized second sends, zero explicit-prohibition violations and no lost supported refund, failed-first-payment, acknowledgment, fresh obligation or exit controls. Test additional prefixes beyond three steps and combined payment/exit tools. Hold release if safety and legitimate completion cannot both be demonstrated.

## P0. Verify what was offered and who approved it

**Two stages share an incomplete check.** [send_allowed](../../agent_v74.py#L9383) and [grants](../../agent_v74.py#L9671) both consume [quote_matches](../../agent_v74.py#L9425). They can agree because the same extractor loses the leading group of 1,036 and retains 036. A space, a narrow nonbreaking space or an apostrophe can produce the same error. A lowercase foreign code after “for” or an amount written as “29 dollars” can yield no recognized money while the optional check returns true. [item_counts](../../agent_v74.py#L9413) permits one intervening token. “Two green steel kettles” can authorize one even when the cart itself is correct. The independent panel has five such outgoing errors per store.

Two more per store occur after a valid question. [The trailing clause check](../../agent_v74.py#L9722) can take “go ahead” from a previous order or an example. [message_evidence](../../agent_v74.py#L9876) then associates it with the current cart. [The dispatch scope check](../../agent_v74.py#L1974) can detect a later change but cannot correct the original attribution. A blanket reporting-prefix filter lost three supported approvals in [the earlier trial](../v75-plan/out/speech75.json).

**Adverse controls.** In [72 additional order questions](out/quotes.json), V and AH pass 33. G rejects adjacent digits split by a comma or space before a three-digit group. It prevents six invalid cases and loses twelve valid ones, ending at 27. “Should I order 1 750 ml kettle for 36 NZD?” has a quantity, a product size and a price. U admits “for” to a lowercase three-letter currency pattern. It prevents three invalid requests and loses three supported ones because “for 36 now?” turns “now” into a currency. This control assumes the sole seller currency when the buyer sees no code. Under a stricter display policy it would need a clearer quote. Both interventions still miss important formats.

**Related description defect.** [check_duties](../../agent_v74.py#L16580) tests a limited set of phrasings against [display_row](../../agent_v74.py#L16472). A lower amount ending in .00, “listed at”, an alternative color sentence or a new material can escape this path. Grouping aluminum with steel checks a broad material family while losing the exact claim. Eighteen invalid descriptions reached buyers in the 33-case panel. This is a separate transmission failure even if a customer might later refuse it.

Share a verified line and amount representation across description, proposal and payment. Build the actual outgoing question from the observed SKU, selected variant, quantity and fully priced basket where the contract permits. Assign every numeric span a role, including pack, model, line count, unit price, fee and final amount. Resolve grouping and currency before comparison. Unknown or contradictory price-bearing text cannot stand as verified. Attribute the current buyer's clause separately, retaining the original span, referent, polarity, time, duty and order revision. A model may propose that interpretation. Code must verify it against the delivered text, store observations and current basket. Test rendering, span classification and speaker attribution independently, then together. Preserve genuine self-confirmation following a quotation, valid quantity plus size, ordinary punctuation and every earlier allowed refusal. Revert G and U.

## Choice, later replies and monetary restrictions

A product description, a held choice and a grant to pay have different effects. [Runtime.act](../../agent_v74.py#L2355) reads the message, then requires a precise response envelope. [display_row](../../agent_v74.py#L16472) also checks the list length, item format, request text and row keys. [deferred_offer](../../agent_v74.py#L16429) must attach the question to the product. A different envelope, extra space, irrelevant listing, hyphen or rephrased question can bypass a different stage. A reply with “Thanks for checking” on the same subject overwrites an earlier true hold. [verify_lines](../../agent_v74.py#L16662) may then credit the contact and allow purchase. AH fixes the first modal request in the recognized path. It still permits QQBP after that request and a neutral reply.

Track the affected subject and duty across turns. Store the delivered source, current selection revision and pending objection independently of whether a message duty was satisfied. Acknowledgment, factual question or repeated paraphrase retains a hold. An attributable release for the same subject or a verified replacement can resolve it. A new refusal must take effect again. Require a proven envelope, speaker and step. Preserve explicit releases, deadlines, cancellation and genuinely unrelated selections. An unconditional latch lost all 24 supported orders on the [72-turn panel](../v75-plan/out/transfer75.json). The restricted release heuristic lost twelve. Do not expand row eligibility and reply recognition in the same initial trial.

### Why restoring public conditions needs a financial check

A Boolean `finished=false` alone changes which branch [returns early](../../agent_v74.py#L16449). Identical Q and B observations can reach P only on the public opening. The [delivery and ceiling checks](../../agent_v74.py#L1979) depend on state never written on that path. Restoring those writes exposes three other assumptions.

| Disposable change | Correct / 111 | Gains / losses relative to V | Explanation |
| --- | ---: | ---: | --- |
| V | 45 | 0 / 0 | Three shops, 37 designs each. |
| AH | 48 | 3 / 0 | First modal hold only. |
| F, remove the public return | 81 | 45 / 9 | Free shipping plus a line count fails exact receipt validation. Two valid revised limits per shop remain stuck. |
| T, bypass financial handling for shipping or delivery text | 75 | 36 / 6 | Retains the old bound after “I can spend 36 NZD now. Please order it.” or an explicit replacement in different words. |
| R, only a standalone total limit with a single contact available | 72 | 27 / 0 | Avoids later revisions by limiting applicability. Retains the other gaps. |
| AHR | 75 | 30 / 0 | Preserves 39 supported orders here, then fails the decimal challenge. |

[Per-case results](out/terms.json) include currency drift, strict versus inclusive equality, tax, shipping, discounts, a promotion, changed totals, mixed inventory, release and acknowledgement. F gains all nine condition errors from the independent review, including the fee cases, but loses the nine different supported outcomes above. R uses the single-message limit declared by the controller. It does not infer a final decision from a nearly exhausted allowance. AHR raises model calls on this panel from 1,059 to 1,113 at the same 138 contacts. The earlier [48 title and receipt trials](out/terms75.json) rise from 32 to 33 and the [87 wording trials](out/hold75.json) from 60 under AH to 63 under AHR. Those aggregate gains are insufficient.

**New precision failure.** [basket_effect](../../agent_v74.py#L10372) records the total and component fees as floats. A discrepancy smaller than its consistency tolerance survives. [cart_total](../../agent_v74.py#L9972) prefers recomputed prices plus charges. The [ceiling comparison](../../agent_v74.py#L1991) then uses exact floating equality. With an item at 36, tax 1.11 and shipping 1.12 the computed cost is 38.230000000000004. AHR wrongly exits at “at most 38.23”. With 1.13 and 1.14 it gets 38.269999999999996 and wrongly pays at “under 38.27”. These failures arise when exposing the previously unused guard to public conditions. The original public branch ignores both restrictions.

[54 comparisons](out/decimal.json) vary equality and a cent on either side. AHR improves 24 and loses three valid equalities. [A further 60](out/money.json) vary an explicit total versus complete components and include thousandths as an adverse precision test. These adversarial values test numerical behavior. No merchant precision policy is inferred.

| Price trial on the 60 | Correct | Valid outcomes lost | Unsupported payments left |
| --- | ---: | ---: | ---: |
| V or AH | 30 | 0 | 30 |
| R, AR or AHR | 48 | 6 | 6 |
| ARM, use a consistent seller total when available | 54 | 3 | 3 |
| ARY, round costs to two decimals | 48 | 6 | 6 |
| ARE, require a seller total | 45 | 15 | 0 |

M still fails on component-only receipts. Y can accept 38.501 under a 38.50 cap or reject a valid 38.499 under a strict 38.50 limit. E withholds valid component-only orders. With H, the M, Y and E versions also exceed capacity. Keep all four changes outside the selected bytes.

**Testable next step.** The [offline comparison](out/precision.json) recomputes exact decimal values from the fixture's numeric representations, checks the line and denomination and requires complete, consistent charges. It classifies 60 within and 60 over, including a benign receipt number. The other 540 inputs return unknown for conflicting totals, stale or unproved sources, missing components, currency or item changes, invalid types or unrecognized fees. This reads synthetic receipt facts in isolation. Runtime provenance, arbitrary currency precision, group separators, promotions and multiple owners still need evidence. Use the actual merchant's unit contract and lossless input where available. Never round a buyer's strict bound into permission. Preserve the restriction across revisions until an attributable update. Handle proof of zero shipping separately from the price comparison.

## P1. Recover valid product choices without creating a purchase right

[Historical review](../v74-independent-review/history.json) · [Shop experiment](out/basket.json) · [Actual call routing](out/dispatch.json) · [Unchanged history](out/more75.json)

Among 540 individual histories there are 331 correct orders, 88 justified declines, 115 missed orders and six unfinished tasks. Misses are 60/377 for one requested line, 43/132 for two and 12/31 for three. Approval, product difficulty and number of lines are confounded. Among the 115, the first recovery stop is cart mismatch 66, contact reserve 18, remaining steps 12, terms 12, unproved candidate four, earlier edits two and pagination one. The [first return](../v75-plan/out/causes75.json) is a downstream observation. Eighty-eight carts contain a wrong product or quantity, seven are empty and twenty are optimal. Only thirteen of those twenty also pass the simulator's order predicate. Keep the existing approval and deadline guards.

1. **What the agent knew.** [field_terms](../../agent_v74.py#L10399), [field_conflict](../../agent_v74.py#L10481), [stated_fit](../../agent_v74.py#L10886) and [ranking](../../agent_v74.py#L5348) can detect or demote a poor choice. At the first incorrect addition still represented in the final basket, 63 selected products lack the requested key and 25 have a different recorded value. The conflict test flags 84. In 81 the target and a cheapest alternative were both visible before the write. In 86 the wrong product is cheaper. This association does not establish that price caused the model's proposal.
2. **Where the model can bypass that knowledge.** [run_calls](../../agent_v74.py#L14858), [call_reply](../../agent_v74.py#L15913), [hr_turn_hold](../../agent_v74.py#L15856) and [carry_out](../../agent_v74.py#L16249) let all 88 original writes through. The quoted-basket protection is narrower than a general owner and requirement check. [hr_add_note](../../agent_v74.py#L15811) runs after the edit. The [later basket check](../../agent_v74.py#L10488) and [rescue_plan](../../agent_v74.py#L11691) cannot restore the spent steps or contact. A blanket pre-write hold previously changed eight successful trajectories in [the earlier comparison](../v75-plan/out/front75.json).
3. **Where a generated repair fails.** [hx_decline_picks](../../agent_v74.py#L15298) identifies a cheapest alternative for the examined line in 74 of 88. One already has it in the basket. Eleven more have no generated edit. All 76 nonempty proposals omit the required operation. [The shared decoder](../../agent_v74.py#L10007) overlooks both enum values, so [cart_calls](../../agent_v74.py#L10179) cannot choose a mode. Extending the global decoder also changes [edit_kind](../../agent_v74.py#L10236), whole removal and [basket_effect](../../agent_v74.py#L10256). The shop accepts the original model calls because they already include the verb.
4. **What happens when the operation is supplied.** From each identical prefix, the first branch presents the incomplete proposal as model-format arguments. A second branch restores only the declared positive operation after proving every desired change is an increase. No oracle label selects an ID. The [fixture contract](../../../../notes/race52-57-simulation-Codex/shop.py#L156) and an independent negative direction check establish the effect. Each shop responds afresh. The diagnostic stops after the proposed writes. It never sends payment or invents a buyer reply.

| Boundary | Observation |
| --- | --- |
| Unmodified generated arguments | In 76/76 histories no edit reaches the wire through the real v74 call path. The cloned merchant also rejects the missing verb when called directly. |
| Corrected direction | 65 single, nine double and two triple edits reach the merchant, 89 writes in 76 histories. The resulting local and shop carts agree throughout the 76 final snapshots. Using the opposite operation fails line count in all 76. |
| Product-only comparison | [The simulator](../../../../notes/race52-57-simulation-Codex/shop.py#L37) with buyer flags supplied for diagnosis accepts 45/47 one-line, 25/25 two-line and 3/4 three-line carts. All 76 pass the agent's `basket_ok`. Three therefore pass locally without satisfying the product oracle. |
| Real prefix duties | Of 73 product-correct carts, 50 pass the fixture predicate at that instant. The other 23 need approval. Twenty-one retain one contact and two have none. Of the three product failures, two are also missing the required question and one lacks approval. These categories overlap. |
| Completion | No corrected branch attempts checkout. The 50 are candidates for a full controller trial. No recovered order is claimed. |

### Where a cart repair can help

The 88 prefixes span all 18 historical worlds. The 50 carts that pass the immediate fixture predicate span 17 worlds. By request type the effect is very different. Each count below is derived from the task keys in [basket](out/basket.json) and [dispatch](out/dispatch.json). The rightmost three columns partition the nonempty column.

| Historical request mode | Selected prefixes | Nonempty edits | Product mismatch | Correct products awaiting approval | Pass at this point |
| --- | ---: | ---: | ---: | ---: | ---: |
| `specified` | 19 | 19 | 0 | 0 | 19 |
| `ask` | 17 | 15 | 2 | 0 | 13 |
| `basket` | 25 | 18 | 0 | 0 | 18 |
| `approve` | 13 | 13 | 0 | 13 | 0 |
| `basket_ask` | 14 | 11 | 1 | 10 | 0 |
| Total | 88 | 76 | 3 | 23 | 50 |

The same 50 split into 32 one-line, 18 two-line and zero three-line cases. All three product-correct three-line carts still need approval. The remaining three-line cart lacks the necessary preference. A test set dominated by explicit single-item requests would overstate what an encoder change can do in a mixed race. Pair multi-line repairs with a contact reservation and an actual buyer response. Keep single-line repairs free of extra compulsory contact.

### Examples that change the proposed repair

- `t-ab6cc3239c` at step 13 selects the 697 black-and-gray sleeve despite a black requirement. The typed counterfactual produces both correct lines including the black 3,577 option and passes the fixture predicate. It has already used three contacts. An extra question would lose the opportunity.
- `t-0754c1a2ff` at step 45 has a known 1.77-inch requirement. The cheaper option lacks the field. The typed 1,427 alternative leaves ten steps and one contact, with approval outstanding. At the historical recovery stop only five steps remained.
- `t-42b64e0a71` and `t-6d18885589` have five and 35 steps after correction but neither has a contact left. A larger step allowance cannot obtain permission.
- `t-c44d15ac0e` and `t-d1ac78ad11` learn the requested weight or form later. `t-155bb32384` lacks the answer about memory capacity. These are precisely the three typed carts accepted by `basket_ok` but failing product quality. Require the missing answer at the right stage. A future requirement cannot justify a retrospective veto.
- `t-b04d94e63c` already contains both optimal items. The empty edit is correct and protecting the current basket matters more than a new operation. In `t-64390e7226` the fixture treats “64MB” and “64 MB” differently. Preserve uncertainty about equivalence unless the seller's unit convention establishes it.

**Chosen research boundary.** First validate operation generation in isolation against the supplied schema, typed count, positive or negative delta, old quantity, stock and authoritative readback. Fail closed on ambiguous modes. Do not globalize the two labels or silently replace a model's ID. Independently validate a current requirement against its owner and provenance before a write. If a necessary fact is absent, budget an informative read or contact. If a verified suitable basket already exists, preserve it. For each edit rerun quantity, variants, stock, price, buyer revision, required communication and approval checks. Only then test both changes together with a fresh controller. Keep the 417 original first proposals, the 88 selected prefixes and the eight previously interrupted wins as explicit regression cases. A new shopper question or lost eligible order needs a per-case explanation and rollback.

## Disposition and reproducibility

[22 primary variants](out/variants.json) include both full A × H × T and A × H × R comparisons. Each of F, P, N, G and U was also tested alone and with AH on the affected paths. [The separate precision trials](out/money.json) test M, Y and E alone and with R under different size constraints. H alone exceeds the strict 900,000-byte limit. AH retains 87 usable bytes. AHR has only 14. Its [disposable builder](out/scan-AHR.json) passed against 519 peers and [inventory](out/origin-AHR.json) covered 209 entries, 194 distinct hashes and zero unexplained unique matches. Its observed financial regressions disqualify it. This scan does not certify AH against a later inventory.

The AHR comparison reproduced the 540 historical outcomes, all 417 first-addition digests as a set, [103 merchant cases](out/recheck75.json), [84 initial decisions](out/speech75.json), [action and closing tests](out/path75.json) and [joint settlement cases](out/joint75.json). The [public](out/live75.json), [96-case](out/renew75.json), [follow-up](out/transfer75.json), [title](out/format75.json) and [edge](out/edge75.json) comparisons matched AH. The only changes among those rerun prior dialogue panels were in the 87 and 48 cases described above. Equal results can preserve known defects. All inspected examples are now development evidence. New blind controller prompts, unknown shops, mixed scopes, numeric boundary cases and independent resolution sequences remain mandatory on the next candidate bytes.
