# fork_2 update plan: `agent_v4.py` (draft for confirmation)

**Status.** Draft, written on December 11, 2026, about 07:35 UTC. It follows the
[confirmed direction](update-direction-2026-12-11.md) and the user's approval of the scope: D1-D5 and D8 ("Proceed
that way.", translated). Nothing is built before the user confirms this plan.

**Builder and author.** Kevin's session. **Reviewer.** Wesley.

**Baseline.** v3 (`agent_v3.py`, `d16586b8…`), the submission candidate. v4 = v3 plus the packages below.

**Method (binding).**
- **The principle.** Every package removes an invariant defect: a wrong assumption in our code that is false in
  every world, or a contradiction our own code can detect.
- **The judge.** Each package is judged by an **exact decision replay**: the decision the changed code makes, given
  the observations an episode recorded or a case built from the replica's real records.
- **What is never built.** No rule depends on a race's reply rates, dialect or catalogue.
- **The build rules.** The $0.0377 ceiling with its pre-call check, the size limit, no identity or explanatory
  text, no code from other lines, D44.

## 1. Packages

| Id | Defect and wrong assumption | General change (where) | Decision replay (offline check) |
|---|---|---|---|
| **D1. The pick is the code's** | Under a pick rule a dearer line is ordered while a proven better listing was read. The assumption was that the check model applies the pick rule to the listings the code shows it. In 4 of the 5 not-best replica losses the code named the cheaper correct listing in the check prompt (`verdict_listings`), and the model passed the dearer cart. | **New `pick_hold`** in `buy_holds`, before the model check. For each cart line whose item has pick "cheapest", it finds the read listings of that item that are buyable and in stock, within the item's cap and the budget, and strictly prove every requirement in force (`need_holds(..., strict=True)`, E''s proof). **One of them is cheaper.** The code replaces the line with the cheapest of them at the item's quantity (`set_cart`), when the steps allow. Otherwise it holds the checkout with that listing named. **The line itself is not strictly proven and a proven candidate exists.** The proven one is preferred at any price within the budget. "Most" and "least" are handled only where the code reads the measure as a number from each record (the existing measure readers); otherwise the model check stays the judge. | **New `checks/pick_code.py`.** The recorded not-best losses rebuilt on the replica's real records of their aisle: run23 and run37 `t-b47de9595e` (4290 ordered, 2290 proven); run25 and run37 `t-32cbbe307e` (4818 and 4161 ordered, 3500 proven). Each must end with the cheapest proven listing. Controls: a cheaper listing that is silent or contradicting is never swapped in, and no swap happens when the cart line is already the cheapest proven one. |
| **D2. No decline while a proven basket exists; one order of authority** | Wrong declines at the step limit (`ruled_swap`, `late_ruled_decline`, `forced_refuse`, or a model hold). The assumption was that alternating between the code's proof and a model's verdict converges. Six recorded cases: `t-a9bf915ffc` three times (v3's run35 among them), `t-3254025544` twice, `t-e622afe641` once. | **New `proven_basket`.** Every item gets its best proven candidate: strict proof of every requirement, buyable, in stock, within its cap, and within the budget together. **Before any ending without a purchase** (`finish` → `decline_now`, `late_ruled_decline`, the loop's own refuse call), the code carts that basket and checks out when one exists and the steps allow. **The order of authority.** The code's strict proof of a requirement outranks a model objection on that requirement (E', extended to holds). A model objection the code cannot test (kind of product, stock, the pick) stands. A line the code has strictly proven is not swapped out again without new evidence: a sold-out note, a changed price, or a new requirement. | **New `checks/no_wrong_decline.py`.** The six recorded declines rebuilt on the replica's real records at the step where the decline was taken: each must end in an order of the proven listing. Controls: the practice-world and replica tasks where declining is right (`t-fc0b16b797`, `checks/decline_tasks.py` 3/3, `decline_verify.py` 9/9) must still decline. |
| **D3. Search before ordering a silent line** | A line whose record states nothing for a stated requirement is ordered while no listing stating it was ever seen. The assumption was that when the shelf shows no proof, a silent line is the best available. The cola tasks lost 9 of 22 task-runs, 8 on `p-49ac068a9d5b` (no pack type); in run37 the four single-can listings never appeared in a prompt. | **New `silent_hold`** in `buy_holds`. It fires for a cart line that is silent on a requirement from the request: no key named for the property, and the value not in its title or description. Once per item and requirement, the code runs the existing `value_search` for that item with the required value, then pages its results while steps allow (keeping the finishing reserve). If a listing that strictly proves every requirement turns up, D1's swap applies. If none does, the silent line stands and is ordered. | **New `checks/silent_search.py`.** The cola tasks (`t-3254025544`, `t-6fd2a792df`) on the replica's real aisle, with `p-49ac068a9d5b` carted. The code must search with the required value and end with a listing that states it. Control: when no listing in the aisle states the value, the silent line is ordered without further holds. |
| **D4. The request reading is checked** | The budget scope is read as a basket total (run30, run32, run38 basket 2, each ending without a purchase); "pack type: large serve pack" was dropped (run38). The assumption was that one model reading of the request is the task. | **New `brief_conflicts`** after the reading (`reread_brief`). It is code arithmetic and text checks against the request: (1) a total below the largest per-item limit, or equal to one item's limit, means the limits are per item; (2) every amount with a currency unit in the request lands in some budget; (3) every sentence carrying "has to", "must", "only", "at least", "no more than" or "got to" shares its property word with some need, rule or process step. On a conflict, the request is read once more (`brief.check`) with the conflicts named. The re-reading is adopted only if it has fewer conflicts. Check (1) with a total below the largest item limit is also applied by code when the re-reading fails. | **New `checks/brief_conflicts.py`.** The recorded readings and request texts of the replica basket runs (events `brief`, the calls' request text): the misreadings of run30, run32 and run38 must raise conflict (1); the correct readings of run26, run28 and run34 must raise none. Plus the 13 recorded readings of probe03: no false conflict. |
| **D5. A heard need is grounded in its question and answer (replaces H)** | H keeps a need only if the reply names its property. That depends on the reply template: value-only answers ("Cotton only, please.") lose true requirements. The real defect: the reader writes a need the reply does not state. | **`named_needs` becomes `grounded_needs`.** A need stands when one question and answer pair of the batch has the need's value words (letters and digits, the agent's spelling) in the answer, and the property words in that answer or in its question. A pointing need keeps its source words in the answer. Drops are traced. | **`checks/heard_named.py` extended.** The recorded readings (probe05, probe08, probe09): every true need kept; "speed: quick" and "latency: quick" dropped. Wesley's value-only cases (`h_value_only`): all four true needs kept. "season: fall/winter" (asked, and the value in the answer as the item's name) is recorded as kept; it states the item's own category. |
| **D8. Nested tool schemas** | `_shape` and the schema readers handle flat objects and simple arrays. A tool with `$ref`, `anyOf`, `oneOf` or `allOf` is shaped wrongly or not at all. The assumption was that tool parameters are flat. | **New `_resolved(schema)`** applied once to each tool's parameters at intake. It inlines local `$ref` (`#/$defs/…`, `#/definitions/…`, with a depth bound); merges `allOf`; and for `anyOf` or `oneOf` keeps the branches for `_shape`, which shapes a value with the first branch it fits after coercion. All readers (roles, cart calls, message arguments, search fields) then see resolved schemas. | **New `checks/nested_schemas.py`.** Synthetic tools for each construct: a search query nested in an object, a `$ref` filter object, an `anyOf` of string or list of terms, an `allOf` of two parts, and a required enum inside a `oneOf`. Each must give a valid call. D43's held-out interface set is then asked of Wesley or the coordinator, because the builder may not open it. |

## 2. Gates

1. **Build gate:** size, `agent_main`, security, identity, explanatory text, cost and refusal rules, and team
   originality.
2. **Decision replays.** Every new check above passes.
3. **Existing checks.** All 24 checks are unchanged, or each change is adjudicated: the 21 from v2, and v3's
   `overrule_strict`, `heard_named` and `cost_replay`.
4. **Paid smoke, no regression only.**
   - One R20 replica run and one basket run.
   - They are read against v1 to v3's range over runs 27-38, not against one threshold.
   - D-F2-1 has $0.77 left. More runs need the user's word.
5. **Freeze** as `agent_v4.py`, and Wesley's review of the v3-to-v4 change.

## 3. Schedule and submission

- **Build and checks.** D1-D5 and D8 with their checks take about four to five hours.
- **Race 51.** It closes at 19:00 UTC today. v4 is put forward for race 51 only if every gate and Wesley's review
  are done in time and the user chooses it. Otherwise v3 stays the race-51 candidate, and v4 aims at race 52.
- **Submission.** The author decides, and the user uploads.

## 4. Not in this plan

- **D6 and D7.** Analysed with no package (direction, section 6).
- **The world-dependent items.** See the direction, section 4.
