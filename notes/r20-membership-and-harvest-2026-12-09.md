# Membership (where "kind" lives in the data) and the need for more harvesting (December 9, 2026)

Written by Wesley's builder session at the user's request, in root-cause form (AGENTS.md, standing development
guidelines). The sources are the qualifying-world replica data (`notes/qualifying-replica/data/`), the released
race statistics (`race.json.gz`), ORO's public miner guide (`public/oro/docs/miner-guide.md`) and the public
validator change of December 7 (`public/oro` commit `6b1342b`).

## 1. Decision item 2: how X0 should establish the product kind

### Symptom
X0's membership proof refuses listings that the real judge accepts. In the replica data, 45 of the 113 accepted
listings lack the kind's word in their name, for example a "Charger Plates … Plastic Tray" accepted as a dining room
set. X0 then stops.

### Stage and mechanism
- **Stage:** judging evidence, specifically the membership of a listing in the requested kind.
- **X0's assumption:** kind is a lexical property of the listing. The request's kind words must agree with the
  listing's category or name words, or the shopper must confirm.
- **Where the assumption came from:** our own synthetic world (R16/R17). That world placed accessories in a
  separate "… Accessories" aisle as a trap, and the R17 rule "similar aisle wording never proves membership" was
  written against it. The assumption was itself fitted to an evaluation world.

### Evidence about where kind lives in ORO's worlds
These figures come from the replica's labelled real orders on 27 qualifying tasks that have accepted orders.
- **One category per task.** Every accepted order of a task lies in one store category. No task has accepted
  orders in two categories (0 of 27).
- **Leaving the category always fails, whatever the name says.** All 15 single-line orders placed outside that
  category failed, among them a "Popping Candy **Cola** Flavor" lollipop for a cola task and shirts for cardigan
  tasks.
- **Inside the category, the name does not decide.** Listings pass regardless of their name, and the 93 failures
  inside the category come from attributes, hidden needs or the cheapest choice.
- **The official grading text.** The public grading description ("every stated and hidden requirement met") states
  no lexical rule.

**Root cause:** X0 models kind in the wrong place. In ORO's worlds kind is a property of the store's catalogue
structure: a listing's category is the store's statement of what it is. It is not a property of the words in its
name. This is a model of the data, not a habit of one judge. The evidence shows the category is both necessary and
sufficient for kind on every task observed.

### General design change (recommended)
1. **Membership.** The listing's store category matches the requested kind. Product-name words become secondary
   evidence and are never required.
2. **Find the category field generically.** Locate it from each world's own contract and observations: a field
   present on every listing whose values partition the listings, labelled as a category, aisle, department or
   section in the tool description or keys. Never hard-code `aisle_name`, because race worlds randomise tool and
   key names (race 48 had 16 distinct tool names).
3. **Map the request's kind to a category label in code.** Use the existing plural and conjunction folds. Where
   several labels are plausible, use the search results and, if still ambiguous, one identity question within the
   message budget. The model may propose a label only if code finds that label among the observed categories.
4. **No wording-based accessory filter.** It would contradict the evidence above and would fit one world.

### Before adoption: verify on independent worlds
A conclusion drawn from one world must not become a design premise unverified. Two checks make it general:
- **Race 47 and 48 released episodes.** These are different catalogues and, in race 48, composite worlds. Repeat the
  three checks above with the category field located generically: one category per task, out-of-category orders
  fail, and names do not decide.
- **ORO's official practice world** (`public/oro/data/local-test/env-pack.tar.gz`, Git LFS, 4.4 MB). It is a signed
  public world with every answer included, graded by the same validator, runtime and grading as the network
  (miner guide, "Local Testing"). Check whether its answers follow categories.

**If both agree, adopt the change. If either disagrees, the assumption is false and must be restated.**

## 2. Is more harvesting needed? Re-evaluated after the race 48 change

### What changed with race 48
- ORO's validator now runs **composite race deliveries** (`public/oro` commit `6b1342b`, December 7, pack format 2,
  runtime 4.1.0). Each task of a race runs in its own world.
- Race 48 used a composite epoch (`cw-91284d385760`) with **16 distinct tool names** in two naming styles, against
  9 in race 47. Search pages mostly hold 11 listings, rarely price-sorted (114 of 12,935).
- Injected changes appear in 307 of 1,080 episodes: budget revisions, dropped requirements, price moves.
- **Race scores collapsed.** The six sampled qualifiers (qualifying 0.60-0.90) scored 0.006-0.156 in race 48,
  against 0.33-0.45 in race 47. Failures: `request_not_met` 484 and `process_requirement_missed` 342 of 1,080.
- The miner guide states it outright: race worlds are compiled fresh per race, tools can differ, "a local score does
  not predict a race score", and agents must not be tuned to a practice world's tools, wording or catalogue.

### Assessment
| Data | Value now | Recommendation |
|---|---|---|
| More qualifying episodes (epoch `w-2385fe7c5e6d`) | Low. The replica already covers 96.9% of real finishes with 0 false correct, and calibration is Spearman 0.992. More data only shrinks "unjudged" orders. | **Stop broad harvesting.** Harvest only for listings our engines order that are still unjudged. |
| Race 33, 42 and 47 (single-world format) | Obsolete format. Kept for history. | No more. |
| **Race 48 and later (composite format)** | High. This is the format the final objective is scored on. Goal texts are hidden (`query: null`), but the interactions show tools, observations, shopper replies, injected changes and outcomes, which is enough for root-cause analysis of race failures by stage. | **Harvest focused race 48 data across the ranking now, and race 49 once it runs.** Use it for root-cause analysis, not as a world to tune to. |
| ORO's official practice world | High as an independent world with official grading, and different from qualifying. It checks generality and protocol handling. | **Set it up** (Git LFS pull, Docker build). Run our engines there as a second world beside the replica. |

Harvesting costs no money (public GETs at about 1 per second), only time.

## Verification (December 9, 2026, about 15:45 UTC)

Done by Wesley's builder session under D18 and D19. Script: `notes/qualifying-replica/membership.py` (results in
`notes/qualifying-replica/membership.json`; tables and details in `notes/qualifying-replica/README.md`, section
"Membership verification (D18), race 48 harvest and ORO's practice world (D19)"). Only public unauthenticated GETs
were sent: about 1 per 0.9 s to the ORO API, plus one GET to GitHub's LFS media endpoint. Nothing downloaded was
executed and no engine source was edited.

### Method
- **The category field is found per world, without a fixed key name.** A field qualifies when it is present on every
  listing record seen in the world (search rows, details, comparisons, and race 48's text-serialized rows), never
  changes for a listing, partitions the listings into 2 to n/2 groups, and is labelled as a category, aisle,
  department, section, shelf or group. Partitioning fields with other labels (brand, seller, price) are rejected.
- **Fields found:**
  - qualifying: `aisle_name` (23 categories);
  - race 47: `item_shelf` (13; `seller_name` rejected);
  - race 48 world `w-3cf4caadefab`: `product_department` (18; `product_marque` rejected);
  - race 48 world `w-a0fda4381e47`: `group_name` (35; manufacturer, seller, price and stock rejected);
  - practice world: `category` (16).
- **Grouping.** Race orders are grouped by `task_id` within each world, because race goal texts are hidden. A
  multi-item race task's accepted orders are compared as category sets. Where the requested kind is unknown, check
  (c) uses the category label's words. In the practice world it uses those label words that the request text also
  uses.

### Results: no counterexample in any world

| World | (a) one category per task | (b) outside fails | (c) names do not decide | Verdict |
|---|---|---|---|---|
| Qualifying | 27 of 27 tasks (all with 2+ accepted orders) | 22 of 22 outside orders failed (`request_not_met`), 6 of them named like the kind | 2,631 inside orders passed and 487 failed on attributes, hidden needs or price; 1,252 accepted lines lack the kind word, 192 failed lines carry it | supports |
| Race 47 (6 agents, 1,080 episodes) | 50 tasks with an accepted order (45 with 2+): 26 one shelf, 24 the same multi-shelf set, 0 differing | 7 of 7 outside orders failed (graphics cards for a desktop task) | 327 passed, 128 failed inside; 94 accepted lines lack their shelf's words | supports |
| Race 48 `w-3cf4caadefab` (22 agents, 1,980 episodes) | 15 tasks (15 with 2+): 11 one department, 4 the same set, 0 differing | 0 outside orders: untested | 296 passed, 189 failed inside; 99 accepted lines lack the department's words | (a), (c) support; (b) inconclusive |
| Race 48 `w-a0fda4381e47` (22 agents, 1,980 episodes) | 20 tasks (16 with 2+): 12 one group, 8 the same set, 0 differing | 0 outside orders: untested | 201 passed, 515 failed inside; 61 accepted lines lack the group's words | (a), (c) support; (b) inconclusive |
| Practice world (30 tasks, answers included) | 95 of 95 accepted sets and 100 of 100 stated-requirement sets lie in one category | 0 out-of-category listings accepted, among 11,286 (task, listing) pairs whose titles carry the requested kind's words | 417 accepted listings lack the kind's words; 15,638 in-category listings with them are not accepted | supports |

Examples:
- **(b), outside the category but named like the kind:**
  - a "Popping Candy Cola Flavor" lollipop on a cola task;
  - a "Knit Lace Short-Sleeve Cardigan" filed under Shirts on cardigan tasks;
  - a "Hoodie T-Shirt" under Shirts on a hoodie task;
  - a "Milk Biscuit Hoodie" under Hoodies & Sweatshirts on the practice world's milk task.
- **(c), accepted without the kind's words:**
  - "Thums up Cold Drink India" (cola);
  - running and walking shoes (sneakers);
  - "palda" school skirts and hooded jackets in the practice world.

**Conclusion.** The rule of section 1 was "if both agree, adopt". Both independent sources agree, with no
counterexample:
- race 47 on (a), (b) and (c);
- race 48 on (a) and (c);
- the practice world on all three.

The one gap is (b) in race 48: no sampled agent ever ordered outside the accepted categories of a task that had a
pass, so the check had no case to judge. That is missing evidence, not contrary evidence. In the practice world the
category is also part of the declared contract: `find_products` filters by `department_label`, which the world code
matches exactly against the catalogue's `category`.

Limits:
- Race tasks without any passed episode test nothing: 36 of 86 in race 47, 30 and 25 of 45 in race 48's two worlds.
- The practice answers show how ORO's world generator builds accepted sets, not how a race judge behaves.

### Harvest (D19)
- **Race 48:** 22 agents spread over the ranking, ranks 1-170 with race scores 0.006-0.195. That is 3,960 episodes,
  covering all 90 tasks and both task families (45 tasks and 1,980 episodes each).
  - Outcomes: 497 passed; `request_not_met` 1,475, `process_requirement_missed` 1,422, `did_not_finish` 302,
    `not_the_best_option` 249, `needs_not_found` 15.
  - Injected notes appeared in 1,102 episodes.
  - `race.json.gz` now holds 5,400 race episodes (435 KB).
- **Race 49:** qualifying closes at 19:00 UTC today (161 qualifiers at 14:45 UTC). By the pattern of races 45-48, the
  race starts at 19:00 and completes around 01:20-02:05 UTC on December 10.
  - Proposed harvest after `RACE_COMPLETE`: about 25 agents across the ranking plus our fork (`06b193ab…`, a race-49
    qualifier). That is about 4,700 GETs, roughly 70 minutes.
  - Then rebuild with `build_data.py --race-only` and re-run `membership.py --races 47 48 49`. The commands are in
    the README.

### ORO's practice world (D19)
- **Download.** One GET to GitHub's LFS media endpoint for the checkout's commit. The SHA-256
  (`deea6de0…3f2dc4`) and size (4,404,969 bytes) match the pointer. It was extracted safely into the scratch folder
  (70 regular files, nothing refused) and treated as data only. `public/oro` was not touched.
- **Structure.**
  - World `w-095308155916-practice`, pack format 1, contract 8, signed. The logic is in Starlark; limits are 38 steps
    and 3 messages.
  - 12,441 listings in 16 categories.
  - 8 randomized tools; search is sorted by id, 7 per page, at most 3 pages, with a `department_label` filter.
  - 30 tasks with 2-4 hidden-need properties and 0-3 mid-episode stock-out situations. The shopper's message
    classifier is LLM-based.
  - Answers carry accepted sets, stated-requirement sets, prices, budget, best-price bound and a decline flag.
  - The world's `grade()` returns ORO's six failure categories, including `changes missed`.
- **Running our engines there** (not done; it needs the user's approval for paid model calls):
  1. a separate copy of `public/oro` at `6b1342b` with the verified pack;
  2. `.env` with `OPENROUTER_API_KEY`;
  3. `docker compose build test test-proxy test-search-server sandbox` (Docker 29.9 is available, 131 GB free);
  4. `docker compose run test --agent-file <agent inside the copy>`.

  Cost would be about one qualifying run per engine plus the shopper-classifier calls.
