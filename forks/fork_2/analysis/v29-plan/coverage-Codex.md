# Position evidence and the empty candidate pool

**Decision.** Defer this change. A strict subcategory can solve a constructed omission without touching prior winning lines, but the arm consumes 3,253 bytes. It also needs a narrowly parsed affirmative instruction. The findings support per-owner diagnosis before a basket change. They do not establish an improvement on paid tasks.

## Where the paths meet

[Active needs](../../agent_v28.py#L3544) merge mandatory facts and shopper additions, omitting withdrawn needs. [Owned products](../../agent_v28.py#L4019) follow category ownership. [Named products](../../agent_v28.py#L11977) preferentially retain all exact labels as soon as one exists. Only then do [candidate tests](../../agent_v28.py#L14035) require detail, price, availability, line cap, budget and strict evidence. A failed exact product can therefore hide a proved product from an assigned subcategory. An empty pool returns immediately from [basket search](../../agent_v28.py#L14421), before allocation and payment.

A second issue occurs with a full cart. [Line owners](../../agent_v28.py#L11380) can be ambiguous. [Allocation](../../agent_v28.py#L13679) has a fast path for uniquely mapped quantities. That path does not prove that the agent discovered every shopper requirement. The [active review](../../agent_v28.py#L12310) and [payment check](../../agent_v28.py#L13728) test what the agent currently knows. A missing shopper fact cannot be recovered by broadening an aisle. For a held line that did receive all credit, a lower price alone cannot justify switching products.

## Archived owner evidence

The [historical check](coverage-history-Codex.py) reproduced v27 first. It compared each later model request, store action, observation and shopper exchange through the first difference. The [pinned results](coverage-history-Codex.json) match all 300 recorded requests and 1,335 actions for each of integrated v28, the 896,854-byte solo arm and the 902,864-byte combined arm. All 14 basket paths matched in full, including the four previous wins. The archive retains 33 credited positions of 72. These are historical outcomes. No alternative responses or forced continuations were used.

On the reference path, independent snapshots at 18 payment checks and five planner returns reconstruct each owner's pool, including positions after the first empty pool where actual search stopped. The reconstruction counts each candidate at its first failed test. Position ordinals refer to the agent's owner list. Original grader labels remain separate and may describe facts the agent never received.

| Short basket | Held | Owner | Named rows | No full detail | Failed a strict requirement | Eligible outside named rows |
|---|---:|---:|---:|---:|---:|---:|
| K6 | 5 of 6 | 4 | 67 | 53 | 14 | 0 |
| K6 | 5 of 6 | 6 | 32 | 17 | 15 | 0 |
| KE6 | 4 of 6 | 4 | 36 | 25 | 11 | 0 |
| KE6 | 4 of 6 | 6 | 30 | 18 | 12 | 0 |

Both owners had two active requirements. Owner 4 had no held line in either run. Owner 6 already had one uniquely owned K6 line with proof for one of two requirements. It was absent in KE6. Both paths had spent all three contacts. Failed proof can mean absent evidence or contradictory evidence. The counts do not classify unobserved products as impossible. The lower-budget KE6 case also had an empty owner 5 pool at both planning attempts, with 12 incomplete details and 12 failing strict proof out of 24. Those attempts reused the same pool. The stock-change case returned six picks. The choice-blocked case reached neither observed method.

Across all 23 snapshots there were **zero** otherwise eligible products excluded by exact naming. A blanket rule demanding strict pool membership for all held lines would also flag two known wins. Of 18 owner positions at four successful payment checks, 16 were in their strict pools. The other two failed strict proof. In five partial orders, six clear payment checks including a retry had 27 of 32 owner observations in their strict pools. Thus a held quantity, strict pool membership and grader credit cannot substitute for one another. The next probe should compare a targeted detail read for a missing requirement against spending the same step on the current search. Keep the final action and shopper duties reserved and compare all prior credited lines. No search policy is selected here.

## Offline controlled experiment

The [protocol](coverage-protocol-Codex.md) specifies the comparison. The [transform](coverage-Codex.py) modifies only `proven_basket`. The primary candidate list, review functions, cart writer and checkout remain unchanged. The extra path requires a single empty owner pool, two to six positions, at most 96 observed rows, all other lines already held in exactly the requested quantities, simple active requirements, an explicit total budget and an affirmative request that is fully accounted for. It excludes unresolved edits, prior checkout blocks, choices, approval duties and linked products. The ignored qualified category must end in the requested product kind, the title must equal that kind and the [named shelf rule](../../agent_v28.py#L12093) must permit it. Exactly one product must pass [listing review](../../agent_v28.py#L12700). Every line is checked for evidence, unique ownership, explicit stock, active conflicts, assignment, price and plan holds. The original amount and refusal checks still apply. The plan must preserve the complete prior cart. [Order execution](../../agent_v28.py#L14551) continues to enforce the reserve and checkout.

The [52 cases](coverage-Codex.json) use fresh local stores and pre-parsed items. A separate instance supplies the diagnostic snapshot. The execution instance enters the ordinary exhausted-inference ending. The simulator records every mutation, total, terminal call and contact. Missing arm results in the JSON mean exact equality to the base transcript recorded for that case. These synthetic expected positions are independent of historical grades.

| Set | Integrated v28 | Narrow test |
|---|---|---|
| 7 omitted qualifying products | All declined | 7 exact checkouts, 19 positions including all 12 held positions |
| 6 prior successes | 11 positions | Same products, quantities, charges, actions, steps and contacts |
| 39 adverse or intentionally unsupported cases | Decline only | Identical calls and carts, no added writes |

Each recovery used one additional store step, a single addition followed by checkout, with zero contacts and zero inference requests. First, middle and last missing owners, multiple quantities backed by a count, exact total and a six-position order were exercised. Cases include duplicated ownership, shared or insufficient stock, unsupported Boolean stock for two units, extra item duties, unavailable or conflicting details, stale state, cap changes, no reserve, competing products, and restrictions on cart additions. The positive request grammar remains deliberately narrow. It does not cover ordinary free-form dialogue.

In the two-position example, a 900-unit cardigan was already held. The exact hoodie aisle contained a green item. The 840-unit black hoodie in a travel subcategory had full proof, a matching title and a unique owner. The catalog did not have the guessed broad shelf. The control selected no candidate. The narrow trial added just the hoodie and checked out at 1,740. Where the requested shelf actually existed, the [line fault](../../agent_v28.py#L12181) remained authoritative.

**Rejected alternatives.** Replacing every exact list with all owned products changed 31 of 52 transcripts. It purchased an accessory, accepted two units on Boolean stock, and wrote a product before an existing shelf veto caused decline. Removing only full-request qualification allowed three new erroneous purchases after a no-add instruction, a subcategory exclusion and an unresolved confirmation clause. Explicit permission at final checkout cannot restore a prohibited earlier mutation. Preserve both rejection controls.

## Reproduction

After building the [planning copies](sources-Codex.py), run `python3 -IB forks/fork_2/analysis/v29-plan/coverage-history-Codex.py ../../local-runs/fork2-v27-2026-12-17/paid "$T"` with `T` pointing to the generated directory containing `c.py` and `epct.py`. The profiler snapshots fields separately, then computes extra eligibility tests only on the copies after replay. An earlier whole-object copy disturbed the last step and was discarded. Reference replay must match the archived trace exactly.

Run `python3 -IB forks/fork_2/analysis/v29-plan/coverage-check-Codex.py` from `private/oro`. An optional combined source path validates that arm in addition to the controls. The test uses [agent_v28.py](../../agent_v28.py) and the existing [offline store](../v21-instruments/fixture_store.py). Stop on any prior position, control transcript or safety regression. Roll back by omitting the coverage transform. No working source was updated.
