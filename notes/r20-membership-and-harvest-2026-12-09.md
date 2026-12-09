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
