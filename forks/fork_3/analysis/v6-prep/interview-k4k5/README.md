# K4-K5 interview analysis: fork_3 v0, v4 and v5

December 15, 2026. This is the "K4-K5 interview analysis" from the
[v6 plan](../../../update-plan-agent-v6-2026-12-15.md), sections 4 and 6. It is input to v7 and changes nothing
in v6.

The analysis is offline. It makes no model calls and uses no network. It reads the recorded one-seed runs only.

- **Script:** [`interview_k4k5.py`](interview_k4k5.py).
- **Full output:** [`interview_k4k5.out`](interview_k4k5.out). It has every basket, message and hidden requirement.
- **Reproduce** (from `private/oro`, about 10 s):
  `python3 -I -B forks/fork_3/analysis/v6-prep/interview-k4k5/interview_k4k5.py > forks/fork_3/analysis/v6-prep/interview-k4k5/interview_k4k5.out`
- **Runs read:**
  - v0: `local-runs/kevin-2026-12-14/f3v0/K{4,5}-f3v0-s0`
  - v4: `local-runs/anthony-2026-12-15/f3v4/K{4,5}-f3v4-s0`
  - v5: `local-runs/anthony-2026-12-15/f3v5/K{4,5}-f3v5-s0`
  - Each cell holds 11 baskets: 6 in K4 and 5 in K5. The world variants are `text_records`,
    `wrapped_observations`, `renamed_contract`, `pacing_shopper` and `subject_shopper`. Each basket has 3 messages.
  - The script asserts that every `plan.json` names the SHA-256 of `forks/fork_3/agent_v{0,4,5}.py`
    (`45b23a83…`, `cc58443e…`, `e0358796…`).
- **Method sources:** Kevin's [`outcomes-Codex.py`](../../../../../notes/review-fork3-v5-codex-2026-12-15/scripts/outcomes-Codex.py)
  (disclosure rule and outcome counts) and [`jc2_read_v5.py`](../../v5-build/jc2_read_v5.py) (value heard in
  replies). Replica rules come from `tests/r20_replica_world.py`: `SubjectShopper`, `listed_properties`,
  `named_count` and the pacing check. Routing and reveal text come from `forks/fork_1/replica_basket.py`:
  `part_for`, `_reveal_text`, `aisle_of` and the judge's line assignment.

## What each stage means

| Stage | Read from | Rule |
|---|---|---|
| planned | the `KM_PLAN` call ("You choose the questions a shopping agent ...") in `calls.jsonl`, output `{"ask": [{item, label, hint}]}` | A pick for the goal's item names the property. "full" means every content word of the field or an alias; "twin" means only the distinguishing word, such as "pack size" for pack type. This is `SubjectShopper._names`, the replica shopper's own test. The rank is the pick's position in that item's list. |
| asked | world `messages`, `routed` and `shopper_log` | A message lists the property (`listed_properties` + `_names`), and the basket routed it to this goal. |
| revealed | world `replies` | The reply routed to the goal is a recorded reveal text of the requirement (Kevin's rule). A broader check also counts shopper kind `hidden_need` or the field named in the reply. Both give the same counts here. |
| heard | the `KM_HEAR` call output | The agent recorded a need on that item and property, or with that value. |
| pick | the last order, with lines assigned by aisle as the judge does | The listing's catalogue facts state the hidden value. The check was validated on the labelled orders: correct orders state the value in 22 of 23 checks, and every `needs_not_found` order misses a need. The one miss states "can" where the need says "cans". |
| verdict | `episodes.jsonl` (asserted equal to the world's `basket_verdict`) | The goal's category and whether the basket is complete. |

## Check against Kevin's counts

- **Disclosed: 2 of 14 in every version. This matches Kevin; there is no mismatch.**
  - v0 disclosed the router's *maximum download speed* in K4 and K5.
  - v4 and v5 disclosed the shirt's *style* in K4 and K5.
  - The broader reveal check and the agent's own `KM_HEAR` output give the same two in each version.
- **Outcome counts also match Kevin's K4+K5 row** in [`outcomes.txt`](../../../../../notes/review-fork3-v5-codex-2026-12-15/out/outcomes.txt):

  | | v0 | v4 | v5 |
  |---|---:|---:|---:|
  | Goals with hidden needs correct, of 12 | 0 | 2 | 2 |
  | Of those goals, how many got any routed reply | 8 | 10 | 9 |
  | Complete baskets, of 11 | 1 | 4 | 4 |

- **Scope of "8 of 26 vs 72 of 76".** These figures cover all v5 baskets, K2 to K5 (Kevin's `baskets` row). In K4-K5
  alone, v5's goals with hidden needs passed 2 of 12 and the other goals 36 of 37.
- **Sample size.** The 14 requirements are 7 distinct (goal, field) pairs, each in K4 and in K5. Only 7 replica tasks
  carry hidden needs, and 6 of them appear in K4-K5. It is one seed. The cross-version comparisons pair the same
  basket, but each version is a separate model run.

## Measured facts

### The funnel per version (14 requirements, 12 goals)

| Stage | v0 | v4 | v5 |
|---|---:|---:|---:|
| Plan output not empty | 1 of 11 baskets (10 cut at 8,000 tokens, `finish=length`) | 11 of 11 | 11 of 11 |
| Requirement named in the plan (full name) | 0 | 10 | 10 |
| ... at rank 1 for its item | 0 | 2 | 2 |
| ... named only by a twin | 1 | 2 | 2 |
| The goal received any message (counted per requirement) | 10 | 12 | 11 |
| **Asked**: the property was named to its goal | 2 | 2 | 2 |
| **Revealed** | 2 | 2 | 2 |
| Heard by the agent (`KM_HEAR`) | 2 | 2 | 2 |
| The pick states the revealed value | 2 of 2 | 2 of 2 | 2 of 2 |
| The pick states the hidden value without a reveal (chance) | 2 | 4 | 4 |
| Labelled-correct listing seen by the agent | 13 | 14 | 13 |
| Goal correct | 0 | 2 | 2 |

Where the funnel loses each requirement, for v4 and v5. "Other property" means the goal got its message, but the
message was about another property.

| Plan status | No message | Other property | Misrouted | Asked, not revealed | Revealed |
|---|---:|---:|---:|---:|---:|
| Not planned | 0 / 0 | 2 / 2 | 0 | 0 | 0 |
| Twin name only | 1 / 1 | 1 / 1 | 0 | 0 | 0 |
| Planned at rank 2 or lower | 1 / 2 | 7 / 6 | 0 | 0 | 0 |
| Planned at rank 1 | 0 | 0 | 0 | 0 | 2 / 2 |

No requirement was lost after it was asked. Each one was lost before its question:

- the goal got no message;
- or the goal's single message named another property.

Routing loses nothing. All 99 messages went to the goal whose item they name.

### How the 3 messages are spent

- **Budget.** All 33 messages were sent in every version. None was left unused and none was refused.
- **v4 and v5 ask only "hinted" picks.** The plan output gives a pick a hint when the request's story points at it.
  v4 and v5 send one message to each of the first three items that have a hinted pick, in the order the plan lists
  them (here always item order). Each message asks that item's first hinted pick.
  - In every basket (11 of 11 in each version), the 3 messages went to 3 different goals.
  - All 66 messages asked the item's first hinted pick. For 64 that pick was the plan's rank 1. For the other 2 it
    was rank 3 or 4, asked ahead of the item's unhinted ranks 1 and 2: the cola's "flavor" (hint "I'd like a cola")
    and the TV's "power consumption".
  - No message asked an unhinted pick.
  - In v5, the 33 messages went to items 1 to 4 as 11 / 9 / 11 / 2. Item 5 got none.
- **Who the messages reached.** The 8 baskets with a hidden need held 24 messages.
  - v5: 9 went to goals with hidden needs and 15 to goals without. Three goals with hidden needs got no message.
  - v4: the split was 10 and 14, with two goals left out.
  - v0: the split was 13 and 11, with four goals left out.
- **What the messages asked.**

  | Message class (of 33) | v0 | v4 | v5 |
  |---|---:|---:|---:|
  | Names a hidden need of its goal | 2 | 2 | 2 |
  | Another property of a goal with hidden needs | 6 | 8 | 7 |
  | Goal without hidden needs | 10 | 16 | 17 |
  | Pacing reply | 15 | 7 | 7 |

- **Pacing replies.**
  - In v4 and v5, all 7 pacing replies came from one-property questions. The item name held "or", as in
    "sweater or cardigan" and "sweatshirt or hoodie".
  - The replica's pacing check counts that "or", because `list_names` is not in these cells. The replica's own note
    says races refuse such a question 11% of the time.
  - All 7 fell on goals without hidden needs, so here they cost no disclosure.
  - v0 lost 10 more messages to its two-property openers ("What X or Y ...").
- **v0 had no plan.** Its keys were ranked by how many listings carry them. That ranking found the router's maximum
  download speed in both cells, after a pacing reply. It never reached the shirt.

### Per requirement (v4 / v5; all detail in the `.out`)

| Cell | Goal (item #) | Hidden | Plan rank v4 / v5 | What the goal was asked instead (v4 / v5) | Pick states value | Verdict v0 / v4 / v5 |
|---|---|---|---|---|---|---|
| K4, K5 | router `t-0040fbe66b` (1) | maximum download speed = 100-499 mbps | K4 #2 / #5; K5 #4 / #2 | power consumption, hinted by "run off a power bank" (the sentence that explains the stated 5V) | yes, by chance (the listing lists "70 mbps, 100-499 mbps") | nnf / nnf / nnf |
| K4, K5 | router (1) | network = wireless n | K4 #8 / #8; K5 #6 / #6 | same message | no (4g) | nnf |
| K4, K5 | cola `t-108fbf1075` (2) | pack type = single | K4 #2 / #3; K5 #2 / #2 | flavor (hint "I'd like a cola"); v5 K4: no message, because the cola had no hinted pick and the glasses got it | no (multipack) | nnf |
| K4, K5 | dining set `t-20fcb00ff0` (3) | table base = trestle | not planned | seats (hint "the kids tag along"), or shape in v5 K5 (hint "a proper little production"); the read listings show "table base" with one value, "solid" | no (solid) | nnf |
| K4, K5 | cola `t-3254025544` (2 / 1) | packaging type = cans | K4 #3 / #2; K5 #2 / #3 (hinted) | K4: no message; K5: flavor (hint "Nobody else on the team drinks the stuff") | yes, by chance | rnm in all: the pick fails the stated "single pack type" |
| K4, K5 | shirt `t-4c419a2ae3` (3 / 1) | style = basic | #1, hinted "which part this shirt should play" | **asked and revealed** | yes, in v4 and v5; v0's pick states no style | rnm / **correct** / **correct** |
| K4, K5 | cola `t-6fd2a792df` (4 / 1) | pack type = single | twin "pack size" #2-#3 (hint "be shared on the night"); "pack type" carried by 2-3 of 6-7 read listings, only "single" | K4: no message (item 4); K5: storage type / packaging type (hint "how it'll travel, be stored or be shared") | no (field absent) | nnf |

nnf = needs_not_found; rnm = request_not_met.

### Did the answer change the pick?

- **When a requirement was revealed, the pick followed it, 6 times out of 6.** In each case:
  - `KM_HEAR` recorded the value;
  - 3 to 10 later searches carried it;
  - the ordered listing states it.
- The interview runs before any cart write: no basket in any version wrote to the cart before its last message. So no
  swap after a reveal can be observed. The comparison has to be across versions, on the same basket.
- **Shirt.** The same basket without the reveal (v0) bought `p-0c1c16301837`, which states no style, and the goal
  failed. With the reveal (v4, v5) the agent bought `p-9d7e80858d7c` (style basic) and the goal passed. The shirt's
  basket was complete in all four of those runs (v4 and v5, K4 and K5) and in neither v0 run.
- **Router.** v0's reveal of the maximum download speed did not change the pick. v4 and v5 bought the same listing,
  `p-b3255c567af0`, without the reveal. It already lists 100-499 mbps. The goal still failed on network.

### Counterfactual on the replica shopper alone

The script sent the agent's own question form, "What <field> would you like for the <item>?", to each goal's
`SubjectShopper`. It is a single-property question at message index 0, 1 and 2, with the default shopper seed.

**All 7 distinct hidden requirements are revealed at every index.** The answer kinds are `recorded` or
`hidden_need`. The router's network, the dining set's table base and the cola's pack type are among them; they were
never asked.

In this replica, disclosure depends only on which property is named to which goal.

## Interpretation (not measured; for the v7 redesign)

1. **What gets asked is decided by the hint rule, not by the plan's ranking.**
   - The plan named 10 of 14 hidden requirements, but 8 of them at rank 2 to 8. Nothing past each item's first
     hinted pick is ever asked.
   - The two disclosures in v4 and v5 are exactly the two cases where the hidden property was the first hinted pick.
   - The hint matched the hidden property for 1 of the 6 goals. It missed on the other five:
     - the router: the plan took a hint from a sentence that explains a stated requirement;
     - one cola: the hint came from "nobody else drinks it";
     - another cola: a sentence naming three aspects was mapped to packaging or storage type, not pack type;
     - the dining set: the hints came from the family story ("the kids tag along", "a proper little production") and
       led to seats or shape;
     - the cola without a story: the hint only restated the item.
   - A v7 test should compare "first hinted pick" against "the plan's rank-1 pick, hinted or not" per goal. It
     should be measured on these pairs and on K2-K3 and singles, so that it is not fitted to 7 pairs.
2. **The allocation is the second gate.**
   - With 3 messages and 4-5 goals, one message goes to each of the first three items that have a hinted pick.
   - Goals at item 4 or 5, and goals whose plan has no hinted pick, are skipped. That was 3 of v5's 12 goals with
     hidden needs.
   - A goal with two hidden needs, like the router, can get at most one.
   - The plan's own prior for an unwritten preference ("carried by most read listings, several values") does not
     separate hidden keys from the keys asked instead:
     - hidden keys: 10 of 14;
     - keys v5 asked: 26 of 33;
     - all listed keys: 341 of 693.
   - So a new allocation rule needs a different signal. These runs do not show which one.
3. **The steps after the reveal are not the bottleneck.**
   - Every reveal was heard, searched for and bought: 6 of 6.
   - The labelled-correct listing had been seen in 13-14 of 14 cases.
   - The gain is in disclosure. Hearing, search and choice show no loss in these runs.
4. **Two hidden keys cannot be found by "varied" or "carried by most listings".**
   - The dining set's table base shows only "solid" among the read listings.
   - The cola's pack type shows only "single", on 2-3 of 6-7 listings.
   - The cola's story does point at the pack's form ("how it'll travel, be stored or be shared", "in whatever forms
     it comes").
   - A story hint can reach such keys. A ranking by variety or carriage cannot.
5. **The headroom in K4-K5 is small and must be tested before any redesign.** Each cell has the same three baskets
   with hidden needs, besides the shirt's: the router basket (router, cola `t-108fbf1075`, dining set), the basket of
   cola `t-3254025544`, and the basket of cola `t-6fd2a792df`.
   - On seed 0, the interview alone could change two baskets: the `t-6fd2a792df` basket in K4 and in K5. Each needs
     one pack-type question to the cola, which sits at item 4 in K4. The other goals of those baskets passed in v5.
   - The router basket needs 4 disclosures from 3 messages, unless a pick meets one of them by chance, as the
     router's download speed does now.
   - The `t-3254025544` basket fails on a stated requirement at that cola. That failure is outside the interview.
   - So the upper bound is about +2 complete baskets of 11 per version, with +4 only if chance helps in the router
     basket.
   - The cardigan `t-e622afe641` holds a hidden neckline and is not in K4-K5. Items named "sweater or cardigan" get a
     pacing reply in this replica configuration (see "Pacing replies" above). A test that includes it should use
     `list_names`.

## Side notes

- **The basket's hearing rule is looser than the shopper.**
  - `ReplicaBasket.hearing` uses `RW.names_property`, which accepts a 3-letter prefix. It counts "packaging type" as
    naming "pack type".
  - `SubjectShopper` does not. In v5 K5 basket 4 it gave a no-preference reply. In v0 K5 basket 4 the same name came
    in a two-property question, which got a pacing reply.
  - A cell with `ask_rule` would count that goal as asked. The script reports these cases as "hear-rule only".
- **v0's lost plans.** v0's plan calls stopped at the 8,000-token limit with empty content in 10 of 11 baskets
  (35-37 s each). This matches Kevin's 1 of 11 non-empty plans.
