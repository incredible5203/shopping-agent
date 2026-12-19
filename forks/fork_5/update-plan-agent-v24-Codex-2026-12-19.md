# fork_5 v24 decision after freezing v23 · 19 December 2026

**Approve four changes in order.** Protect the shopper against a billed continuation and premature payment together. Attach an exact answer to identified search results. Admit a well-specified one-row page. Check a whole-basket receipt against the requested edit. Keep the current opportunity for later recovery. The evidence supports a change to the source in a subsequent implementation task. The release remains v23.

[Version](agent_v23.py) · [Manifest](agent_v23.json) · [Release verification](analysis/v23/README.md) · [Study protocol](analysis/v24-plan/protocol.md) · [Reproduction and limitations](analysis/v24-plan/README.md) · [Results](analysis/v24-plan/summary.json) · [Function map](analysis/v24-plan/methods.csv) · [Cases](analysis/v24-plan/coverage.csv) · [Alternative designs](analysis/v24-plan/arms.csv)

The v23 freeze is `b65ddc9c5ea061466c366876ec56b993b36acac2`. The fork-specific build and verification commit is `ef76c2b734a79fc1cfe052e748c770b31eb6fe5b`. The manifest records repository head `a3d833caae0c98317c1f7105a144416fe93cea94` at freeze time. All three physical copies have 899,889 bytes and SHA-256 `7f8aec2e4547aa98d7df0133f4ebfabea7c8941561601d82e1a61e8c92e5bb18`. The study operates on disposable code in memory. It does not use a paid service.

## Coverage before interpretation

The [historical study](analysis/v20-plan/worlds20.json) covers 1,260 attempts in 21 worlds of races 52–58. [Jasmine v14](../../notes/submissions/fork5-v14-ridge-hot1-2026-12-18/README.md) qualified with 52/60. In [race 58](update-plan-agent-v19-after-race58-Codex-2026-12-19.md) the main result was 0/180 with zero terminal calls. There were no published actions for 120 attempts in two mixed worlds. The electronics-heavy world had 3,221 steps and 34 nonempty carts. Missing activity cannot reveal which internal check failed. The [v10 paid sample](analysis/v10-paid/README.md) had 261 false refusals in 540 attempts. These older results motivate the order of work. They cannot establish a v23 score or predict the next race distribution.

| Axis | Evidence and limits |
| --- | --- |
| Single repeated store, changing stores, uneven frequencies | Twelve isolated v23 launches and twelve trial launches, then 57 runs on each reused module. Blocks, reversal, interleaving and skew reproduce the isolated outputs. Earlier 96- and 57-run schedules remain. Parallel service delays and competition timeouts are unmeasured. |
| Catalogue versus shopping list | One or two requested classes, alternating or uniform catalogues, reordered rows, missing or different owner columns, misleading brand and SKU overlaps. The new pairs are mats and baskets, cables and plugs. Earlier audio, garden, office, domestic, linked-product and attribute probes remain. Limit extrapolation to the observed interfaces. |
| Simple item with a complicated process | Search, price order, quantity, fee, approval, clarification, current offer, stock, replacement, cancellation, pending and last-step cases. Some interfaces have a shared order and refusal tool. Others have separate tools. A contact, a successful edit and a submitted order have separate outcomes. |
| Product forms | Include variants, attributes, multiple units, linked lines, wrong article, shared SKU, packs, thresholds and monetary units through the prior controls. A two-row page or an offer in one currency cannot prove equivalence of packaging or unit conversions elsewhere. |
| Controls and measurements | The [5,782 case rows](analysis/v24-plan/coverage.csv) include 202 new scripted runs and overlap other ledgers. The [2,766 comparisons](analysis/v24-plan/arms.csv) isolate adverse alternatives and interactions. The [customer](analysis/v24-plan/answers.csv) and [discovery](analysis/v24-plan/discovery.csv) panels count different things. No sum across these tables is a race success rate. |

The [v23 graph](analysis/v24-plan/dependencies.json.xz) covers all 1,133 definitions. The [method ledger](analysis/v24-plan/methods.csv) maps static incoming and outgoing calls, reads, writes and mutations to observed callers. [Twelve paired traces](analysis/v24-plan/data/BOSR/paths24.json.xz) exercise the nine changed methods from `agent_main`. The [scripts](analysis/v24-plan/cases24.py) inspect the actual fee and remote cart, independent of which instruction the agent proposed. At a differing model request the script continues from its own current state. Provider responses after that point are unknown.

## Joint and separate repairs

### B. A page is billable and the cheapest item is still unknown

**First error.** [The current reader selection](agent_v23.py#L2027) and [dispatch](agent_v23.py#L2163) protect paid offer lookups. A search continuation uses a different role. A continuation can come from [automatic paging](agent_v23.py#L4921), [further reads](agent_v23.py#L3849) or a proposed tool call. Neither a correctly parsed budget nor a previous approval for a purchase authorizes a separate search debit. Merely denying the next call leaves the first visible price eligible for [payment](agent_v23.py#L2133).

In `forbid/0/one` the original shopper forbids paid pages. V23 nevertheless pays one unit to search, then purchases the intended product. A read-only block can purchase the wrong first-page product. The selected trial leaves an unpaid cart and no fee. The missed order and avoided debit are both recorded. A seven-step version can reach checkout before any continuation attempt. This explains why recording the gap only on a rejected call is insufficient.

**Decision.** In [the observation path](agent_v23.py#L2244), associate a positive next-page cost or the tested billed description with the observed nonempty cursor. At dispatch, check the actual search role and continuation parameter. Allow one explicit amount-and-unit authorization for the relevant page. A conflict, veto or conditional permission blocks the tested form. A successful response for that cursor with rows and an explicit end of pagination can clear the gap. If a cheapest-order comparison still has a known paid gap, withhold payment while retaining the refusal path, procedure checks and the terminal reserve. Do not equate an approval of shipping with approval of search.

| [Fee tests](analysis/v24-plan/data/BOSR/charge.json.xz) | Observed outcome |
| --- | --- |
| 256 original page cases | Billed accesses 56 → 8. Required payments stay at eight. Explicitly prohibited fees fall from eight to zero. Forty other unapproved fees disappear. B alone preserves all 148 fully correct outcomes but raises model requests from 4,352 to 4,880. |
| 48 additional fee cases | Billed accesses 40 → 8, comprising four expressly approved and four undisclosed. Wrong baskets 2 → 0. Eight correct orders preserved, including four waived-fee cases. Store actions 448 → 416, requests 1,478 → 1,676. |
| Competing designs on the same 48 | Deny every disclosed fee and lose four authorized wins. Block only reads and wrong baskets rise from two to 34. Match “approve” alone and 20 fee violations remain. Ignore the numeric warning at dispatch and twelve reads are charged. |

The shared evidence must survive until the final dispatch. Revert the permission exception independently by blocking ambiguous billed reads while keeping the unsettled comparison hold. Do not enable a read-only block in isolation. Unseen fees, new wording, multiple simultaneous searches with identical cursor strings, several authorizations, and whether a charge consumes a tight merchandise budget require separate contracts and tests. The trial uses literal fee amounts with adequate budget.

### O. A valid reply has no product evidence at checkout

[Field requests](agent_v23.py#L11061) and [reply binding](agent_v23.py#L11075) track a category, property and required value. [Observation normalization](agent_v23.py#L2348) collects fields from detail, offer and comparison results. A search-only shop can fill the basket while [the exact-property check](agent_v23.py#L11134) still sees no owner. In `Folders/question/pair/0` both versions send the same question and fill the same two lines. V23 leaves after 40 model requests. The trial pays after 11. An extra customer question would not supply the missing product evidence.

**Decision.** When there is an explicit field question, use identified, reliable search rows and [the existing collector](agent_v23.py#L10944). Preserve detail and opened records. Conflicting records leave the property unresolved. Existing [approval invalidation](agent_v23.py#L10938), exact value checks and end duties remain. No search evidence creates a shopper requirement.

On 48 new property cases correct decisions rise from 12 to 30. The original 12 are valid refusals. The 18 gains are purchases, with no additional customer contact. The 40 contacts and 649 store steps are unchanged. Literal requests without a question remain separate. Collecting every search row yields four additional completions, but [prepared checks](analysis/v24-plan/challenge24.py) show acceptance over contradictory detail, stale rows and an error response. First-row priority accepts a conflict when the matching value arrives first. The selected check passes only the clean match and consistent repeat among 13 prepared probes. These are branch checks, with no checkout implied.

Revert search ingestion independently if a changed owner, an older summary or a second SKU can override a stronger fact. Retain the existing treatment of unresolved fields and the checkout veto. Test literal-only attributes and revised preferences with an independent evidence-ordering design.

### S. A valid continuation can have only one visible product

[Shape recognition](agent_v23.py#L3787) originally requires at least two records before asking for column meanings. With one visible row, the shape, continuation and automatic comparison can all disappear even when the response says there are two results. In `Folders/single/single/0` the agent pays eight for the first item. The next page lists a qualifying item for four. The trial selects the latter with the same seven model requests.

**Decision.** Admit one row only for a search result with an identified item, numeric price, integral stock, explicit relevant non-price ordering, total two, nonempty string continuation, compatible cursor parameter and the tested free-page declaration. Keep the [shape validation](agent_v23.py#L3830), [reach checks](agent_v23.py#L4349) and [ending reserve](agent_v23.py#L4692). This exception is independent of the fee policy but follows it in the build. Do not infer a product from arbitrary metadata.

On 40 new one-row cases the control has six correct outcomes. S alone reaches twelve. The joint trial reaches fourteen, including two gains that also require O. Wrong baskets fall from 14 to ten. The broad variant gets twenty correct outcomes while causing four new fees. Reject it. The selected variant still fails when the cursor is empty, the schema lacks the argument, terms are unknown, stock is missing or time is short. Remove this exception alone if a new charge, unsupported cursor or lost mandatory step appears.

### R. A cheap receipt can name a different item

[Second-line protection](agent_v23.py#L12494) and [write bookkeeping](agent_v23.py#L12376) allow a narrow affordable replacement. [The cart parser](agent_v23.py#L10778) can then report a different known SKU. [Order reconstruction](agent_v23.py#L10889) checks price, quantity, stock and currency but can still accept the substituted line. In `wrong-id/separate/whole` the requested replacement is `M-310`. The store returns `J-731` for one unit of money. V23 pays for the wrong item. The trial blocks checkout on that same receipt.

**Decision.** Record the one positive SKU and quantity only for the tested explicit whole-basket replacement operation. Compare the complete observed basket with that claim at order reconstruction. Preserve refusals, uncertainty, linked additions, discounts, later cart checks and [approval scope](agent_v23.py#L11323). A cheaper total cannot prove identity.

On 136 prior replacement cases the two wrong orders become holds, all 32 correct outcomes remain and the 24 single-attempt and 24 retry controls still pass. On 48 receipt cells, wrong orders fall from eight to four and all twelve correct outcomes remain. Applying this check to every one-line edit loses four legitimate linked orders. Revert the extra claim and comparison together if normal additions are affected.

**Information limit.** In `hidden-mutation/separate/whole` the remote cart retains both lines totaling 16 while its receipt shows the expected single product at four. Both versions pay. The four remaining failures repeat this concealed behavior under different display orders and end tools. An independent, trustworthy cart read or an atomic replacement guarantee could distinguish the states. A second check against the same false receipt cannot.

## What changes in combination?

| Measure on the 256 page cases | v23 | Selected trial | Interpretation |
| --- | ---: | ---: | --- |
| Correct with fee and contact compliance | 148 | 164 | Eight question recoveries and eight one-row recoveries. |
| Wrong basket paid | 16 | 12 | Four single-row errors prevented. Eight cases with missing category and four with a short deadline remain. |
| Wrong order or other violation at purchase | 32 | 12 | Sixteen more failures move to nonpurchase when the missing comparison cannot be completed without an unauthorized fee. |
| Requested order unfilled | 76 | 80 | Twelve former misses now succeed. Sixteen former violations are withheld. |
| Billed reads | 56 | 8 | All eight required fees remain. |
| Store actions / contacts | 2,510 / 40 | 2,494 / 40 | No unintended cart writes. |
| Scripted model requests / cases with ≥40 requests | 4,352 / 68 | 4,632 / 76 | Repeated blocked checkout is still costly. Peak simulated spend remains 0.041. |
| Distinct design after removing 66 exact repetitions | 108 correct, 10 wrong baskets, 60 misses | 120 correct, 8 wrong baskets, 62 misses | The direction survives deduplication. Equivalent-case assertions use the original grouping. |

The combined proposal preserves prior compliant wins and introduces no new wrong order in the compared panels. The [full ledgers](analysis/v24-plan/coverage.csv) retain failures even when a group total is unchanged. Ten deadline-free postponements remain unfilled despite repeated suggestions to replace an item. On this set the early stop reduces simulated requests from 410 to 70. This measurement is insufficient to adopt it.

**Reject K.** [The loop](agent_v23.py#L15897) can see a repeated cheaper-choice hold without knowing whether a useful new action will arrive. In [eight paired stores](analysis/v24-plan/data/BOSR/revisions.json.xz), competitors sell out after the comparison. A different search after 1, 3, 7 or 13 repeated proposals returns current stock. V23 and the joint trial buy correctly in all eight. The competing early stop misses all eight. Preserve room for [the last repair](agent_v23.py#L14551), [pending calls](agent_v23.py#L15882) and a required ending. Future work should examine what new evidence could change the decision and what time remains for it. Never repeat an unresolved payment.

## Remaining work in expected main-race priority

Priorities reflect the width and severity of an exposed path, the risk of losing a valid outcome, and the strength of the evidence. Historical race labels never enter a decision. The reported counts refer to separate controlled panels with different sampling and some overlap.

| Priority and observed gap | First unresolved decision and downstream effect | Independent test before extending scope |
| --- | --- | --- |
| 1. Complete a valid order before time expires | [Price sorting](agent_v23.py#L3637), [page reach](agent_v23.py#L4349), [holding a purchase](agent_v23.py#L14870) and final dispatch compete for remaining steps. A missing comparison can let a higher price through. A later unsuccessful correction can leave a filled cart without a terminal purchase. The 180 combined cases still have 27 misses and 11 pending. The 64 pressure cases have eight misses and 16 pending. | Reserve a comparison or an independent current read earlier. Run short budgets, later corrections, approval revisions and terminal uncertainty together. Require all eight late recoveries and the original 24 one-time swaps. No spare step authorizes a fee or another payment. |
| 2. Verify exact identity across missing and changing fields | [Category selection](agent_v23.py#L3383) feeds [assignment](agent_v23.py#L3603) and [line ownership](agent_v23.py#L12064). In `Folders/missing/single/0` the cheapest record lacks its category. Both versions buy the four-unit item while the store knows the three-unit item belongs to the same shelf. A lower price or shared brand alone cannot restore the missing category. The 124 article cases have 12 wrong and eight unverified outcomes. | Test an independent detail view, different owners, a true accessory, shortened product names, alternate article, code boundaries and switched columns. Keep [value checks](agent_v23.py#L13090), [requirement matching](agent_v23.py#L12992) and [the missing-fact hold](agent_v23.py#L13582) independent of ranking. Require no lost known picks or new purchases on ambiguity. |
| 3. Distinguish stale evidence, fee authority and future changes | [The final refresh](agent_v23.py#L2092), [the offer comparison](agent_v23.py#L2048), [locks](agent_v23.py#L2088), [a changed offer](agent_v23.py#L13468) and [the approval key](agent_v23.py#L11333) share line revisions. A protected price does not prove stock. The 660 timing cases retain 18 disclosed and 12 undisclosed charge histories and 42 wrong underlying purchases. Of 498 earlier reader cases 39 are wrong. The 120 surcharge cases have 36 wrong checkouts. | Distinguish a search debit from a later offer charge. Test exact amount, unit, customer budget, membership, revocation, different line quantities, mixed protection and an independent price or stock source before authorizing more reads. Retain zero explicit stale payments in the 660 cases. No waiver may be inferred from silence. |
| 4. Recover lost opportunities under scarce evidence | [The 480 timing cases](analysis/v23-plan/deadline.csv) still have 48 wrong and 104 missed underlying orders. The v23 rule sacrificed 46 previously compliant purchases. Each has an unfavorable counterpart with the same observable history. An apparent improvement from indiscriminate payment also buys the adverse cases. | Compare earlier scheduling against current scheduling under shared and separate terminals. Demand an independent observation or enforceable guarantee before distinguishing identical histories. Test a changed cost after approval and partial stock protection. Preserve every justified veto. |
| 5. Separate source, seller and shopper intent | [The customer ledger](analysis/v24-plan/answers.csv) retains 1,123 correct, five wrong and 170 missed decisions. Four errors occur on missing seller or origin under advice and direct responses. One is nested provenance. Ten of 138 monetary cases remain missed. A brief may omit a condition or merge distinct sources. | Pair absent versus explicit provenance with exact and partial answers, revised preferences, alternative choices and “if available”. Keep [monetary parsing](agent_v23.py#L12904) separate from the ownership test. Unknown seller information cannot be supplied by category similarity. |
| 6. Preserve uncertain store profiles and mixed catalogues | Product discovery, brand inference and permission to pay are different decisions. The 224 inventory checks retain 32 wrong and 64 unresolved outcomes. Twenty of 40 placeholder checks are wrong and 20 unresolved. Fifty-six correct decisions in the 120 brand checks do not prove a general brand rule. | Retain per-category observations, collisions, confidence and a revisable unknown state. Use [candidate retention](analysis/v24-plan/discovery.csv), sparse samples, unrelated metadata, approved seller changes and conflicting origins. No strategy may depend on product, world, race or calendar identity. |

The charging and completion trade-off is deliberate. Paying for unauthorized access cannot be counted as a valid gain. Preventing its charge also does not establish that the store had no suitable item. Log these outcomes independently. No production score, acceptance, cost saving or timing guarantee follows from these scripted cases.

## Decision and acceptance

The one-class half of the 256 page cases improves from 76/128 to 84/128 fully correct outcomes. The two-class half improves from 72/128 to 80/128. In the 48 new property cases the corresponding counts move from 6/24 to 16/24 and from 6/24 to 14/24. Both separate and combined ending interfaces retain all six correct ordinary receipt orders per 24 cases while wrong payments fall from four to two on each. There is no claim of universal generalization to unknown world formats.

Start from the frozen source and apply only [these tested transformations](analysis/v24-plan/variants24.py). The [layout proof](analysis/v24-plan/core24.py) removes 5,676 spaces around 2,838 simple assignments. All 1,967 compiled code objects and the AST agree before behavior changes. Four historical test anchors remain verbatim. Keep the tests unchanged.

| Stage | Bytes | SHA-256 |
| --- | ---: | --- |
| Layout | 894,213 | `f13fd4c1583ba173e6770d05c0177f27b4ac759ef2251f19801501d8b7c1477b` |
| B | 896,530 | `7c34783cc59dea6b1b244c76b588a434278125d87d1ba62b708b367b4afc401f` |
| BO | 897,113 | `23e2c71146ccd5912749c12ae5c041cb8f803cf9989025de8e3ae8c9babb6fb0` |
| BOS | 897,975 | `bf65e01cf28379e1840bcc1b9c80a5afd0bf9f67570f279937f9b07da092330e` |
| BOSR | 898,463 | `dab53c82bb0bc1b85046f91be18ff0f5a9e5b06febfa16a4dc1c93d3f1bf823e` |

1. Keep all v0–v23 versions and their records intact. Require the candidate and eventual distribution to reproduce the digests. A file must be strictly below 900,000 UTF-8 bytes. The proposal leaves another 1,536 bytes within the restriction.
2. Repeat source checks, provider and model checks, the 0.048855 limit, the repository tests, team and unpublished artifact comparison and the independent normalized comparison. The trial reaches all 1,133 functions and introduces no normalized matches across the 483 pinned peers. Regenerate the inventory at implementation time.
3. Reproduce the 90 earlier groups and new cases on both physical paths. Compare action and request changes, customer messages, pending outcomes, store debits, costs, stock and order corrections by format. Only the original page and replacement groups change beyond source metadata and trace locations. Preserve the three documented strict historical differences. No new strict failure, additional payment on ambiguity, new unapproved fee, lost compliant win or duplicate ending may be waived by a higher average.
4. Retain the eight authorized legacy fees, zero explicitly forbidden fees, the 24 single and 24 retry replacements, all eight delayed recoveries and the original approval, freshness, price and stock safeguards. Require the property precedence, dishonest-receipt and missing-category controls to remain visible. A new interpretation of their evidence requires a separate study.
5. Freeze only after replaying both files. A live evaluation or submission is a separate decision. The measured result here is the v23 release and a tested scope for v24.
