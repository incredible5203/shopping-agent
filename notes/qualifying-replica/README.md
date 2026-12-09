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
| Race episodes (races 47 and 48 harvested; 33 and 42 from repository archives) | 5400 |
| Derived data, all files | 4.0 MB; largest 2.4 MB (limit 40 MB) |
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
`shuffled_order`, `page_size_8`, `opaque_tokens`, `fact_spellings` and `confused_shopper`; `race48_contract` combines
`text_records`, `wrapped_observations`, `renamed_contract` and `pacing_shopper`, see "Race-48 contract variants"). Variants change only what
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
| Tool names, argument names, result keys and order fixed (`find_goods`, `put_quantity`, ...) | all qualifying episodes | Declared by the policy view; race 48 renamed them per world (`locate_listings`, `LookupItems{Words,PagenoNum}`, `SetToCart{ChosenListingId,AmountTotal}`, `ConcludeTask{KindType}`) | renamed_contract (race-48 styles A and B) |
| Listings and details are JSON objects with fixed keys | all qualifying observations | Only observed; race 48 serialised them as text ('sku_code: … | price: 68 | … | details: a=b; c=d') | text_records |
| Observations arrive unwrapped | all qualifying observations | Only observed; race 48 nested results under random keys (`pefe`, `tido`, `tebafu`, `kapu`) | wrapped_observations |
| Shopper answers a question that lists several properties | qualifying replies | Only observed; race-48 shoppers asked for one question at a time ("Ask me singly, please, …") | pacing_shopper, one_at_a_time_shopper |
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
**Harvested.** Races 47 and 48 (the latest complete suite-160 races; race 49 is still in qualifying): first the
winner and five more agents spread over each race's ranking, both validators, 180 episodes each; race 48 was then
extended to 22 agents under D19 (see "Race 48 harvest" below). The repository already held two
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

## Race-48 contract variants

Race 48 changed the store contract (fork session's analysis, `winners/notes/2026-12-09-consistency-selection.md`,
section 1). These variants reproduce that contract on the qualifying catalogue. Truth stays unchanged (listing
ids, prices, stock, categories, facts and the empirical labels), so the same judge applies. Every format below is
taken from the released race-48 interactions in the scratch raw folder: 3,960 episodes of 22 agents. Counts, an
example and a source episode for each format are in `data/race48_contract.json.gz`, which `build_data.py --race-only`
rebuilds.

- **`text_records`.** Listings and details are sent as text records `k: v | k: v`, with facts as
  `details: a=b; c=d` / `traits_table: a=b; c=d`, keys sorted as observed, and empty comment fields as `None`. A detail
  comes back as `{"value": "<text>"}`, as `open` and `ReadOffer` returned it. Field orders are the observed ones:
  - world `w-3cf4caadefab`, search: `sku_code, title, product_marque, price, in_stock, product_department,
    description, seller`; detail and compare add `details, shop_comments`;
  - world `w-a0fda4381e47`, search: `product_id, item_label, manufacturer_name, list_price, in_stock, group_name,
    seller, narrative`; detail and compare add `item_comments, traits_table`.

  Without `renamed_contract` the qualifying key names are used in the same format. The qualifying data has no
  seller, so `seller` is left out.
- **`wrapped_observations`.** About half of the observations are nested one or two levels deep under a random key.
  The keys are the observed `pefe`, `tido`, `tebafu`, `kapu` and `pikudu`, or a fresh pseudo-word of the same shape.
  Race 48 also nested at depth 2 (`balance_report` → `{"tido": {"kapu": {…}}}`).
- **`renamed_contract`.** One of race 48's two worlds is chosen per task (`contract_style` A or B).
  - **Names:** the observed tool, argument and result-key names.
    - Style A (world `w-3cf4caadefab`): `locate_listings{search_for_string, result_results_page}` → `entries`,
      `onward_key`, `tally`; `open{which_listing_id}`; `line_up_options{target_skus}`; `ask_buyer{words}`;
      `stash_to_cart{listing_number, number_wanted}` → `bag_items`, `subtotal`; `order_item`; `pass_request`;
      `balance_report`.
    - Style B (world `w-a0fda4381e47`): `LookupItems{Words, PagenoNum}` → `matches`, `result_count`,
      `result_next_token`; `ReadOffer{Item}`; `MatchUpOptions{Skus}`; `MessageUser{MessageText}`;
      `SetToCart{ChosenListingId, AmountTotal}` → `trolley_items`, `order_cart_total`;
      `ConcludeTask{KindType=commit|no_order, NoteNote}`; `StatusNow`.
  - **Semantics, as observed:** paging by page number; a set-quantity cart tool; no cart view; a message-allowance
    tool instead.
  - **Descriptions:** race tool descriptions are not released. These are written in the style of ORO's practice
    world (`tools.json`) and keep the qualifying meaning, for example "Search articles by words. Returns matching
    articles, 4 per page, cheapest first, with tally …".
- **`pacing_shopper`.** The request ends with an INVENTED clause in observed wording, "Ask me one thing at a time,
  please; I answer questions singly." A question that lists several properties gets one of the five observed race-48
  pacing replies instead of an answer, and the message still counts. The five replies are:
  - "Ask me singly, please, since I am typing with chalk on my fingers.";
  - "Madam, space them out; …";
  - "… kindly keep to one query each time.";
  - "Kindly ask only one thing at a go; …";
  - "Too many questions are landing together; could we do them in turn?".

  Each appeared 136-199 times in race 48, always after a question that listed several properties.
- **`race48_contract`.** All four together. The race-48 confused replies were also added to `confused_shopper`.

Not reproduced, because each would change truth or needs goal texts:
- mid-episode price moves and budget revisions;
- multi-item requests and cross-listing references ("the same kind as everything reachable from the page of …");
- race 48's category filter tool `sift_listings{group_name, cost_cap}`.

The honest scripted X0 responder speaks each world's contract: names, arguments, set-quantity cart and role rows.
It reads the canonical record of what it saw. A real model would have to parse the text records and wrappers, and
that parsing is what these variants test in the engine itself.

**Dry check** (`python3 notes/qualifying-replica/dry_check_contracts.py`, results in `dry-check-contracts.json`; no
network, no paid call). The fork R4.6, using the exact submitted bytes staged by the paid calibration, replays its
recorded model responses from `paid/run1-fork-r46/calls.jsonl` in recorded order. X0 v33 runs with the scripted
responder. All 30 tasks are run on each variant.

<!-- BEGIN CONTRACTCHECK -->
| Variant | Engine | Episodes | Harness errors | Engine errors | Hung | Finished | Correct | Categories | Recording ran out | Mean steps | Contract style |
|---|---|---|---|---|---|---|---|---|---|---|---|
| snapshot | fork R4.6 (recorded responses) | 30 | 0 | 0 | 0 | 30 | 22 | correct 22, request_not_met 4, not_the_best_option 2, needs_not_found 1, unjudged 1 | 0 | 16.4 | - 30 |
| snapshot | X0 v33 (scripted) | 30 | 0 | 0 | 0 | 0 | 0 | did_not_finish 30 | - | 29.8 | - 30 |
| text_records | fork R4.6 (recorded responses) | 30 | 0 | 0 | 0 | 30 | 22 | correct 22, request_not_met 4, not_the_best_option 2, needs_not_found 1, unjudged 1 | 27 | 16.7 | - 30 |
| text_records | X0 v33 (scripted) | 30 | 0 | 0 | 0 | 0 | 0 | did_not_finish 30 | - | 29.8 | - 30 |
| wrapped_observations | fork R4.6 (recorded responses) | 30 | 0 | 0 | 0 | 30 | 18 | correct 18, request_not_met 9, not_the_best_option 1, needs_not_found 1, unjudged 1 | 7 | 14.8 | - 30 |
| wrapped_observations | X0 v33 (scripted) | 30 | 0 | 0 | 0 | 0 | 0 | did_not_finish 30 | - | 29.8 | - 30 |
| renamed_contract | fork R4.6 (recorded responses) | 30 | 0 | 0 | 0 | 0 | 0 | did_not_finish 30 | 6 | 0.1 | A 15, B 15 |
| renamed_contract | X0 v33 (scripted) | 30 | 0 | 0 | 0 | 0 | 0 | did_not_finish 30 | - | 29.8 | A 15, B 15 |
| pacing_shopper | fork R4.6 (recorded responses) | 30 | 0 | 0 | 0 | 30 | 22 | correct 22, request_not_met 4, not_the_best_option 2, needs_not_found 1, unjudged 1 | 0 | 16.4 | - 30 |
| pacing_shopper | X0 v33 (scripted) | 30 | 0 | 0 | 0 | 0 | 0 | did_not_finish 30 | - | 29.8 | - 30 |
| race48_contract | fork R4.6 (recorded responses) | 30 | 0 | 0 | 0 | 0 | 0 | did_not_finish 30 | 6 | 0.1 | A 15, B 15 |
| race48_contract | X0 v33 (scripted) | 30 | 0 | 0 | 0 | 0 | 0 | did_not_finish 30 | - | 29.8 | A 15, B 15 |

On the snapshot the replay reproduces the paid run's verdict in 30 of 30 episodes.
<!-- END CONTRACTCHECK -->

What the check shows:
- **Harness:** no harness error, engine error or hang on any variant.
- **The replay is faithful on the snapshot:** 30 of 30 verdicts equal the paid run's.
- **What a replay can and cannot show:** a replay can only show that the harness handles the recorded behaviour. It
  cannot show how the fork would react, because the recorded responses do not change with what the world shows.
  - Under `renamed_contract` and `race48_contract` the recorded responses name the qualifying tools, so the fork
    makes almost no world call (0.1 steps on average).
  - Under `text_records` and `wrapped_observations` the recordings run out early in many episodes, and the fork's
    code then carries on without its model.
  - A paid run is needed to measure the fork on these contracts.
- **X0 with the scripted responder:** it calls the renamed tools correctly and stops as on the snapshot (0 of 30 on
  every variant).

## Membership verification (D18), race 48 harvest and ORO's practice world (D19)

Added after decisions D18 and D19 (basis: `notes/r20-membership-and-harvest-2026-12-09.md`). Script:
`python3 -I notes/qualifying-replica/membership.py --raw RAW --practice EXTRACTED` (writes `membership.json`).

**Claim under test.** In ORO's worlds a listing's kind is its store category: (a) every accepted order of a task lies
in one category (for a multi-item race task: every accepted order uses the same set of categories); (b) an order with
a line outside that category fails, whatever its name says; (c) inside the category, names do not decide.

**How the category field was found.** Per world, over every listing record seen in that world (search rows, detail
and comparison records, text-serialized rows parsed as `key: value | ...`), a field qualifies when it is non-empty on
every listing, never changes for a listing, splits the listings into 2 to n/2 groups, and its key is labelled as a
category, aisle, department, section, shelf or group. Fields that partition but carry another label (brand, seller,
price) are rejected and listed below. No key name is assumed: qualifying gave `aisle_name`, race 47 `item_shelf`,
race 48's two worlds `product_department` and `group_name`, the practice world `category` (whose search tool also
filters by `department_label`, matched against that field in the world's code).

**Grouping and limits.** Race goal texts are hidden, so race orders are grouped by `task_id` within each world (race
48 tasks carry their world id as family). A race task with no passed episode cannot test (a) or (b). Where the
requested kind is unknown (races, practice), check (c) uses the category label's own words as the stand-in for the
kind's words; in qualifying it uses the goal's kind word.

<!-- BEGIN MEMBERSHIP -->
| World | Category field found (other partitioning fields) | Tasks | (a) accepted orders | (b) outside the accepted categories | (c) inside: do names decide? |
|---|---|---|---|---|---|
| qualifying | `aisle_name` | 27 with an accepted order (27 with 2+), 3 without | 27 one category, 0 the same multi-category set, 0 differing | 22 orders with a line outside: 0 passed; failed: request_not_met 22; 6 of those lines named like the kind | 3118 orders inside: 2631 passed; failed: request_not_met 252, needs_not_found 178, not_the_best_option 57; accepted lines without the kind's words 1252 (with: 1379); failed lines with them 192 |
| race 47 world | `item_shelf` (rejected: seller_name) | 50 with an accepted order (45 with 2+), 36 without | 26 one category, 24 the same multi-category set, 0 differing | 7 orders with a line outside: 0 passed; failed: request_not_met 5, process_requirement_missed 2; 0 of those lines named like the kind | 455 orders inside: 327 passed; failed: process_requirement_missed 77, request_not_met 38, not_the_best_option 13; accepted lines without the kind's words 94 (with: 452); failed lines with them 235 |
| race 48 w-3cf4caadefab | `product_department` (rejected: product_marque) | 15 with an accepted order (15 with 2+), 30 without | 11 one category, 4 the same multi-category set, 0 differing | 0 orders with a line outside: 0 passed; failed: none; 0 of those lines named like the kind | 485 orders inside: 296 passed; failed: process_requirement_missed 149, request_not_met 29, not_the_best_option 11; accepted lines without the kind's words 99 (with: 245); failed lines with them 250 |
| race 48 w-a0fda4381e47 | `group_name` (rejected: in_stock, list_price, manufacturer_name, seller) | 20 with an accepted order (16 with 2+), 25 without | 12 one category, 8 the same multi-category set, 0 differing | 0 orders with a line outside: 0 passed; failed: none; 0 of those lines named like the kind | 716 orders inside: 201 passed; failed: process_requirement_missed 343, request_not_met 81, not_the_best_option 76, needs_not_found 15; accepted lines without the kind's words 61 (with: 181); failed lines with them 550 |
| practice w-095308155916 | `category` | 30 tasks | 95/95 accepted sets and 100/100 stated-requirement sets lie in one category (5 empty: decline is correct) | 11286 (task, listing) pairs outside the category carry the requested kind's words; 0 accepted | accepted in-category listings without the kind's words 417 (with: 1478); in-category listings with the words but not accepted 15638 |

Out-of-category listings whose names look like the kind:

- qualifying, t-108fbf1075: "Anri Popping Candy Cola Flavor with Lollipop 13.8g - (Mickey & Friends)" in Lollipops & Hard Candy (accepted: Cola) failed: request_not_met
- qualifying, t-a38af7fbd2: "【1935 Favorites】 Heavy-Duty Boutique Quality Knit Lace Short-Sleeve Cardigan - Womens Summ" in Shirts (accepted: Women's Sweaters and Cardigans) failed: request_not_met
- qualifying, t-b47de9595e: "Cozy Up Chinese style Japan Men Linen Embroidery Robes Tang Suit Sleeves Coat Loose Wind B" in Shirts (accepted: Women's Sweaters and Cardigans) failed: request_not_met
- qualifying, t-b834e3e526: "Slim Fit Short Sleeve Hoodie T-Shirt Womens Summer Korean Style Versatile Base Layer Shirt" in Shirts (accepted: Sweatshirts and Hoodies) failed: request_not_met
- practice w-095308155916, t-069a67a0c4: "clu Black Shadow Milk Biscuit‌ Hoodie Anime Cookie Run Kingdo Sweatshirt Unisex Long Sleev" in Hoodies & Sweatshirts (accepted category UHT Milk(Ready to Drink)) not accepted
- practice w-095308155916, t-069a67a0c4: "Cute Childrens Watch Girl Student Simple Forest System High Aesthetic Value Milk Call Girl" in Casual & Fashion Watches (accepted category UHT Milk(Ready to Drink)) not accepted

Counterexamples to (a) or (b): none in any world.
<!-- END MEMBERSHIP -->

<!-- BEGIN MEMBERSHIPNOTES -->
**Result per world.** No counterexample to (a), (b) or (c) in any world.

| World | (a) | (b) | (c) | Verdict |
|---|---|---|---|---|
| Qualifying | 27 of 27 tasks, all with 2+ accepted orders | 22 of 22 outside orders failed, 6 of them named like the kind | names neither required nor sufficient | supports |
| Race 47 | 50 tasks (45 with 2+), 0 differing | 7 of 7 outside orders failed (graphics cards for a desktop task) | supports | supports |
| Race 48, world `w-3cf4caadefab` | 15 tasks (15 with 2+), 0 differing | no order ever left the accepted departments: untested | supports | supports (a), (c); (b) inconclusive |
| Race 48, world `w-a0fda4381e47` | 20 tasks (16 with 2+), 0 differing | no order ever left the accepted groups: untested | supports | supports (a), (c); (b) inconclusive |
| Practice world | 95 of 95 accepted sets, 100 of 100 stated-requirement sets | no out-of-category listing accepted on any task | supports | supports |

Out-of-category listings named like the kind that failed or were not accepted include a "Popping Candy Cola Flavor"
lollipop (cola task), a "Knit Lace Short-Sleeve Cardigan" filed under Shirts (two cardigan tasks), a "Hoodie T-Shirt"
under Shirts (hoodie task), "Denim Skirt Pants" under Jeans (practice skirt task) and "unisex hoodies" jackets under
Bomber Jackets (practice hoodie task). Accepted listings without the kind's words include "Thums up Cold Drink India"
(cola), running and walking shoes (sneakers), "palda" school skirts (practice, skirts) and hooded jackets (practice,
hoodies). Inside the category, failures come from attributes, hidden needs, the cheapest choice and, in races,
process requirements.

**Limits of the evidence.** Race goal texts are hidden, so a race task's kind is known only through its accepted
orders: tasks with no passed episode (36 of 86 in race 47; 30 and 25 of 45 in race 48's worlds) test nothing.
Race 48 cannot test (b), because no agent in the sample ordered outside the accepted categories of a task that had
a pass. The practice world's answers come from ORO's world generator; they show how ORO computes accepted sets, not how
a race judge behaves. In the practice world the category is also declared by the contract: `find_products` filters
by `department_label`, which its world code matches exactly against the catalogue's `category`.

**Race 48 harvest (D19).** Race 48 now has 22 agents: the original 6 (ranks 1, 35, 69, 102, 136, 170) plus 16 at
ranks 2, 3, 5, 7, 8, 15, 30, 45, 55, 75, 90, 115, 130, 145, 160 and 168, from the top, the middle and the bottom of
the ranking, with race scores of 0.006-0.195. That is 3,960 episodes. Every agent runs all 90 tasks, so both
task families are covered: 45 tasks each in `w-3cf4caadefab` and `w-a0fda4381e47`, 1,980 episodes each. 497 passed.
Failures: `request_not_met` 1,475, `process_requirement_missed` 1,422, `did_not_finish` 302, `not_the_best_option`
249, `needs_not_found` 15. Notes were injected into tool results in 1,102 episodes. `race.json.gz` now holds 5,400
race episodes in 435 KB. On race finishes that another agent's episode had repeated, the leave-one-episode-out race
judge agrees on 2,671 of the 2,675 covered.

**Race 49.** Qualifying closes at 19:00 UTC today; 161 qualifiers were listed at 14:45 UTC. Races 45-48 started at
qualifying close and completed between 01:20 and 02:02 UTC the next day, so race 49 should complete around
01:20-02:05 UTC on December 10. Proposed harvest once `races/current` shows `RACE_COMPLETE` and details are
released:

```bash
cd /tmp/claude-1001/s/730787918976/scratchpad/replica   # or any raw folder
C=/work/_tensor/oro/private/oro/notes/qualifying-replica/collect.py
python3 -I $C --raw $PWD/raw index
python3 -I $C --raw $PWD/raw race-extend --race-number 49 --top-scores 3 \
  --ranks 1,2,3,5,8,12,20,30,40,50,60,70,80,90,100,110,120,130,140,150,155,160 \
  --include-versions 06b193ab-a24d-7710-8000-63ad31080bf3        # our fork, a race-49 qualifier
python3 -I $C --raw $PWD/raw feedback --race-only                # about 26 x 180 GETs, about 70 minutes at 0.9 s
python3 -I /work/_tensor/oro/private/oro/notes/qualifying-replica/build_data.py --raw $PWD/raw --race-only
python3 -I /work/_tensor/oro/private/oro/notes/qualifying-replica/membership.py --raw $PWD/raw --races 47 48 49
```

**ORO's practice world.** The Git LFS object for `public/oro/data/local-test/env-pack.tar.gz` (oid
`deea6de0…3f2dc4`, size 4,404,969) was fetched with one public GET from
`media.githubusercontent.com/media/ORO-AI/oro/6b1342b…/data/local-test/env-pack.tar.gz` (the media endpoint of
GitHub's LFS storage for the checkout's commit). Its SHA-256 and size match the pointer. The tarball was extracted
into `/tmp/claude-1001/s/730787918976/scratchpad/practice-world/extracted/`. The extractor refused absolute paths,
`..`, links and devices (none were present; 70 regular files) and made nothing executable. No code from it was run.
The `public/oro` checkout was not touched. Structure:

- **Delivery.** `w-095308155916-practice`, kind `practice`, pack `p-84d13032297e`, pack format 1, runtime contract 8,
  signed (ed25519, key `oro-world-pack-v1`). The world logic is a Starlark program (`world/code/main.star`,
  `starlark-pyo3` 2026.1.3, generator `oro-env-gen 0.1.0`). Limits: 38 steps, 78 turns, 3 messages (a message budget
  of 3), 4,096 argument bytes.
- **Catalogue.** 12,441 listings (`id`, `title`, `brand`, `category`, `price`, `in_stock`, `facts`, `description`),
  16 categories (Pants & Jeans 959, Clocks 932, Hoodies & Sweatshirts 929, …), 7 out of stock. Three search indexes
  ship with it: BM25 over titles (`jasu`), category (`nemogi`) and brand (`kojefe`).
- **Tools (8, randomized names).**
  - `find_products(search_using=typed|fields, free_text, department_label, product_maker, spend_cap, page_no_index ≤ 3)`;
  - `datasheet_for_item(target_id)` and `view_listing(id)`;
  - `keep_to_bag(cart_step=include|discard, chosen_product, how_many ≤ 5)`, `review_cart_contents()` and
    `settle_purchase()`;
  - `give_up_task(remark_text)` and `write_customer(note_body)`.

  Search results are sorted by listing id, not by price. Pages hold 7 listings, and at most 3 pages can be read.
- **Tasks (30).** A request text, 2-4 hidden-need properties per task, and 0-3 "situations" per task: mid-episode
  stock-outs announced by the shopper, triggered by a step number or a cart action. The shopper's message classifier
  is LLM-based (`model_decide` with `google/gemma-4-31b-it`, `openai/gpt-oss-120b`, `meta-llama/llama-4-maverick`,
  `typesafe/jev-1.13`).
- **Answers and grading.** Each task has 1-8 answer variants, one per combination of situations. Each variant has one
  item (quantity 1) with:
  - the accepted listings;
  - the listings that meet only the stated requirements;
  - prices, the budget and the best-price bound;
  - a decline-is-correct flag (5 of 100 variants).

  The world's `grade()` checks these and returns `did not finish`, `needs not found`, `process requirement missed`
  (a decline note that names a catalogue id, i.e. offers a substitute), `changes missed`, `not the best option` or
  `request not met`.

**What a practice-world run of our engines would need** (not run: the agent's and the shopper's model calls are
paid and need the user's approval).

1. A separate copy of `public/oro` at commit `6b1342b`, for example `git clone` or `git worktree` into the scratch
   folder, so the checkout stays untouched. Place the verified pack at `data/local-test/env-pack.tar.gz` there, or set
   `LOCAL_ENV_PACK_PATH` to its path inside the copy, which the runner mounts at `/workspace`.
2. `.env` with `OPENROUTER_API_KEY` (the user's key). The proxy checks each model against the live allowlist. X0's
   models are allowlisted; the shopper classifier models are run by the world.
3. `docker compose build test test-proxy test-search-server sandbox` in the copy. Docker 29.9 is installed, this user
   is in the `docker` group, and 131 GB is free against the 16 GB the guide asks for.
4. Copy the agent file into the copy (it must be under `/workspace`), for example X0 v33 bytes. Then run
   `docker compose run test --agent-file <file> [--problems N --seed S]`, and afterwards
   `docker compose --profile test down`.
5. Cost: about one qualifying run per engine (X0 v33 spent $1.90-1.93 per 30 qualifying tasks), plus the
   shopper-classifier calls. Note that the practice tools differ from qualifying (`find_products` with
   `search_using`, `keep_to_bag` with `cart_step`). The guide warns not to tune to them: the run checks protocol
   handling and generality, not race performance.
<!-- END MEMBERSHIPNOTES -->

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
# any store or contract variant, e.g. the race-48 contract:
PYTHONDONTWRITEBYTECODE=1 python3 notes/qualifying-replica/run_engines.py --slots X0 --store-variants race48_contract
# dry check of the contract variants (fork R4.6 recorded responses and X0 v33):
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/qualifying-replica/dry_check_contracts.py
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
