# Finding F2 of the v18 review: the root cause

**Written.** December 14, 2026, 15:05 to 15:25 UTC, by Wesley's Claude session, on the user's instruction ("Analyse
the root cause of defect F2"). No paid call was made; every figure comes from recorded runs, the fork's records,
the practice pack (decision D44) and the public bodies of race 53.

**For.** The user; Kevin's builder session.

**What F2 is** ([the v18 review](review_KevinClaude.md), section 4). On one four-goal basket of the replica the
first reading of the request gave the first item's budget, 2800 cents, to the whole order. The code check saw
that another item's own limit is 8300 and asked again; the second reading repeated the first; the first reading
was kept; the basket was declined with nothing met. It cost 7 basket goals in v18's exit judge.

Statements are marked **MEASURED** or **INFERRED**. Scripts are in [`scripts/`](scripts/), outputs in
[`out/`](out/).

## In brief

1. **The cause is in the test world, not in the agent and not in v18.** The basket replica makes its request by
   joining one-item requests. A one-item request states its budget as the order's ("I can spend 2800 US cents";
   23 of the 30 name no item), because there the order is the item. Joined, the sentence is meant as that item's
   limit. Where the first part states its amount before it names its item, the joined request opens "I need 4
   things this time. … I can spend 2800 US cents, and not a cent over that." That reads as the order's budget,
   and three parts later the text allows 8300 "on it". **The request contradicts itself, and the reading follows
   the words.**
2. **Measured**: a whole-order budget in 72 of 260 first readings on the 8 basket requests whose first part
   states its amount first, and in 0 of 820 on the other 29.
3. **The agent's part is what it does with the contradiction.** Its code check finds it every time. The second
   reading is the same model on the same words. It gave the total up in 8 of 8 cases where the sentences quoted to
   it all name no item, and in 2 of 8 where three say "on it" and one does not. Then the rule of v5 applies: the
   first reading stands. The basket is declined: 0 goals of 24 in 6 episodes.
4. **No sign of it in a race.** In the one world of race 53 where a stated limit can be traced (a search tool
   with a price cap), each limit sits on one item's searches for 8 to 20 of the 20 agents, and for v17 in all 18
   of its runs on those tasks. Race request texts are not public, so this is as far as the evidence reaches.
5. **So nothing changes in the agent for F2, and F2 is no reason to hold v18.** A rule for this sentence would
   fit our own replica. What needs repair is the judge: the composer should tie each part's amount to its item.
6. **The same cause explains more than F2: the fork's lead over its source on baskets.** The source's reading has
   one budget for the order. On joined requests it scopes that budget as a total in 120 of 176 baskets and then
   meets 51% of the goals with 24 declines; scoped as "each" it meets 75% with 2. The fork, which reads a limit
   for each item, meets 78%. The 34 goals between v17 and the source on the matrix measure how joined requests
   are read. That is why the plan's "ahead on several-item tasks" failed in race 53.

## 1. The chain, step by step (MEASURED)

| Step | What happens | Where |
|---|---|---|
| The request | "I need 4 things this time. Only show me what's actually on the shelf … In our Durban office … **I can spend 2800 US cents, and not a cent over that.** … It's men's sneakers I want …"; then cola "126 US cents on it", hoodie "8300 US cents on it", maternity bottoms "965 US cents on it" | `forks/fork_1/replica_basket.py`, line 91: the parts' texts joined with "Also, " |
| The first reading | the light model, reasoning effort low, temperature 0: `budget` 2800, scope "total", no limit on the sneakers, in 8 of 28 runs (and in 10 of 40 replays of the same bytes) | `ask_brief`; [`out/brief_stability.out`](out/brief_stability.out) |
| The code check | "the whole-order budget 2800 is below the limit 8300 the reading gives the hoodie alone": raised in 8 of 8 | `brief_conflicts` |
| The second reading | the same model and effort, the same prompt with the conflict and the four sentences quoted: repeats the total in 6 of 8 | `checked_brief`, call kind `brief.check` |
| The decision | the second reading still conflicts, so `budget_fields` returns nothing and the first reading stands | `checked_brief` |
| The episode | 2800 for four items. Three of them take about 670 cents, no cotton hoodie fits the rest, the item is held twice and the basket declined | trace kinds `decline_held`, `decline_filled` |
| The judge | each part is judged against its own request, where 2800 was the sneakers' budget: 0 goals of 4 | `ReplicaBasket` |

In the 22 runs that read a limit for each item the same basket met 69 goals of 88 with no decline.

## 2. The trigger is in the joined text (MEASURED)

[`scripts/brief_stability.py`](scripts/brief_stability.py), parts 3 and 4, over every basket run I hold with the
fork's request prompt (1,080 first readings of 37 distinct requests, nine arms).

| First part of the basket | Requests | First readings with a whole-order budget |
|---|---|---|
| states its amount before it names its item | 8 | 72 of 260 (28%) |
| names its item first | 29 | 0 of 820 |

| Basket (first goal) | Amounts by part (u names no item, a names it) | Whole-order budget read | What followed |
|---|---|---|---|
| K2 `t-cfa0144fb0` | u a | 30 of 32 | not flagged: 1300 is not below the other limit, 665 |
| K2 `t-2f74bb051d` | u a | 26 of 32 | not flagged: 2800 is not below 126. Goals the same after either reading |
| K4 `t-2f74bb051d` | u a a a | 8 of 28 | flagged 8 times, kept 6 times: **F2** |
| K2 `t-e0ee1dc390` | u u | 6 of 32 | flagged, and all 6 put right by the second reading |
| K3 `t-e0ee1dc390` | u u u | 2 of 36 | flagged, and both put right |

- **On two baskets the whole-order reading is the common one** (81% and 94%). It is not a slip of the model: it
  is what the text says to a reader who has met no item yet.
- **It goes unnoticed there.** The check compares the total with the items' own limits, and the total is the
  larger. The order then has to fit a sum that is tighter than the composer meant. On the first of the two
  baskets the goals are the same after either reading (half of them); on the second only 2 episodes of 32 read a
  limit for each item, too few to compare.
- **Of the 30 one-item requests 23 state the amount without naming the item.** In a one-item request that is
  right. The composer's own note says "each goal keeps its own budget and pick sentences, so both are per item":
  true of what was meant, not of what the joined words say.

## 3. The second reading, and the rule that keeps the first (MEASURED)

| Sentences quoted to the second reading | Second readings | Gave the total up |
|---|---|---|
| all name no item ("I can spend 306 US cents …", "I can spend 3250 US cents …") | 8 | 8 |
| mixed: three say "on it", one does not | 8 | 2 |

- **The contrast is what holds the reading.** Asked to "keep a whole-order total only if the request's own words
  state one for the whole order", the model looks at four sentences of which three name an item and one does
  not, and answers that the fourth is the order's.
- **How the rule came about** (the fork's own records):
  - **v3, December 11**: the misreading is known on this basket and "left without a package"
    (`build-log-agent-v3.md`).
  - **v4, D4**: the check, a second reading by the heavy model, and a drop by code of a total that survives. The
    heavy second reading put it right. It cost $0.027 of the $0.0377 ceiling and starved the episode, so the
    second reading moved to the light model: "a re-reading with the conflicts named needs no more"
    (`build-log-agent-v4.md`, run40).
  - **v5, F4**: the drop by code is removed, after finding C9 of my v4 review: a made-up request, "altogether no
    more than $180" with an item limit of $200, lost its total. Since then "the first reading stands".
- **INFERRED.** Each step was judged on this one basket or on a made-up sentence. None was judged on a request
  of a race, because none can be read. The agent now carries three layers (a limit for each item, a check, a
  second reading) whose only measured subject is the joined text of our own replica.

## 4. What race 53 shows (MEASURED, as far as it reaches)

- **The practice pack** (D44): all 30 tasks are of one item, each with one amount ("Nothing over 475 cts"). Its
  world code compares the order's total with one limit. It holds no request of several items.
- **The bodies** carry no request text and no message that speaks of a budget.
- **The price cap.** One world of race 53 has a search tool with a price-cap argument
  ([`scripts/race_price_caps.py`](scripts/race_price_caps.py), [out](out/race53_price_caps.out)). A limit the
  request states shows as the same round cap in many agents' searches.

| Race 53, world `w-ee5000`, tasks of two items and more | |
|---|---|
| Tasks with a round cap that 8 or more of the 20 agents used | 9 |
| Tasks where the cap goes on one item's searches | 8 (power supply, charger, graphics card, necktie): 1,778 searches by all agents carry it, and 6 of them lack the item's words (fragments such as "sata") |
| The ninth | the cap goes on two items' searches (screen protectors and laptops), for the field and for v17 alike |
| Runs of v17 on the 9 tasks | 18. On the 8 tasks all 102 of its searches with the cap are for that item; on the ninth it does as the field does |

- **INFERRED.** Race requests do state price limits for single items, and twenty different readers agree on the
  item. A limit read as the whole order's would show as that cap on the other items' searches; v17 shows none.
  One world of one race cannot rule the case out elsewhere.

## 5. The same cause behind the fork's lead on baskets (MEASURED)

[`scripts/source_budget_scope.py`](scripts/source_budget_scope.py) ([out](out/source_budget_scope.out)): baskets
of two and three goals, four seeds, two arms a side.

| Arms | Reading of the budget | Baskets | Goals met | Declined |
|---|---|---|---|---|
| The source's prompt (one budget for the order) | scoped as a total | 120 | 144 of 285 (51%) | 24 |
| | scoped as "each", or no budget | 56 | 104 of 139 (75%) | 2 |
| | within the 17 requests read both ways: total, then each | 80, then 56 | 53%, then 75% | 14, then 2 |
| The fork's prompt (a limit for each item) | a limit on each item | 160 | 304 of 392 (78%) | 4 |

- **The source's prompt cannot hold two amounts**, so on a joined request it keeps one and scopes it. Scoped as a
  total, an item whose own amount is larger cannot be bought, and the basket is declined or filled short.
- **With the budget scoped per item the source meets 75% of basket goals, the fork 78%.** On the matrix the fork
  stands at 76% (161 and 163 of 212) and the source at 57% to 60% (121 and 127).
- **INFERRED.** The fork's lead of 34 goals on baskets is, nearly all of it, the per-item reading of joined
  requests (change P-F of December 10). The phase 1 plan read that lead as an advantage on several-item tasks and
  predicted it for race 53; v17 passed 7 runs there on tasks of three items and more, its source 12. The matrix's
  basket cells compare arms that share one reading prompt. They do not compare the fork with its source.

## 6. How steady the reading is in general (MEASURED)

The same script, parts 1 and 2: readings of one prompt against the commonest reading of that prompt.

| Field | One-item requests (3,840 readings of 120 prompts) | Baskets (1,080 readings of 37 prompts) |
|---|---|---|
| Number of items | 1 differs | none differs |
| Money | 17% differ; no effect on goals (z = −0.7) | 2.3% differ; **−16 goals where they do (z = −5.1)** |
| Pick rule | 2.9% differ; +9 goals (z = +3.7) | 18% differ; −15 goals (z = −1.8) |
| Wording of the musts | 11% differ; z = −1.1 | 31% differ; z = +1.4 |

- **Money on baskets is the only field whose other reading costs goals beyond doubt**, and that is F2.
- **The pick rule moves too.** A part's "the cheapest one gets the lead role" is, like its amount, an
  order-level sentence inside one part. Whether its reading costs goals on baskets is not settled by these
  figures; on one-item requests the less common reading does better, which says the common one is wrong on some
  tasks. I did not follow this further.

## 7. What follows

1. **v18 stays as it is.** F2 is carried from v17, belongs to the local judge, and has no known counterpart in a
   race.
2. **No rule in the agent for this sentence.** Dropping a surviving total by code (v4) and never dropping it
   (v5) were both decided without a race request in hand. A third rule now would be the same.
3. **Repair the judge** (the fork track's test tooling, `replica_basket.py`; the builder's file). The joined
   request should say what the composer means: each part's amount tied to its item, or one true total. After
   that the basket cells need their baselines run again, the source arms above all.
4. **Until then, read basket comparisons with the episodes set apart** whose reading kept a whole-order budget.
   `ceiling_report.py`, part 5, already does this for two arms.
5. **Do not read the basket cells as the fork against its source** (section 5). The phase 1 plan carries a dated
   note to that effect.
6. **Two agent-side questions are left open, to be asked again when a request of several items from a race can
   be read or modelled:**
   - what an agent should do with a reading its own check has found inconsistent, since acting on it as it
     stands ends in a decline;
   - whether one reading by the light model at low effort should be the task, given that a second reading by the
     same model adds no evidence.

## 8. Limits

- **Race request texts are not public.** Section 4 rests on one world of one race and on the agents' own calls.
- **"Names its item" is a pattern match** ("on it", "on them", "for it" …), and "before it names its item" uses
  the words of the first item's name in the commonest reading.
- **Section 5 compares baskets by how they were read**, not by a controlled change of the reading. The
  within-request figure (53% against 75% on the 17 requests read both ways) is the closest to one.
- **The replica's judge goes by the composer's intention.** Under the words' reading the agent's decline was a
  consistent answer to an inconsistent request.

## Appendix: scripts and outputs

| Script | Output | What it gives |
|---|---|---|
| [`scripts/brief_stability.py`](scripts/brief_stability.py) | [`out/brief_stability.out`](out/brief_stability.out) (the fork's prompt), [`out/brief_stability_source.out`](out/brief_stability_source.out) (the source's) | readings of one prompt compared; whole-order budgets by basket; the position of the first amount; the second readings |
| [`scripts/source_budget_scope.py`](scripts/source_budget_scope.py) | [`out/source_budget_scope.out`](out/source_budget_scope.out) | basket goals by the scope the reading gave the budget |
| [`scripts/race_price_caps.py`](scripts/race_price_caps.py) | [`out/race53_price_caps.out`](out/race53_price_caps.out) | where agents put a stated price limit on race tasks of several items |
| [`scripts/run_facts.py`](scripts/run_facts.py), part 3 | [`out/run_facts.out`](out/run_facts.out) | the first reading of the four-goal basket by arm |
| the briefing's `brief_replay.py` | the briefing's `out/brief_replay.out` | 40 replays of the recorded first reading |
