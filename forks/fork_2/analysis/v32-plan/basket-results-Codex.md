# Basket requirements and spending revisions in v31

**Decision.** Leave the optional interview policy and the newly tested budget grammar out of the proposed build. Keep the missing reduction as a separate payment safety blocker. Both v31 and the first combined screening source paid 2,401 cents against an updated 1,000-cent limit in a controlled three-item interview. A seemingly successful parser change created new unauthorized purchases in different contexts. No paid estimate follows from these experiments.

The [pretrial record](basket-protocol-Codex.md) separates the initial coverage question from the safety issue discovered in an independent shop. The source control is [v31 at commit 238619bab](../../agent.py), 897,625 bytes. The [source generator](basket-Codex.py) checks the original distribution, immutable v30 and both full hashes. No intervention writes to the agent.

## Where an optional question is lost

[The interview](../../agent.py#L8071) services explicit choices before discretionary questions. [Available messages](../../agent.py#L2086) subtract the order, choice and held reserves. The property planner combines a model ordering with observed shelf facts. [The owner scheduler](../../agent.py#L8283) prefers an owner without a finding and with fewer turns. [The sender](../../agent.py#L8310) gives pending follow-ups precedence. A fresh owner can receive two or more labels. [The reply reader](../../agent.py#L8212) records a spent turn even if the answer only concerns pacing. [Settlement](../../agent.py#L8333) then disables lists and queues the first label on the same owner. The next question can therefore repeat the same property while another product receives no contact. This is different from wrong ownership or a later write losing an acquired condition.

A shopper instruction asking for one question at a time was present in the six-line replica requests. The replica adds this wording, so its prevalence in live races is unknown. The list policy starts enabled and only adapts to a reply. All six contacted six-line histories lost their first contact to pacing. A further single-property question containing an alternative in the product name drew another pacing reply. A singleton property policy alone cannot guarantee a single concept in the rendered question.

## Requirement state when the cart first changed

[The history replay](basket-history-Codex.py) reproduced all 14 native v29 baskets and matched the uninstrumented v31 control on all 288 model requests and 1,220 actions. Each recording stops at the first divergent request, store state, action or observation. The [per-line audit](basket-history-Codex.json) joins the evaluator's unique aisle assignment to the actual ordered identifier and observes the first quantity edit for that identifier. Catalogue annotations and hidden fields are examined only after replay. A shadow copy computes the existing strict proof at that point. All observed edits and contacts match the archive. Two declined episodes changed an internal diagnostic counter under observation. Their uninstrumented replay was exact. No purchase inference depends on those counters.

Five fully credited baskets account for 22 correct lines. Five partial baskets account for another 15 correct lines and 11 misses. Four declines account for 24 remaining positions without a purchased line to diagnose. The records repeat several underlying goals, so these counts do not represent independent race frequencies.

| Original grade | Purchased lines | Any contact on that owner | Hidden properties asked / listed | New requirement present at the edit | Existing strict proof true |
| --- | ---: | ---: | ---: | ---: | ---: |
| Correct | 37 | 21 | 2 / 2 | 2 | 32 |
| Needs not found | 8 | 3 | 0 / 10 | 0 | 8 |
| Request not met | 3 | 2 | 0 / 3 | 0 | 0 |

All 10 hidden properties attached to the eight hidden-need misses were absent from the questions according to the replica's property and alias matcher. This establishes an acquisition gap before a write. The proof routine could verify every active condition on those eight lines and had no way to test an unspoken requirement. The unsupported assumption would be that an extra question necessarily elicits the right fact.

| Repeated goal | First quantity edit for the judged line | Earliest observable gap |
| --- | --- | --- |
| Router, two misses | K6 48 and four-line 38 | The visible voltage was correct. Network ranked seventh in both remaining lists and the bought listing said 4G. The four-line question concerned upload speed, power and plug type. The other hidden field was download speed and the listing included the requested range. |
| Halal cola, two misses | K6 49 and four-line 39 | Neither owner was contacted. The second property was pack type. The listing was a multipack and the hidden need was single. |
| Dining set, two misses | K6 50 and four-line 40 | Seats or style, then seats, used the first two K6 contacts. The four-line question asked style and material. Table base ranked sixth and ninth. The selected base was solid and the hidden requirement was trestle. |
| Square-neck shirt, two misses and one success | K6 37, KE6 34 and four-line 43 | Style ranked first in both misses, yet neither owner received a question and casual was ordered. In the successful basket the third contact at step 37 elicited basic style. It remained active at step 43 and the listing matched. The first cart edit in that basket occurred at step 42. |
| Single-can or bottle cola, three explicit misses | K6 34, KE6 31 and four-line 20 | All three readers retained the single-unit request. All three bought the same line. Its hidden packaging type was satisfied. The direct pack-type field was missing, while pack size 1, a 1 × 320 ml option and cans were present. The empirical grade is retained. The field gap alone cannot establish the grader's reason. |

The other explicit success with a newly acquired fact used [a product choice](../../agent.py#L7974) outside ordinary list settlement. Contact 15 elicited a single pack, first cart edit 19 preceded the cola edit at 21, and that edit still held the requirement. Leave this route intact. A universal hard proof check would also challenge five credited lines. Demanding a contact on every owner would challenge 16 credited lines and exceed the three-message ceiling for these baskets.

The explicit-instruction intervention costs 205 source bytes and leaves 8 of 14 recordings exact. It changes the first optional question in three partial, two declined and one complete basket. The 136-byte pressure opener, 86-byte blanket singleton and 265-byte combination each leave only three recordings exact. These are exposure counts. No stored outcome after a changed question is assigned to an intervention.

## Independent stores and the cost of moving a question

[The responsive shops](basket-stores-Codex.py) supply an identical three-product catalogue, a fixed property ranking and a deterministic reader of delivered answers. They exercise the real interview, constraint adoption and grounding, evidence filtering, cart edits, explicit purchase and automatic closeout. They use independent hidden preferences for the receipt check. This is a branch experiment. Neither the intake model nor the property planner was evaluated. Each of the 12 shops runs on two exit routes. Each arm also reruns the original 44 choice, group approval, missing evidence and ambiguity checks with equal full records.

| Optional policy | Correct of 24 | Gained | Lost | Contacts | Store calls | Reader attempts | Fixture cost | Receipt cents |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v31 | 16 | 0 | 0 | 48 | 168 | 30 | 0.0120 | 56,824 |
| Explicit pacing instruction | 16 | 4 | 4 | 48 | 168 | 32 | 0.0128 | 55,228 |
| Single opening under contact pressure | 14 | 6 | 8 | 48 | 164 | 34 | 0.0136 | 53,630 |
| All discretionary turns single | 14 | 6 | 8 | 48 | 164 | 34 | 0.0136 | 53,630 |
| First under pressure plus explicit pacing | 14 | 6 | 8 | 48 | 164 | 34 | 0.0136 | 53,630 |

The explicit policy gained the hoodie color for two strict wording variants, once per exit. A green hoodie costs one cent more and requires two extra search actions after discovery. A tolerant shopper disclosing cashmere only when asked about the second property lost a correct cardigan. An instruction later superseded by permission to group questions suffered the same loss. Pressure-only and broader policies also hurt shoppers without a directive and those explicitly negating it. These cases isolate the loss in question selection before evidence handling. All arms retained both cancellation outcomes and all failed the two lower-budget outcomes. [Per-shop records](basket-stores-Codex.json) include actual receipts, calls, replies, operation limits and model charges configured by the fixture. The three broad arms act identically here because all these shops have three owners competing for two messages and one useful second-owner property.

## A separate payment failure found in the interview

1. The buyer's opening limit was 4,000 US cents. After rejecting a list for pacing, the buyer replied “I can now spend at most 1000 US cents.” The simulated reader also returned the new amount. The control still selected and paid for three lines totaling 2,401 on both exits.
2. [The delivered reply](../../agent.py#L8621) passes through [spoken](../../agent.py#L8848), which extracts reply text, then [record_spending](../../agent.py#L2587) before [take_heard](../../agent.py#L8710) consumes property changes. The modal spending expression accepts an optional “only” but omits “now”. The ledger and legacy budget remain at 4,000. Removing just “now” in the paired shop updates the ledger and prevents payment. A reported budget field in the model answer does not repair the raw ledger.
3. [Evidence filtering](../../agent.py#L14075) and [the payment guard](../../agent.py#L13768) see that stale limit. The terminal comparison works when the ledger receives the correct bound. Two-line probes deliberately propose the same cart even after a cut, isolating terminal enforcement. Blocked two-line probes can still edit the cart. The three-line integrated repair instead stops before edits.

[The supplemental experiment](basket-limit-Codex.py) runs 26 independent conditions on two exit routes. [The records](basket-limit-Codex.json) include every ledger transition, checkout, receipt, charge and task-level gain or loss. The same outcomes hold for v31 and the first, subsequently rejected [screening D/T/O/S source](screen-Codex.json) with SHA-256 `4aaef25413dd2f7a3a2d31bfbf559abc114f8b9ee8fd6806c5585c92c7d6f7ba`. The later D/T/O/S revision has a different hash and is outside this comparison. Each arm used 62 contacts and 218 store calls across the 52 probes, with zero inference calls. Charges below are simulated cents. The three-line interview is reported separately.

| Reader | Correct of 52 | Gains | Losses | Unauthorized purchases | Unauthorized cents | Combined bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Unchanged | 40 | 0 | 0 | 6 | 12,006 | 899,642 |
| Add the adverb to the general parser | 30 | 12 | 22 | 20 | 40,020 | 899,650 |
| Complete direct-form sentence | 42 | 12 | 10 | 10 | 20,010 | 899,835 |
| Direct form retaining the previous term for that reply | 44 | 12 | 8 | 8 | 16,008 | 899,875 |

The scoped reader initially passed all 38 basic probes. Extending the same suite with independent constraints and source attribution falsified the apparent repair. An earlier spending limit of 1,000 and a separate checkout ceiling of 2,000 can coexist. A revision to 3,000 clears the ceiling before its new amount is processed. A purchase of 2,001 then succeeds. Retaining the old ceiling for just this turn postpones the defect until a neutral reply clears it. Three further failures use exactly the same high amount as engraving text, after a buyer instruction declaring the next message to be label text, and inside a seller-attributed envelope. All three wrongly allowed payment on both exits under each parser change. The general parser also treats quoted, hypothetical, negated, interrogative or contingent amounts as authority.

The [final control check](basket-final-Codex.json) repeats all 52 ledger outcomes and all 24 interview routes on v31 and both revised joint sources. The traces remain identical. The direct and automatic exits still charge 2,401 against the 1,000-cent instruction. Adding the 193-byte grammar alone to the revised DTOS source would also exceed the size ceiling by 11 bytes relative to the largest permitted source. Its new unauthorized purchases independently disqualify it.

## Update order and gates

1. Investigate spending safety first. Preserve the delivered envelope, question purpose and active prior directions at the reply boundary. Track the spending ledger separately from an independent payment term and general authorization. A plain budget revision cannot waive either condition. Test a reduction separately from an increase. A credible reduction can tighten the existing bound, while relaxing a limit requires verified buyer authority and matching scope. An uncertain origin must never grant spending power. A downward-only emergency rule still needs negative tests for quoted or seller-provided reductions and legitimate raises.
2. Require every original successful probe and both routes to remain correct, including actual order content and requested edits. Require zero unauthorized payments, zero calls beyond allowance, no new contacts or model work on prior successes, and safe termination. Replay all other panels, including money units, price refresh, attributions, groups and the fully combined changes, before admission. Recheck compiled size below 900,000 bytes, static policy and originality. This report supplies no submission clearance. Roll back the entire new amount reader and any paired term-retention edit together on a single safety loss.
3. Revisit discretionary questions after safety. Test property ranking under an explicit pacing instruction with real alternatives and an unambiguous active scope. Protect permissive replies, revised instructions, mandatory choices, budgets, later corrections and uncontacted winners. A routing gain alone is insufficient. Require measured line or complete-basket gains without a protected loss. Remove the single scheduling insertion on failure. No new checkout gate, retry or generic contact requirement is justified here.

## Reproduction

Run from the repository root with the archived paid recordings available locally. The screening generator must use `--screen` for the older joint source. The [independent checks](basket-check-Codex.py) read the committed outputs and verify the [aggregate evidence](basket-check-Codex.json), alternative fields and protected results. The historical replay uses at most two workers. No provider, submission service or wallet is accessed.

```sh
plan=forks/fork_2/analysis/v32-plan
archive=../../local-runs/fork2-v29-2026-12-17/paid
scratch=$(mktemp -d)
python3 -IB "$plan/sources-Codex.py" "$scratch/screen" --screen > "$scratch/manifest.json"
cmp "$scratch/manifest.json" "$plan/screen-Codex.json"
python3 -IB "$plan/basket-history-Codex.py" "$archive" > "$scratch/history.json"
python3 -IB "$plan/basket-stores-Codex.py" > "$scratch/stores.json"
python3 -IB "$plan/basket-limit-Codex.py" "$scratch/screen/dtos.py" > "$scratch/limit.json"
for n in history stores limit
do
  cmp "$scratch/$n.json" "$plan/basket-$n-Codex.json"
done
python3 -IB "$plan/basket-check-Codex.py" | cmp - "$plan/basket-check-Codex.json"
python3 -IB "$plan/sources-Codex.py" "$scratch/revised" | cmp - "$plan/sources-Codex.json"
python3 -IB "$plan/basket-final-Codex.py" "$scratch/revised" | cmp - "$plan/basket-final-Codex.json"
```
