# Qualifying-world replica (R20, decision D12)

Built December 9, 2026 (UTC) by Wesley's builder session for the coordinator, after X0 v33 scored 22/30 on the R16
`LiveWorld` and **0.0** in ORO's real qualifying (60 of 60 episodes `no_final_order`). This replica rebuilds the real
qualifying world (ORO-Bench, `oro.world.contract.8`, runtime 4.0.0, catalogue epoch `w-2385fe7c5e6d`, suite 160) from
public episode feedback, so that an agent's offline score can be checked against reality before any paid judgement.
No paid call was made. Numbers below are from the final build (see "Validation"); `validation.json` and
`engines-offline*.json` beside this file hold every figure.

## Data sources and counts

**Requests.** Only unauthenticated `GET https://api.oroagents.com/v1/public/...`, one request every 0.55-0.9 s (never
above 2 per second; the server answered HTTP 429 a few times at 0.55-0.65 s, so the collector slowed to 0.9 s). No
credential, key, wallet or personal value was sent; the user agent is a generic `replica-research/1`. No downloaded
code was executed. Raw responses (gzip envelopes with the request, HTTP status and observation time) are in the
scratch folder `/tmp/claude-1001/s/730787918976/scratchpad/replica/raw/`; only the compact derived data is in the
repository.

| Endpoint | Use |
|---|---|
| `leaderboard?suite_id=160` (17 pages of 500) | the 8,093 publicly listed suite-160 agent versions and their final scores |
| `top`, `top/history?suite_id=160`, `races/current`, `races/history?suite_id=160`, `races/{id}` (49 races) | race qualifiers and winners |
| `agent-versions/{id}/status`, `/runs`, `/problems?phase=QUALIFYING` | per selected version: state, runs (validator, score, completion), the 30 `qualifying_tasks` goal texts and the episode ids of both runs |
| `agent-versions/{id}/problems?race_id=...` | race-phase episode ids (races 47 and 48) |
| `episode-results/{id}/feedback` | every episode's full interaction: tool calls, arguments, observations, shopper replies, verdict |

**Selection.** 8,093 versions are listed and each has 60 qualifying episodes (485,580 feedback requests), far beyond a
day at the allowed rate. `collect.py select` took (1) our versions and the fork: X0 v33, the VENUS fork R4.6, S0 v19,
M0 v19, X0 v19, M0 R17, plus VENUS v10 and child v4; (2) 40 random qualifiers of the current race 49 (the most recent
behaviour in this world); (3) a score-stratified sample of the leaderboard (bins 0.0-0.1 ... 0.9-1.0, the 60 most
recent versions of each bin shuffled first), interleaved so a partial download stays balanced. Feedback was then
downloaded in that order until the cut-off. Every selected version ran in catalogue epoch `w-2385fe7c5e6d` (all 240
had released details), so one replica covers every harvested qualifying episode back to October 2026.

**Counts (final build).**

<!-- BEGIN COUNTS -->
| Item | Count |
|---|---|
| Agent versions selected / with harvested episodes | 240 / 75 |
| Qualifying episodes harvested (full interaction) | 4453 |
| Products (exact search row) / with exact detail record | 2750 / 1453 |
| Recorded search pages (query, token) / distinct query strings | 5986 / 3311 |
| Race episodes (races 47 and 48 harvested; 33 and 42 from repository archives) | 2520 |
| Derived data, all files | 3.7 MB; largest 2.4 MB (limit 40 MB) |
<!-- END COUNTS -->

**Provenance.** Every episode row keeps `episode_result_id`, `agent_version_id`, `eval_run_id`,
`validator_hotkey`, the run's `completed_at` and the feedback's `observed_at`; every recorded search page keeps the
first episode that showed it; `versions.json.gz` keeps each version's status observation time, runs and selection
reason.

**Derived files** (`data/`, gzip-compressed JSON; sizes and SHA-256 in `data/manifest.json`, each far below 40 MB):

| File | Content |
|---|---|
| `catalogue.jsonl.gz` | one line per product: exact search row, exact detail record (or null) |
| `search_pages.jsonl.gz` | one line per (query, token): `count_count`, `further`, listing ids, times seen, first episode |
| `episodes.jsonl.gz` | every harvested qualifying episode: provenance, verdict, and each call with arguments, the observation's SHA-256 prefix, and the observation itself where the replica does not rebuild it from the catalogue |
| `tasks.json.gz` | per task: goal text, limits, shopper question-reply pairs, generic replies, hidden needs, empirical labels and validated rules |
| `terminal.json.gz`, `search_model.json.gz`, `shopper_model.json.gz`, `twins.json.gz`, `versions.json.gz`, `race.json.gz` | finishing-tool table and observed issue shapes; fallback tie order; reveal rates; identical-listing table; per-version scores; race statistics and labels |

## What the real world looks like (observed, not assumed)

* **Tools.** Eight tools, in this order, with these descriptions (one agent, version `06aff43a…`, echoed its whole
  policy view into `contact_customer` in 60 episodes and the world answered `{"detail": "$.note_text: expected
  string", "error": "invalid_arguments"}`, so its tool list is in the public feedback):
  `contrast_products(chosen_listings)` "compare up to 4 articles."; `submit_purchase()` "turn bag into order; chat
  closes after this call."; `trolley_contents()` "your bag."; `decline(explanation_note)` "wrap up with no order;
  chat closes."; `contact_customer(note_text)` "send message to customer."; `detail_product(chosen_item_id)` "full
  detail on single article."; `find_goods(free_search_for, token_token)` "look up matching articles; 4 results per
  call, cheapest first; pass returned cursor for more."; `put_quantity(article, count_needed, verb_type=plus|discard)`
  "adjust bag: add or remove units on line; replies with changed line." The policy view also said `Step limit: 38`.
  **No tool states a price unit.** The R16 world gave the engines invented names (`put_in_trolley`, `settle_trolley`,
  `walk_away`), invented descriptions and a "US cents" unit sentence.
* **Search.** Four listings per page; `count_count` is capped at 750; continuation tokens are `vuvepa<offset>` in every
  episode; every recorded chain is sorted by price ascending ("cheapest first"); results come from one aisle; within
  that aisle a listing is a result exactly when every query word occurs in its name, aisle, brand or fact values (not
  in `about_text`). A recorded query and token always returned the same page (0 conflicting keys), and every product
  always returned the same row and detail (0 conflicts).
* **Cart and finish.** `put_quantity` answers `{"id", "qty"}` (the line's new quantity; `count_needed` may be omitted
  and counts as 1); `trolley_contents` answers `{"grand_total_cost", "lines_lines": [{"id", "name", "price", "qty"}]}`;
  `submit_purchase` and `decline` answer `{"fine": true}` (`decline({})` without a note was accepted);
  `submit_purchase` on an empty bag answers `{"issue": "nothing selected"}`. `contrast_products` answers
  `{"listings_set": [detail records in request order]}` for 1-4 ids, leaving out an unknown id, and `{"issue": "too
  many items, remove some"}` for 5 or more; a bad continuation token or an unknown article answers `{"issue": "no
  article has that id"}`; an argument of the wrong type or an unknown argument answers `{"detail": "$.note_text:
  expected string" / "$: unknown property 'first'", "error": "invalid_arguments"}`.
* **Messages.** A fourth message answered `{"error": "budget_exceeded"}` and that episode still passed: the limit is
  enforced by refusal, not by a penalty. No harvested episode has more than three answered messages.
* **Shopper.** Ten persona no-preference replies shared across all tasks ("Pick whichever you like, I won't be
  fussed." ...), and twelve reveal wordings for hidden needs ("Please keep pack type locked to single, because that
  part isn't up for debate."). Reveals are stochastic: when a question names every word of the hidden property and at
  most two properties, the shopper revealed about 3 times in 4; with more properties listed about half the time;
  with only one property word shared about 1 in 4.
* **Hidden needs.** <!-- BEGIN HIDDEN -->
Hidden needs revealed in harvested dialogues (7 of 30 tasks): `t-0040fbe66b`: maximum download speed = 100-499 mbps; network = wireless n, `t-108fbf1075`: pack type = single, `t-20fcb00ff0`: table base = trestle, `t-3254025544`: packaging type = cans, `t-4c419a2ae3`: style = basic, `t-6fd2a792df`: pack type = single, `t-e622afe641`: neckline = boat neck. Observed reveal rates when a question touches the property: full_few 0.7437, full_many 0.522, partial 0.2782, none 0.0832 (`none`: no property word shared).
<!-- END HIDDEN -->
* **Verdicts.** No (task, order) pair ever received two different verdicts; `not_the_best_option`, `request_not_met`
  and `needs_not_found` are properties of the ordered listing. The judge treats the requested kind as the aisle: many
  accepted orders are listings that are not the named kind but sit in its aisle and meet the stated facts ("Elegant
  Charger Plates Gold Embossed PVC Plastic Tray" passed as the cheapest plastic dining room set; a "Textured Sheer
  Lined Flutter Sleeve Blouse" as a brown cardigan; counts in the regularity table). X0 demands proof that a listing
  is the named kind; on the oracle diagnostic it refuses exactly these accepted listings ("an unverified or currently
  unaffordable item cannot enter the cart"). This is observed judge behaviour, not a declared rule, and a design should
  not rest on it.

## Regularities of the snapshot, and the store variants that break them

The replica must not become a world engines are tuned to. Each regularity below was observed in the qualifying
snapshot; the table says whether the tool contract declares it (tool names, descriptions and schemas as echoed from
the policy view, the goal text, ORO documentation) or whether it is only observed, and which store variant breaks it
(`ReplicaWorld(task, variants=[...])`, `STORE_VARIANTS` in `tests/r20_replica_world.py`; `race_like` combines
`shuffled_order`, `page_size_8`, `opaque_tokens`, `fact_spellings` and `confused_shopper`). Variants change only what
the agent sees; listing ids, prices, stock and the empirical verdicts are unchanged, so the same judge applies
(`test_variants_keep_the_verdicts`). Evidence counts are in `validation.json` `regularities` and `race`.

<!-- BEGIN REGULARITIES -->
| Regularity | Evidence | Declared or only observed | Variant that breaks it |
|---|---|---|---|
| Search results sorted by price ascending | 2122/2122 recorded chains | Declared in qualifying: find_goods says "cheapest first" (echoed description). Not in race: race 33 pages price-sorted 587/5529 | shuffled_order, relevance_order, accessories_first, drifting_repeats |
| Four listings per page | listings per recorded page: 4: 4317, 0: 966, 1: 301, 2: 223, 3: 179 | Declared ("4 results per call"); race pages hold 8 (race 33) or 10 (race 47) | page_size_3, page_size_8 |
| Continuation token `vuvepa<offset>` | 4108/4108 tokens | Only observed (description: "pass returned cursor for more"); race tokens differ (`galo8`, `rowFirst`) | opaque_tokens |
| Same query and token, same page | 0 conflicting of 5986 keys | Only observed | drifting_repeats |
| A query returns one aisle; all query words must match name, aisle, brand or fact values | 821/888 complete chains one aisle | Only observed | not varied as a set (the fallback is a different engine); order varied by the search variants |
| `count_count` capped at 750 | 364 pages at 750, max 750 | Only observed | search variants report the servable list length |
| Accessories and near-duplicates share the aisle; duplicates sit together in price order | 1472/2750 products share a name with another | Only observed (store content) | accessories_first |
| Fact keys in two spellings (`input voltage` and `input_voltage`); multi-values as comma strings | 824/1453 detailed products with duplicate spellings; 621 with comma values | Only observed | fact_spellings |
| Shopper is never confused; persona no-preference replies; reveal wording fixed | 1/10928 confused replies in qualifying | Only observed; race 33 shoppers were confused in 243/624 replies | confused_shopper |
| Shopper may reveal a need named anywhere in a multi-property question | see shopper model rates | Only observed | one_at_a_time_shopper |
| The judge accepts any listing of the requested aisle that meets the stated facts as the requested kind | 45/113 accepted listings lack the kind's word in their name; some are the kind under another name ("Thums up Cold Drink" as cola), others are not the kind (a charger-plate tray as a dining room set, a blouse as a cardigan; see Verdicts above) | Only observed (judge behaviour; nothing in the goal or tools says the aisle defines the kind) | not varied: the replica's judge is empirical and inherits it; a design must not rest on it |
| Tool names and order fixed (`find_goods`, `put_quantity`, ...) | all qualifying episodes | Declared by the policy view; race worlds rename tools and result keys | not varied here: `r17_live_worlds` renamed surfaces |
| No price unit in the tools; budget in US cents in the goal | observed descriptions | Goal declares the budget unit; no tool declares a price unit | not varied here: `r17_live_worlds` money variants |
| No mid-episode changes: prices, stock and the shopper's needs stay fixed | no extra keys in any qualifying observation | Only observed; every race injects price moves, budget revisions and dropped requirements into tool results | not varied: a change would alter the truth the empirical judge relies on |
| Single item, quantity one; 3 messages; 38 steps | all 30 goals | Declared by the goal text | not varied (declared) |
<!-- END REGULARITIES -->

## Design (`tests/r20_replica_world.py`)

`ReplicaWorld(task_id)` exposes the `LiveWorld` protocol: `episode()` returns `environment.binding` and a
`policy_view` (goal text, tools, `max_steps` 38); `respond(envelope)` serves one step; `calls`, `observations`,
`messages`, `orders`, `declines`, `spec`, `product()` and `tools` are as in R16. `judge(world)` returns an
`r16_live_worlds.Verdict` (`correct`, `category`, `details`) extended with `judged`, `basis`, `fallback` and
`termination_code`. `patched_r16()` points `r16_live_worlds.LiveWorld` and `judge` at the replica, so existing
harnesses run unchanged (see "How to run").

1. **Catalogue and search.** A recorded `(free_search_for, token_token)` replays exactly. Any other query uses
   `SearchIndex`, the calibrated fallback: all-words match over name, aisle, brand and fact values, one aisle chosen
   (most query words in the aisle name, then most matches), sorted by price, then the tie order seen in recorded
   chains, then id; page size 4, cap 750, tokens `vuvepa<offset>`. By default the fallback returns only listings
   whose detail record was harvested, so every listing it shows can be opened exactly. Each fallback search and each
   detail request for a listing without a harvested detail (served as its row with `facts: {}`) is logged in
   `world.fallbacks` / `world.unrecorded_details`, and the verdict carries `fallback: true`.
2. **Shopper.** The goal text is the public `qualifying_tasks` text. A recorded question for the task gets its most
   frequent recorded reply. A new question touching a hidden need's property reveals it at the observed rate of its
   band (decided deterministically from task and question text); otherwise one of the task's observed no-preference
   replies. A fourth message gets `{"error": "budget_exceeded"}`.
3. **Judge.** Empirical first: the order (sorted listing ids and quantities) is looked up in the verdicts real
   episodes received for the same order on the same task. A decline takes the real declines' verdict; with no real
   decline, a decline on a task where a real order passed is `request_not_met`. Rule checks judge orders no episode
   labelled, only on tasks where they agree with every single-unit label (leave-one-out): over budget or off the shelf
   (`request_not_met`), a stated constraint's fact clearly different (`request_not_met`), a hidden need's fact clearly
   different (`needs_not_found`), an identical twin listing (same row except id, same facts) with a label, and on a
   cheapest-objective task whose accepted orders share one price, a different price (dearer: `not_the_best_option`;
   cheaper: `request_not_met`). Anything else is `unjudged`: reported, `judged: false`, never correct.
4. **Limits and termination.** 38 steps: the world ends the episode at the 38th call with termination `step_limit`,
   as the five harvested 38-call episodes ended. 3 messages, a fourth refused as observed. Termination codes as
   observed: `placed_order`, `declined`, `no_final_order` (calls but no finish), `step_limit`, `unknown` (no call).

5. **Store variants.** `ReplicaWorld(task, variants=[...])` turns on any of `STORE_VARIANTS` (table above). Search
   variants page through the recorded chain of the exact query followed by fallback matches, reorder, repage or
   re-token it, and rewrite the `find_goods` description accordingly; `fact_spellings` rewrites detail records;
   the shopper variants change replies. Truth (ids, prices, stock, labels) is untouched.

Labels on every element (`world.labels`): FAITHFUL (copied from public evidence), OBSERVED-ECHO (the tool
descriptions), ASSUMED (semantics we chose: JSON types, `verb_type` required, the shopper's
selection rule, rule checks), INVENTED (fallback retrieval; descriptions of the R16-style variants).

## Validation

All figures: `python3 notes/qualifying-replica/validate.py` (writes `validation.json`, about a minute). Replaying a
recorded episode returns its own recorded observations by construction for search pages and details; the held-out
measures (shopper, fallback search, verdicts, calibration) are the informative ones.

<!-- BEGIN VALIDATION -->
**Observation fidelity** (every harvested episode's calls replayed through the replica; an observation matches when its canonical JSON hash equals the recorded one):

| Tool | Steps replayed | Exact |
|---|---|---|
| contact_customer | 10991 | 75.52 % |
| contrast_products | 9343 | 100.00 % |
| decline | 630 | 100.00 % |
| detail_product | 8648 | 100.00 % |
| find_goods | 30415 | 100.00 % |
| put_quantity | 4014 | 100.00 % |
| submit_purchase | 3315 | 100.00 % |
| trolley_contents | 3492 | 100.00 % |

Search, detail, comparison and trolley observations together: 51898/51898 (100.0 %) exact. Episodes fully exact including shopper replies: 2629/4453 (59.0 %). Termination code reproduced: 4453/4453. Shopper replies differ only where the real shopper gave the same question different replies in different episodes: the replica returns the most frequent one, so its exact rate equals the ceiling any deterministic replay can reach on these recordings.

**Shopper, held out by agent version** (each reply predicted from the other versions' data only):

| Measure | Value |
|---|---|
| Messages | 10928 |
| Reply class (no-preference / reveal of which need) matches | 95.5 % |
| Exact reply text matches | 9.7 % |
| Real reveals the replica also reveals (recall) | 67.0 % |
| Replica reveals that were real reveals (precision) | 72.2 % |
| Reveals on questions no other version asked: real / replica | 499 / 433 of 6622 |

**Fallback search calibration** (recorded queries re-run through the fallback; `held_out`: catalogue from half of the versions, queries only the other half recorded):

| Set | Queries | Aisle right | Empty agrees | First-page overlap (top 4) | Complete-chain recall of reachable | Precision | Count ratio (median) | Catalogue |
|---|---|---|---|---|---|---|---|---|
| held_out | 1180 | 81.8 % | 326/335 | 0.7345 | 0.8593 | 0.9141 | 0.6 | 2256 |
| held_out_detail_only | 1180 | 82.0 % | 326/335 | 0.7227 | 0.9021 | 0.9348 | 0.5 | 1348 |
| in_sample | 3215 | 82.6 % | 871/892 | 0.7631 | 0.8497 | 0.9266 | 0.6349 | 2750 |
| in_sample_detail_only | 3215 | 82.2 % | 871/892 | 0.7456 | 0.9129 | 0.9531 | 0.5439 | 1453 |

**Verdict agreement, leave one agent version out** (labels and rules rebuilt without the episode's own version, both runs):

| Measure | Value |
|---|---|
| Episodes | 4453 |
| Real final orders and declines | 3922 |
| Judgeable (coverage) | 3801 (96.9 %) |
| Category agrees with the real failure category, on judged | 99.95 % |
| Passed / not passed agrees, on judged | 100.00 % |
| Replica correct but real failed / replica wrong but real passed | 0 / 0 |
| Orders: judged / agree | 3171/3292 / 3169 |
| Declines: judged / agree | 630/630 / 630 |
| All episodes, category agrees (did_not_finish included; unjudged counts as disagreement) | 97.2 % |
| Unjudged real finishes by real category | {'needs_not_found': 5, 'request_not_met': 64, 'correct': 50, 'not_the_best_option': 2} |
| Judged by basis (basis:agrees) | {'empirical:True': 3769, 'rule:True': 30, 'rule:False': 2} |

**Agent-level calibration** (replica-judged score of each version's recorded episodes, leave one version out, against its real qualifying score; `upper` counts unjudged as correct):

Versions with 50+ harvested episodes: 74. Spearman rank correlation replica vs real: **0.9922** (upper: 0.9947); mean absolute error 0.0113.

| Agent | Version | Why selected | Episodes | Real score | Replica | Replica upper | Unjudged |
|---|---|---|---|---|---|---|---|
| win | 06b15a8f | pinned: M0 v19 (hot2, win) | 60 | 0.0 | 0.0 | 0.0 | 0 |
| VENUS | 06b14521 | pinned: VENUS v10 (public winner source of the fork) | 60 | 0.85 | 0.85 | 0.85 | 0 |
| cruz | 06b193ab | pinned: VENUS fork R4.6 (emerald/hot1, cruz) | 60 | 0.7 | 0.7 | 0.7 | 0 |
| mind | 06b15a90 | pinned: X0 v19 (hot3, mind) | 60 | 0.0 | 0.0 | 0.0 | 0 |
| find_goods | 06b19439 | pinned: X0 v33 (hot3, find_goods) | 60 | 0.0 | 0.0 | 0.0 | 0 |
| win | 06b16db3 | pinned: M0 R17 (hot2, win) | 60 | 0.0 | 0.0 | 0.0 | 0 |
| free | 06b15a8d | pinned: S0 v19 (hot1, free) | 60 | 0.0 | 0.0 | 0.0 | 0 |
| child | 06b04862 | pinned: child v4 (public leader) | 60 | 0.9333 | 0.9167 | 0.9333 | 1 |

All versions: `validation.json` `calibration.table`.
<!-- END VALIDATION -->

## X0 and X2 offline on the replica (no paid call)

`python3 notes/qualifying-replica/run_engines.py` runs the current sources (`implementations/mixed_adaptive/agent.py`,
X0 v33 bytes; `implementations/mixed_adaptive/x2.py`, X2 v5) on all 30 tasks with honest scripted responders
(`tests/r20_replica_responders.py`). Those are the R19 gate responders (`r16_mixed_live_responders.x0`,
`r19_x2_responders.x2_responder`) with only the real tool contract and reveal wording changed: `put_quantity` with
`verb_type`, `submit_purchase`, `decline`, `contrast_products`, and no price-unit claim where the tools state none.

<!-- BEGIN ENGINETABLE -->
| Run | Engine | Episodes | Finished | Orders | Declines | Correct | Unjudged | Wrong orders | Wrong declines | Mean steps | Mean messages | Stop reported by the engine | With fallback |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| default (observed descriptions) | X0 | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 29.8 | 0.0 | no_progress_stop 30 | 18 |
| default (observed descriptions) | X2 | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 28.6 | 0.43 | stopped open-domain words cycling 11; stopped step reserve cycling 18; stopped no certified basket cycling 1 | 24 |
| oracle_pick (diagnostic) | X0 | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 16.8 | 1.1 | no_progress_stop 30 | 13 |
| oracle_pick (diagnostic) | X2 | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 28.6 | 0.43 | stopped open-domain words cycling 11; stopped step reserve cycling 18; stopped no certified basket cycling 1 | 24 |
| verb_optional | X0 | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 29.8 | 0.0 | no_progress_stop 30 | 18 |
| verb_optional | X2 | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 28.6 | 0.43 | stopped open-domain words cycling 11; stopped step reserve cycling 18; stopped no certified basket cycling 1 | 24 |
| complete_search (R16 descriptions) | X0 | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 29.8 | 0.0 | no_progress_stop 30 | 18 |
| complete_search (R16 descriptions) | X2 | 30 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 26.1 | 0.67 | stopped open-domain words cycling 13; stopped step reserve cycling 15; stopped commit path blocked cycling 1; stopped no certified basket cycling 1 | 21 |

X0's last withheld action per episode (its own guard feedback): default: "decline requires observed infeasibility evidence" 21; "(none)" 9 | oracle_pick: "a search literal must be source words: no invented term, placeholder kind, numeric-only literal or OR" 14; "an unverified or currently unaffordable item cannot enter the cart" 7; "(none)" 4; "decline requires observed infeasibility evidence" 3; "model did not choose an environment tool" 2.

Store variants (each variant on all 30 tasks):

| Store variant | Engine | Finished | Correct | Unjudged | Wrong orders | Wrong declines | Mean steps |
|---|---|---|---|---|---|---|---|
| accessories_first | X0 | 0 | 0 | 0 | 0 | 0 | 30.0 |
| accessories_first | X2 | 0 | 0 | 0 | 0 | 0 | 36.0 |
| confused_shopper | X0 | 0 | 0 | 0 | 0 | 0 | 29.8 |
| confused_shopper | X2 | 0 | 0 | 0 | 0 | 0 | 28.6 |
| drifting_repeats | X0 | 0 | 0 | 0 | 0 | 0 | 30.0 |
| drifting_repeats | X2 | 0 | 0 | 0 | 0 | 0 | 36.0 |
| fact_spellings | X0 | 0 | 0 | 0 | 0 | 0 | 29.8 |
| fact_spellings | X2 | 0 | 0 | 0 | 0 | 0 | 28.4 |
| one_at_a_time_shopper | X0 | 0 | 0 | 0 | 0 | 0 | 29.8 |
| one_at_a_time_shopper | X2 | 0 | 0 | 0 | 0 | 0 | 28.6 |
| opaque_tokens | X0 | 0 | 0 | 0 | 0 | 0 | 30.0 |
| opaque_tokens | X2 | 0 | 0 | 0 | 0 | 0 | 36.0 |
| page_size_3 | X0 | 0 | 0 | 0 | 0 | 0 | 25.5 |
| page_size_3 | X2 | 0 | 0 | 0 | 0 | 0 | 36.0 |
| page_size_8 | X0 | 0 | 0 | 0 | 0 | 0 | 33.0 |
| page_size_8 | X2 | 0 | 0 | 0 | 0 | 0 | 36.0 |
| relevance_order | X0 | 0 | 0 | 0 | 0 | 0 | 30.0 |
| relevance_order | X2 | 0 | 0 | 0 | 0 | 0 | 36.0 |
| shuffled_order | X0 | 0 | 0 | 0 | 0 | 0 | 30.0 |
| shuffled_order | X2 | 0 | 0 | 0 | 0 | 0 | 36.0 |
| shuffled_order+page_size_8+opaque_tokens+fact_spellings+confused_shopper | X0 | 0 | 0 | 0 | 0 | 0 | 33.0 |
| shuffled_order+page_size_8+opaque_tokens+fact_spellings+confused_shopper | X2 | 0 | 0 | 0 | 0 | 0 | 36.0 |
<!-- END ENGINETABLE -->

<!-- BEGIN ENGINENOTES -->
**X0 stops as it did live.** On the default replica X0 (v33 bytes) finishes none of the 30 tasks: every episode ends
`no_final_order` with the engine's own `no_progress_stop` and no trolley action, as all 60 live qualifying episodes
did (live 18-32 steps, 25.0 on average; replica 29.8). Its last withheld action is mostly a decline it refuses for
want of "observed infeasibility evidence": after reading a few pages of hundreds of listings and finding no listing
that literally matches, it can neither prove a fit nor prove that none exists. The stop does not depend on the scripted
model's strict reading of facts. In the `oracle_pick` diagnostic the scripted model searches a recorded query that
lists a listing real passed episodes ordered and calls exactly that listing a fit; X0 still finishes none. There it
refuses the recorded query itself ("a search literal must be source words": other agents' query words are not goal
words), refuses to put the accepted listing into the trolley ("an unverified or currently unaffordable item cannot
enter the cart": the accepted listings are often not the named kind, see "Verdicts" above), or withholds a decline.
One trace shows the live message pattern: on `t-38edeb49f9` X0's own code-driven discovery opened four listings,
spent all three messages on three spellings of one observed field ("number of pieces", "number of pieces in set",
"set pieces") and stopped at step 8; live, X0 v33's episode on that task asked about "number of chairs", "style" and
"options" and never added to the trolley. The scripted responder asks fewer questions than the real model (live 2.1
messages per episode), so offline trajectories are not identical.

**X2 does not finish either, and cannot in this contract.** X2's tool-role detector reads the observed descriptions
and refuses `buy` for `submit_purchase` ("turn bag into order; chat closes after this call.") and `decline` for
`decline` ("wrap up with no order; chat closes."): its polarity check needs words such as "buy", "purchase",
"checkout" or "without buying", which these descriptions lack, and a model's role proposal cannot override it
(checked directly on X2's `Toolbox`). It also has no argument slot for `put_quantity`'s `verb_type`. Its R19 paid runs
used the R16 world's invented names and descriptions, where both roles were certain. Under the R16 descriptions on the
observed names (`complete_search`), both engines still stop, so the store itself (hundreds of noisy listings,
accessories, fact noise) blocks them as well.

(`oracle_pick` changes only the X0 responder; X2's `oracle_pick` rows repeat its default run.)

**Store variants.** Both engines run without errors or hangs on every variant and on `race_like`, and finish none;
no variant changes a verdict on its own (`test_variants_keep_the_verdicts`).
<!-- END ENGINENOTES -->

## Race phase (reported separately)

<!-- BEGIN RACETABLE -->
| Race | Catalogue epoch | Tasks seen | Episodes | Passed | Process missed | Request not met | Not best option | Needs not found | Did not finish | Goal text null | Multi-unit or multi-line orders | Orders | Search pages price-sorted | Confused replies | Tool names | Episodes with notes injected in tool results | Task families |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 33 | w-8e0e54484599 | 90 | 180 | 26 | 67 | 66 | 5 | 0 | 16 | 180 | 64 | 108 | 587/5529 | 243/624 | 7 | 42 | world: 180 |
| 42 | w-e4faf6b9ad00 | 90 | 180 | 74 | 44 | 44 | 17 | 1 | 0 | 180 | 0 | 135 | 0/0 | 78/852 | 6 | 53 | world: 180 |
| 47 | w-31c5ca61a2ba | 90 | 1080 | 346 | 254 | 237 | 71 | 0 | 172 | 1080 | 467 | 720 | 3174/22629 | 624/1842 | 9 | 293 | world: 1080 |
| 48 | cw-91284d385760 | 90 | 1080 | 120 | 342 | 484 | 61 | 2 | 71 | 1080 | 118 | 550 | 114/12977 | 500/8222 | 16 | 307 | w-3cf4caadefab: 540, w-a0fda4381e47: 540 |

Empirical race judge, leave one episode out within each race task: 1090 of 1796 race finishes had another episode with the same order on the same task; 1085 agree, 5 disagree. Repeated identical non-message calls within a race task returned the same observation 47058 times and a different one 759 times. Race 42's search pages use a shape the counter does not parse (0/0).
<!-- END RACETABLE -->

<!-- BEGIN RACENOTES -->
**Harvested.** Races 47 and 48 (the latest complete suite-160 races; race 49 is still in qualifying): the winner and
five more agents spread over each race's ranking, both validators, 180 episodes each. The repository already held two
earlier public race archives, child in race 33 and REIGN in race 42 (180 each); they are included with their
provenance. Every race is suite 160 with 90 tasks; races 33, 42 and 47 label every task family `world`, race 48 labels
each task with one of its two world ids.

**What the race data shows.** Every race episode has `query: null`: the race goal texts are not released. Each race
runs in its own catalogue epoch (race 47 `w-31c5ca61a2ba`; race 48 the composite `cw-91284d385760`, made of two worlds
`w-3cf4caadefab` and `w-a0fda4381e47` with 45 tasks each and different tool sets; race 33 `w-8e0e54484599`; race 42
`w-e4faf6b9ad00`), none of them the qualifying epoch. Tool and result-key names are randomized per world (race 47:
`lookup`, `showDetails`, `matchUpOptions`, `askBuyer`, `holdSelection`, `bagList`, `checkout`, `abstainNow`,
`listShelf`; race 48: `locate_listings`, `sift_listings(cost_cap, group_name)`, `line_up_options`, `open`,
`stash_to_cart`, `order_item`, `pass_request`, `ask_buyer`, `balance_report`, and a second set `LookupItems`,
`ReadOffer`, `SetToCart`, `MessageUser`, `ConcludeTask`, `StatusNow`, ...). Race 48 serializes listings as text lines
("product_id: … | item_label: … | list_price: 812 | in_stock: True | group_name: …"). Every race delivers store and
shopper changes inside tool results under randomized keys: price moves ("Pardon me, but the figure for your pick has
moved since I last looked, …"), budget revisions ("Change of plan on funds, 598 US cents, tops."; "Revised limit is
104¢, …") and dropped requirements ("You may forget about sleeves; …"). Search pages hold 8-11 listings and are not
price-sorted;
baskets hold several items and quantities; shoppers are often confused; agents sent up to 37 messages in race 48;
`process_requirement_missed` and `request_not_met` are the largest failure classes; agents send totals ("Your order
total is 2153 cents.") that qualifying never asks for.

**No race mode is built.** A runnable race task needs its goal text, which states the items, quantities, duties,
budgets and objectives; no public endpoint releases it (0 of all harvested race episodes carry it). Without it the
replica could only replay recorded race calls, not pose a task to an agent, and the duties and hidden needs that decide
`process_requirement_missed` cannot be reconstructed. Released race outcomes do support an empirical judge (orders
repeated across agents get the same verdict, table above), and `race.json.gz` keeps per race task the order labels, so
a race episode of ours could be judged when its order matches one of them. The race surface properties the data does
show (unsorted pages, 8-listing pages, opaque tokens, confused shoppers) are available on the qualifying tasks as the
`race_like` store variant. What public race data cannot cover: goal texts and their duties, hidden needs, quantities,
the race catalogues beyond what the sampled agents saw, the race tool descriptions, and when and why the mid-episode
changes fire. The qualifying replica has no mid-episode changes because none was observed in qualifying.
<!-- END RACENOTES -->

## Known gaps

* **Catalogue coverage.** The replica knows only listings some harvested agent saw. Real searches return up to 750
  listings; a fallback query returns a median of about half the real count (held out: 0.5-0.6). An agent that searches in
  its own words sees fewer listings than reality, mostly ones other agents also found. Listings seen only in search
  rows have no harvested detail: opening one returns its row with `facts: {}`, logged as an unrecorded detail.
* **Fallback ordering and aisle.** The fallback picks the right aisle in about 4 of 5 held-out queries; the real
  engine sometimes maps a query to a surprising aisle (`"women's sweater regular fit"` returned Shirts) and orders
  equal prices in an order we only partly know.
* **Shopper.** The real shopper is stochastic (the same question gets different replies; only 3 in 4 or 1 in 2
  property questions reveal the need). The replica is deterministic with the observed rates, never reveals on a
  question sharing no word with the property (the real shopper did, about 8 % of the time, e.g. "collar" revealed the
  neckline need), and does not reproduce the rare confused replies ("I'm afraid that was all Greek to me…"). Hidden
  needs are known only where some agent's question revealed them.
* **Judge coverage.** An order no harvested agent made, on a task where no validated rule fires, is `unjudged`.
  Cheapest-objective tasks are well covered by the validated price rule; the others only by exact labels, identical
  twins and negative fact checks.
* **Tool schemas.** Descriptions, names, order and the `verb_type` values are observed; JSON types and required flags
  are partly assumed (`verb_type` required: always present in 1,000+ calls but never observed missing;
  `count_needed` and `explanation_note` observed optional). Error wording other than `$.x: expected string`,
  `$: unknown property 'x'`, `too many items, remove some`, `no article has that id`, `nothing selected` and
  `budget_exceeded` is assumed.
* **Sample.** 75 of the 8,093 listed versions were harvested (rate limit; 240 were selected and the download stopped
  at a time cut-off), stratified by score; the current race-49 qualifiers and our own versions are included.
* **Inference budget.** The real runtime also ends episodes on the miner's inference budget (`budget_exhausted`,
  seen in about 4 % of harvested episodes); the replica does not model the proxy or its cost cap. `paid_eval.py`'s own
  budget applies in paid runs.

## How to run an engine on the replica

```bash
cd /work/_tensor/oro/private/oro
# offline, scripted honest responders (no network):
PYTHONDONTWRITEBYTECODE=1 python3 notes/qualifying-replica/run_engines.py --slots X0 X2 \
    [--variant default|verb_optional|complete_search|oracle_pick] [--store-variants race_like | --each-store-variant]
# validation and tests:
PYTHONDONTWRITEBYTECODE=1 python3 notes/qualifying-replica/validate.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 -m pytest -q tests/test_r20_replica_world.py
# any harness that builds r16_live_worlds.LiveWorld(task) and calls r16_live_worlds.judge(world):
#   with r20_replica_world.patched_r16(): ...
# paid_eval.py on the replica (dry: no network call):
python3 -I notes/qualifying-replica/replica_harness.py paid -- --out /tmp/replica-dry --slots X0 --tasks t-0040fbe66b \
    --build 50aeef122 --path X0=miners/03_mixed_adaptive/agent.py \
    --artifact X0=92cf324104b0f1596b990071444f425b9553c1ce33c38d96564565586b305d07 --workers 1 --dry
# r19_real_replay.py on the replica (in-process):
PYTHONPATH=/tmp/oro-private-test-deps python3 notes/qualifying-replica/replica_harness.py real-replay -- run --slots X0 --out /tmp/replay.json
```

Rebuilding the data: `python3 -I notes/qualifying-replica/collect.py --raw RAW index|select|versions|race|feedback`,
then `python3 -I notes/qualifying-replica/build_data.py --raw RAW`.

## Proposed paid calibration run (not run; needs the user's instruction)

The point is to check, with real model output, that the replica predicts real qualifying scores for agents whose
real scores are known, before it is used to judge X0 or X2. Run, in this order, through `replica_harness.py paid`
(it reuses `paid_eval.py`'s proxy, budget, staging and key handling, and charges a separate ledger,
`notes/qualifying-replica/paid-ledger.json`):

1. **The VENUS fork R4.6** (real qualifying 0.70; submitted bytes `0b255e63…`, commit `2688d8cd`), 30 goals. The fork
   keeps its source's models, so `--allow-model anthropic/claude-sonnet-5.5` is needed.
2. **X0 v33** (real 0.0; `92cf3241…`, build `50aeef122`), 30 goals. Expected to stop as live.
3. X2 v5 is not proposed: decision D15 (recorded in AGENTS.md during this work) stops X2 for this cycle. Its command
   is kept below, commented, for a later cycle.

```bash
cd /work/_tensor/oro/private/oro
H=notes/qualifying-replica/replica_harness.py
python3 -I $H paid --cycle-limit-usd 6 --allow-model anthropic/claude-sonnet-5.5 -- \
  --out notes/qualifying-replica/paid/run1-fork-r46 --slots X1 --build 2688d8cd \
  --path X1=forks/venus/dist/agent.py --artifact X1=0b255e6361e36e428523f49221b06c26a97949bfef97b95583da5d099c02c14f \
  --workers 6 --limit-usd 2.5 --key-file KEYFILE
python3 -I $H paid -- --out notes/qualifying-replica/paid/run2-x0v33 --slots X0 --build 50aeef122 \
  --path X0=miners/03_mixed_adaptive/agent.py --artifact X0=92cf324104b0f1596b990071444f425b9553c1ce33c38d96564565586b305d07 \
  --workers 6 --limit-usd 2 --key-file KEYFILE
# not proposed (D15): python3 -I $H paid -- --out notes/qualifying-replica/paid/run3-x2v5 --slots X2 --build 4c8adc33e \
#   --path X2=implementations/mixed_adaptive/x2.py --artifact X2=5f7fcf705a948019c59cea47a731a219852d660e0060d563d2d000a1857ff21a \
#   --workers 6 --limit-usd 1.5 --key-file KEYFILE
# optional third run: the fork on the race_like store variant
python3 -I $H paid --store-variants race_like --allow-model anthropic/claude-sonnet-5.5 -- \
  --out notes/qualifying-replica/paid/run3-fork-race-like --slots X1 --build 2688d8cd \
  --path X1=forks/venus/dist/agent.py --artifact X1=0b255e6361e36e428523f49221b06c26a97949bfef97b95583da5d099c02c14f \
  --workers 6 --limit-usd 2.5 --key-file KEYFILE
```

(Slot `X1` only names the staging slot for the fork; the runner stages the exact bytes at the given commit and checks
the SHA-256.) Expected cost: about $2 per 30-goal run (X0 v33 cost $1.90-1.93 per real qualifying run); the two
runs are capped at $4.5 together, $7 with the optional race_like run (the first command's `--cycle-limit-usd 6`
creates the ledger; use 7 if the optional run is wanted).
Acceptance of the replica: the fork scores within about ±0.15 of 0.70 with few `unjudged` orders, and X0 v33 stops
in most episodes. Each run's `summary.json` gives the replica verdicts, `unjudged` counts and fallback use. Dry runs of
the X0, X2 and fork commands were checked (no network call; the fork ran through the `agent_main` adapter). The optional
third run (capped at $2.5) repeats the fork on the `race_like` store variant (`replica_harness.py paid --store-variants
race_like ...`), to see how much of its score rests on regularities of the snapshot.

## Decisions for the coordinator

1. **Paid calibration run** (above: the fork and X0 v33, capped at $4.5; the optional race_like fork run adds $2.5):
   needed to show the replica predicts real scores for model-driven agents; the offline evidence covers recorded
   behaviour (judge and fidelity) and our engines with scripted responders only.
2. **X2 cannot finish in the real qualifying world as built.** On the observed tool descriptions its role detector
   refuses `buy` for `submit_purchase` ("turn bag into order; chat closes after this call.") and `decline` for
   `decline` ("wrap up with no order; chat closes."), whatever the model answers, and it cannot bind the
   `verb_type` argument of `put_quantity`. Its R19 paid runs used the R16 world's invented names and descriptions.
   D15 has since stopped X2 for this cycle; the finding stands for any later X2 work.
3. **X0's live stop reproduces offline.** With the honest scripted responder, and even when the scripted model is
   given a listing real passed episodes ordered, X0 stops without an order (details under "X0 and X2 offline").
4. **Race mode.** Not built (see "Race phase"): race goal texts are not released (`query: null` in every race
   episode), race worlds use a new catalogue epoch per race, and race tool names are randomized. A decision is needed on
   whether to pursue race evidence another way.
5. **More harvest.** Collection can continue (`collect.py feedback` resumes) at about 4,000 episodes an hour to widen
   catalogue and judge coverage; the cut-off here was a time choice.
