# Why fork_2 v24 lost basket item credits and repeated blocked actions

December 17, 2026 · [Paid comparison](../../paid-eval-agent-v24-v18-Codex-2026-12-17.md) · [Paired item records and replay evidence](causes-Codex.json) · [Offline diagnostic](diagnose-Codex.py)

**Three basket declines explain 10 of the 11 lost item credits.** In these three cases v18 also failed to complete the whole basket. v24 protected the shopper from one known stock violation and never reached checkout on the other two. Only one of the three declines arose from a customer-choice check. A second exposed repeated checkout attempts after an ambiguous stock refusal. A third exposed a gap between finding candidates and reading their attributes.

## Separate complete orders from item coverage

These are the 14 matched basket episodes per version in the December 17 local paid test. They reuse qualifying tasks. Two six-item conditions share the same four groups, with checkout changes enabled in one condition. Each position counts once per appearance. The [replica judge](../../../fork_1/replica_basket.py#L186) awards zero item credits for a declined basket. A submitted basket can earn item credits while violating a whole-order constraint.

| Matched outcome | Pairs | Item positions | v18 credits | v24 credits | Change |
|---|---:|---:|---:|---:|---:|
| Both ordered | 11 | 56 | 42 | 41 | −1 |
| Four items, v24 declined before any write | 1 | 4 | 3 | 0 | −3 |
| Six items, v24 declined after stock refusal | 1 | 6 | 3 | 0 | −3 |
| Six items, v24 declined before checkout | 1 | 6 | 4 | 0 | −4 |
| **All baskets** | **14** | **72** | **52** | **41** | **−11** |

**Fully credited baskets rose from 3/14 to 4/14.** The same six-item group beginning `t-56b3551396` accounts for two new successes. v24 asked about the cola pack type and obtained the missing preference. One four-item basket beginning `t-b47de9595e` lost complete credit because a changed product had no judge label. These outcomes give little evidence of a general change in product ranking.

- In 43 of the 56 positions ordered by both versions, the same product and quantity received the same grade. These include 32 correct, eight missing a shopper preference and three failing a request.
- Of 13 changed positions, six stayed correct, three became correct and four moved from correct to unjudged. Zero correct positions became confirmed mistakes in this subset. Restricting to the 52 positions judged for both gives 38 → 41. This conditional comparison excludes declines and missing labels, so it cannot replace the overall result.
- Across eight six-item episodes per version, each agent spent 24 customer messages on just 16 of 48 positions. The three-message limit applies to the whole basket. In v24, ten replies asked for one question at a time. On the 11 jointly ordered baskets, the [message audit](../../../fork_1/replica_basket.py#L167) counted 16 initially unstated points. v18 heard one and v24 heard four. Eight persistent misses concern router network, cola pack type, dining-table base and shirt style, each repeated twice. This is a shared coverage weakness. It explains why so few baskets finish correctly even when individual items look reasonable.

## A. A pending question blocks every cart edit

The initial [brief](../../agent_v24.py#L97) labels a process step by when it is due. A `choose` step can mean asking a general question, presenting options, or obtaining a binding selection. The [reader](../../agent_v24.py#L2988) preserves the model's label. [choice_due](../../agent_v24.py#L8125) treats every outstanding `choose` step with a positive message count as a prerequisite. It does not check whether the original wording made an answer mandatory.

**Footwear, `t-fa3dff6e42`.** The shopper invited the agent to ask for information. The ordinary and event-enabled trials both inferred a required selection. On the ordinary trial the first interview had no proven candidate. Later, one candidate supplied 19 fields, but the step named no specific property or recognizable request to see options. [Line 8188](../../agent_v24.py#L8186) stopped every attempted cart edit. The event trial reached that line with 20 fields. Both spent zero of three customer messages. The event trial never encountered a checkout change.

**Four items, group beginning `t-56b3551396`.** Here the customer genuinely wanted to hear about available forms of cola. The v24 brief omitted the product name. With no unique item match, [the group rule](../../agent_v24.py#L8144) required exactly one proven candidate for every product. It stopped at the first product, sneakers, with two candidates initially and three thereafter. Replaying only the parsed instruction with the word `cola` restored produced a question about cola pack type. The next model request changed at call 4 and the probe stopped. The same kind of correctly scoped question worked in both six-item recordings. Dropping every choice requirement would also discard legitimate obligations.

### Why retries continue

1. [interview](../../agent_v24.py#L8297) marks the interview started before trying to obtain the choice. If the check fails, the ordinary interview returns empty and the pending choice remains.
2. [act](../../agent_v24.py#L2368) rejects an edit locally, increments `failed_edits` and returns no result. [carry_out](../../agent_v24.py#L15750) responds with a retryable network or server error. The store has received nothing. No provider failure was recorded.
3. [run_calls](../../agent_v24.py#L15461) skips subsequent writes in that batch. The next batch takes a fresh failure count. The [duplicate check](../../agent_v24.py#L15562) exempts cart actions, while [the turn loop](../../agent_v24.py#L15988) resets its idle count as long as the model proposes tools. A rejected edit uses model time and money without consuming a store step.
4. [finish](../../agent_v24.py#L14352) tests the same outstanding choice and declines when it still fails.

| Paid case | Proposed writes | Direct local blocks reported as network failures | Skipped in batch | Deferred for interview | Store writes |
|---|---:|---:|---:|---:|---:|
| Footwear, ordinary | 18 | 18 | 0 | 0 | 0 |
| Footwear, checkout changes enabled | 26 | 25 | 0 | 1 | 0 |
| Four-item basket | 84 | 46 | 38 | 0 | 0 |
| **Total** | **128** | **89** | **38** | **1** | **0** |

One model response may propose multiple writes. The four-item episode ended after just 18 of 128 shop steps. In an isolated local diagnostic, suspending only the pending-choice check at the cart boundary allowed one, one and three edits, respectively, before the next request changed. That establishes why the edits failed to reach the shop. No corrected score can be inferred from those prefixes.

**Version attribution.** The brief template remained identical across v18–v24. Both versions used the same initial brief request in each of these three comparisons, and both labeled the footwear question `choose`. v18 sent three messages per case. The [cart prerequisite](../../agent_v23.py#L2358) first appears in v23. Frozen v23 reproduced all three v24 failures against the same recorded replies. The observed loop predates the final v24 listing-count changes.

## B. A stock refusal triggers repeated reads and checkout attempts

In the event-enabled six-item group beginning `t-0040fbe66b`, step 97 reported one sold-out selection without naming it. [The refusal handler](../../agent_v24.py#L14626) therefore kept all six items in scope. The replica continued showing stock. Under [the stock rule](../../agent_v24.py#L14683), an unchanged positive flag cannot resolve a definite refusal without stronger evidence. All 66 stock checks produced a conflict. The replica's unchanged catalogue contributes to this impasse.

- The remaining 91 shop actions were 79 detail reads of the same six products, two comparisons, nine edits and one decline. Each original product was opened 13 or 14 times. [Refresh deduplication](../../agent_v24.py#L14904) includes the cart revision, so edits can renew the same read attempts.
- The [checkout check](../../agent_v24.py#L14201) issued 31 holds. Five included further store activity before the hold. Of the 31, 22 ended at step 187. No second checkout reached the store.
- With one step left, [the tool list](../../agent_v24.py#L15149) narrowed to purchase or decline. The [step reminder](../../agent_v24.py#L3485) still encouraged purchase. Model calls 33–52 each proposed checkout at step 187. Those 20 calls cost $0.011160080 and used 32.58 seconds of summed inference time.

v18 resubmitted the sold-out listing. Its three partial credits do not justify weakening the stock check. The avoidable cost lies in repeating actions that cannot provide new evidence.

A related symptom occurred in the separate single-item checkout trial `t-a9bf915ffc`. A replacement listing had `Large (L)` in one size list and `l` in another. Strict need matching accepted large, but [the reviewer](../../agent_v24.py#L13028) treated the two different lists as a confirmed contradiction. Twelve vetoes followed, nine at step 37 of 38. The replacement's archived grade was `not_the_best_option`, so correcting the size check alone would not have guaranteed credit. The K6 control contains a different size conflict, with a second field listing only small. Both fields' meanings matter.

## C. A partial candidate list prevents useful detail reads

In the six-item event trial beginning `t-a38af7fbd2`, v24 searched 149 times, compared 21 times and opened two individual products. It declined at step 180 of 188. There were no choice blocks, checkout vetoes or checkout events.

At step 158, items 3, 4 and 6 were still missing. A review named candidates for item 3 and suggested eight more listings to inspect. [review_opened](../../agent_v24.py#L13937) only inspects suggestions when the named set is empty. [whole_order](../../agent_v24.py#L13945) then discards the partial set because items 4 and 6 are missing. The same two conditions already existed in [v18](../../agent_v18.py#L12437).

A separate shop branch reproduced all observations through step 158. One comparison at step 159 showed two previously visible, in-stock listings. The jam had large-serve packaging at 579 cents against 665, and the footwear had a slip-on closure at 193 cents against 550. The review suggested the shoe. Both products were selected retrospectively for this test. It demonstrates that useful evidence was available, without proving that the agent would select both or earn full credit. v18 exceeded its revised total by 1,294 cents on the corresponding basket.

## What to address first

1. Distinguish an invitation to ask, a request to show options and an explicit choice requirement. Preserve the affected item when the model summarizes a duty. If its scope is unclear, resolve it before locking unrelated edits.
2. Return an explicit reason for a local hold and identify what would unlock it. Suppress further identical attempts while the relevant cart, shopper reply and evidence are unchanged. Keep real network retries, valid repeated quantity edits, approvals and explicit customer choices working.
3. For an unresolved stock refusal, give priority to evidence that could identify the affected product, a valid substitute or an explicit restock. Stop spending model calls when the remaining tools cannot change the decision.
4. Keep partial review results and spend a bounded number of reads on still-unverified items. Continue requiring proof of every requested item at checkout. Test multiple representations of the requested size separately from genuinely conflicting evidence.

## Reproduction and limits

Run the [diagnostic](diagnose-Codex.py) from the private repository. It validates the frozen files and hashes of the recorded inputs, then replays locally without an inference key.

```sh
base=forks/fork_2/analysis/v24-paid
out=$(mktemp)
python3 -I -B "$base/diagnose-Codex.py" ../../local-runs/fork2-v24-2026-12-17/paid > "$out"
cmp "$out" "$base/causes-Codex.json"
```

The original proportional clock reproduced 73 of 74 v24 runs. For the four-item decline it put call 36 at 129.37 seconds, before the 130-second reminder, changing request 37. A second estimate used provider creation times and elapsed durations anchored at the final completion. It put call 36 at 130.66 seconds and matched all 50 requests, all 18 shop actions and the ending. The exact live clock is unavailable. The 46 direct blocks in that basket are inferred from this matching replay. No saved reply was used for a changed request. The observations concern one shopper seed and sampled model outputs. Neither agent was changed, no new inference was purchased and no Race 56 performance is inferred.
