# fork_2 v100 · Keep edit permission separate from permission to pay

21 December 2026 in Berlin · [Frozen v99](freeze-agent-v99-Codex-2026-12-21.md) · [Failure analysis](analysis/v100-plan/review-Codex.md) · [Reproduction and coverage](analysis/v100-plan/README.md)

## Confirmed scope

The selected scratch program is **reply**, 899,658 bytes with room for 341 below 900,000. Its SHA-256 is `ba07566ddf0710dd1c822b2cbefe08a9c43f93628ab566804267935ea372442e`. Rebuild from v99 at 899,924 bytes, SHA-256 `8310c5e64abaf87980747c6cc0c79693f96769e4148ec0b0a542e3e5d8d5345a`. The experiment writes only disposable sources. No v100 production file, paid run or submission was made. [Construction](analysis/v100-plan/trials-Codex.py) and [independent recount](analysis/v100-plan/verified-Codex.json) define the exact experiment. Recheck all gates when building.

A remembered basket restriction can survive while the seller dispatch guard opens. A repeated neutral restriction can drop a payment wait. A first answer about editing can arrive before there is any cart rule to renew. These defects meet in [Interview.note_reply](agent_v99.py#L7917). The selected changes share the parser but keep distinct writes and rollback points. Do not change global spending parsing, basket planning, tool selection, cost limits, prompts, fallback or receipt accounting.

### 0. Recover room before changing behavior

Shorten only the private isinstance and regular expression fullmatch aliases from _ia and _fm to _b and _f. Match name tokens only. Reject collisions in binding or lookup. Reverse the substitutions byte for byte and restore the old abstract syntax tree including the import alias. The 667 bytes saved yield 899,257. Compile and compare all 1,434 complete observations. Reject any contact, effort, argument, receipt, state or outcome difference. Preserve externally visible names. If this fails, roll back both name changes and remeasure size before continuing.

### 1. Contain a price-only response at the last contact

After [the adjacent price branch](agent_v99.py#L8227) establishes a protected prior cart and recognizes the complete price answer, restore cart_pause when the current turn equals msg_limit. Keep the existing stricter amount and turn advance. Price permission does not approve any edit. [Runtime.act](agent_v99.py#L2115) must prevent the unauthorized first write. Do not alter the payment comparator or turn a final price into consent to fill a missing line.

The 65-byte change independently recovers 78 visits in the controlled comparison. On 16 equal-bound and 16 strict-bound examples with no message left, both move from 4 to 16 correct. With two spare contacts, each stays at four. This is partial containment. Unused contacts supply no authority. A universal pause added 20 new faults in already unsuccessful visits, including cases with a later real release and no second preparation opportunity. Reopening on a later grant requires a separately tested retry opportunity. Reject any lost later edit, new forbidden operation, extra step or price relaxation. Roll back only the new pause and repeat chronological controls.

### 2. Carry a wait across a neutral restatement

In [the existing renewal branch](agent_v99.py#L8230), extend only the current fixed-basket match beginning with the neutral “use only” formulation. Keep the prior-turn requirement for delivery_turn and copy the active delivery_term exactly as for an equivalent repeat. Do not interpret an explicit instruction to pay for present items as a new wait. Do not turn either instruction into permission to edit. The neutral condition uses the already complete fixed match, so an arbitrary prefix is insufficient.

This 50-byte change recovers 14 cases alone. In the exact-contact cells the neutral reply moves 12/16 to 16/16 while express payment remains 16/16. Carrying every fixed answer loses 17 valid purchases. Verify the wait, a genuine cancellation, printed content, a failed response, explicit payment and later edit. Remove only this predicate if a definite grant is withheld or a later refusal is bypassed. The pair with step 1 must recover 92 with zero lost.

### 3. Initialize the payment wait on an edit-only first reply

Before the later-turn branch at [line 8235](agent_v99.py#L8235), require turn one, a direct on-topic answer to an order question, no order events, no prescribed process and an explicit opening wait or sign-off clause. Match the complete polite edit-only or change-only instruction for the customer's cart or basket. Set delivery_turn and delivery_term from this turn and its active price. Leave cart authorization, quantities and pending write handling to their own checks. Preserve a later positive authorization. Never infer a price when no amount was established.

The 286-byte change independently recovers 65 cases. With the two prior repairs it accounts for the remaining 65 of 157 gains. Test delivery-only, seller, failed delivery, an answer about editing, quoted payment, a real edit-and-pay grant and a later buyer reversal. The rollback is the first-answer assignment alone. Keep the earlier conditional and fixed-basket checks intact.

## Why this combination

[Identical-input comparison](analysis/v100-plan/contrast-Codex.json) with 1,434 visits per program. The sample deliberately contains counterexamples. Correct sales, final cart, receipt and timing are checked separately. New faults include a newly wrong behavior even when that visit was already wrong.

| Program | Correct | Gained | Lost | New faults | Disallowed payments | Disallowed writes |
|---|---:|---:|---:|---:|---:|---:|
| v99 or reversible shortening | 1,041 | 0 | 0 | 0 | 234 | 389 |
| Price only | 1,119 | 78 | 0 | 0 | 208 | 282 |
| Neutral restatement only | 1,055 | 14 | 0 | 0 | 220 | 389 |
| First edit only | 1,106 | 65 | 0 | 0 | 169 | 389 |
| Price plus neutral | 1,133 | 92 | 0 | 0 | 194 | 282 |
| **Selected three changes** | **1,198** | **157** | **0** | **0** | **129** | **282** |
| Every price pauses editing | 1,182 | 141 | 0 | 20 | 166 | 161 |
| Every fixed reply renews a wait | 1,038 | 14 | 17 | 17 | 220 | 389 |
| Three changes plus unconditional delivery pause | 1,266 | 225 | 0 | 0 | 61 | 214 |

The last row loses 48 previously correct free-delivery cases in the separate [768-visit shipping test](analysis/v100-plan/shipping-Codex.json). Reject it. Keep all 365 successful purchases in the main contrast, 6,350 dispatched calls versus 6,455 and 8,507 internal attempts versus 8,279. Recheck the 228 extra attempts on a loaded machine. A lower number of dispatches cannot guarantee lower latency.

## Where this decision applies

The [input axes](analysis/v100-plan/residual-Codex.json), [paired program changes](analysis/v100-plan/verified-Codex.json) and [ordering tests](analysis/v100-plan/contrast-Codex.json) separate task structure from response timing. The first four rows below describe two partitions of the same primary visits. The remaining rows are controlled contrasts and overlap other work. No row lost a previously correct result.

| Scope | Visits | v99 correct | Trial correct | Gain |
|---|---:|---:|---:|---:|
| One requested line | 10,976 | 10,524 | 10,572 | 48 |
| Two requested lines | 23,664 | 23,308 | 23,404 | 96 |
| Direct proposal | 17,704 | 17,300 | 17,372 | 72 |
| Fallback completion | 16,936 | 16,532 | 16,604 | 72 |
| Matched dialogue at its contact limit | 256 | 140 | 200 | 60 |
| Same dialogue with two spare contacts | 256 | 140 | 176 | 36 |
| Novel instructions | 104 | 80 | 104 | 24 |
| Later instructions | 330 | 292 | 314 | 22 |
| Wording controls | 96 | 96 | 96 | 0 |

Prioritize the shared permission path because an error here can invalidate the whole order even with perfect selection, across different completion tools and basket sizes. Two experiments isolate the limits of this gain. Contact headroom changes the effect despite identical words. Moving an edit between replies can leave the correct final contents after a forbidden action. Preserve the seller's action order and check authority at dispatch. The [per-script schedules](analysis/v100-plan/schedules-Codex.md) distinguish those risks, changed fees, stock and restoration.

All three orderings of the 1,434-case contrast preserve the per-program observation digest for v99, the selected trial and the version that also blocks delivery. Test single shops as well as interleaved shops. Keep both absolute and incremental tools, distinct and shared checkout and refusal tools, compatibility, changed quantities, more than one price, unfamiliar labels, stock and tight step limits in the release checks. The store fixtures exercise supplied tools and scripted proposals. They leave model-generated retrieval, unscripted multilingual replies, arbitrarily long baskets and unseen tool contracts open. No qualifying or main-race outcome was measured.

## Build acceptance and rollback

1. Reproduce the selected source, compile and prove scope after undoing the two renames. Check all 30 [shop groups](analysis/v100-plan/screen-reply-Codex.json), 39,554 observations, using the full control hashes. On the primary 34,640 require 33,976 correct, 144 gains and no losses. Retain all 10,656 correct purchases. Require 608 prohibited payments, 48 forbidden edit visits, 16 misses and no unfinished primary visits. Boundary, holdout and tape each gain 48. External calls decrease by 128. Internal attempts increase by three in this run, including one unreproduced reduction on an unchanged paper refusal. The 48 changed tape visits use eight reads both before and after the change. They add 108 attempts. Review these costs even where total action counts stay within budget.
2. On [the separate chronological replay](analysis/v100-plan/full-reply-Codex.json) require 7,104/10,704 correct, 432 gains, no loss, no new fault and 2,752 valid purchases. Require 1,728 prohibited payments and 4,288 prohibited write operations. Keep misses at 336 and unfinished at 24 or improve only with explained independent evidence. Dispatches fall from 77,472 to 76,816 while attempts rise by 80. The protected set must reach 520/568, up 96 without loss. Preserve 216 literal histories, the 304 inventory states and the two 1,152-case crossed schedules. Keep the 960 final-only false successes visible.
3. Recheck all 528 [inscription and continuation cases](analysis/v100-plan/follow-Codex.json), the [196 wording and cart controls](analysis/v100-plan/wording-Codex.json), extra contact headroom, mixed orders, timings, changed totals and fees, role changes and single versus linked items. No new unauthorized action, missed delivery of a required contact, extra external step, extra model request, lost required item, expired receipt reuse or exhaustion. Reject a local improvement that worsens any protected visit. Compare complete seller sequences and effort. Stop recorded inference reuse on the first different request.
4. Repeat [local gates](analysis/v100-plan/gates-Codex.json) with the current peers, including strict size, identity and originality, all 49 current checks, retained historical outcomes, simulator, recorded replay and installed-versus-scratch equality. Check the exact release bytes and manifest before freezing. Remove the smallest responsible change on failure and rerun its isolated and coupled checks. Preserve v99 throughout.

## Separate work after v100

* **First, prevent earlier edits without losing the only legal later opportunity.** Store the outstanding requested operation independently of the dispatch restriction. Require an actual release, a fresh basket and a remaining tool slot. Prove what happens with an unanswered question and with an authorized edit followed by a stop. A delayed write still needs a new context check. Include spare contacts, unavailable tools and the last usable step.
* **Next, retain the right price and permission after substitutions and further replies.** Test the 224 changed-order cases against the 144 answer and 64 opening cases. Distinguish invalidation of the old line from the continuing customer-wide cap. Carry explicit waits across neutral text and reapply a later veto. Require evidence before adding a new quote, speech or unit grammar. A separate inscription study must cover both the lost extra-contact approvals and the original failures after price increases.
* **Independently verify conditional delivery.** Gate the edit and payment separately with current delivery evidence that applies to the target, then recheck the new total. Cross positive, absent, conflicting, stale and verified-zero evidence. Reject any loss on the 64 genuinely free cases.
* **Keep stock recovery, quantity tracking, waivers and termination separate.** Use the [failure-specific tests](analysis/v100-plan/review-Codex.md) for identical retries, valid restocks, changed identities, lower counts, changed fees, literal instructions, withdrawal scope and remaining steps. Do not merge any of them merely because they share the final payment function.

This decision is for a local implementation. It does not estimate an official score. A different store, customer response or available tool set can change the outcome.
