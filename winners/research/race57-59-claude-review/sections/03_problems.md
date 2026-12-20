## 3. What the races ask for

This section was produced and frozen before any agent code was reviewed (digest `f0f1799a…`). It uses sanitized records: store results, tool names, argument names, and shopper replies, with outcomes and agent identities removed.

### 3.1 Inventory and sampling

| Race | Store worlds | Unique tasks | Evaluations in the records | Evaluations per task |
|---|---|---|---|---|
| 57 | 3 | 90 | 180 | 2 |
| 58 | 3 | 90 | 792 | 8 to 10 |
| 59 | 3 | 90 | 180 | 2 |

All 270 task IDs are unique; no task repeats across races. Race 58 was sampled far more heavily, so its raw counts must not be read as harder tasks. Replies and products were recorded only when some agent asked or searched, so absence is weak evidence. The full list is in Appendix A.

### 3.2 What the published contract requires

1. One tool call per step. Every call costs a step, including unknown tools, invalid arguments, and calls over a stated budget.
2. The finish, an order or a decline, is itself a tool call.
3. The shopper reveals a need when asked about it. Each message counts against a budget stated in the request, and a message over budget is refused.
4. A task scores 1 only if every stated and hidden requirement is met, the cheapest or best choice is made where asked, all budgets hold, and any stated procedure is followed, including a rule for declining. Everything else scores 0.
5. Tools differ between worlds and must be read from the task.
6. By default, a task is stopped after 5 minutes and a whole run after 30 minutes, with a cap on model spend.

### 3.3 Dialogue: most replies contain no requirement

| Reply class | Race 57 | Race 58 | Race 59 |
|---|---|---|---|
| Clarity complaint | 261/504 (52%) | 839/2,077 (40%) | 189/417 (45%) |
| "One question at a time" | 74/504 (15%) | 402/2,077 (19%) | 40/417 (10%) |
| Indifferent | 64/504 (13%) | 321/2,077 (15%) | 125/417 (30%) |
| Bare acknowledgment | 27/504 (5%) | 305/2,077 (15%) | 0/417 (0%) |
| **Requirement disclosed** | **78/504 (15%)** | **210/2,077 (10%)** | **63/417 (15%)** |
| Tasks with any disclosure | 42/90 | 43/90 | 32/90 |

A clarity complaint means the question spent a message and returned nothing: the need is still open. With a budget of a few messages, question wording is a first-order skill. Where a need was disclosed more than once (98 of 130 task-need pairs), its value never changed. The value of 2 pairs could not be parsed.

### 3.4 Requirements that point at another listing

29 of 270 tasks (9, 10 and 10 by race) disclosed a need by reference, for example "the same as that listing". The relations were same (18), compatible (6), different (3), at least (1) and close to (1). Of the 17 that could be followed in the observed catalog, 9 needed at least one further redirect, and the longest chain had 4. In 7 of 29, the first page showed its own value for the attribute and also redirected it elsewhere, so reading only that page gives a wrong answer. "Compatible" is not "equal": some stores publish pairing rules.

### 3.5 Store interfaces

| World | Finish | Basket | Paging | Where attributes are | Result shape |
|---|---|---|---|---|---|
| 57 `w-67b94f84` | one shared tool | sets one row | page number | detail tool | objects |
| 57 `w-bbd7e51d` | one shared tool | full list replaces | page number | detail tool | objects |
| 57 `w-e8d0e18f` | one shared tool | adds or removes units | page number | detail tool | objects |
| 58 `w-1db6ba0f` | **separate** order and refuse tools | sets one row | page number | **a second tool** | objects |
| 58 `w-85262b6e` | one shared tool | full list replaces | page number | detail tool | objects |
| 58 `w-e5163ac5` | **separate** | adds or removes units | page number | detail tool | objects |
| 59 `w-23bbef6e` | one shared tool | full list replaces | **opaque key** | detail tool | objects |
| 59 `w-e6548df6` | **separate** | sets one row | page number | detail tool | **one text line per listing** |
| 59 `w-e7454015` | one shared tool | full list replaces | **offset** | **a second tool** | objects |

Basket behavior is inferred from argument names and examples, because official descriptions are unpublished. No two worlds share a full set of tool names, and search results never included an attribute list (0 of 28,384 views). What is new in Race 59 is three paging styles in one race and text-line results.

### 3.6 Changes during an episode

| | Race 57 | Race 58 | Race 59 |
|---|---|---|---|
| Finish calls refused with news | 5/185 | 29/640 | 20/200 |
| Distinct stock-loss messages | 1 | 4 | 10 |
| Distinct price-change messages | 1 | 3 | 1 |
| Distinct budget-change messages | 2 | 3 | 15 |
| Distinct dropped-requirement messages | 7 | 8 | 0 |

- **A refused finish does not end the episode** (inferred: in all six worlds of Races 57 and 59, finish calls minus refusals equals episodes exactly). An agent that stops at its first finish call loses the task.
- **A decline can also be refused.** A decline that was correct can stop being correct when a requirement is dropped.
- **News also arrives inside ordinary tool results**, wrapped under keys that differ in every world.

### 3.7 Store inventory is not a requirement

Compatibility wording with an exception ("fits every X model, except Y") appears in the catalogs of 6 of 9 worlds (54, 1,383 and 868 products by race). Pack sizes above one, part cross-references and duplicate titles are also common. These describe the shelves. Which tasks needed them is unknown.

### 3.8 Not observable

Delivery fees, conflicting requirements, per-task quantities, which tasks set a "cheapest" or "best" objective, and which tasks should have been declined cannot be observed, because the opening requests are unpublished. Telling the shopper the order total is suggested in 3 of 9 worlds (one in Race 57, two in Race 58, none in Race 59); the rule text is unknown.

## 4. Matched test scenarios

23 synthetic scenarios were frozen before the code reviews (digest `d7bc26e2…`): 11 in Race 58 interface style and 12 in Race 59 style. Each non-control differs from its control in one factor. The simulator's own tests pass (19 of 19), a scripted optimal sequence solves all 23 within their limits, and 11 of 11 deliberately planted errors were caught. A separate check found no hidden need or accepted answer in what the agent receives.

These scenarios are **synthetic**. They are not race tasks, and a pass rate on them does not predict a race score. Delivery fees, approval wording, and the exact rules for when the shopper complains are design choices with no confirmed counterpart in the records.
