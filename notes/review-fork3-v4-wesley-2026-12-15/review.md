# fork_3 v4: review (Wesley, December 15, 2026)

**Reviewed:** [`forks/fork_3/agent_v4.py`](../../forks/fork_3/agent_v4.py), 898,325 bytes, sha256
`cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed`, frozen in `36be20bae`. It is compared with v3:
`forks/fork_3/agent.py` at `9b48e488a`, 895,013 bytes, `58bf45d2…`.

**Read with:**
- the [v4 plan](../../forks/fork_3/update-plan-agent-v4-2026-12-15.md);
- the [build log](../../forks/fork_3/build-log-agent-v4.md), up to "After the freeze" (`e3206c363`);
- the [race-55 registration](../../forks/fork_3/analysis/race55/preregistration-race55-v4.md);
- the [staging note](../submissions/fork3-v4-ridge-hot1-2026-12-15/README.md);
- the [v5 draft](../../forks/fork_3/update-plan-agent-v5-draft-2026-12-15.md), which waits for this review.

**Labels:**
- **verified**: measured here; the output is linked.
- **supported**: by reading or in direction, not measured.
- **not verified**: open.

**How it was checked.** Nothing was paid and no model was called. The fork's functions ran offline in one of two ways:
- through its own fixtures' loader (`forks/fork_3/analysis/v3-build/guard_fixtures_v3.py`, `load`: a stub client);
- copied from the frozen bytes by syntax tree.

Before hand-over, a context-free cold read checked every claim against its evidence. What it found, and what changed,
is listed at the end.

The findings carry ids (W1-W6) for the assessment under AGENTS.md, "Review assessment".

## In brief

1. **v4 is v3 with A1, A2 and B, and nothing else.**
   - Against v3, seven units changed and two were added. Every module-level statement is the same.
   - A1 is in `finish`.
   - A2 is `cart_took`, used by `place_lines`, `fill_short_cart` and `cheaper_set`.
   - B is `_shuns_ok`, used by `states_needs` and `_v16_fit`. `_v16_fit` serves four paths: the end replan, the
     strict rescue, the mid-loop cart nudge and the budget rows.
   - Verified (section 1).
2. **The judges reproduce: v4 is level with v3 on the replica.**
   - 108 of 153, against v3's 107, v0's 110 and XING v2's 110.
   - v3 declined one basket while holding 3 lines; v4 declined none.
   - v4 has the most unjudged one-item orders (9). In 7 of them the listing states what its reading asked for.
   - Verified (section 2).
3. **A2 refuses only what the store refused, but misses refusals worded outside its failure words (W3).**
   - Races 50-54 hold 40,814 cart writes that add lines.
   - It refuses 5, each a real refusal.
   - It calls taken 4 refusals worded `problem_text`, `call_issue` and `issue_text`, each after a write with a
     malformed id.
   - A rule that needs positive evidence, and otherwise reads the cart once, catches all 4 and nothing else.
   - Verified (section 3).
4. **B is right for every exclusion fork_3's reading wrote. It is wrong for wordings its reading did not write but
   another reading did (W1).**
   - On the qualifying tasks' labelled orders, its fills are 11 correct of 14; v3 filled none.
   - On the replica catalogue, for the six plain exclusions the readings wrote ("not leather", "not black", …), it
     accepts:
     - every listing without the excluded thing (1,810);
     - none with it (593).
   - **Defect:** it reads the excluded phrase's words literally. With any of these, no field holds every word, and B
     accepts **every** listing that has the excluded thing (162 of 162 on the catalogue, five wordings):
     - an article ("not a multipack");
     - the property's own name repeated ("not plug type 2 pin");
     - a plural where the seller wrote the singular ("no laces" against "lace-up").
   - **Incidence:**
     - none in the 1,145 readings of fork_3 and its source;
     - 5 of the 41 exclusion requirements written in all the local readings (20,076), all from fork_2's runs.
   - The same mechanism would accept heeled shoes for "heel: no heel" (W2). No reading wrote that form: fork_3's
     reading writes absences as "laces: none", which B does not read.
   - **A content-word repair** removes the 162 false accepts and keeps v4's fills on the labels. Its catalogue result
     is partly true by construction (section 4.5).
5. **A1 is sound by reading.** It is new behaviour only where v3 ignored the gate's own answer. No judge run sent a
   gate prompt, and how often it acts in a race is unknown. Supported (section 5).
6. **v4 does not reach the two weaknesses the v3 analysis found.** These are the interview's reach and the cost of
   long-task turns.
   - The v4 plan rated the second "small: tasks of four items or more are a fifth of a race and pass about 1 in 10".
     Its source was my committed analysis ("small in a race", "little").
   - For races like 51-53 that is about right: about 1 run.
   - Race 54 was half long tasks. There, v0's failed declines on those tasks cost about 3 passes.
   - R4's worth depends on the mix, and the mix has moved toward long tasks (W4, section 6).
7. **I withdraw my recommendation "after a refused list, ask the next unasked pick" (W5).** The plan's count from my
   own data showed it wrong (section 7).
8. **No finding blocks v4's upload for race 55.**
   - Qualifying closes at 19:00 UTC today. The upload is the user's decision.
   - The replica puts v4 level with v0 and XING v2. Whether it is carried depends mostly on race 55's mix.
   - Two readings should be added or changed in the race-55 readout (W6, section 8).

## 1. Identity

**Verified** ([`scripts/unit_diff.py`](scripts/unit_diff.py), [`out/unit_diff_v3_v4.out`](out/unit_diff_v3_v4.out)).
Units are compared by the sha1 of their `ast.dump`, with the source diff of each changed unit. In all:
- 801 units in v3, 803 in v4: 7 changed, 2 added, none removed;
- the 514 module-level statements are identical.

| Change | Units | What it does |
|---|---|---|
| A1 | `Cairn.finish` (line 11544) | the order and end gates' answers are now used |
| A2 | `Cairn.cart_took` added (line 8787); `place_lines`, `fill_short_cart`, `cheaper_set` call it; `run_calls` passes on `cheaper_set`'s new "Not run yet" message | a cart write the store did not take is not noted as placed |
| B | `_shuns_ok` added (lines 1104-1112); `states_needs` (line 8758) and `_v16_fit` (line 1099) accept an exclusion it passes | "not black", "not leather" can be met by code |

**Who uses `_v16_fit`, and so B:**
- `_v21_end_plan` (line 855): the end replan;
- `_v16_rescue_plan` (line 1174): the strict rescue;
- `_v18_cart_nudge` (line 2064): the "[cart now]" line that tells the model which listing to cart, mid-loop;
- `_v22_budget_rows` (lines 4839, 4850): the budget rows.

`states_needs` is used by the wrap-up fill (`fill_short_cart`). Nothing else differs, and the C arm stayed out, as
JC decided.

## 2. The judges, reproduced

**Verified.** The count is the replica's seed-0 cells A-D (120 one-item pairs) and K2-K5 (33 baskets), counted as a
race counts them ([`out/replica_arms_s0_v4.out`](out/replica_arms_s0_v4.out), the v3 analysis's
`replica_arms.py`).

| Arm | One-item passed of 120 (judged) | Baskets complete (K2 / K3 / K4 / K5) | Goals correct of 129 | Total of 153 |
|---|---|---|---|---|
| XING v2 | 95 (117) | 15 (7 / 5 / 1 / 2) | 78 | 110 |
| v0 | 97 (117) | 13 (7 / 5 / 1 / 0) | 74 | 110 |
| v1 | 94 (117) | 11 (6 / 4 / 0 / 1) | 67 | 105 |
| v2 | 94 (113) | 17 (8 / 5 / 3 / 1) | 71 | 111 |
| v3 | 92 (114) | 15 (8 / 6 / 0 / 1) | 74 | 107 |
| **v4** | **94 (111)** | **14 (6 / 4 / 2 / 2)** | **76** | **108** |

- **The builder's J3 + J4 result stands:** 108 against 107. Every arm lies between 105 and 111, so the replica
  separates none of them.
- **Declined baskets.**
  - v3 declined one: K4, `t-b47de9595e+…`, holding 3 lines. That is the decline B was built for (build log, "The K4
    decline, replayed").
  - v4 declined none. It ordered that basket, but with a pair its own loop carted (p-15adabe81084, PU, labelled
    `request_not_met`), so the basket still failed. That is from my trace of the run.
  - In K5, v4 swapped to p-97eb98e713a9 and that goal passed.
- **v4 has the most unjudged one-item orders: 9, against v3's 6** ([`scripts/unjudged_orders.py`](scripts/unjudged_orders.py),
  [`out/unjudged_orders_v4.out`](out/unjudged_orders_v4.out)).
  - An unjudged order counts as failed for every arm.
  - In 5 of the 9 the ordered listing states every requirement the episode's reading wrote. Examples: "frame type:
    rimless"; "color: brown" with material "knits" for "not leather"; "table base: solid".
  - In 2 more it states their substance: "pack_type: large serve" for "large serve pack", and "closure: slip-on"
    for slip-on with no laces, buckles or straps.
  - In 2 it has no field for them.
  - So v4's one-item count may be understated a little. This does not change "level".

**JC.** I read its record and agree that C stays out by its rule. Its pacing cells refuse every list, which a race does
not, so JC does not settle C. JC2 in the v5 draft is the right next test. Its measure of hearing is "a reply states
the held-back value", not the replica's `hearing()`.

## 3. A2, the cart-write check

**Method.**
- `Cairn.cart_took` is copied by syntax tree from the frozen bytes.
- It is put to the recorded cart writes in the public bodies of races 50-54.
- It runs on a stand-in that holds only the listing ids seen before the write, and no tool schemas.

**What it does with an answer** (lines 8787-8806):
- it refuses on a failure key (`FAIL_KEY`, line 3619) or a lone false;
- otherwise it calls the write taken in three cases:
  - the write names no known listing;
  - every known written listing appears in the answer;
  - **the answer names no known listing at all**.

### 3.1 What it refuses is refused (verified)

**Writes that add lines:**
- one listing: 28,301;
- several: 12,513;
- 40,814 in all ([`scripts/positive_evidence.py`](scripts/positive_evidence.py),
  [`out/positive_evidence.out`](out/positive_evidence.out); single-listing writes in a stricter first pass,
  [`out/cart_took_on_races.out`](out/cart_took_on_races.out); several, [`out/cart_took_multi.out`](out/cart_took_multi.out)).

It refuses 5, and the store refused each:

| World | Write | Answer | Evidence |
|---|---|---|---|
| w-583a30c7 (2 runs) | `itemAdd` 3 of p-023700be0773, a second time | `{"failure_message": "LIMIT"}` | the first addition of the same line was taken |
| w-08976aa5 | `set_to_cart` 2 of p-8faf0b5dee2b, already held 2 | `{"failure": "BEYOND_CAP"}` | the next `my_items` lists p-8faf0b5dee2b × 2, as before |
| w-08976aa5 | `set_to_cart` 2 of p-5bf43eafec20, a second time | `{"failure": "BEYOND_CAP"}` | the first addition of the same line was taken |
| w-8e8aeb5759 | `hold_item` of several lines | `{"fault_text": "NO_SUCH_ID"}` | — |

### 3.2 W3: refusals it calls taken (verified; minor)

**Four answers it calls taken are refusals** ([`out/positive_evidence.out`](out/positive_evidence.out)). Each
followed a write with a malformed id, and each worded the failure with a key outside `FAIL_KEY`:

| Race, world | Write | Answer | What follows |
|---|---|---|---|
| 53, w-3c446946 | `set` of `p-032b1113cfde5` (13 hex digits) | `{"problem_text": "Product absent from catalog."}` | the next write, of a valid id, is echoed |
| 54, w-d79724be2b | `HoldToBasket` of several lines, one id `p-82759` | `{"call_issue": "E65"}` | the corrected write is `{"was_applied": true}` |
| 50, w-211220fc06 | `stashToCart`, one row's item "1" | `{"issue_text": "E77"}` | — |
| 50, w-211220fc06 | `stashToCart`, item "Green Tea Loose Leaf (Ratatalu, p-717d56218203)" | `{"issue_text": "E77"}` | `listBag` shows an empty basket |

**Root cause.**
- The check knows a failure only by its own words.
- It reads an answer that names no known listing as taken. These answers name none, because the write named
  nothing the store knew.
- A store words its failures freely. A word list can cover the failures seen so far, not the next store's.
- The same `FAIL_KEY` serves the agent's general failure reading (line 3624).

**A rule that does not depend on wording, checked on the same writes:**
- An answer is evidence that the write was taken when it holds a true flag (to three levels), or names every
  written listing.
- Anything else is unknown, and the agent reads the cart once before noting the line.

| Writes that add lines, races 50-54 | `cart_took` refuses | `cart_took` takes, the rule finds evidence | `cart_took` takes, the rule says unknown |
|---|---|---|---|
| one listing (28,301) | 4 | 28,294 | 3 (all refusals above) |
| several (12,513) | 1 | 12,511 | 1 (the refusal above) |

- The rule catches all four refusals and asks for no other cart read.
- Adding a word catches only the refusals worded with it. With "problem" added, the check refuses one more answer,
  that one, and nothing else changes ([`out/cart_took_on_races_problem.out`](out/cart_took_on_races_problem.out)).

**Weight.**
- 4 answers in 40,814, all after malformed ids.
- fork_3's code-made writes take ids from listings it has seen, while the loop's model writes its own. That the
  former cannot produce such ids is supported by reading, not measured.
- v3 had no check at all, so this is not a regression.

## 4. B, the exclusion test

### 4.1 What it does

`_shuns_ok(block, need)` (lines 1104-1112):
- It takes a requirement whose value starts with "not", "no", "without", "anything but" and the like. Limit words and
  broken limits answer None.
- It answers **True** when two things hold:
  - a field named for the property states a value;
  - no such field contains every word of the excluded phrase, as written.

`states_needs` and `_v16_fit` now accept a requirement it passes. v3 left every exclusion unmet by code. Through
`_v16_fit` this reaches four paths: the end replan, the strict rescue, the budget rows, and the mid-loop "[cart now]"
nudge. So B can act before the wrap-up, not only at it.

### 4.2 The plain exclusions: right (verified)

**The exclusions the readings wrote.** These are every answer to the request-reading prompt ("You prepare a shopping
task") in the local runs: 20,076 readings in 41 run folders
([`scripts/absence_musts.py`](scripts/absence_musts.py), part 1 of
[`out/absence_musts.out`](out/absence_musts.out), which lists each requirement's run folders).
- They hold 41 exclusion requirements on 26 tasks or baskets.
- **fork_3 and its source** wrote only four:
  - "material: not leather";
  - "color: not black";
  - "plug type: not 2 pin";
  - "sleeve length: not short".

  Those runs are f3v0-f3v4 with their smoke runs, JC, and XING v2's M0 runs: 1,145 readings.
- **fork_2's runs**, whose reading prompt starts the same way, also wrote:
  - "style: not casual" and "occasion: not casual";
  - the five wordings of section 4.3.
- I call an exclusion **plain** when its words are the excluded thing's own words, in the catalogue's number, with no
  article and no repeated property name.

**On the catalogue** ([`scripts/exclusion_wordings.py`](scripts/exclusion_wordings.py),
[`out/exclusion_wordings.out`](out/exclusion_wordings.out)):
- Every listing with a field named for the property was tested as `states_needs` tests it: 69 to 897 listings per
  property, of the catalogue's 2,750.
- Whether a listing has the excluded thing was judged leniently: the phrase's content words appear among one field's
  words, plurals taken as singular.

| Exclusion (task keys) | With the excluded thing: v4 accepts | Without it: v4 accepts |
|---|---|---|
| material: not leather (12) | 0 of 90 | 807 of 807 |
| color: not black (6) | 0 of 187 | 396 of 396 |
| plug type: not 2 pin (6) | 0 of 5 | 64 of 64 |
| sleeve length: not short (6) | 0 of 39 | 161 of 161 |
| style: not casual (4) | 0 of 144 | 323 of 323 |
| occasion: not casual (2) | 0 of 128 | 59 of 59 |

**On the qualifying tasks' labels** ([`scripts/exclusion_on_labels.py`](scripts/exclusion_on_labels.py),
[`out/exclusion_on_labels.out`](out/exclusion_on_labels.out)):
- These are the 5 tasks with "Cross off anything with …", read as v4's reading worded them in its judge runs.
- They have 36 listings that real episodes ordered alone. v4 fills 14, v3 none.

| Label of the listing | Listings | v4 fills |
|---|---|---|
| correct | 16 | 11 |
| not correct | 20 | 3 |

**The 3 wrong fills meet the exclusion, so B read it rightly:**
- two are "not the best option": p-ec356171d42d (plug "universal") and p-b2966827e541 (sleeves "long");
- p-996ed231ba7b ("long") fails something else in its task.

No code fill can see what decides these.

**Of the 5 correct listings v4 does not fill:**
- four, all on t-9dd842ad5e, fail "pattern: embroidery", as in v3;
- the fifth is p-97eb98e713a9, material "pu" and "pu leather", labelled correct in 18 real episodes. "Not leather"
  against "pu leather" is a matter of meaning that a word test cannot settle. v3 refused it too, so it stays with the
  model's judgment.

### 4.3 W1: the literal-words defect (verified mechanism)

**On the same catalogue test, the other five wordings the readings wrote:**

| Exclusion (task keys) | With the excluded thing: v4 accepts | What those listings say |
|---|---|---|
| pack type: not a multipack (1) | **105 of 105** | "multipack" |
| plug type: not plug type 2 pin (1) | **5 of 5** | "2 pin" |
| closure: no buckles (1) | **18 of 18** | "buckle", "one-line buckle" |
| closure: no laces (1) | **32 of 32** | "lace-up" |
| closure: no straps (1) | **2 of 2** | "adjustable strap" |

These values, read by eye, all state the excluded thing. That reading does not depend on my lenient rule.

**Root cause.** The design assumes that a field holding the excluded thing contains every word the reading used for
it. That is false in general:
- The reading is a model's paraphrase of the request. It adds articles, repeats the property's name, and names a
  category in the plural ("no laces").
- A field states the seller's words ("lace-up", "strap", "multipack").

A missing exact phrase is not a missing thing. Because the test accepts when the phrase is missing, every mismatch in
wording becomes a false accept. The error runs one way: toward ordering what the shopper excluded.

**Incidence:**
- In the 1,145 readings of fork_3 and its source: none.
- In fork_2's runs (folders `e1`, `e14`, `t2` of December 13): 5 of the 41 exclusion requirements.
- Race requests are not public, so how often a race brings such a wording to fork_3's reading is not known.

### 4.4 W2: absences (verified mechanism; not seen in the readings)

**The mechanism.** A requirement that asks for an absence names the property itself: "hood: no hood". Nothing is left
to look for except the property's own name, so B accepts any listing whose field does not repeat that word in the same
form.

**The test.** Each requirement was worded as the catalogue's own absence value
([`out/absence_musts.out`](out/absence_musts.out), part 2). The table counts listings whose field states something
other than the absence.

| Requirement | Such listings | v4 accepts | What v4 accepts |
|---|---|---|---|
| heel: no heel | 44 | 35 | heeled ("3 cm", "1 cm", "5 cm", "low-heeled"): 20, wrong; flats: 13, right; 2 others |
| hood: no hood | 5 | 4 | "hooded", "attached, drawstring", "drawstring", "attached, roomy" |
| pocket: no pocket | 20 | 8 | "side pockets", "kangaroo pockets", "hand pockets", "oversized", "hidden" |
| prescription: no prescription | 5 | 4 | "myopia" |

**No reading wrote this form.**
- Part 1's own marker flags one requirement as an absence: "plug type: not plug type 2 pin". It is a repeated
  property name (W1), not an absence.
- fork_3's reading writes absences as "laces: none", "buckles: none", "straps: none" (task t-fa3dff6e42,
  [`out/unjudged_orders_v4.out`](out/unjudged_orders_v4.out)). B does not read that form ("none" is not an
  exclusion word), so it stays unmet by code, as in v3.

### 4.5 A repair, checked offline

**The candidate** is in [`scripts/shuns_fix_check.py`](scripts/shuns_fix_check.py),
[`out/shuns_fix_check.out`](out/shuns_fix_check.out). It keeps `_shuns_ok`'s gate and changes one step: the
excluded phrase is reduced to its content words before the field test.
- Drop articles ("a", "an", "the", "any") and the property's own name.
- Put both sides through the fork's own singular rule (`_spelled`).
- When no content word is left, answer None. An absence then stays unmet by code, as in v3.

| Check | v4 | Candidate |
|---|---|---|
| The 11 wordings: listings with the excluded thing accepted (of 755) | 162 | 0 |
| The 11 wordings: listings without it accepted (of 2,557) | 2,557 | 2,557 |
| Heel / hood / pocket / prescription absences: other fields accepted | 35 / 4 / 8 / 4 | 0 / 0 / 0 / 0 |
| Qualifying labels: correct filled (of 16) / not correct filled (of 20) | 11 / 3 | **11 / 3** |

**What this shows, and what it does not:**
- **The first two rows are partly true by construction.** My lenient reading of "has the excluded thing" uses the
  same reduction as the candidate, so the candidate cannot disagree with it.
- **What does not depend on that reading:**
  - the 162 accepts it removes are, by eye, all presences (section 4.3);
  - it keeps every plain exclusion's result;
  - it fills the same labelled listings as v4.
- **It gives up the 13 flats** that v4 accepted rightly for "heel: no heel". v3 did not accept them either, so it
  loses nothing v3 had.
- **Two catalogue absence wordings it leaves as they are:**
  - "warranty: no warranty": 22 accepts, all by v3's own plain word match;
  - "warranty policy: no video no refund policy": a seller's policy phrase that no reading wrote.
- It is general: it depends on no world's words, only on how a phrase and a field are compared.
- It has not run in an episode. A build would carry it through the fixtures and the usual judges.

## 5. A1, the gates' answers (supported, by reading)

**What changed.**
- In v3, `finish` called `self.gate('order')` and `self.gate('end')` and ignored what they returned.
- `gate` (lines 8133-8197, unchanged) returns `(False, text)` in one case only. The gate's own action, telling the
  total or a process question, drew a shopper reply that changes the task (`told`) or asks to hold (`hold`), at line
  8155.
- In v4, `finish` uses that answer:
  - if another loop turn is available (`again`), it returns the text to the loop;
  - if not, it does not buy, and it skips the decline review and the strict rescue.

**Assessment.**
- This corrects an ignored return value: v3 bought the cart the shopper had just asked to change.
- The cost is a decline in the last-turn case, where v3's order would most likely have been wrong anyway.
- **No judge exercised it.** v4's judge runs (J3 + J4 and JC) sent no gate prompt at all: 0 calls contain the gate's
  "STEPS DUE NOW". I did not run its fixtures.
- How often a gate draws such a reply in a race is not measured.

## 6. What v4 leaves, and W4: the rating of R4

**v4 changes nothing of the interview.** C stayed out by JC, and the registration expects no change in R10. Race 54
measured the gap:

| Runs that heard every held-back property (of 106 facing one) | Share |
|---|---|
| fork_2 v18 | 47.2% |
| Hero | 45.3% |
| fork_3 v0 | 40.6% |
| XING v2 | 34.9% |

Only the XING family leads with a single property. See section 1.1 of the
[v3 analysis](../review-fork3-v3-wesley-2026-12-15/analysis.md).

**v4 changes nothing of the long-task turn cost either.** Long-task turns go out with no reasoning field, and the
provider then thinks at its default.

**W4, on the rating.** The v4 plan rated R4 "small: tasks of four items or more are a fifth of a race and pass about 1
in 10". Its source was my committed analysis, which called the race value "small in a race" (In brief, item 6) and
"little" (section 5). Read against race 54's bodies
([`race54_decline_cost.out`](../review-fork3-v3-wesley-2026-12-15/out/race54_decline_cost.out), now with the
long-task cost):

| Tasks of four items or more | Races 51-53 | Race 54 |
|---|---|---|
| Share of the race's tasks | 17%, 19%, 24% | 51% (46 of 90) |
| v0: runs declined (of 92), median steps left | — | 63, 47 |
| v0: what its failed declines there cost, at the other versions' pass rate on the same tasks | about 1 (race 54's figure scaled by the share; an estimate, v0 did not run then) | **about 3** (61 failed declines) |

- **About 3 is an upper bound for R4 in a race like 54.** Cheaper turns recover a decline only if the run would
  then pass.
- For races like 51-53, "small" was about right.
- **The share has risen in each of the last four races** (17, 19, 24, 51%). So the mix that decides R4's worth is
  moving its way. That is supported in direction only: one large step.
- The carry line is the anchor less one run, so even 1 to 3 runs matter.
- The proposed replay costs about $0.20 and decides whether R4 can enter at all. It is worth running early in v5.
- **My own error.** My working copy of the analysis cited "about 5 passes" as the long-task cost. That figure counts
  all 84 of v0's failed declines, at every task size. It is corrected there, with dated notes, and those corrections
  are in the working tree, **not yet committed**. The plan, which read the committed text, could not see any of this.

## 7. W5: a recommendation of mine, withdrawn

My v3 analysis recommended: "after a refused list ask the next unasked pick rather than the refused list's first".
The v4 plan checked it on my own race 51-53 data. When XING v2's list drew "one at a time", the held-back property
stood **first** in that list 34 times and later 23 times. Asking the next unasked pick would skip the likelier one.

My recommendation assumed the held-back property sits late in the list, and I had not checked that on the counts I
had. I withdraw it, and the plan was right to reject it. The analysis now marks it as withdrawn in both places
(uncommitted).

## 8. Race 55, and W6: two readings

**Upload.** v4 is staged (ridge/hot1) and not uploaded. Qualifying closes at 19:00 UTC on December 15. No finding here
blocks it:
- W1 and W2 need wordings that the reading of fork_3 and its source did not produce in 1,145 readings;
- W3 is 4 answers in 40,814, after malformed ids, where v3 had no check at all;
- the upload is the user's decision.

**What to expect (supported).**
- v4 is v0 with the guard repairs of v1-v3 and with A1, A2 and B. On the replica every one of these versions is level
  (105 to 111 of 153).
- v0 was 5 runs under race 54's anchor, and the carry line is the anchor less one run.
- XING v2 stood at +0.7, +12.6, +8.6 and −6.0 runs in races 51 to 54. A version at its level would have cleared the
  line in three of the four.
- Race 54 was the exception: 51% long baskets, which none of the line handles.
- So carry depends mostly on race 55's mix.

**W6, two readings for the readout.**
1. **Add one line to R1-R10:** v4 against XING v2 on tasks of four items or more, giving:
   - declines;
   - runs stopped by the validator;
   - the median of steps left at a decline;
   - the cost of the failed declines at the other versions' pass rate.

   This is the measure that showed the ceiling's cost in race 54, and the measure R4 would move.
2. **Read R9 ("orders after a refused cart write") from the cart, not from the answer's words.** A refusal is a write
   whose line no later cart answer holds. Read from the words, R9 misses the four refusals of section 3.2.

## 9. For the v5 plan

The order is by expected race effect per unit of work. Each item is for the builder to assess.

1. **B′, the content-word exclusion test (W1, W2).**
   - Small, and checked offline on the catalogue and the labels.
   - It needs no paid run of its own beyond the usual judges.
   - B now reaches the mid-loop cart nudge, so it is worth closing before B's race effect is read.
2. **R4's replay first, then R4 if the tool calls agree (W4).**
   - It is worth up to about 3 runs in a race like 54, and about 1 in a race like 51-53.
3. **JC2 for C, as drafted.**
   - The interview's reach remains the largest lever: in races 51-53, runs that heard every held-back property passed
     56%, runs that heard none 3%.
4. **A2's positive-evidence rule (W3).**
   - Trivial.
   - Checked on 40,814 race writes: it catches the four missed refusals and asks for no other cart read.
5. **The two readings of W6.**

## Corrections before hand-over

A context-free cold read checked this review against its evidence before I reported it. It confirmed:
- the diff, line numbers, sizes and hashes;
- the replica table;
- the A2 refusals;
- the B tables;
- the race-54 figures and the 34 / 23 count.

It found the following, each checked and corrected above:

| | What the cold read found | Now |
|---|---|---|
| a | v3's declined K4 basket was missed ("none for v4, as for v3") | section 2 |
| b | the cost of v0's declines (about 5) counted every task size, not the long tasks (about 3) | section 6, and the v3 analysis |
| c | A2 was tested on single-listing writes only. Writes of several listings hold one more real refusal and one more missed refusal, and two more missed refusals were found with the widened filter | section 3 |
| d | the repair's catalogue result is partly true by construction; it gives up 13 flats; two warranty wordings were dropped without comment | section 4.5 |
| e | `_v16_fit` also serves the end replan and the mid-loop cart nudge | sections 1 and 4.1 |
| f | "v4 near v0 because A1, A2 and B act on few runs" skipped v1-v3's changes; the replica result is the support | section 8 |
| g | smaller points: quotes made exact, the absence marker's one flag explained, the unfilled correct listings counted, the catalogue's tested sets stated, the gate-prompt count, and outputs linked for every "verified" | throughout |

## Files

**Scripts** (`scripts/`). Each states its usage in its docstring. Each runs with `python3 -I -B`, offline, with no
model. AGENT_V3 is `git show 9b48e488a:forks/fork_3/agent.py` written to a file.

| Script | Output (`out/`) | What it shows |
|---|---|---|
| `unit_diff.py` | `unit_diff_v3_v4.out` | v3 against v4, unit by unit, with source diffs |
| `cart_took_on_races.py` | `cart_took_on_races.out`, `cart_took_on_races_problem.out` | A2 on single-listing additions (strict filter), and with "problem" added |
| `cart_took_shapes.py` | `cart_took_shapes.out` | the answers A2 calls taken, by shape (single-listing additions) |
| `cart_took_multi.py` | `cart_took_multi.out` | A2 on writes of several listings |
| `positive_evidence.py` | `positive_evidence.out` | A2 against the positive-evidence rule on every write that adds lines |
| `exclusion_on_labels.py` | `exclusion_on_labels.out` | B's fills on the qualifying labels, v3 and v4 |
| `absence_musts.py` | `absence_musts.out` | the readings' exclusions with their run folders (part 1); absences on the catalogue (part 2) |
| `exclusion_wordings.py` | `exclusion_wordings.out` | the readings' exclusions on the catalogue, v3 and v4 |
| `shuns_fix_check.py` | `shuns_fix_check.out` | the candidate repair beside v4 |
| `unjudged_orders.py` | `unjudged_orders_v4.out` | v4's unjudged one-item orders, with the requirements read and the listing's fields |
| (the v3 analysis's `replica_arms.py`) | `replica_arms_s0_v4.out` | the judges' cells, counted as a race counts |

**Run data:**
- `/work/_tensor/oro/local-runs/wesley-2026-12-15/arms-s0` holds links to the seed-0 cells, v4's added from
  `anthony-2026-12-15/f3v4`.
- The race bodies are those harvested for races 50-54.
