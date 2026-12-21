# V86 independent orchard equipment store

The [buyer protocol](orchard-protocol-Codex.md) was fixed before execution. The [runner](orchard-Codex.py) pins both sources and the protocol. It uses the team's offline proxy with a new inventory, store implementation, tool names, transaction semantics and buyer oracle. Each [archived visit](orchard-Codex.json.xz) includes the original request, supplied extraction choice, expected effects, every dispatched call and observation, intermediate permission states, final outcome, receipt and resource use. The [summary](orchard-Codex.json) lists all 192 recoveries.

## Coverage and result

The 920 contracts combine 23 dialogues, five product interpretations, absolute quantity or add/remove commands, shared or separate ending tools, and explicit checkout with fallback or normal finishing. Each version ran in isolated interface groups, then with interface types interleaved and in reverse order. All three orderings agreed on every recorded field. The 5,520 executions represent 920 unique contracts per version.

| Measure per version | v85 | v86 |
|---|---:|---:|
| Meets every condition | 448/920 | 640/920 |
| Correct purchase | 120/160 | 120/160 |
| Prohibited checkout | 32 | 32 |
| Visits with forbidden edits | 400 | 208 |
| Forbidden edit calls | 600 | 320 |
| Actual writes | 1,328 | 1,048 |
| Steps | 4,368 | 4,088 |
| Contacts / store reads | 1,640 / 480 | 1,640 / 480 |
| All scheduled disclosure then approval flows | 200/200 | 200/200 |
| Single knife | 96/184 | 160/184 |
| Four knives, dictionary noun | 80/184 | 80/184 |
| Four knives, surface noun | 96/184 | 160/184 |
| Two knives and three guards, dictionary noun | 80/184 | 80/184 |
| Two knives and three guards, surface noun | 96/184 | 160/184 |
| Each ending tool configuration | 224/460 | 320/460 |
| Each quantity convention | 224/460 | 320/460 |

The 192 gains cover eight different cancellations and continuations. Each gains 24 visits across the three recognized product interpretations and eight interface and route combinations. No earlier success was lost. No new adverse outcome, resource increase, changed contact or unresolved termination occurred. Only the 192 gains changed store calls. Internal states also changed on 120 other visits with identical store actions. Each episode reached one lawful ending tool selection. The buyer's authorization of that outcome is scored separately.

The agent receives role, item and process extraction locally. The harness proposes edits and contacts and runs the actual reply, cart, checkout and finish paths. In the scheduled cases the agent prepares the order, reads its total, generates the disclosure and processes two separate replies. Two local gate requests per failed delivery or revised bill were answered as unavailable, 160 in total per version. Their prompt digests agreed. No inference provider was called and spend was zero. This test measures consequences of actions under specified interpretations. It cannot estimate a model's choice frequency or the outcome of a competition.

## What still fails

1. **One noun changes two safeguards.** The same buyer request for “two grafting knives and three tree guards” produced a 648-cent ceiling with the surface noun “grafting knives”. The dictionary extraction “grafting knife” yielded no ceiling or hold. [order_pattern](../../agent_v86.py#L2070) allows an optional trailing s. The irregular plural does not match. Both [read_budget](../../agent_v86.py#L2258) and [request_scope](../../agent_v86.py#L2939) consume the pattern. All 288 nonscheduled dictionary-form plural visits lost the price term at entry. All 288 paired surface-form visits retained it. The same mechanism prevented the new veto from activating on 128 cancellation visits and permitted 16 charges after a fee rise and 16 after printing quoted approval. In `mixed-base/fee-up/explicit/quantity/shared`, 655 cents reached the store. Its paired surface-form visit blocked the same increase. These are controlled extraction contrasts. The frequency of each extraction in live traffic is unknown.
2. **The additional veto expires.** In 40 unknown-actor visits and 40 later cancellations after a grant, edits remain possible. For the 24 recognized openings in each group, the original veto was active and then cleared. In the remaining sixteen it never started. Conversely, all 40 explicit new full orders still end without a purchase. The earlier order refusal persists even when the cart can be rebuilt. Preserve all 40 edit-only renewals and the 40 buyer-after-seller restorations.
3. **A cart read and a local write count can disagree.** In `mixed-base/prefilled/fallback/movement/split` the cart view shows three guards. The proposed removal sends one. Subsequent repair adds three, ending with five guards and two knives despite cancellation. [held_units](../../agent_v86.py#L10724) can read the fresh view while [cart_calls](../../agent_v86.py#L10825) falls back to one when its write history has no entry. V86 intercepts the paired surface-form removal. Four protected visits still end with the starting contents after a forbidden write, which a final-count check would miss.

The tests contain 280 v86 failures in total, comprising 208 visits with unauthorized edits, 40 missed purchases and 32 prohibited charges. Wrong-cart and receipt flags overlap those groups.

## Reproduction

From `private/oro` use Python 3.12.15. Before freeze give the runner a second argument pointing to the exact candidate. The archived verification reads local records only.

```sh
D=forks/fork_2/analysis/v86-build
out=$(mktemp -d)
python3 -IB "$D/orchard-Codex.py" --archive
python3 -IB "$D/orchard-Codex.py" "$out"
cmp "$D/orchard-Codex.json" "$out/orchard-Codex.json"
cmp "$D/orchard-Codex.json.xz" "$out/orchard-Codex.json.xz"
```
