# R20 relaxation analysis: why X0 and X2 do not finish in ORO's real worlds, and how they can with code in control

Written December 9, 2026 (about 12:20-15:00 UTC) by Wesley's builder session, at the coordinator's request after X0 v33
scored 0.0 in qualifying ([submission record](../submissions/x0-v33-hot3-2026-12-09/README.md)).

## Question, objective and binding rules

**The question (user).** X0 and X2 must not become model-dependent agents like the VENUS fork, and code must keep
control. X0 scored 0.0 in the real qualifying world, so some relaxation is needed. Which relaxations would let X0 and
X2 finish correctly while code keeps control?

**Objective.** The basic goal is a high score in the main race. Qualifying (0.55) is a must-pass gate, not the goal
(AGENTS.md, December 9, 2026).

**The standing development guidelines (AGENTS.md, December 9, 2026) bind this record.**
- **Evidence, not targets.** The 60 live episodes, the fork's 60 episodes and VENUS v10's released race feedback are
  evidence. They locate the decision stage where each failure arose and the shared mechanism behind it.
- **How the record is built.**
  - Section 3 is organised by root cause, ranked by its expected effect on the race score.
  - Each design change is judged against the full task set and store variants.
  - Episode counts appear only as evidence of how widespread a mechanism is. No change is framed as making some
    number of tasks pass.
  - Regression tests built from these cases are guards, never acceptance targets.
- **Submission hygiene.** Section 3 states, for each change, whether it would need explanatory text or identity
  values in the artifact.

**What was done.**
- No engine, test or registry was edited. Nothing was committed, no paid call was made, and no archived or downloaded
  agent was executed.
- Network use was unauthenticated public GETs only, at most 2 per second:
  - the fork's 60 qualifying feedback files and its runs;
  - VENUS v10's race problems, its race feedback for races 46-48 (526 of 540 episodes; 14 requests were refused with
    HTTP 429 while another session was collecting), and its runs.
- The only engine code executed was X0's own source module (`implementations/mixed_adaptive/agent.py`), imported with
  a stub proxy client so three pure functions could be called: `_kind_fold`, `_label` and `_request_ranges`. No model
  call was made.
- Fork line references are to the submitted R4.6 bytes (`git show 2688d8cd0:forks/venus/dist/agent.py`, 85,138
  bytes). The working file has since been stripped of comments by `fe06eae42`.
- Statements that rest on code reading or arithmetic rather than on an observation are marked as inferences.

## Files

| File | Content |
|---|---|
| [x0-episodes.json](x0-episodes.json) | The 60 X0 v33 episodes: counts; whether the judge-accepted listing was seen or opened; membership and attribute checks; the blockers left; the full action string |
| [fork-episodes.json](fork-episodes.json) | The 60 fork R4.6 episodes: outcome, final cart, and the decision stage behind each failure |
| [task-structure.json](task-structure.json) | The 30 goals reduced to: requested aisle, stated attribute, exclusions, cheapest objective, budget, revealed hidden needs, and the listings the judge accepted or rejected |
| [attribute-matchers.json](attribute-matchers.json) | Three code attribute rules applied to the 29 judge-labelled listings |
| [accepted-listing-positions.json](accepted-listing-positions.json) | Where each accepted listing sits in the observed price-ordered chains |
| [spend.json](spend.json) | Run costs and calls (X0, fork, VENUS v10 race and qualifying), the official caps, and X0's spend-guard constants |
| [race-venus-v10.json](race-venus-v10.json) | VENUS v10 race outcomes by category, steps, confused or pacing replies, tools, and search ordering in race worlds |
| [root-cause-prevalence.json](root-cause-prevalence.json) | How widespread each mechanism is, as evidence only |
| [raw/fork-r4.6-qualifying/](raw/fork-r4.6-qualifying/) | The fork's raw public responses (problems, runs, 60 feedback files). X0's are in the [submission record](../submissions/x0-v33-hot3-2026-12-09/raw/) |
| [scripts/](scripts/) | The analysis scripts. Outputs go to `$R20_OUT`. `table.py` imports X0's source as described above. The race scripts read raw race files that were kept only in scratch |

The two qualifying runs are labelled A and B separately for each agent. X0's A is `06b19439…` and the fork's A is
`06b193ab…`, so A for X0 and A for the fork are different runs.

## 0. Findings in brief

1. **Finishing.** X0's model budget runs out before its code finish can act.
   - X0 holds each episode to 1/30 of the $2 qualifying cap ($0.0667; `agent.py:3106-3108`).
   - Both runs cost 95-96% of 30 shares: 31-32 model calls per episode at about $0.0020 each.
   - No episode came near the 38-step limit: the most steps any episode used was 32.
   - Once the budget is gone, every shopper message or cart view leaves the plan "dirty". Only a model patch clears
     that state (`agent.py:7919`, `8245-8253`), and the code finish refuses a dirty plan (`agent.py:7103`).
   - X0 had seen the judge-accepted listing in 39 of 40 episodes and opened it in 36.
2. **Root causes, ranked by expected race effect.** These are the shared mechanisms behind X0's 60 stops and the
   fork's 18 failures (section 3).

   | Rank | Root cause | Stage |
   |---|---|---|
   | 1 | RC-A: the model budget is consumed per step, and the code finish depends on a model replan | finishing |
   | 2 | RC-D: questions carry little information and do not adapt to a confused shopper | dialogue |
   | 3 | RC-B: the attribute evidence standard does not match how the world states and grades attributes | judging evidence |
   | 4 | RC-G: declines without proof, and clauses no listing can evidence treated as unmet | finishing |
   | 5 | RC-E and RC-F: search and screening follow coverage, not price order; membership folds miss aisle labels | searching, reading the request |
   | 6 | RC-C: the cheapest choice demands the whole result chain | choosing |

3. **The world has structure that code can check** (section 2.0):
   - search results are price-ascending on 959 of 959 pages;
   - search is deterministic;
   - search matches facts values;
   - the judge's membership is the aisle;
   - the judge's attributes are facts values, often given as lists or spelling variants.
4. **The race differs** (section 6):
   - search results are unordered;
   - episodes run to 128 steps;
   - confused and pacing shoppers are common;
   - the per-task cap is lower ($5/90).

   VENUS v10 lost most race episodes to process misses (33.5%) and wrong declines (23.6%). RC-A and RC-D therefore
   rank above RC-C, which matters mainly for the qualifying gate.
5. **The 0.55 gate.**
   - **X0 within D8:** this leaves RC-C unaddressed. The cheapest goals are 9 of the 30 tasks, and the decline goals
     are 2 more. Together with the residual risks of the other changes, that makes a pass at 0.55 unlikely.
   - **The ordered-scan certificate (RC-C)** needs the user.
   - **X2:** cannot reach 0.55 here without crossing two of its own design rules: coverage authority before a cheapest
     purchase (R7/R8), and the rule that a multi-valued field never passes `same`.

## 1. Where X0 stopped (60 live episodes)

### 1.1 The proximate stop: the per-episode spend share

| | X0 v33 run A | X0 v33 run B | Fork run A | Fork run B |
|---|---:|---:|---:|---:|
| Model calls per episode | 32.1 | 31.1 | 14.8 | 14.3 |
| Cost per episode | $0.0642 | $0.0635 | $0.0177 | $0.0166 |
| Cost per call | $0.00200 | $0.00204 | $0.00119 | $0.00116 |
| Share of the $2 run cap used | 96.3% | 95.2% | 26.5% | 24.9% |
| Median steps | 25 (range 18-32, limit 38) | | 13 (max 36) | |

**How the stop happens in the code:**
1. `inference()` skips any model that does not fit the episode's remaining share (`agent.py:9835-9837`) and raises
   `PlanningFailure` (`agent.py:9945`).
2. The actor path then falls back to `code_discovery_task`, which opens the next listing (cheapest first) or reads the
   next page of an incomplete chain (`agent.py:6867-6913`).
3. When nothing is left to open or read, `terminal_act` tries the F2 code finish (`agent.py:10084-10094`).
4. `code_commit_task` returns nothing while the plan is dirty (`agent.py:7103`), and only `_apply` clears the dirty
   state after a model patch (`agent.py:7919`, `8245-8253`). Even on a clean plan, the guard demands the full
   certificate.

**Supporting observations:**
- 16 of 60 episodes end with at least 3 consecutive reads that fit `code_discovery_task`.
- In the R19 paid runs on the local world, X0 used 25-26 calls at about $0.031 per episode. Real listings carry long
  names and about-texts, which roughly doubles the cost per call.

**Inference, flagged.** Per-episode costs are not released. That nearly every episode reached the share rests on two
pieces of arithmetic:
- the run average is 95-96% of the share;
- a model is skipped once the remaining share is below $0.0022.

On that arithmetic, at least about 25 of the 30 episodes in each run reached the share. The 270-second deadline did
not bind: each whole run took 144-164 seconds.

### 1.2 What X0 did, in aggregate

| Per episode (median) | X0 | Fork |
|---|---:|---:|
| New searches | 3 | 2 |
| Page continuations | 3.5 | 2 |
| Listings opened | 11 | 2 |
| Cart views | 3.5 (all on an empty cart) | 1 |
| Messages to the shopper | 2 | 3 |
| Exact repeated calls | 0 | 0 |

- X0's 1,502 actions were:
  - 517 searches and pages;
  - 640 listings opened;
  - 219 views of an empty cart (14.6%);
  - 126 messages.
- X0's searches (first pages) returned a median of 38.5 listings: 72 of 240 returned 100 or more, and 17 returned
  none.
- Pages hold 4 listings each, so a full chain of 750 results takes 188 steps.

### 1.3 The per-task table

**Columns.**
- **Membership** is X0's own `_kind_fold` or request-range rule, run on the aisle and a plausible compiled kind. The
  kind phrase is an assumption.
- **Exact rule** approximates X0's R1: one agreed value per field label, with folded equality. `-` means the field's
  variants disagree, which X0 reads as absent (`agent.py:1521-1523`), or that no listing is known.

**Blocker codes.**

| Code | Meaning |
|---|---|
| ATTR | Attribute not provable by the exact rule |
| CERT | No complete chain contains the correct listing, so the cheapest certificate is missing |
| COND | The shopper revealed a condition that still needed compiling |
| NEED | A hidden need that X0 never asked about |
| REACH | The correct listing was never opened |
| MEMB | Aisle does not fold to the kind |
| DECL | Decline proof missing |
| ? | Correct answer unknown, because neither fork run passed |

**Other abbreviations.**
- In the "Seen/opened" column, `y`/`n` give seen and then opened, for run A / run B; `-` means no accepted listing is
  known.
- In the "Fork" column: RNM = request not met, NB = not the best option, NNF = needs not found, (decl) = the fork
  declined.

| Task | Aisle; stated attribute | Cheapest | Hidden need | Steps A/B | Largest result | Opened A/B | Empty-cart views A/B | Messages (need replies) A/B | Seen/opened A/B | Membership | Exact rule | Blockers beyond the model budget | Fork A/B |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| t-0040fbe66b | Routers; input voltage 5V | yes | max download speed 100-499 mbps | 21/26 | 750 | 12/14 | 3/0 | 0(0)/3(1) | yy/yn | fold | y | CERT COND NEED REACH | pass/pass |
| t-108fbf1075 | Cola; dietary needs halal | yes | pack type single | 20/25 | 192 | 8/10 | 7/7 | 2(0)/3(0) | yy/yy | fold | - | ATTR CERT NEED | pass/pass |
| t-19e695ad40 | Multipacks & Sharing Bags; packaging plastic bottles (decline correct) | yes | | 29/25 | 750 | 11/12 | 2/1 | 0(0)/2(0) | -/- | unproven | - | DECL | pass/RNM |
| t-20fcb00ff0 | Dining Room Sets; table feature bench seating | | table base trestle | 27/25 | 377 | 10/10 | 4/6 | 0(0)/1(1) | yy/yy | fold | y | COND NEED | pass/pass |
| t-275498f5da | Prescription glasses; frame type rimless | | | 28/25 | 653 | 14/12 | 5/2 | 3(0)/3(0) | yy/yy | fold | y | none | pass/pass |
| t-2f74bb051d | Men's Sneakers; toe style round toe | | | 32/26 | 208 | 8/9 | 7/0 | 3(0)/3(0) | yy/yy | fold | y | none | pass/pass |
| t-3254025544 | Cola; pack type single | | packaging type cans | 25/25 | 192 | 16/11 | 1/4 | 1(1)/2(2) | -/- | fold | - | COND ? | RNM/RNM |
| t-32cbbe307e | Sweatshirts and Hoodies; material 100% cotton | yes | | 25/25 | 50 | 13/15 | 2/1 | 2(0)/2(0) | -/- | fold | - | CERT ? | NB/NB |
| t-3553587b35 | Maternity Bottoms; occasion formal | | | 23/25 | 750 | 14/12 | 2/5 | 2(0)/2(0) | -/- | fold | - | ? | RNM/RNM |
| t-38edeb49f9 | Dining Room Sets; material plastic | yes | | 29/25 | 377 | 11/13 | 5/1 | 3(0)/3(0) | yy/yy | fold | y | none | pass/pass |
| t-43bc201724 | Lollipops & Hard Candy; packaging jar (decline correct) | | | 26/27 | 750 | 7/6 | 4/4 | 3(0)/3(0) | -/- | fold | - | DECL | pass/pass |
| t-4818b794cc | Dresses & Jumpsuits; style elegant | | | 30/24 | 750 | 6/13 | 5/4 | 3(0)/3(0) | yy/yy | unproven | y | MEMB | pass/pass |
| t-4c419a2ae3 | Shirts; collar square neck | | style basic | 25/25 | 25 | 7/11 | 12/7 | 2(0)/2(0) | yy/yy | fold | y | NEED | pass/pass |
| t-52bddabbe7 | Smart TV; screen size at least 43 inch | | | 27/25 | 750 | 7/12 | 4/2 | 2(0)/2(0) | yy/yy | fold | y | none | pass/pass |
| t-56b3551396 | Men's Sneakers; style walking shoes; not black | | | 19/20 | 8 | 8/8 | 5/5 | 2(0)/2(0) | yy/yy | fold | y | none | pass/pass |
| t-58da11237f | Routers; input voltage 5v; not plug 2 pin | yes | | 25/25 | 750 | 13/15 | 1/0 | 0(0)/3(0) | yn/yy | fold | y | CERT REACH | pass/pass |
| t-6d9462687c | Dining Room Sets; table base solid | | | 26/22 | 377 | 10/8 | 8/5 | 3(0)/3(0) | yy/yy | fold | y | none | pass/pass |
| t-6fd2a792df | Cola; dietary needs sugar free | | pack type single | 26/25 | 46 | 10/13 | 8/1 | 3(0)/3(0) | yy/yy | fold | - | ATTR NEED | NNF/pass |
| t-9bcd8e8a37 | Shirts; material polyester | | | 29/25 | 305 | 9/8 | 3/2 | 3(0)/3(0) | yy/yy | fold | y | none | pass/pass |
| t-9dd842ad5e | Fall/Winter Footwears; pattern embroidery; not leather | | | 24/20 | 750 | 13/9 | 4/3 | 3(0)/2(0) | yy/yy | unproven | n | ATTR MEMB | pass/pass |
| t-a38af7fbd2 | Women's Sweaters and Cardigans; fit regular fit | | | 21/27 | 204 | 3/8 | 3/4 | 2(0)/2(0) | yy/yy | fold | n | ATTR | pass/pass |
| t-a9bf915ffc | Sweatshirts and Hoodies; size large; not short sleeve | yes | | 26/25 | 220 | 14/16 | 2/1 | 3(0)/0(0) | -/- | fold | - | ? | RNM/RNM |
| t-b47de9595e | Women's Sweaters and Cardigans; color brown | yes | | 19/26 | 12 | 8/12 | 3/4 | 0(0)/1(0) | -/- | fold | - | ? | NB/NB |
| t-b834e3e526 | Sweatshirts and Hoodies; color blue | | | 24/25 | 33 | 12/11 | 5/3 | 2(0)/2(0) | yy/yy | fold | n | ATTR | pass/pass |
| t-cfa0144fb0 | Mary Janes; color brown; not leather | | | 27/25 | 63 | 11/10 | 5/3 | 3(0)/3(0) | yn/nn | fold | y | REACH | pass/pass |
| t-dea5de2a48 | Jam & Marmalade; pack type large serve | | | 26/27 | 750 | 10/9 | 2/3 | 3(0)/0(0) | yy/yy | fold | y | none | pass/pass |
| t-e0ee1dc390 | Shirts; style basic | | | 26/23 | 75 | 8/8 | 6/7 | 3(0)/3(0) | yy/yy | fold | y | none | pass/pass |
| t-e622afe641 | Women's Sweaters and Cardigans; material polyester; arrive before the 15th | | neckline boat neck | 25/25 | 53 | 14/13 | 2/3 | 0(0)/1(0) | -/- | fold | - | NEED ? | RNM(decl)/RNM(decl) |
| t-fa3dff6e42 | Fall/Winter Footwears; slip-on | | | 27/27 | 750 | 11/11 | 5/4 | 0(0)/2(0) | -/- | fold | - | ? | RNM(decl)/RNM(decl) |
| t-fc0b16b797 | Prescription glasses; lens power up to +/- 6.00; lens color clear or multicolor | yes | | 18/27 | 653 | 12/11 | 0/2 | 3(0)/3(0) | -/- | fold | - | CERT ? | RNM/RNM |

### 1.4 Which X0 requirement most plausibly blocked

**Method.** Each obligation that a code finish needs was checked against what was observed (the "blockers" field in
[x0-episodes.json](x0-episodes.json)). The primary blocker is the first one that applies, in this order:
1. correct listing not opened;
2. cheapest certificate;
3. membership;
4. attribute;
5. hidden need or shopper condition.

The model budget is the proximate stop in every episode, so it is not counted below. The counts show how widespread
each mechanism is. They are not targets.

| Primary blocker beyond the model budget | Episodes | Tasks |
|---|---:|---|
| None visible: every observable obligation was met when the budget ran out | 18 | 2754, 2f74, 38ed, 52bd, 56b3, 6d94, 9bcd, dea5, e0ee |
| Cheapest certificate over a huge or unfinished result set | 8 | 0040 (A), 108f, 32cb, 58da (A), fc0b |
| Attribute match on noisy facts | 6 | 6fd2, a38a, b834 |
| Hidden need not asked | 5 | 20fc (A), 4c41, e622 |
| Correct listing never opened | 4 | 0040 (B), 58da (B), cfa0 |
| Decline proof missing | 4 | 19e6, 43bc |
| Membership | 4 | 4818, 9dd8 |
| Unresolved shopper condition | 3 | 20fc (B), 3254 |
| Correct answer unknown, no visible blocker | 8 | 3553, a9bf, b47d, fa3d |

What the other candidate causes looked like:
- **Repeated-read stall.** The guard refuses an identical read before it is dispatched (`agent.py:9330`), so the
  observations contain none. Refused proposals cost model calls, not steps, which fits 31-32 calls against 25 steps.
- **Step budget.** It never bound.
- **Empty-cart views.** These are the observable stall-like pattern. Each one sets the plan dirty and forces a replan
  (`agent.py:9061-9064`).

### 1.5 The step patterns, tied to X0's rules

| Pattern seen | Rule that produces it |
|---|---|
| One field per message, then "no preference": 121 of 126 replies; needs revealed on 3 tasks | Single-field question builder (`agent.py:2084-2087`). A message is spare only when no discovered listing is unopened and no page is unread (`spare_question_budget`, `agent.py:5793-5800`), which never holds with hundreds of results |
| Long runs of page continuations on one query (13 of 52 pages; 12-14 of 77) | R8 needs a complete page chain (`runtime_scope_complete`, `coverage`, `optimum`; `agent.py:2629`, `2808`, `2862`) |
| 11 listings opened per episode, cheapest first, in tails | `code_discovery_task` after a refused or failed model proposal (`agent.py:6867-6913`) |
| Empty-cart views, often 2-3 in a row | The actor proposes them. The guard allows two per read context (`agent.py:9330`). The context changes whenever a listing is read (`agent.py:9251-9252`) |
| A withdrawal question spent on a revealed need ("Do you withdraw this unresolved condition: Count packaging type as fixed at cans…?") | The L2 reply-condition latch (`agent.py:4964`) |

## 2. Decision points of the real world (evidence by stage)

### 2.0 Structure that code can check

| Property | Evidence |
|---|---|
| Search results are price-ascending | 959 of 959 pages, within each page and across consecutive pages (`scripts/order.py`) |
| Search is deterministic | The same query and token returned the same rows in 315 of 315 repeats, across episodes and runs |
| Search matches facts values, but not facts keys | Rows by where the query words were found (`scripts/match2.py`): 1,012 in the name, aisle or brand; 492 that needed the about-text; 994 that needed a facts value; 290 not explained by any field; 619 with facts never read. "router 5V input" returned 0 while "router 5V" returned 31, so key words such as "input" are not searched |
| Search rows carry the aisle, price and stock but no facts | Every attribute check needs an opened listing (1 step) |
| The judge's membership is the aisle | 21 of 21 accepted listings sit in the requested aisle, including "Elegant Charger Plates … Plastic Tray For Dining Table Set Up" (Dining Room Sets, the cheapest plastic one) and "(2)barbie boots for cute girls" (Fall/Winter Footwears) |
| The judge's attributes are facts values | Literal values were accepted, for example "input voltage: 5v". Lists were accepted for fit, material, style and color. The stem "embroidered barbie name" was accepted for "embroidery". Variant keys disagree ("dietary needs: organic" against "dietary_needs: organic, healthier choice, halal"), and halal was accepted |

The fork's root-cause analysis (`forks/venus/analysis/rca-2026-12-09.md`, RC2) states that search needs every query
word in the name, aisle or brand. The 994 rows above disagree: they matched on words found only in facts values.
Both analyses agree that a query built on the category label's own words reaches listings that a product-noun query
misses.

### 2.1 Search strategy on huge result sets

- **Evidence.**
  - The first query carried the stated value in 58 of 60 fork episodes and 51 of 60 X0 episodes.
  - In a value-bearing chain, the accepted listing sits on page 1 in 19 of 20 known-answer tasks, and at rank 1 or 2
    in 17 ([accepted-listing-positions.json](accepted-listing-positions.json)).
  - Kind-only queries return 192-750 rows.
- **Fork.**
  - It searches "<kind> <value>" and pages up to 6 pages on cheapest goals (`AUTO_PAGES`, R4.6 lines 34 and
    1339-1361).
  - Searching is at fault in 2 of its 18 failures: t-fa3d, 25-30 searches and then a wrong decline.
- **X0.**
  - The model proposes queries, and G9 checks the words (`agent.py:6935-6948`).
  - R8 then pages the chain far past the answer.
- **X2.**
  - It queries the item's head phrases without the must values (`x2.py:2514-2526`). The wider ladder runs only after
    zero results (`x2.py:4912-4942`).
  - Under `lowest_total`, it pages the whole chain before opening (`x2.py:4124-4138`). For 750 rows that is about
    188 steps (arithmetic).
- **Race.** The tools differ by world, with aisle browsing (`listShelf`, `Seek SearchWay=aisle`, `sift_listings
  group_name`) and a price cap (`sift_listings cost_cap`). Results are unordered.

### 2.2 Screening many candidates within the step budget

- **Evidence.** Opening a listing costs 1 step. X0 opened 11 per episode, the fork 2.
- **Fork.** The model picks which rows to open. In t-b47d it skipped four cheaper page-1 rows; in t-32cb it opened
  4-6 of 49-50. Both gave not-best orders.
- **X0.**
  - Code discovery opens rows cheapest-first after refusals.
  - R8's `pending_ids` makes every discovered, unopened row a debt (`agent.py:2789`).
- **X2.** Ascending price under `lowest_total`, and only rows below the incumbent; StoreSketch order under `any`
  (`x2.py:4121-4140`).

### 2.3 Membership with accessories in the aisle

- **Evidence.**
  - The judge accepts what sits in the requested aisle.
  - No fork failure came from buying an accessory filed in an aisle. Its one membership failure was the wrong aisle
    (t-19e6 B: a Cola listing for "multipacks and sharing bags").
  - A generic accessory guard ("for X", "set up") would refuse t-38ed's accepted cheapest listing.
- **Fork.** For one item, `belongs()` accepts every listing (R4.6 lines 1229-1237). The model and the cart review
  decide.
- **X0 (`member`, `agent.py:2673-2700`).** The fold proves the aisle for most kinds. It misses "&" against "and"
  ("Multipacks & Sharing Bags"), a kind with an adjective ("elegant dress"), a plural aisle against a singular stated
  range ("Fall/Winter Footwears"), and a kind narrower than the aisle ("boots").
- **X2.** A JUDGE "yes" counts only when its verbatim words contain the head phrase (`x2.py:5116-5122`). A "no" stays
  OPEN.
- **Race.** Unknown semantics: "race worlds include situations, tools and rules no public world has" (miner guide).
  Aisle browse tools exist in two of the three race worlds seen.

### 2.4 Attribute matching on noisy, unstructured facts

Three code rules on the 29 judge-labelled listings ([attribute-matchers.json](attribute-matchers.json)); the cells
count listings:

| Rule | Accepted that pass (of 21) | Wrong orders refused (of 4 request-not-met with a plain value) |
|---|---:|---:|
| Approximation of X0's exact rule | 14 (5 fail, 2 unknown) | 4 |
| Provenance-checked rule: the value appears as a whole list item or whole-word phrase, stem-folded, with no negation, in a key named for the property | 20 | 2 (3 with the aisle check) |
| Loose, fork-like reading: value words anywhere in the record | 20 | 1 (2 with the aisle check) |

- **Not caught by any rule.**
  - **t-a9bf.** "size: Small, Medium, Large, …" with "sizes: small"; the judge rejected it.
  - **t-fc0b.** A lens-power range.
- **Fork.** Its 8 wrong orders came from a neighbouring key, a contradicting key, a variant list and a range.
- **X0.** Exact evaluation on one agreed value. A field whose variants disagree reads as absent (`agent.py:1521-1523`).
- **X2.**
  - A whole-value relation in which a partial word overlap is a code-proven FAIL.
  - A multi-valued field never passes `same` (`x2.py:3516`).
  - Disagreeing spellings give OPEN.
  - JUDGE's meets/misses verdict is discarded (`x2.py:5075`).

### 2.5 The cheapest choice without full coverage

- **Evidence.**
  - The judge accepted the fork's purchase on 4 of the 9 cheapest goals and its decline on one.
  - In 0040 and 108f, the first row that meets the stated attribute is not the answer: a hidden need moves it to
    rank 2.
  - The fork's 4 not-best failures are screening failures inside price-ordered chains.
- **Fork.** It pages up to 6 pages and holds a cheapest checkout once when a search was not seen in full
  (`cheapest_hold`, R4.6 line 1112).
- **X0.** R8 needs `pending_ids` empty, a complete chain and a ranking with no unresolved competitor
  (`agent.py:2789-2901`). The D.1 boundary relief comes only within the reserve plus 4 steps (`agent.py:6996`).
- **X2.** READY under `lowest_total` needs a complete chain and whole-store "authority" wording in the tool
  description (`x2.py:1145-1149`, `1222-1226`, `3815-3825`). The real descriptions are not released.
- **Race.** Search results are unordered (Seek: 370 of 4,593 multi-row pages ascending; lookup: 223 of 3,053;
  listShelf: 0 of 264). VENUS v10 lost 7.6% as not the best option.

### 2.6 Hidden-need elicitation within 3 messages

- **Evidence.**
  - Needs surfaced on 7 of 30 tasks.
  - The shopper reveals a need when a question names a related property: "pack size" brought out packaging type, and
    "collar" brought out neckline.
- **Fork.**
  - Up to 3 of the most varied open properties per message (R4.6 lines 861-886).
  - 15 need replies on 6 tasks.
  - One needs-not-found failure.
- **X0.** One field per message, and messages wait for discovery to finish. 5 need replies on 3 tasks.
- **X2.** It asks only identity, comparison and tie-disclosure questions for decisive listings
  (`x2.py:3955-4020`, `4149-4153`), so it never asks about a hidden need in an untied `lowest_total` episode.
- **Race.**
  - A confused or pacing reply occurred in 299 of 526 VENUS v10 episodes, and in 123 of its 176 process misses.
  - The fork's Q1 rule (one plain property after confusion) took 7 confused hidden-need goals from 0/7 to 5/7
    (`forks/venus/README.md`).

### 2.7 The terminal act

- **Evidence.**
  - Correct declines exist: t-43bc both runs, t-19e6 run A.
  - The fork declined t-e622 with an eligible listing already in its cart, over an arrival-date clause that no
    listing states.
- **Fork.** It buys when the cart has lines and no hard fault, and otherwise declines (R4.6 lines 1448-1466).
- **X0.** F2 at a stop, under the full guard. It declines only on proven infeasibility. After the model budget ran out,
  F2 was unreachable.
- **X2.** It buys only on READY and declines only on ABSENT. Everything else is a stop.
- **Race.** Wrong declines are VENUS v10's second-largest race loss (124 of 526).

### 2.8 The fork's 18 failures by stage

| Stage | Failures | Kind |
|---|---:|---|
| Judging evidence (neighbouring key, contradicting key, variant list, range) | 8 | wrong orders (3254, 3553, a9bf, fc0b; 2 each) |
| Choosing and screening | 4 | not best (32cb, b47d) |
| Searching | 2 | wrong declines (fa3d) |
| Finishing on an unverifiable clause | 2 | wrong declines (e622) |
| Reading the request (membership) | 1 | wrong order (19e6 B) |
| Dialogue | 1 | needs not found (6fd2 A) |

## 3. Root causes and the design changes that remove them

Ranked by expected effect on the race score. Each entry gives:
- the stage and the mechanism;
- the evidence, including passed episodes where they show the same weakness;
- the general change, for X0 and for X2 in each engine's own mechanism;
- how the change is judged on the full task set and store variants;
- the standing rule it touches;
- whether it needs any text or identity value in the artifact.

### RC-A. The model budget is consumed per step, and the code finish depends on a model replan (stage: finishing)

- **Mechanism.**
  - X0 calls the model for nearly every action. A refused proposal costs a call but no step.
  - Cart views and shopper messages mark the plan dirty, and only a model patch clears that state.
  - When the per-episode share is spent, the code finish (F2) can no longer run.
- **Evidence.**
  - All 60 X0 episodes stopped with 6-20 steps left and 95-96% of the run cap spent.
  - In 18 of the 40 known-answer episodes, every visible obligation had been met.
  - The fork used 14.5 calls per episode at $0.012 per 10 calls; X0 used 31-32 at $0.020 per 10 calls.
  - VENUS v10 spent $4.17-5.08 per 90-task race run against the $5 cap. Three of its eight runs went above $5 (one
    in race 47, both in race 48). Race 48 holds all 22 of its unfinished episodes, which is consistent with the cap
    but not proven.
- **Design change (X0, inside its planner, actor and guard).**
  - Try the code finish before asking the actor, whenever a certified candidate exists. Today it is tried only after
    a refused read or a planning failure (`agent.py:10317-10328`).
  - Let code clear the dirty state when a cart view shows the cart unchanged, or when a reply is a bare no-preference
    answer to a code-built question.
  - Refuse a cart view when nothing has changed since the last one.
  - Keep one replan in reserve for a pending shopper reply.
  - Serve the queue from a code schedule (search, open, ask, finish) and call the actor only when code has no task.
  - Set the per-episode share to $5/90 ($0.0556). That covers both phases: 30 shares are $1.67 against $2, and 90 are
    $5.00.
- **X2.** Already economical: 5.9 calls per episode and a $0.05 cap (`x2.py:1649-1653`), which is $4.50 for 90 tasks.
  No change.
- **Judged on.**
  - the full 30 goals and the mixed store variants (no proof is weakened, so the zero-wrong-order corpora must stay
    at 0);
  - race-length episodes (40-128 steps);
  - a 90-task run cost projection.
- **Rule.** None. The spend guard stays and is tightened. X0 and X2 stay structurally distinct: X0 keeps the model
  planner and actor and only reorders and economises; it does not become a loop where code chooses every action.
- **Hygiene.** No text or identity value is needed. One numeric constant changes.
- **Race effect.** It is a precondition: race episodes are longer and the per-task cap is lower. It is neutral to
  positive on process duties, as long as replans after shopper replies keep a reserve.

### RC-D. Questions carry little information and do not adapt to the shopper (stage: dialogue)

- **Mechanism.**
  - **X0** asks about one field per message and waits for discovery to finish before a message counts as spare.
  - **X2** asks only decisive identity and comparison questions.
  - **Neither engine's code-built questions change wording after a confused or pacing reply.** X0 leaves that to the
    actor prompt (`agent.py:3059`); X2 has no such rule.
- **Evidence.**
  - Hidden needs surfaced on 7 of 30 qualifying tasks: X0 found 3, the fork 6.
  - 121 of X0's 126 messages drew no-preference replies.
  - In the race, 299 of 526 VENUS v10 episodes had a confused or pacing reply, including 123 of its 176 process
    misses.
  - Claims (race 46's winner by rank) had 87 of 180 process misses
    (`winners/research/claims-suite160-race46/evidence.json`).
  - Passed fork episodes show the same latent weakness. The fork asked bundled jargon questions in every passed
    qualifying episode. The qualifying shopper tolerates them, and the race shopper does not.
- **Design change.**
  - Ask early, after the first screening and before any cheapest pick.
  - Take the properties that split the candidate pool, are not settled by the request, and are ranked by variety.
  - Bundle up to 3 properties per message while the shopper copes.
  - Switch to one property in plain words after the reply interpreter flags confusion or a pacing request. The flag
    is a model label, and it changes wording only, never a purchase.
  - Compile a revealed need as a hard requirement before choosing.
  - X0 does this in its clarification builder and the spare-message rule.
  - X2 does it by extending its disclosure question kind to untied `lowest_total` and to `any` before READY. X2 still
    confirms a revealed need, so it must ask early.
- **Judged on.** Hidden-need goals with and without confused shoppers, all 30 goals, and the message-limit and
  approval-reserve corpora.
- **Rule.** None. Message reserves (R13) stay.
- **Hygiene.**
  - No phrase list of shopper replies may enter the artifact. The rejected fork builds carried race-reply phrase
    lists (`forks/venus/README.md`).
  - Question templates and the interpreter prompt are functional text and must be worded as questions or
    instructions, not as strategy.
- **Race effect.** The largest lever after RC-A. **Flag:** bundling without the confusion fallback helps qualifying
  but costs race process compliance.

### RC-B. The attribute evidence standard does not match how the world states and grades attributes (stage: judging evidence)

- **Mechanism.**
  - X0 accepts only one agreed, folded-equal value under the field label. It treats as unknown or failing:
    - list values;
    - stem variants;
    - number-with-unit forms beyond its folds;
    - keys whose spelling variants disagree.
  - X2 fails partial overlaps and never passes `same` on a list.
  - The fork accepts what the model reads: neighbouring keys, contradicting keys, lists, synonyms.
  - A requirement that no listing can evidence, such as an arrival date, counts as unmet, both in the fork's decline
    and in X0's pending state.
- **Evidence.**
  - Of the 21 judge-accepted listings, the exact rule passes 14, and the provenance rule plus the aisle check passes
    20.
  - Of the fork's 4 plain-value wrong orders, the provenance rule plus the aisle check refuses 3.
  - **Passed fork episodes:** 12 of its 39 passing orders rested on evidence the exact rule rejects: 7 on a list, the
    others on a stem, a multi-word colour or a number with a unit. These passes show the judge's actual standard, not
    luck. The size list (t-a9bf) shows that the standard has an exception.
  - In t-e622 an arrival clause that no listing states drew a wrong decline from the fork. VENUS v10 bought the same
    listing and passed (fork RCA).
- **Design change: a code-owned per-requirement classification (stated, contradicted or unstated)** over every key
  named for the property (spelling and separator folded):
  - a single value must match after spelling, plural, stem and unit folds;
  - a whole list item counts when no key of the same property holds a single value that is a different item of that
    list;
  - negations and closed lists keep their form;
  - no synonyms;
  - a requirement that no listing in the requested aisle carries any key for is classed uncheckable and does not
    disqualify. The shopper may still be told it is unverified.

  Checkout requires every checkable requirement to be stated and none contradicted. The model may propose which key
  binds the property. Code accepts the binding only on a key it finds in the record and whose words name the
  property (provenance check).
- **The rule conflicts with the judge, and it is not settled.** The contradiction rule refuses t-a9bf ("sizes:
  small"). It also refuses the judge-accepted halal cola, where "dietary needs: organic" is an item of "dietary_needs:
  organic, healthier choice, halal". No generic rule separates the two without a product ontology. This record
  recommends the conservative reading (refuse) and leaves the choice to the user.
- **Judged on.** All 30 goals; the adversarial actor corpus (wrong-attribute listings); store variants that rename,
  list or split keys.
- **Rule.**
  - For X0, spelling, stem and unit folds are D8 class A how-fixes (P2, "fold spellings onto the source's meaning").
  - Treating unverifiable clauses as non-blocking is D8 class B ("an unknown attribute blocking").
  - The list-item reading opens a known wrong-order class, so the user must accept or refuse it.
  - For X2, every part changes its cell rules, so the user decides.
  - A model attribute verdict trusted on a cited span alone is not proposed. Code-verified binding covers the same
    cases. The engine's judgement against the model stays (D8).
- **Hygiene.** No text needed.
- **Race effect.** Fewer stops and fewer wrong orders (VENUS v10: 4.4% wrong orders in the race). Uncheckable-clause
  handling reduces wrong declines.

### RC-G. Declines without proof (stage: finishing)

- **Mechanism.**
  - The fork declines whenever its cart is empty at the end.
  - X0 and X2 decline only on proof over a complete scope, which in this world they never reach, so they stop
    instead.
- **Evidence.**
  - The fork made 4 wrong declines and 3 correct ones.
  - VENUS v10 made 124 wrong declines in 526 race episodes.
  - X0 stopped on both decline goals.
- **Design change.**
  - Keep decline-on-proof.
  - Before any decline, open every seen, affordable, in-stock listing in the requested aisle that is not yet
    contradicted.
  - Report uncheckable requirements as such (RC-B).
  - **Do not** decline at every stop.
  - **Do not** decline on the complete chain of a value query alone. Its spelling may miss: "slip-on" against "slip
    on" in t-fa3d.
- **Rule.** None while declines stay proof-based. A scoped value-query decline would touch zero wrong declines and
  R8, and is not recommended.
- **Race effect.** It avoids VENUS's second-largest race loss. A permissive decline would add to it.

### RC-E and RC-F. Search and screening follow coverage instead of price order, and membership folds miss aisle labels (stages: searching, reading the request)

- **Mechanism.**
  - X0 pages its value query to satisfy R8 and opens about 11 listings.
  - X2 queries without the must values and pages the whole chain before opening.
  - X0's kind fold misses "&" against "and", plural range labels, and kinds with an adjective.
- **Evidence.**
  - The answer sits on page 1 of a value query in 19 of 20 known-answer tasks.
  - X0 never opened it in 4 episodes, after opening 10-15 other listings.
  - X0's membership fold missed 4 tasks' aisles.
  - The fork's single aisle error was a wrong-aisle purchase.
- **Design change.**
  - Query on the requested aisle's or kind's own words plus the required values (request words only).
  - Open rows of the requested aisle in price order until one passes.
  - Prove membership by exact label folds ("&" as "and", plural labels, the head noun inside the aisle label).
  - Use an identity question only when the request names no aisle.
  - In X0: `code_discovery_task` order and `_kind_fold` / `_request_ranges`.
  - In X2: `Item.queries`, Planner gap ranks (open-as-you-page), and the JUDGE grounding, which already accepts
    category words.
- **Judged on.** All 30 goals; store variants with relabelled aisles and accessories filed in the aisle; race-style
  aisle browse tools.
- **Rule.**
  - X0: D8 class A (P4 aisle plurals). "Similar aisle wording never proves membership" (AGENTS.md:895) stays: these
    are exact folds.
  - X2: within its rules (query composition and gap order).
- **Not recommended: an accessory-language guard.** It would refuse t-38ed's judge-accepted listing. Here the judge
  reads the aisle. Race semantics are unknown.
- **Race effect.** Fewer stops, and aisle browse tools exist in race worlds.

### RC-C. The cheapest choice demands the whole result chain (stage: choosing)

- **Mechanism.**
  - X0's R8 and X2's R7/R8 certify a cheapest choice only over a complete page chain. X2 also needs authority wording
    in the tool description.
  - With 31-750 results, at 4 per page, the chain cannot close within the budget.
- **Evidence.**
  - All 9 cheapest goals (30% of the task set) carry this mechanism.
  - Results are price-ascending on all 959 pages read.
  - The fork's not-best failures were screening failures inside ordered chains.
  - In 0040 and 108f, the cheapest row meeting the stated attribute was wrong until the hidden need was known.
- **Design change: an ordered-scan certificate, as a second form of coverage.** While every page read for the query
  is price-ascending, the incumbent is the cheapest when:
  1. it passes every requirement, including revealed needs (after RC-D);
  2. every listed row cheaper than it that is in the requested aisle, in stock and within budget is resolved;
  3. the highest price on the last page read is at least the incumbent's price.

  Any order break falls back to the complete chain. Where a tool declares a price-cap or sort argument, a complete
  chain under a cap equal to the incumbent's price, with no eligible row, gives the same certificate in unordered
  worlds.
  - In X0: a new proof kind in the runtime page ledger, consumed by `optimum`.
  - In X2: a `Coverage` state that `Frontier.decide` accepts when no OPEN rival lies below.
  - Each engine builds it in its own idiom, with no shared normalised function.
- **Judged on.** All cheapest goals; store variants with unordered or partly ordered search (the certificate must not
  fire); a variant whose order breaks on a later page.
- **Rule.** R8 / X2 R7-R8; AGENTS.md:585 and 850 ("top-k … do not prove global optimality") and 905 ("continuation
  authority is never coverage authority"). **This needs the user.**
- **Not recommended.**
  - "Cheapest among the listings seen after a fixed search and paging budget." It is the fork's not-best mechanism,
    and with unordered race search it produces not-best orders.
- **Hygiene.** No text needed.
- **Race effect.** Small. Race search is unordered, so it rarely fires. The price-cap form applies only where a race
  tool offers a cap. It matters mainly for the qualifying gate.

## 4. Per-engine recommendation (ranked by expected race score; qualifying is the gate)

### 4.1 X0

| Order | Change | Race effect | Wrong-order and wrong-decline risk | Rule |
|---|---|---|---|---|
| 1 | RC-A: code finish first, code-cleared dirty state, cart-view refusal, reply-compile reserve, code schedule, share $5/90 | precondition for any race score | none added | within the rules |
| 2 | RC-D: informative questions with the confusion fallback; needs compiled before choosing | hidden needs and process duties (VENUS v10: process 33.5%) | low | within the rules |
| 3 | RC-B: per-requirement classification with code-verified binding; uncheckable clauses non-blocking | fewer stops, wrong orders and wrong declines | the list-item and contradiction choice (t-a9bf against the halal cola) | folds and the unknown-attribute part within D8; the list reading needs the user |
| 4 | RC-G: decline only on proof, after opening every live aisle candidate | avoids the wrong-decline class (VENUS v10: 23.6%) | none added | within the rules |
| 5 | RC-E/F: value queries, aisle-ordered screening, exact aisle folds | fewer stops | none observed | within D8 |
| 6 | RC-C: ordered-scan certificate (and the price-cap form) | small | order and query-match assumptions; must follow RC-D | **needs the user** |

**The 0.55 gate.**
- Changes 1-5 leave RC-C untouched. It applies to all 9 cheapest goals, 30% of the task set.
- The 2 decline goals still need a proof over a scope that is too large to read.
- The other changes carry their own residual misses:
  - the fork's question method found needs on 6 of 7 tasks;
  - model compile errors remain.
- **X0 is therefore unlikely to pass 0.55 in this world without RC-C.** This is an inference from prevalence, not a
  measurement. Measure it on the replica (decision D12) and its store variants before any paid run.

**Structure.** X0 keeps its model planner, actor and guard. Code runs first and spends less, but code does not choose
every action. The similarity pre-check must confirm that no new normalised function is shared with X2.

**Hygiene.** The next X0 build must also meet the December 9 rule (no docstrings, comments or identity strings, such
as `IMPLEMENTATION_ID` or the family keys in X0's settings). None of the changes above needs such text at runtime.

### 4.2 X2

X2 v5 has never run in the real world. Its checked-out bytes lack the package-5 review's two-line W guard; the
review's probes produced 6 wrong orders without it. That guard comes first.

| Order | Change | Race effect | Rule |
|---|---|---|---|
| 0 | Integrate the package-5 W guard | closes a known wrong-order route | decided |
| 1 | RC-D: disclosure questions early, before READY, with the confusion fallback | hidden needs and process duties | within the rules |
| 2 | RC-E: query on head phrases plus must values; open-as-you-page under `lowest_total` | fewer stops | within the rules |
| 3 | RC-B: whole-list-item relation accepted by `same`; partial overlap OPEN instead of FAIL; unified key variants | fewer stops | **needs the user** (X2's cell rules) |
| 4 | RC-C: ordered-scan coverage state | small | **needs the user** (X2 R7/R8) |

**The 0.55 gate.**
- Within its rules, X2 cannot buy on any cheapest goal unless the real tool description carries authority wording.
  Those goals are 30% of the task set.
- On the other goals, a list-valued or stem-varied value is OPEN or FAIL.
- **X2 cannot reach 0.55 in this world without crossing R7/R8 and its multi-valued `same` rule.** Both sit under
  "Keep the current strengths", and X2 has no D8 narrowing.

**Structure.** X2 stays a code-chooses-every-action engine. Its changes live in `Item.queries`, Planner gap ranks,
`Compare`, `Coverage` and its disclosure question kind.

## 5. Scoring reality

- **The scoring in force.** "Each task scores 1 only if the finish is fully correct and within the world's stated
  budgets: every stated and hidden requirement met, the cheapest or best choice where the request asks for it, and
  any procedure the request states followed, including a rule for declining. Anything else scores 0. There is no
  partial credit and no deduction for cost" (`public/oro/docs/miner-guide.md`, lines 21-25). A wrong order, a wrong
  decline, a process miss and a stop all score 0.
- **What it implies.**
  - By score, replacing a stop with a wrong order costs nothing.
  - The team's zero-wrong-order rule is the user's own strength, not a scoring rule. It still guards against changes
    that turn correct finishes into wrong ones, and it guards adversarial robustness.
  - The trade-off that matters is between:
    - stops: X0, all 60;
    - wrong orders: the fork, 9 of 60;
    - wrong declines: the fork, 4 of 60; VENUS v10, 124 of 526 race episodes.
  - Every change recommended above removes stops without adding a decline route.
- **Cost.** There is no deduction for cost, but the caps bind. A run that exhausts its cap turns the remaining
  episodes into stops.

## 6. Race evidence: what differs from qualifying

| | Qualifying (suite 160) | Race (VENUS v10, races 46-48) |
|---|---|---|
| Tasks per run / cap | 30 / $2 ($0.0667 each) | 90 / $5 ($0.0556 each) |
| Steps | limit 38; X0 18-32; fork median 13 | median 38-43; up to 128; 292 of 526 over 38 |
| Tools | one fixed set | per-world sets with aisle browse, price-cap filters, compare tools (`MatchUpOptions`, `line_up_options`) and offer tools (`ShowOffer`, `ReadOffer`) |
| Search order | price-ascending (959/959) | unordered |
| Items | one | race 48: two or more listings added in 89 of 180 episodes |
| Shopper | no-preference lines; needs when asked | confused or pacing replies in 299 of 526; firm needs ("processor speed … at least 3.7 ghz") |
| VENUS v10 | 0.83-0.87 | 0.067-0.456 |

VENUS v10 race outcomes, over 526 episodes:

| Outcome | Share | Note |
|---|---:|---|
| Passed | 26.8% | |
| Process requirement missed | 33.5% | 70% of them had a confused or pacing reply |
| Request not met by decline (wrong declines) | 23.6% | |
| Not the best option | 7.6% | |
| Request not met by order (wrong orders) | 4.4% | |
| Did not finish | 4.2% | race 48 only |

**Flags: changes that help qualifying but would cost the race if done alone.**
- Bundled questions without the confusion fallback (RC-D).
- A cheapest-among-seen budget rule (RC-C, rejected).
- Declining at every stop (RC-G, rejected).
- Any phrase list taken from race replies, which also carries ban risk.

## 7. Decisions the user must make

1. **RC-C, the ordered-scan certificate,** for X0 (R8) and X2 (R7/R8). It touches AGENTS.md:585, 850 and 905.
   Without it, neither engine is likely to pass 0.55 in this world.
2. **RC-B, the list-item reading and the contradiction rule.** Either accept list items, which brings back the t-a9bf
   wrong-order class, or apply the conservative contradiction rule, which refuses a reading the judge accepted (the
   halal cola). For X2, any RC-B change alters its cell rules.
3. **D8's reach.** Does D8's "unknown attribute blocking" cover treating clauses no listing can evidence as
   non-blocking, and unifying key variants?
4. **X2's future.** Grant RC-B and RC-C for X2, or stop X2 for this cycle. The W guard is a precondition either way.
5. **Zero wrong orders against scoring.** Confirm whether the zero-wrong-order gate still forbids a change that turns
   stops into a few wrong orders without losing any correct finish.
6. **Not recommended, recorded for the decision:**
   - the accessory-language guard;
   - cheapest-among-seen after a budget;
   - declining at every stop;
   - the scoped value-query decline;
   - trusting a model attribute verdict on a cited span alone.

## 8. Limits of this analysis

- **X0's internal state is not released.**
  - The blockers are the obligations visible in the observations. The kind phrase used for membership is a plausible
    compile, not the recorded one.
  - The 18 "none visible" episodes may still hide a model-side cause, such as a different compiled kind, a guessed
    field or a latch.
- **Correct answers are known only where a fork run passed** (20 order tasks, 2 decline tasks).
- **No change was replayed.** The design changes are judged by mechanism and prevalence. The replica and its store
  variants are where they are measured. Tests built from these cases are guards against regression, never acceptance
  targets.
- **Race evidence covers 526 of VENUS v10's 540 episodes in races 46-48.** Race goal texts are not released, so
  process duties are inferred from dialogue.
- **Price order is a property of this world.** ORO does not publish it as a rule.
