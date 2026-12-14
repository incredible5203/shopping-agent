# Finding F4 of the v18 review: the root cause

**Written.** December 14, 2026, 17:33 to 18:06 UTC, by Wesley's Claude session, on the user's instruction
("Analyse the root cause of defect F4"). No paid call was made for it; every figure comes from recorded runs, the
fork's sources, the replica's code and the public bodies of races 49 to 53.

**For.** The user; Kevin's builder session, for the next fork_2 build and for the fork track's test tooling.

**What F4 is** ([the v18 review](review_KevinClaude.md), finding F4). On the replica's baskets of two and three
goals v18 heard 10 held-back needs of 64, against 68 of 128 on one-item cells. In races no run on a task of
several items passed without hearing every held-back property, and such tasks were most of race 53.

Statements are marked **MEASURED** or **INFERRED**. Scripts are in [`scripts/`](scripts/), outputs in
[`out/`](out/). A **point** is a held-back property; a **lane** is the agent's ordered list of names to ask for
one item.

## In brief

1. **The figure F4 reported is made by the measuring cell.** Every basket cell carries the pacing shopper, and it
   refuses every list and every question about an item whose own name holds "or". Under it the agent asks two
   names alone a basket, on two items, whatever the basket's size. A need is heard only when it is the first
   name of one of those two lanes. The source's functions hear as little there (13 of 64). I compared unlike
   cells.
2. **In races the fork hears on tasks of several items as the field does.** Race 53: v17 heard 46% of the known
   points, the field 40%, its source 38%. The gap the v17 review reported (41% against 49%) is not in race 53.
3. **The loss is real, common to every agent, and the largest of a race.** Half of all runs on tasks of several
   items end as process misses (race 53: the field 49%, v17 43%), and those tasks were 69 of 90.
4. **How the shopper answers on such a task (new).** A name it holds nothing on gets "I did not follow" (89% of
   one-name questions), where a one-item task gets "no preference" (94%). Where the shopper answers lists, a
   point of the item asked is revealed 96% of the time when named alone, and in a pair 92% in first place and 70%
   in second. Where it paces, 87% alone, and a pair is refused half the time.
5. **So a point's fate is set before any reply**: by which name leads each message, with two messages a task. A
   quarter of all messages lead with a point of the item they ask about (v17 19%, its source 25%, the leaders
   24%, XING 28%).
6. **No rule of the agent is at fault in F4.** The lane order is the planner's own order; the code moves nothing.
   On the replica the planner puts a need first in its lane in one case of five to eight, and its model does
   not change that.
7. **The fork's own loss on these tasks comes after the hearing.** Of v17's 31 runs that heard every known point
   in race 53 it declined 17 (55%; its source 38%, the leaders 20%): 9 early, 11 on tasks some agent passed,
   none with a whole cart. That is the subject of F3 and of change D.
8. **What follows** (section 7): four repairs for the test tooling; nothing to build in the agent from F4; one
   belief to drop (asking again after "did not follow"); one small measured effect (an item's name with "or" in a
   question); and new figures for a decision that is the user's (the form of a question at a budget of two).

## 1. What the basket cells measure (MEASURED)

[`scripts/basket_hearing.py`](scripts/basket_hearing.py) ([out](out/basket_hearing.out)) places every held-back
need of every episode at the first stage it did not pass. Four seeds, eight on K4 and K5; v18's runs are the
builder's exit judge.

| Cell | Shopper | v18: needs heard | The source's functions |
|---|---|---|---|
| A, one item | answers lists | 27 of 32 (84%) | 27 of 32 |
| B, one item | answers lists; one reply in three is confused | 19 of 32 (59%) | 18 of 32 |
| C, one item | paces | 14 of 32 (44%) | 11 of 32 |
| D, one item | paces; one reply in three is confused | 8 of 32 (25%) | 3 of 32 |
| K2, baskets of two | paces | 6 of 32 (19%) | 5 of 32 |
| K3, baskets of three | paces | 4 of 32 (12%) | 8 of 32 |
| K4, K5 | paces | 0 of 56; 8 of 56 | not run |

- **"68 of 128 against 10 of 64" sets cells that answer lists beside cells that do not.** The like comparison is
  cell C: 44% against 19% and 12%.
- **Every episode sends three messages, and on a basket under the pacing shopper they are always the same
  three**: a pair (refused), its first name alone, and the next item's first name alone. Two names are asked an
  episode.
- **So two items are reached, whatever the basket holds**: 104 of 104 parts on K2, 72 of 108 on K3, 96 of 192 on
  K4, 80 of 200 on K5, 32 of 96 on K6.
- **On one item the two names are the lane's first and second; on a basket they are two lanes' firsts.** A need is
  then heard only if it leads a lane: it led some message for 16% of the needs on K2 and 12% on K3, and the
  hearing there is 19% and 12%.
- **Where the needs went on K3** (v18): no message to the need's part 8, a message that did not name it 19, a
  refused list 1, heard 4.

**The replica paces more than a race does.** Its rule counts every comma and every "or" of the message
(`named_count`), so the item's own name is counted too.

| One-name questions | Replica, pacing cells (v18) | Races 49 to 53, worlds that pace |
|---|---|---|
| The item's name holds "or" or a comma | 161 of 177 refused (71 of 71 on baskets) | 11% refused (279 questions on a point) |
| The item's name is plain | 0 of 617 | 0% (952) |
| A pair | every one | half of those that lead with a point; 37% of all pairs |

- **Four item names carry it**: "sweatshirt or hoodie", "sweater or cardigan", "jam or marmalade", "multipacks or
  sharing bags". A need on such an item cannot be heard in a pacing cell.
- **A quarter of the one-name questions are lost to it** on the replica: 57 of 240 in cell C, 27 of 104 on K2.

**The basket has no price for hearing.** Its verdict goes by the order placed, part by part. A race fails an
order placed with a point unasked, whatever was bought (the phase 2 study, section 3.7). So a basket's goals do
not move with what was heard.

## 2. The planner's rank of a need, and every arm (MEASURED)

[`scripts/plan_rank.py`](scripts/plan_rank.py) ([out](out/plan_rank.out)) reads the plan event of each episode:
the planner's picks in its own order, and each lane as the code ordered it.

| Where the need stands | One item, v18 | Baskets, v18 | One item, the source's functions | Baskets, the source's functions |
|---|---|---|---|---|
| First of its lane | 20% | 14% | 12% | 12% |
| Second | 26% | 15% | 23% | 16% |
| Third | 20% | 27% | 23% | 6% |
| Fourth or later, or not ranked | 35% | 44% | 42% | 65% |
| Picked with a hint from the request | 23% | 15% | 23% | 6% |

v18's baskets are those of two to five goals (176 needs); the source's functions ran on two and three (64).

- **The lane order is the planner's order.** Over nine arms, 1,114 needs stood among the planner's first three
  picks for their item, and the lane has 1,113 of them in the same place. Of 836 others the code brought 10 into
  the first three. The code that could reorder a lane (the shelf lead, which needs 30 records read; the guard
  keys) decides nothing here.
- **A hint is found for nearly every item.** A basket with a need has 2.45 items; 1.2 to 1.3 of them hold a
  need; the planner gives a hinted pick to 1.9 to 2.2. Each joined request brings its own story sentences.
- **The plan's model does not change the rank.** On baskets of three the need was first in its lane in 5 of 32
  cases with the plan on the heavy model and in 0 of 32 on the light one; on baskets of four in 2 of 27 and 12
  of 56. Needs heard: 3 and 5 on three; none on four. Two arms with the same planner differ as much on baskets
  of two (2 and 5 of 32).
- **Every arm of the phase 1 chain hears the same on baskets**: the source's functions 13 of 64, the three arms
  between 6 to 11, v17 10, the reference 12, v18 10.

## 3. Races: the fork against the field (MEASURED)

[`scripts/race_item_hearing.py`](scripts/race_item_hearing.py) places every known point of every run on a task of
several items at the first stage it did not pass
([race 53](out/race53_item_hearing.out), [races 49 to 52](out/race49_52_item_hearing.out)). A point is known when
some reply revealed it in two runs; a point the whole field failed to hear is not seen.

| Race 53, tasks of several items | v17 (`train`) | `sasu_v8` | Leaders | Field |
|---|---|---|---|---|
| Known points, by run | 68 | 68 | 544 | 680 |
| Heard | 46% | 38% | 38% | 40% |
| Listed, and every such message refused or not followed | 15% | 19% | 24% | 17% |
| The item was asked, the point not listed | 28% | 31% | 22% | 27% |
| The item was not asked | 12% | 12% | 16% | 17% |
| Questions a run; items named, of 3.2 | 2.00; 1.67 | 1.99; 1.68 | 1.99; 1.60 | 2.00; 1.58 |
| First question: one name, two, three or more | 0%, 100%, 0% | 0%, 99%, 1% | 16%, 40%, 44% | 4%, 86%, 10% |

- **v17 heard as much as any group in race 53**, and more than its source (31 points against 26; not a
  difference 68 can carry).
- **The gap of the v17 review (its M4) belonged to an earlier form.** In races 49 to 52 the fork heard 42% of the
  known points and its source 50%. The versions that raced then led with one name in 66% of their first
  questions on these tasks and listed 1.5 names a message against the source's 2.1. In race 53 v17 asks as its
  source does (100% pairs against 99%).
- **Two questions a task in race 53**, in every group, for 3.2 items. The message budget is below the item count
  on 26 of the 36 three-item tasks and on all 22 larger ones, and runs sent two questions where it is three too.
- **No agent asks about two items in one message** to any effect: 188 such messages in five races, 131 refused,
  7 reveals.

## 4. The shopper on tasks of several items (MEASURED, races 49 to 53, 15 worlds)

[`scripts/race_shopper_several.py`](scripts/race_shopper_several.py) ([out](out/race49_53_shopper_several.out)).
Nine of the 15 worlds pace (a tenth or more of the replies to lists are pacing replies); every one of the six
worlds with a budget of two messages is among them.

**A name the shopper holds nothing on.**

| One-name question that names no point of the item asked | "I did not follow" | "No preference" | Refused for pace |
|---|---|---|---|
| One-item tasks (2,141 questions) | 0% | 94% | 2% |
| Tasks of several items (5,561) | 89% | 6% | 2% |

- **On a task of several items "I did not follow" is the shopper's "nothing held on that".** It says nothing
  about how the message was worded.
- **The reply belongs to the name**: of 284 names asked alone three times or more on such tasks, 264 were never
  followed and 20 always got "no preference"; none got both.
- **Neither reply says where the points are.** The item asked held a point in 51% of the questions that were not
  followed and in 50% of those answered "no preference".
- **In race 53 the first question of v17 was not followed in 83 of 138 runs**, refused for pace in 27, and
  revealed a point in 13. After "did not follow" it moves to another item (80% of the time), as its source does.

**A point of the item asked**, by its place in the message:

| | Worlds that do not pace (6) | Worlds that pace (9) |
|---|---|---|
| Alone | 96% revealed | 87% |
| A pair: first; second | 92%; 70% | 47%; 51% |
| A list of three: first; second; third | 94%; 54%; 38% | 27%; 20%; 23% |
| How often the list is refused: a pair; three names | never | half (with a point first); 72% |

- **Named alone, a point is heard.** The same one-name question was revealed in one run and not followed in
  another in 17 of 1,231 cases.
- **The form is a bet on the kind of shopper.** A pair beats one name where lists are answered (a second name at
  70%) and loses where they are refused (47% against 87% for the first). No form is better in both.
- **At a budget of two, in a world that paces, about one of v17's two messages is answered.** Its first message
  is a pair. Refused (half the time), the second message repeats its first name alone. Answered, the second
  message is a list of three for the next item, and that is refused 72% of the time. By these rates 1.1 of its
  two messages are answered; of two one-name questions, 1.9.

## 5. What decides a point's fate: the name that leads (MEASURED)

[`scripts/race_lead_hits.py`](scripts/race_lead_hits.py) ([race 53](out/race53_lead_hits.out),
[races 50 to 52](out/race50_52_lead_hits.out)): runs on tasks of several items with a known point.

| Race 53 | v17 | `sasu_v8` | Leaders | XING | Field |
|---|---|---|---|---|---|
| Messages on an item that holds a point | 54% | 54% | 55% | 57% | 54% |
| Messages whose first name is a point of that item | 19% | 25% | 24% | 28% | 23% |
| Messages that list one anywhere | 34% | 34% | 36% | 40% | 34% |
| Runs in which every known point led a message | 32% | 41% | 35% | 46% | 36% |
| Runs that heard every known point | 46% | 38% | 38% | 51% | 40% |
| Runs that passed | 10% | 13% | 16% | 26% | 17% |

- **A quarter of the messages lead with a point**, in every group and in races 50 to 52 as well (25%, 25%, 26%,
  XING 32%).
- **v17's first names hit less often than its source's (26 messages of 136 against 34 of 135) and it still
  heard more**: more of its points were revealed from a second place. Neither difference is beyond 68 runs.
- **INFERRED.** With two messages and one or two points on different items, a run hears everything when both
  leads are right or the list is answered and a second name is. That happens in a third to a half of the runs.

## 6. Where the fork's loss on these tasks is (MEASURED)

The same script, part 2, and [`scripts/heard_then_declined.py`](scripts/heard_then_declined.py)
([out](out/race53_heard_then_declined.out)).

| Race 53, tasks of several items | v17 | `sasu_v8` | Leaders | XING |
|---|---|---|---|---|
| All runs: passed; declined; process miss | 10%; 41%; 43% | 14%; 29%; 51% | 13%; 23%; 53% | 20%; 18%; 41% |
| Runs that heard every known point | 31 | 26 | 205 | 35 |
| Of them passed | 7 (23%) | 9 (35%) | 87 (42%) | 18 (51%) |
| Of them declined | 17 (55%) | 10 (38%) | 41 (20%) | 6 (17%) |
| Declined with under 70% of the step limit used | 9 | 0 | | 3 |
| Declined on a task some agent passed | 11 | 7 | | 1 |

- **v17 heard everything known in 31 runs and declined 17 of them**, never with a line for every item (12 short,
  5 empty).
- **Nine of those declines came early**, and none of its source's did. That is the ending F3 describes and
  change D was built for; race 54 reads it for v18.
- **In races 50 to 52** the fork passed 34% of the runs that heard everything and its source 43%, with like
  shares of declines (23% and 18%). The declines are race 53's and v17's.

## 7. Root cause, the assumptions that do not hold, and what follows

**The root cause of the figure** is in the measuring cell, not in the agent: a shopper that refuses every list,
that also refuses a one-name question about an item whose own name holds "or", and a basket verdict that does
not know the race's rule on asking.

**The root cause of the loss in races** is not a rule of this agent. A task of several items holds one or two
known points on different items; the shopper answers a message for its first name that is a point; there are two
or three messages; and a message that asks about the right item leads with its point 35% to 49% of the time (v17
35%, its source 46%, XING 49%). Every agent meets the same arithmetic, and v17 meets it as well as the field.

**The assumptions that do not hold.**

- **Mine, in the review**: "a basket cell measures hearing as a one-item cell does".
- **Mine, in the phase 2 study**: "a reply that the shopper did not follow reports a message it could not read".
  It named five "confusion worlds" by it and proposed to ask again (H2). On tasks of several items the reply
  means "nothing held on that name", in every world. The fork's plan prompt already says so; the test of H2
  found no gain (the study, section 6.1), and this is why.
- **The replica's**: "every 'or' of a message is another question"; "a basket is judged by its lines".
- **The agent's, shared with its source: none that F4 shows.** Its form bets that lists are answered. That holds
  in 6 of 15 worlds and fails in 9, among them all six with a budget of two messages.

**For the test tooling** (the builder's; stated, not changed):

| Repair | Why |
|---|---|
| Count the names of the list, not the "or" of the item's own name | a race refuses such a one-name question 11% of the time; the replica every time, on four item names |
| A basket cell whose shopper answers lists, and a pacing cell that refuses a pair half the time | 6 of 15 worlds do not pace; where one does, half the pairs are answered |
| The race's rule in the basket verdict: an order with a point unasked fails | without it hearing has no price on baskets |
| "I did not follow" for a name with nothing held, on baskets | what the race's shopper says there (89%) |
| Report "led a message" beside "heard" | under a pacing shopper they are the same number |

**For the agent.**

1. **Nothing to build from F4.** No rule misfires; no comparison shows the fork below its source or the field.
2. **H2 is dropped, with its cause** (above).
3. **A candidate, small: name the item in a question without "or" or a comma.**
   - MEASURED: one-name questions on a point are refused for pace 11% of the time with such a name and never
     with a plain one. 279 of 1,231 such questions carried one, so 2% to 3% of them are lost.
   - Not measured: whether the shopper knows the item by one of its two names.
4. **The form at a budget of two is the user's open decision (H1 of the phase 2 study), with new figures.**
   - Every world with a budget of two paces: six of six over five races. Of the nine other worlds three pace.
   - In such a world about one of v17's two messages is answered; two one-name questions would both be, each
     revealing a point it names 87% of the time.
   - Where lists are answered the pair is the better form: a second name at 70%.
   - It leans on a regularity of the worlds seen, and the team's rule does not allow that alone. The replica
     cannot judge it: its shopper paces every list, so it would favour the change by construction.
   - 48 of race 53's 69 tasks of several items had a budget of two.
5. **Where runs are within reach now** is section 6: what the agent does after it has heard everything. That is
   F3 and change D, and race 54 reads it.

**Reading race 54 for this.** [`scripts/build_race_runs.py`](scripts/build_race_runs.py) makes the run records
of a harvested race, and `race_lead_hits.py` and `heard_then_declined.py` then give v18's figures beside v17's:
points heard, and the runs that heard everything known and were then declined (v17: 17 of 31, 9 of them early).
These are descriptive readings beside the registered readout of change D; they carry no threshold.

## 8. Limits

- **A point is known only when two runs heard it.** A point no agent found is invisible, so "heard 46% of the
  known points" overstates hearing for everyone alike. On tasks with no known point, half the field's runs in
  race 53 still ended as process misses (52%), which says such points exist.
- **Race request texts are not public.** How a request points at its points, and whether it says how it wants to
  be asked, cannot be read.
- **Kinds of reply are told by wording.** fork_2's classifier, the phase 2 patterns, and patterns written here
  from the 62 recurring texts the first two left unlabelled ([`scripts/replykind.py`](scripts/replykind.py)).
  Under 1% of the replies stay unlabelled.
- **A point's item is the item most often named when it was revealed.** Two items with shared words can be taken
  for one.
- **The fork's figures in race 53 are 138 runs, 68 of them on tasks with a known point.** Differences of five
  points between the fork and its source are within chance. Earlier races ran earlier versions.
- **The replica's figures are four seeds on 30 real one-item tasks and their joins.**
- **Nothing here was tested by a paid run.**

## Appendix: scripts and outputs

| Script | Output | What it gives |
|---|---|---|
| [`scripts/basket_hearing.py`](scripts/basket_hearing.py) | [`out/basket_hearing.out`](out/basket_hearing.out) | replica: each need's stage by cell and arm; messages and parts reached; the need's place in the first message to its part |
| [`scripts/plan_rank.py`](scripts/plan_rank.py) | [`out/plan_rank.out`](out/plan_rank.out) | replica: the need's rank among the planner's picks and in the lane; hints by item |
| [`scripts/build_race_runs.py`](scripts/build_race_runs.py) | `runs53.pkl` in `/work/_tensor/oro/local-runs/wesley-2026-12-13/racecache53/` | per-run records of a harvested race, by fork_2's reader |
| [`scripts/race_item_hearing.py`](scripts/race_item_hearing.py) | [`out/race53_item_hearing.out`](out/race53_item_hearing.out), [`out/race49_52_item_hearing.out`](out/race49_52_item_hearing.out) | races: each known point's stage by group and size of task; questions and items named; the first question |
| [`scripts/race_shopper_several.py`](scripts/race_shopper_several.py), [`scripts/replykind.py`](scripts/replykind.py) | [`out/race49_53_shopper_several.out`](out/race49_53_shopper_several.out) | races: what the shopper replies, by shape of task, what the question names, place in the list and kind of world |
| [`scripts/race_lead_hits.py`](scripts/race_lead_hits.py) | [`out/race53_lead_hits.out`](out/race53_lead_hits.out), [`out/race50_52_lead_hits.out`](out/race50_52_lead_hits.out) | races: messages that lead with a point; how runs end by what they heard; every agent |
| [`scripts/heard_then_declined.py`](scripts/heard_then_declined.py) | [`out/race53_heard_then_declined.out`](out/race53_heard_then_declined.out) | race 53: the declines of runs that heard every known point |
