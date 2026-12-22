# Why fork_2 v108 still loses purchase and cart authority

22 December 2026 in Berlin · [Frozen source](../../agent_v108.py) · [Verification](../v108-build/validation-Codex.json) · [Design](design-Codex.md) · [Experiments](README.md) · [v109 decision](../../update-plan-agent-v109-Codex-2026-12-22.md)

## Read the results by contract

The most consequential remaining failure is a real checkout call in the simulated store after an information request, a change of goods, or a fee increase. A second family reaches a correct receipt by making an earlier forbidden edit. Another family blocks a purchase the buyer actually approved. The earliest different decision matters because a checkout guard cannot undo an edit that the store has accepted.

| Control group | Frozen v108 | Evidence and scope |
|---|---:|---|
| Main shop contracts | 34,624 / 34,640 | [All failures](ledger-Codex.tsv) include an early edit. All 10,672 compliant purchases remain. The wider shop screen contains 39,554 observations. |
| Chronological controls | 8,208 / 10,704 | [First offending operation](timing-Codex.tsv) separates 2,112 premature edit visits, 336 missed restarts and 48 seller conflicts. No prohibited charge here. |
| Extended conversation study | 4,401 / 8,597 | [Per-case records](comparison-Codex.tsv) include 5,109 prohibited edits, 1,664 apparent final successes with an earlier fault and 384 misses. The original 7,541 conversations contribute 4,329 successes. |
| Price and permission study | 706 / 788 distinct | [Original and new wording](verified-Codex.json) contributes 844 rows before removing duplicates. The original 496 distinct visits miss 34 purchases, with 48 further misses across the extra cases. |
| Earlier product changes and equivalent orders | 5,296 / 6,040 | [744 failing visits](backlog-Codex.tsv) include 392 prohibited purchases, 104 prohibited edit visits, 176 misses and 72 repeated refusals. Count each case once even when the receipt also failed. |
| Broader numeric wording | 2,392 / 3,312 | [New combinations](wide-Codex.json) cross 23 word quantities and matching digits, 36 buyer contracts and two tool arrangements. This is a stress test of a known weakness. |

These denominators overlap. The original shop, price and dialogue sets use different constraints. An older revision case may recur in a later panel. No aggregate across rows is valid. These are local results with scripted decisions. No claim follows about a live model, cost, qualification, or race ranking.

## Dependency inventory and tracing method

The [static index](graph-Codex.json) covers 38 classes, 1,287 functions, 6,375 call sites, 19,126 names by scope and 56,560 sites. [Variable records](variables-Codex.tsv.xz), [function records](functions-Codex.tsv), [field writers and consumers](state-Codex.tsv) and the [compressed graph](graph-Codex.json.xz) support per-name inspection. There are 613 fields, 267 written by several functions and 189 shared between feature areas. [Bytecode flow](flow-Codex.json) links 45,390 loads to 47,805 possible edges across 2,138 scopes. The 1,710 loads with multiple potential origins and [43 conditionally read bindings](conditional-Codex.tsv) identify places to inspect. A static edge alone does not demonstrate a runtime defect.

[Instrumented v108](trace-Codex.json) observed 307 of 317 tracked Loom fields at 1,332 sites in 1,222 visits across 28 panels. The [repeat on the numbered file](repeat-Codex.json) preserved the input order, initial values, access sites, 40 sampled transitions and component summaries. Of 3,421,256 versus 3,418,682 accesses, all differences are 858 fewer reads each of `adopted`, `items` and `owners_seen` in [CatalogRows.owner_of](../../agent_v108.py#L3657). Those counts do not establish an outcome change. Ten fields were unobserved, including `cancel_pair`, `card_ok`, `failed_scope` and `renew_at`. Coverage is incomplete.

[The 16 primary failures](ledger-Codex.json) contain 4,704 recorded calls with before and after values. The [matched success and failure](first-Codex.json) differ in the buyer's answer and script. [Their function traces](routes-Codex.json) cover 7,143 calls. [124 selected histories](branches-Codex.json) and [17 intervention comparisons](causes-Codex.json) connect state changes to actual seller calls. The traces were checked against executions without instrumentation. The order tests vary the sequence of separate visits. They do not simulate several buyers sharing one live account.

## Causal paths and independent interventions

### 1. The buyer's quantity decides whether the approval rule is recognized

[GROUND_NUMBERS](../../agent_v108.py#L965) already knows quantity words beyond five. [Runtime.order_pattern](../../agent_v108.py#L2091) uses a separate map ending at five. The structured items can correctly contain eight units while the reconstructed pattern rejects “eight relief dies”. The digit 8 matches through a different branch. The item identities, accessory link, stock, price, number of units and the shopper's reply agree in the paired trials.

The mismatch reaches [opening_block](../../agent_v108.py#L2094), [read_budget](../../agent_v108.py#L2281), [request_scope](../../agent_v108.py#L2962) and the opening price and approval checks in [note_reply](../../agent_v108.py#L8213). In [the example with eight dies](quantity-Codex.json.xz) the shopper asks when the order would arrive. The digit version sets `delivery_turn=1` and withholds payment. The word version leaves the turn unset and `purchase_hold` returns an empty reason. The local store accepts payment. Replacing just the quantity map restores the hold. A similar mismatch loses protection after cancellation.

* [The six-through-ten comparison](quantity-Codex.json) repairs 160 prohibited payments and 80 prohibited edit visits among 560 word forms. The 560 digit forms retain all effects. The first attempted boundary still leaves 22 payments and 12 edits on “eleven” in [1,008 control visits](expanded-Codex.json).
* Reusing the unambiguous single-word values in the existing map brings the word side from 805 to 1,587 correct out of 1,656. The digit side stays at 1,587. The [3,312-visit screen](wide-Codex.tsv) eliminates 506 prohibited payments and 276 prohibited edit visits. Per-unit cost is 11 cents in this screen so a large quantity stays inside the same budget. All 138 remaining failures are 92 restarts and 46 repeated refusals. The screen does not cover compound numbers, dozens, pack conversion or arbitrary languages.
* On the original [4,576 spelling and product contracts](products-Codex.json), 4,088 become 4,328. Another 280 visits change only the internal state digest. Seller actions, result, requests, contacts and effort of those 280 agree exactly. Fixing quantity recognition leaves all four separate revision panels unchanged.

### 2. A price withdrawal and a withdrawal of consent share a prefix

[Interview.send](../../agent_v108.py#L7894) hands the original envelope to [note_reply](../../agent_v108.py#L7917). The latter records delivery, extracts the words, checks the approval context and calls [record_spending](../../agent_v108.py#L2395). Four methods write `pay_term`. Only `read_budget` writes `scheduled_cap`. [The compass trace](causes-Codex.json) shows that the new ceiling of 1,400 cents has already replaced the old 385-cent term for a 386-cent order. [reply_holds](../../agent_v108.py#L10646) still stops on “I withdraw”. The refusal is stored in `refused_baskets`. [approval_hold](../../agent_v108.py#L10375) checks the terms again. Adjusting just the first decision leaves the second reader inconsistent.

A related failure occurs with “final total”. The grant matcher at [8080](../../agent_v108.py#L8080) fails to carry the old ceiling, and the condition matcher at [10654](../../agent_v108.py#L10654) cannot read the new subject. In the 503-cent order the 117-cent fee is already present. The failure occurs in recognition and retention. The inclusive comparison should pass and the strict comparison at equality should fail. The [two isolated treatments](verified-Codex.json) recover 68 and 14 distinct purchases respectively. The [combined result](scaled-Codex.json) retains all 96 prior purchases, restores 82, preserves every cart and customer contact and increases no individual request count.

**A successful price test concealed a serious defect.** The [first withdrawal trial](first-price-Codex.json) caused eight additional proposal requests after failed delivery. An initial [restriction to the scheduled approval](bound-Codex.json) avoided these increases and passed the broader 788 price visits. On [68 independent context cases](context-Codex.json) it newly paid 24 times. Five nonbuyer or unknown envelopes caused 20 and two simultaneous price restrictions caused four. A single stored minimum cannot say how many constraints it represents. A second [final-total study](actors-Codex.json) independently exposes 20 unauthorized charges. [Checking identity alone](strict-Codex.json) leaves four. Checking only the number of directives leaves 20. Both checks are mandatory.

The final trial binds a single original reply to a delivered, direct approval exchange with one scheduled ceiling and one matching prohibition. Only exact, anchored affirmative forms can use the special reading. Ambiguous senders, embedded quotations, failure markers, a distinct budget and unresolved restrictions continue through the existing guards. The [withdrawal](scale-scope-Codex.json) and [final-total](scale-actors-Codex.json) screens each recover eight authorized purchases with zero new charges. Each also leaves four positive no-limit cases unhandled. The number of literal “do not” phrases is a conservative filter inside an already recognized brief. It is not a general natural-language proof of unique scope.

### 3. Price, basket contents and edit permission are separate

[The reset in note_reply](../../agent_v108.py#L8019) can clear `cart_pause`. [8218–8219](../../agent_v108.py#L8218) preserve it for “use” or “select” plus a wait, while “choose”, “pick” and a bare wait can leave it false. `fixed_at` still holds the old revision and lines. [Runtime.act](../../agent_v108.py#L2110) reads the pause before dispatch. [purchase_hold](../../agent_v108.py#L12977) sees the changed basket later. In the [four-answer irrigation example](causes-Codex.json) the agent adds two units and then refuses payment. The scoped intervention preserves the pause, avoids that write and still ends safely. The general availability of a product was never the missing fact.

[Testing the changes separately](pilot-Codex.json) recovers 24 visits each, with disjoint changes. In the [8,597-visit comparison](scale-Codex.json), 144 additional visits pass and 192 forbidden writes disappear. All gains occur when the reply precedes preparation. A late preference cannot undo the earlier write. The wider waiver trial adds 17 pilot successes but clears a spending term across an interruption. This requires independent replacement and mixed-authority tests before adoption.

### 4. Edits between replies need a different repair

[The chronology ledger](timing-Codex.tsv) separates 3,072/3,072 when all replies arrive first from 960/3,072 when preparation intervenes. At [8233–8237](../../agent_v108.py#L8233) a numerical answer updates `cart_rule`, `fixed_at` and the minimum amount. It reasserts the pause only at the contact limit. [run_cart](../../agent_v108.py#L4585) calls [cart_calls](../../agent_v108.py#L10925) and dispatches through `act`. All 2,112 affected visits first violate edit authority after answer two. The 2,816 writes include a later correctly paid order in 960 otherwise misleading successes. A permission received on turn three cannot justify the edit on turn two.

| Disposable intervention on 1,031 histories | Gains | Evidence against adopting it |
|---|---:|---|
| Pause every protected price reply | 253 | 179 visits acquire new faults, five prohibited charges, 67 expected payments disappear and 32 paid receipts are wrong. |
| Save an intended basket only in the fallback writer | 138 | 107 new faults, two prohibited charges and 51 expected payments disappear. Other writers still act. |
| Resume the saved target on a later grant | 219 | 26 new faults and 12 changed nonempty write sequences. The seller's revision, quantity ownership and the point of dispatch are still coupled. |

The [per-visit differences](pilot-Codex.tsv) count a lost payment even on an already flawed path. None of the three variants loses an entirely correct visit. That aggregate would conceal the adverse changes. A preliminary resume prototype passed a list where [assignments_fit](../../agent_v108.py#L12924) requires a quantity map. Only the corrected prototype was scored.

### 5. Seller proof can arrive too late

For all 16 [primary failures](transition-Codex.tsv) the cart starts empty. A customer grants an edit and payment only if delivery is free. [8253–8255](../../agent_v108.py#L8253) set `free_due` and `fee_turn` but skip the pause with no view or lines. The third seller call changes the basket. [checkout_observed](../../agent_v108.py#L13586) and [free_shipping](../../agent_v108.py#L12971) can then block later actions. The correct refusal still leaves an unauthorized change. The matched direct-grant visit has the same tool sequence and a different permission.

Across [768 seller cases](fees-Codex.json), blocking every unknown first fee prevents 80 forbidden changes and loses 16 valid purchases. A safe next step requires evidence from a current read-only quote for the target basket. Absence, a boolean, a conflicting fee, an expired revision and an integer zero must remain distinguishable. If proof is unavailable, count an unresolved purchase and preserve the cart. Reserve the final action before requesting a fresh view. In 48 separate conflicting quantity observations, [quote_lines](../../agent_v108.py#L13500), `pending_write`, `count_lock` and [refresh_checkout](../../agent_v108.py#L13658) cannot establish a unique quantity. Twenty-four short visits exhaust their budget. Check the seller revision and the remaining ending cost together. Keep the payment hold until the conflict is resolved.

### 6. Changed products, cancellation and repeated refusals

The [older product ledger](backlog-Codex.tsv) and [instrumented examples](quantity-Codex.json.xz) separate faults that quantity recognition does not fix.

* An equal-price lamp substitution followed by “Get my permission first” clears the 298-cent term and does not renew `delivery_turn`. The two questions lead to a cart change and purchase. A later arrival question after a fresh grant can also clear the live term. One lamp then costs 301 cents against the earlier 298-cent limit. Bind the latest consent to the new product, quantity, fee and quote revision. Preserve independently active limits and explicitly invalidate the old product grant.
* A cancellation after switching lamps sets `cancelled_order` and prevents checkout. The direct edit path still accepts a lamp before refusal. Use the same identified cancellation event at proposal and dispatch. A price waiver or a preparation-only reply must never release both actions.
* In [the six-turn restart](branches-Codex.json.xz), `resumed_at` advances to 2 and 5, while `cancelled_order` survives the final payment directive. [refusal_stands](../../agent_v108.py#L10326) returns the old cancellation before checking exclusions. The isolated restart treatment required an active price term. That term is absent in this example. The trial changes no pilot outcome. A safe restart must establish who renewed which order, then recheck exclusions, price and basket approval. Clearing all refusal state would also erase seller and item restrictions.
* A rejected absolute write for a ticket embosser is followed by a die proposal and another embosser attempt. No line is accepted. Track a refused operation by seller revision, target line and intended quantity. A retry needs a material state change. Never apply the same increment twice or let an old refusal block a distinct substitution.

The [four revision groups](products-Codex.json) still miss 80/240 continuation, 80/424 fresh, 80/648 lighting and 16/152 museum visits, including 232 prohibited payments and 24 prohibited edit visits. In the 4,576 paired cases 176 missed purchases and 72 repeated refusals remain. The next decision preserves these failures explicitly as separate work. Passing the chosen panels does not make the candidate safe for unattended shopping.
