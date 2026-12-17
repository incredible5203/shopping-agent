# Fork 2 v28 planning inventory

The [inventory](outcomes-Codex.json) joins the [v26 episodes](../v26-paid/episodes-Codex.jsonl), [v27 episodes](../v27-paid/episodes-Codex.jsonl), [transaction details](../v27-paid/details-Codex.json) and [matched replay](../v27-paid/impact-Codex.json) by group and ordered task list. The 74 records reuse 30 underlying requests. They are local observations with repeated inputs. Neither the distribution of future races nor an expected score uplift follows from these counts.

## All matched outcomes

Each pair lists v26 first. A 1 means full episode credit. The four gains comprise three ordinary singles and one four-position order. Both losses were orders that became declines. The four-position loss reached a choice hold, while the six-position loss encountered a lower spending cap. The two baskets share their first four requests. On all 74 records the independent runs first differed in the answer to an identical model request. The recorded v27 histories replayed completely with v26. Changes between paid runs therefore do not establish a causal effect of the v27 code.

| Group | 00 | 01 gained | 10 lost | 11 retained | v26 | v27 |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary singles | 2 | 3 | 0 | 25 | 25/30 | 28/30 |
| AE | 10 | 0 | 0 | 20 | 20/30 | 20/30 |
| Four positions | 2 | 1 | 1 | 2 | 3/6 | 3/6 |
| K6 | 3 | 0 | 0 | 1 | 1/4 | 1/4 |
| KE6 | 3 | 0 | 1 | 0 | 1/4 | 0/4 |
| All | 20 | 4 | 2 | 48 | 50/74 | 52/74 |

## Partition of the 22 uncredited episodes

Classify by terminal action, then by the observed decision or checkout event. Vetoes, contacts and search exposure overlap these groups. They are supporting observations and receive no extra failure counts.

| Terminal path | Count | Evidence and consequence for the design |
|---|---:|---|
| No checkout, choice held | 3 | Two singles and one basket used zero contacts and held 13, 11 and 36 edits. Check whether a customer question is justified. Repeated edits cannot supply consent. See the [rejected trials](choice-notes-Codex.md). |
| No checkout, missing positions | 2 | The final six-position carts held 5 and 4 positions. Both had used all three contacts. Test earlier coverage, with preservation of other valid lines. |
| Declined after stock refusal | 4 | Three cases had 1, 1 and 6 refresh vetoes. A fourth had 15 review vetoes. All reached the store once. Distinguish stale evidence from a current cart defect before changing retry behavior. |
| Declined after lower cap | 4 | Initial carts cost 469, 2, 2,290 and 2,350 cents. New limits were 375, 1, 1,832 and 1,880 cents respectively. Each initial cart was unaffordable. The records alone do not prove a qualifying cheaper basket existed. |
| Purchased a lower-ranked replacement | 3 | All three retried after stock refusal. One had three refresh vetoes. A successful retry still needs a fresh comparison of eligible replacements. |
| Purchased an unmet single request | 1 | The ordinary order failed its request with one checkout and no checkout veto. Inspect product evidence and constraints independently of stock recovery. |
| Purchased a partial-credit basket | 5 | All positions were represented. Seven missed grades were `needs_not_found`, three were `request_not_met` and one was `unjudged`. One order followed a drop event and a retry. The unjudged position remains uncertain. |

Five basket declines account for 28 uncredited positions. The five partial orders account for the other 11. Basket credit fell from 48/72 to 33/72. Four orders that became declines lost 19 credits. One decline that became an order gained three, eight retained orders gained one net and one retained decline gained none. Filling positions alone cannot resolve the quality gap.

## Successful behavior to protect

- Of 56 orders, 47 earned full credit. Five of 18 declines were correct, including one after a review veto and another without any contact. A blanket rule forcing an order or contact endangers those outcomes.
- Seventeen of 21 two-attempt episodes succeeded, including eight stock events, four price changes, two drops, two budget increases and one lower cap. Protect valid recovery, refreshed comparisons and the budget check. Internal vetoes do not count as store attempts.
- The 27 internal checkout vetoes split into 16 review and 11 refresh vetoes. One review veto occurred on a correct decline. Of the 52 successful episodes, 51 used all three contacts, 43 reached a range check and 12 had fallback searches or missing details. These exposures make useful controls. They do not prove dependence on a particular decision.
- The 74 records contain 210 customer contacts, 2,645 recorded actions and 1,379 model calls costing USD 1.276997670. The audit found no overspend, unknown charge or sold-out purchase. Preserve the controls for all three.

## Reproduction

Run from `private/oro` with CPython 3.12. This reads tracked files and verifies both frozen source hashes. The [paid audit](../v27-paid/README.md) separately documents reconstruction from private archives.

```bash
set -eu
A=forks/fork_2/analysis/v28-plan
T=$(mktemp)
python3 -IB "$A/outcomes-Codex.py" > "$T"
cmp "$T" "$A/outcomes-Codex.json"
```

The `columns` array names the fields of each row. Failed records come first. The paired fields `ending`, `items` and `cents` use the same order as `pair`. Credits include correct declines. Position numbers start at one in task order. `held` lists the last cart, `misses` maps positions to v27 grades, and `gained` and `lost` track position credit. `cart_and_cap` gives the initial cart and reduced limit for unsuccessful budget changes. `choice` counts edits blocked before dispatch, `review` and `refresh` count checkout vetoes, and `last` can overlap those vetoes. Remaining activity and cost fields describe v27.
