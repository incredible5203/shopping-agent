# fork_2 phase 2, tested: what improvements above the source can deliver

**Written.** December 13, 2026, by Wesley's Claude session, on the user's instruction ("verify the effectiveness
of phase 2; the paid runs it needs are allowed"). Phase 2 is section 8.3 of
[the v17 review](../review-fork2-v17-wesley-2026-12-13/review_KevinClaude.md): after parity with the source, gain
3 to 4 runs a race over it on one-item tasks.

**For.** The user; Kevin's builder session; Anthony.

Every number comes from a script in [`scripts/`](scripts/) with its output in [`out/`](out/), or from the run
records named beside it. Statements are marked **MEASURED** or **INFERRED**.

## Verdict in brief

1. **Phase 2 as the review wrote it is not effective.** Its two items were the cheaper row left unread and the
   wrong decline. On the public bodies of twelve race worlds, the first is worth 1.5 runs a race to the source at
   most and 0.25 within reach of the rule the review had in mind. The second is worth 1.75 at most. Neither can
   carry 3 to 4 runs.
2. **The runs are in hearing.** A one-item run that hears its held-back property passes 69% of the time; one that
   does not, 16%. The source hears 73% of them. The loss has a mechanism the builder already established (one
   subject per message), and this study adds what it looks like over twelve worlds: two kinds of shopper, three
   rules that follow from the mechanism, and what each is worth.
3. **Every single improvement found is worth about one run a race or less** (section 5). The agents that hold the
   top five steadily are 3 to 4 runs above the source; that is the sum of several such pieces, not one mechanism.
   So phase 2 is a portfolio of small rules, each needing its own judge, and a race cannot confirm any one of them
   (one run is under the noise of a race).
4. **What a local paid test can and cannot verify.** It can show that a rule does what it is meant to do on the
   episodes it touches (section 6). It cannot show a gain of one run in 180: that would take thousands of paired
   episodes. The estimate of each rule's worth therefore comes from the race bodies, and the local test checks the
   mechanism.
5. **Paid tests today** (section 6), each a prototype on the control arm, paired on task and shopper seed:
   - **One property per message at a budget of two** gains 20 to 25 needs heard of 80 where the shopper refuses
     lists and loses 12 of 80 where it does not. It works as the race bodies say, and it is a bet on the kind of
     shopper.
   - **Asking again after "I did not follow"** gains nothing. **A list of eight in the last message** gains a
     little, inside the noise.
   - **The planner picking among the keys it has read, only** (H4) removes every question about a property the
     model named itself (121 of 1,440 questions in the control, none with the rule), and more held-back needs are
     heard: 65 to 76 of 128 over four runs against 59 on the control, 71 against 64 on v17. Passes: about two
     points up on the control over four runs, level on v17 (sections 3.5, 6.3).
   - **The model putting a misspelt key's name right** (S1), in its final form, doubles the hearing where keys are
     misspelt: 66 of 112 needs heard against 30 (z = +4.7), passes 48 of 98 against 26. On clean cells it respelt
     no key in 960 episodes, and over two runs it passes as many episodes as the planner rule alone, 671 against
     670 of 960 (sections 3.6, 6.4, 6.5).
   - **The guard's estimates** can be lowered without any gain, and not safely.
6. **The largest lever found today is not in the review's phase 2 at all: the cart judgment under the team's
   ceiling.** The source at its own spend limits passes 73.8% of one-item episodes on the replica and 67.7% under
   the ceiling, and neither v17 nor any arm of the chain wins the lost tasks back; v17's cheaper judgment is not
   shown the cheaper listings ([phase 1 plan, section 4.3](phase1-plan.md)). Prototypes of a judgment that reads
   those listings and stays under the ceiling win them back: 27 to 30 passes of 32 on the two tasks, against
   v17's 16 ([phase 1 plan, section 4.6.1](phase1-plan.md)).
7. **The API key's total limit of $100 was reached during the first run of the last two tests**, and the user
   raised it to $250 on the same evening. Both tests were then run again whole, in new folders; the figures here
   are from those runs. The cut-off runs are kept and are read by no report.

## 1. What was to be verified, and how

**The claim.** Two studies on the source's own path would yield two improvements worth 3 to 4 runs a race
together: (a) under a cheapest rule, the rows left unread at the finish; (b) declines made with a fitting listing
opened.

**The method**, in three steps:

1. **Size each mechanism on the race bodies** of races 49 to 52 (twelve worlds, 13 to 24 harvested agents a race).
   This gives how often the mechanism costs the source a run, and what a rule could recover at best.
2. **Find the root cause in the source's code and in local runs with full traces.** The control arm of
   [the phase 1 plan](phase1-plan.md) is the source under the team's spend guard; its failed episodes on the
   replica's race-like cells can be read call by call ([`scripts/episode_card.py`](scripts/episode_card.py)).
3. **Test a prototype where one is justified**, paired against the control arm on the episodes the rule touches.

Race request texts are not public, so no local run can use a race task; the replica of the qualifying world with
its store variants is the only executable ground.

## 2. The two items of the review

### 2.1 Cheaper rows left unread at the finish (MEASURED)

[`cheaper_unread.out`](out/cheaper_unread.out). One-item tasks, single-line orders, races 49 to 52.

- The rule is a cheapest rule in 331 of 374 "not the best option" failures (the accepted listing costs less than
  the pick).
- Where the accepted listing was lost, per agent and race:

| Group | Never shown | Shown, not opened | Opened, not carted | Carted, dropped |
|---|---|---|---|---|
| sasu_v8 | 3.00 | 1.50 | 0.25 | 0.00 |
| leaders | 3.95 | 0.58 | 0.37 | 0.26 |
| train | 3.00 | 0.67 | 1.33 | 1.00 |

- **The source's gap to the leaders is at "shown, not opened": 1.50 against 0.58.** That is the item the review
  named.
- **What a finish-time rule can reach.** In those failures the run had a median of 10.5 cheaper unread rows on
  screen, the accepted listing was the 3rd cheapest of them (median; up to the 34th), and 3.5 steps were left. A
  rule that opens the cheaper unread rows cheapest first while steps allow reaches 14 of 42 such failures; for
  `sasu_v8`, 1 of 6, which is **0.25 runs a race**.
- **A stricter rule is not possible.** Runs that passed the same tasks left a median of 1 to 3.5 cheaper rows
  unread, and 42% to 65% of them left more than their remaining steps could open. Passing runs do not read every
  cheaper row; they judge rows by their titles.
- The larger share is "never shown": 3 runs a race for everyone, the leaders included. The accepted listing never
  appeared in any reply of the run. Nobody in the field has an edge there.

**Verdict:** worth 1.5 runs a race at most; 0.25 by the rule proposed. Not a lever.

### 2.2 Declines with the accepted listing in hand (MEASURED)

[`decline_notes.out`](out/decline_notes.out). Declines on one-item tasks that some run passed by ordering, per
agent and race:

| Group | Never shown | Shown, not opened | Opened, not carted | Carted | All |
|---|---|---|---|---|---|
| sasu_v8 | 2.50 | 0.75 | 1.25 | 0.50 | 5.00 |
| leaders | 2.32 | 0.89 | 0.53 | 0.53 | 4.26 |
| train | 2.67 | 0.33 | 0.67 | 1.67 | 5.33 |

- With the accepted listing opened or carted: `sasu_v8` 1.75 a race, leaders 1.06. Several are on tasks that 44
  of 48 runs passed.
- **One root cause, seen in a local run with its trace** (control arm, cell A, `t-e622afe641`). The request says
  the item must "arrive before the 15th". The brief makes that a requirement. No listing record states a delivery
  date. The run hears the held-back neckline, finds and carts the accepted listing, and the cart check rejects it:
  "the records say nothing about delivery or arrival". The run searches on, finds nothing, and declines. Real
  episodes that ordered that listing passed. v17 does the same on the same task in the same cell. **A requirement
  no record of the store can state vetoes every cart.**
- How many of the race declines have this cause cannot be read from public data: the decline notes say only
  "nothing in the store meets all of your requirements".

**Verdict:** worth 1.75 runs a race at most. One cause is established and is general (section 5, D1); its share of
the 1.75 is unknown.

## 3. Hearing: where the runs are

### 3.1 What it is worth (MEASURED)

[`reveal_reask.out`](out/reveal_reask.out), part 5. One-item runs whose task holds back one property:

| Group | Passed when it was heard | Passed when it was not |
|---|---|---|
| sasu_v8 | 69% of 104 | 16% of 38 |
| leaders | 77% of 507 | 10% of 209 |
| train | 68% of 81 | 6% of 31 |

A property heard is worth 0.5 to 0.65 of a pass. The source hears 73% of them, the leaders 71%, `train` 72%. Of the
source's 27% unheard: 12% were never asked, 15% were asked and not heard
([`hearing_loss.out`](out/hearing_loss.out), part 3 of `reveal_reask.out`).

### 3.2 The mechanism, and what twelve worlds add to it

The builder established the mechanism on December 11, from the practice world's code (decision D44) and race 49
([agent_v2 plan](../../forks/fork_2/update-plan-agent-v2-2026-12-11.md), section 2.2): each shopper holds a list
of subjects, held-back properties and decoys; **a message is answered for one subject, the first listed one it
asks about**; a held-back property gets its reveal and is logged as asked; an order placed with one not asked is a
process miss, whatever was bought.

**MEASURED over races 49 to 52** ([`reveal_by_position.out`](out/reveal_by_position.out),
[`reply_kinds.out`](out/reply_kinds.out), [`reveal_reask.out`](out/reveal_reask.out)):

| How the held-back property was asked | Revealed | Range over the twelve worlds |
|---|---|---|
| Alone | 87% | 67% to 100% |
| First of two or three | 63% | 25% to 91% |
| Second or third of two or three | 42% | 19% to 51% (second or later) |
| In a list of four or more | 36% | |

- **Asking alone works in every world.** No other form does.
- **There are two kinds of shopper, and a world has one of them.**
  - **Pacing worlds** (7 of 12): a list gets "one at a time" in 41% to 64% of cases and nothing is revealed; a
    one-property question is revealed 76% to 100% of the time. All four worlds with a budget of two messages are of
    this kind. (fork_2's own reply classifier knows about half of the pacing wordings of these races; the counts
    here use wider patterns, `scripts/questions.py`.)
  - **Confusion worlds** (5 of 12): any message, alone or in a list, gets "I did not follow" in 12% to 31% of
    cases; lists are never paced.
- **Asked again alone, a missed property is revealed 90% of the time** (1,116 cases). The property was held back
  all along; the form of the question lost it.
- **The planner's first choice is the held-back property in 37% of the source's runs**, its second in 20%, its
  third in 9%; 12% are never asked.

### 3.3 What the source does with each kind of reply (MEASURED in its code and in the bodies)

The source asks in pairs, with three properties in its last message (`list_pair` 2, `list_last` 3). After a reply:

| Reply | The source's code (`Interview.settle`) | In the bodies: listed again / heard by the end of the run (`sasu_v8`) |
|---|---|---|
| "One at a time" | recognised by `HEAR` as `crowded`: lists are turned off and the first property is asked again alone | 58% / 53% |
| "I did not follow" | **no rule: the question counts as answered and every property it listed is settled** | 36% / 24% |
| "No preference" | every listed property of a short list is settled | 0% / 0% |

`HEAR` tells its reader to keep "did not follow" replies out of `crowded`, and nothing else takes them up.

### 3.4 What agents above the source do (MEASURED)

[`first_question_form.out`](out/first_question_form.out), part 5, and the question sizes per run:

- **With a budget of two, `Pinnacle`, `Star`, `ORO4` and `lumos` ask one property per message** (every one-item
  run of theirs is "1, 1"). The source, `emerald` and `train` ask "2, 3". On one-item tasks with a held-back
  property in those four worlds the single askers heard 67% to 76%, the source 61%, `emerald` 59%, `train` 57%.
- **With a budget of three, `MINATO` and `Curlew2` end with a list of eight** ("2, 3, 8"). They heard 69% and 70%
  on one-item tasks, the source 61%.
- `emerald` asks exactly as the source does, in every world; its edge is elsewhere.

### 3.5 Property names the planner writes itself (MEASURED)

[`out/plan_labels.out`](out/plan_labels.out), [`out/own_named_race.out`](out/own_named_race.out).

**What the prompt says.** The questions come from one model call, the plan (`PLAN`), which returns property names;
the code puts each name into a fixed sentence ("What … would you like for the …?"). No other prompt lets a model
name a property to ask about: the loop model is told it never messages the shopper and its call is refused, and
the model that carries out the request's own steps is told that "questions on a product's properties do not do a
step". `PLAN` has these sentences, the same in the source and in v17:

- "An unwritten preference may be on a property that no listed key names."
- For each story sentence that hints at a preference: "name the one property it points at … Name a hinted property
  by a listed key of that item when one fits the hint …; a property no listing of the item carries comes after the
  item's three most carried keys."

**What the code does with such a name.** It keeps any name of up to five words. A name that came with a hint is
never moved out of the first three places. The prompt's "after the three most carried keys" is not enforced.

**How often, and with what result.**

| | Names no key read carries | What came of them |
|---|---|---|
| Local matrix, control arm, 480 one-item episodes | 95 of 3,972 picks (2.4%), in 19% of episodes; 94 came with a hint; 83 of 91 such episodes had one in the first three places | 121 questions led by one: no reveal |
| Local matrix, v17, 480 episodes | 84 of 3,767 picks (2.2%), in 16% of episodes | 103 questions led by one: no reveal |
| Races 49 to 52, `sasu_v8` | 109 of 4,016 listed properties (2.7%), in 88 of 1,886 questions; 22 questions hold nothing else | on tasks with a held-back property, a question of two that holds one revealed 17% of the time, one that does not 31% |

- **Every held-back property known is on a key of the item's listings**: 331 of 331 in races 49 to 52 (named by
  a key shown in some run of the task), and all of the replica's. At its first message `sasu_v8` had already read
  the key of 96% of them.
- **The hint rule is worth keeping where it lands on a key.** In the control arm's first three picks on tasks
  with a held-back need, a pick that came with a hint and names a key read was the held-back property 26 times of
  77 (34%); a pick without a hint, 48 of 249 (19%); a name the model wrote itself, 0 of 83 over all tasks.
- **What it costs.** In the races, about 7 reveals in four races by the question (14 reveals in the 70 such
  questions on tasks with a held-back property, where questions of the same lengths without such a name would
  give 21), which is at most 0.9 runs a race; by the run it is less, because later questions make up for it
  (a held-back property was revealed in 64% of the runs that asked such a name and in 66% of the others). Between
  0.2 and 0.9 runs a race for the source. **INFERRED** from those two readings.

**The assumption that does not hold:** "an unwritten preference may be on a property that no listing names". The
shopper holds preferences on the properties the listings state, and answers to their names.

**Rule H4: the planner picks among the keys read, and nothing else.** A hint chooses the key it points at and
gives no pick when none fits. The code leaves a name that no key read carries out of the question order. Section
6.3 has the test. (The test arms are called `k1`, `k2` and `k3`; the letter has nothing to do with rule K1 of
section 5.)

### 3.6 Spelling: the shopper answers to its own name for a property (MEASURED, and a test cut short)

[`out/spelling_race.out`](out/spelling_race.out). All agents, races 49 to 52, questions on tasks with a known
held-back property, by how the question names it:

| The question names the held-back property | Asked alone: revealed | First of a list: revealed |
|---|---|---|
| by its own words | 88% of 1,855 | 64% of 4,423 |
| with words added ("collar type" for collar) | 74% of 100 | 36% of 201 |
| by some of its words ("packaging type" for pack type) | 17% of 217 | 18% of 755 |
| in another spelling ("parttype" for part type) | 0 of 1 | 0 of 1 |

- **The name matters.** The nearer the question is to the shopper's own name, the more often it is answered.
- **Listing keys do carry other spellings of one name**: in 116 of 360 race tasks some key differs from another
  only by a space, a swapped or missing letter, or a unit ("shoe closure type" and "shoe closuretype" in 53 tasks,
  "view finder" and "viewfinder", "heel height" and "heel hight", "model" and "modle", "output voltage" and
  "output voltage v"; 14 such pairs in all).
- **It is rare where it counts**: 2 of the 331 held-back properties have such a twin among the keys, and in four
  races the whole field asked a misspelt name twice. So the worth of a spelling rule in the races seen is close to
  nothing; what it buys is that a catalogue with misspelt keys does not cost the hearing.
- **A model can put a spelling right and code cannot tell which spelling is right**: "neckline" is the shopper's
  name where a key says "neck line", and "closure type" where a key says "closuretype". The constructed test of
  section 6.4 shows the model does it when told to, and not otherwise.
- **The same pattern shows in two other places today (INFERRED).** Class P, which reads records by code, loses in
  the cell where fact keys and values are spelt differently (7 wins, 19 losses) and nowhere else. v17's cart judge
  is shown only the listings its code has not ruled out, and misses the cheaper fit that the source's judge reads
  for itself ([phase 1 plan, section 4.3](phase1-plan.md)). In each case a reading by code stands where the model
  read before.

## 4. Other causes seen in local traces

Read from the control arm's failed episodes in the matrix of [the phase 1 plan](phase1-plan.md). Each is one or two
tasks; none is sized on race data.

- **The kind of a product is decided against the store's category.** On two cheapest-rule tasks the accepted
  listing is a jogger and a blouse that the store files under the requested kind's aisle ("Sweatshirts and
  Hoodies", "Sweaters and Cardigans"). The run opens it, reasons that a blouse is not a cardigan, and buys a dearer
  listing. In one episode the heavy cart check said the category decides and the run swapped to the accepted
  listing; a second check on the light model said the opposite and it swapped back. Both arms fail these tasks in
  the same way.
- **The heavy cart judge is refused by the spend guard.** In the control arm 23 of 80 cart judges ran on the light
  model because the guard's guess for the heavy call was too high (section 6.2). The swap-back above happened
  after such a refusal.
- **A record read differently when its facts are presented differently** (cell B, `fact_spellings`): a cola whose
  record real episodes passed is rejected as "organic, not halal". Every arm fails it there and passes it in
  cell A.

## 5. The portfolio: rules, what each rests on, and what each is worth

Sizes are for the source, in runs a race of 180, from the race bodies; each is an upper estimate with its
assumption stated. **INFERRED** unless marked.

| | Rule | The assumption of the source that does not hold | Holds in | Worth, runs a race |
|---|---|---|---|---|
| **H2** | A reply that says the shopper did not follow settles nothing; ask the same question once more | "every reply answers the question" | every world: the reply carries no information about the properties listed | about 0.5. Confusion worlds are 5 of 12; the source had 55 held-back properties first met by such a reply in four races and heard 24% of them by the end, against 53% after a pacing reply. Most were on several-item tasks, where one more property heard turns few runs |
| **H3** | The last message the budget allows lists as many properties as fit, not three | "a short list is safer" (true before the last message only) | every world where no pacing reply was seen in the episode | about 0.5. `MINATO` and `Curlew2` ("2, 3, 8") heard 69-70% on one-item tasks at a budget of three, the source 61% (MEASURED); they differ from the source in more than this |
| **H1** | With a budget of two, one property per message | "a list covers more" (true unless the list is refused) | pacing worlds only: 4 of 4 budget-two worlds so far, 7 of 12 worlds overall | about 0.8 where it holds: single askers heard 67-76% in the four budget-two worlds, the source 61% (MEASURED). **In a world with two messages and no pacing it loses**: the list covers five properties, two questions cover two |
| **D1** | A requirement that no record of the store states cannot be checked against records and does not make a listing unfit | "every requirement of the request can be read off a record" | every world | part of the 1.75 of section 2.2; share unknown |
| **K1** | The store's category decides the kind of a product when the request names a kind | "the title decides the kind" | to be shown: seen on two replica tasks, where the real verdicts follow the category | part of the "not the best option" failures with the accepted listing opened (0.25 to 1.3 a race across groups); share unknown |
| **A** | (the review's item) open the cheaper unread rows at the finish | | | 0.25 |
| **H4** | The planner picks among the keys it has read, and nothing else (section 3.5) | "an unwritten preference may be on a property that no listing names" | every world: all 331 known held-back properties are on a listing key | 0.2 to 0.9 |
| **S1** | The model writes a misspelt key's name in its proper spelling, and the question says that (section 3.6) | "a key's spelling is the property's name" | every world; it acts only where keys are misspelt | close to nothing in the races seen: 2 of 331 held-back properties have a spelling twin |
| **J1** | A cart judgment under the team's ceiling that reads the cheaper listings itself, and whose naming of a better listing is not undone by a second review on the light model ([phase 1 plan, 4.3 and 4.6.1](phase1-plan.md)) | for a fork under the ceiling: "a second review will settle it", and in v17 "the code may choose what the judge is shown" | wherever the rule is the cheapest and pages are unsorted | not a gain over the source, which has it at its own limits: it is what a fork under the ceiling is missing. On the replica 6 points of one-item passes for the source's design; prototypes win back the two tasks concerned (27 to 30 of 32 against v17's 16) with no episode above the ceiling. In races 50 to 52 `train` lost 2.3 runs a race as "not the best option" with the accepted listing opened or carted, the source 0.25 (section 2.1) |

- **H1 is the only one that leans on a regularity of the worlds seen**, and by the team's rule it cannot be built
  on that alone. What would make it sound is a way to know the shopper's kind before the first message. Some
  agents seem to have one: `XING` and `ghost-v2` led with one property in exactly one of race 52's three pacing
  worlds, not by budget. Race requests are not public, so the signal cannot be read here.
- **The source loses most to pacing, and no rule above removes that.** On its one-item tasks, 27% of held-back
  properties first met a pacing reply and 10% were never heard for it. The source already does the right thing
  after the reply (it asks alone, and 88% are then revealed); what it loses is the message. With lists refused
  41% to 64% of the time in 7 of 12 worlds, knowing the kind of shopper in advance is worth more than any rule
  here.
- **Added up**: H2, H3, D1, K1 and A are 2 to 3 runs a race if each works as sized, 3 to 4 with H1 where it
  holds, and H4 adds a part of a run. That is the size of the steady leaders' edge over the source, and it is made
  of at least five separate builds. J1 is not in the sum: it belongs to parity with the source, which is phase 1.

## 6. Paid tests

All on the replica of the qualifying world, paired against the control arm (the source's functions under the
team's spend guard) on the same tasks and shopper seeds. Run records are under
`/work/_tensor/oro/local-runs/wesley-2026-12-13/` (`h/` for 6.1, `e1/` for 6.2, `e2/` for 6.3 and the clean cells of 6.4, `t2/` for the misspelt-key condition); the reports are in `out/`.

### 6.1 The three hearing rules (MEASURED)

Prototypes on the control arm ([`arms/build_h.py`](arms/build_h.py)): h1 changes one function, h2 four functions
and the `HEAR` prompt, h3 one constant. The seven replica tasks with a held-back need (8 needs), four cells with a
budget of three and the same four with a budget of two: A the qualifying shopper; B a shopper confused by one
message in three, with unsorted pages; E a pacing shopper with text records and renamed tools; F both together.
1,526 episodes, no crash ([`hearing_prototypes.out`](out/hearing_prototypes.out)).

**h1, one property per message at a budget of two** (10 seeds: 80 needs and 70 episodes a cell and arm):

| Cell | Needs heard: control | Needs heard: h1 | Paired difference | Episodes passed: control → h1 |
|---|---|---|---|---|
| A, two messages (no pacing, no confusion) | 50 of 80 (62%) | 38 of 80 (48%) | **−12** (z = −2.2) | 38 → 37 |
| B, two messages (confusion) | 28 of 80 (35%) | 34 of 80 (42%) | +6 (z = +1.2) | 24 → 35 |
| E, two messages (pacing) | 12 of 80 (15%) | 37 of 80 (46%) | **+25** (z = +4.4) | 17 → 27 |
| F, two messages (pacing and confusion) | 2 of 80 (2%) | 22 of 80 (28%) | **+20** (z = +4.3) | 13 → 28 |

- **The rule does what the race bodies say it does**: a large gain where lists are refused, a loss where they are
  not. The sign by kind of shopper is as section 5 predicted.
- The replica's pacing shopper refuses every list; race shoppers refused 41% to 64% of them. So the gain in a race
  world of that kind is smaller than here. In the four budget-two worlds of the races the single askers heard 67%
  to 76% against the source's 61%.

**h2, ask again after "I did not follow"** (10 seeds in B and F, 4 in A and E):

| Cell | Control | h2 | Paired difference |
|---|---|---|---|
| B (confusion) | 45 of 80 (56%) | 42 of 80 (52%) | −3 (z = −0.6) |
| F (pacing and confusion) | 12 of 80 (15%) | 10 of 80 (12%) | −2 (z = −0.7) |
| A, E (no confusion) | 43 of 64 | 44 of 64 | +1 |

- **No gain.** The rule fired 134 times in 196 episodes and the needs heard did not rise. A difference under about
  8 points cannot be seen at this size, so a small gain is not excluded; the half run a race of section 5 is not
  supported by this test.
- Why it does not pay here: the question asked again is again a pair, the reply again goes to the first property
  the shopper holds, and the message it costs would have reached two or three new properties.

**h3, a list of eight in the last message** (10 seeds in A and B, 4 in E and F):

| Cell | Control | h3 | Paired difference |
|---|---|---|---|
| A | 66 of 80 (82%) | 68 of 80 (85%) | +2 (z = +0.5) |
| B | 45 of 80 (56%) | 50 of 80 (62%) | +5 (z = +0.9) |
| E, F (pacing) | 21 of 64 | 19 of 64 | −2 |

- **A small gain where lists are answered, inside the noise.** Nothing in pacing cells, where the source asks
  singly after the first refusal anyway.

### 6.2 The spend guard's estimates (MEASURED)

[`matrix_guard_ctl_seeds01.out`](out/matrix_guard_ctl_seeds01.out),
[`matrix_guard_v17_seeds01.out`](out/matrix_guard_v17_seeds01.out). The same guard with lower estimates
([`arms/build_gc.py`](arms/build_gc.py)), on the control arm and on v17, six cells, two seeds.

| | Control | Control, lower estimates | v17 | v17, lower estimates |
|---|---|---|---|---|
| One-item passes (240 episodes) | 68.3% | 68.3% | 73.8% | 72.5% |
| Cart judges on the heavy model / the light one | 57 / 23 | 62 / 10 | 75 / 0 | 82 / 0 |
| Three-goal baskets: plan on the heavy model | 11% | 100% | 0% | 100% |
| Three-goal baskets: goals correct of 54 | 28 | 32 | 40 | 38 |
| Two-goal baskets: goals correct of 52 | 32 | 29 | 40 | 39 |
| Episodes above the ceiling of $0.0377 | 0 | **2** (at $0.0416 and $0.0444) | 0 | 0 |

- **The estimates are high**: the guess for the heavy plan is about four times its cost, and for the cart judge
  a little over twice ([`call_costs.out`](out/call_costs.out): plan $0.0217 guessed against $0.0062 on average;
  judge $0.0272 against $0.0119). In the arms that keep the source's check prompt, 29%
  to 40% of the cart judges ran on the light model for that reason; v17's own check prompt is small enough that
  none did.
- **Lowering them bought nothing that can be measured**: no change in one-item passes for either arm, nothing in
  baskets beyond noise, although the heavy plan came back on every three-goal basket.
- **And the judge's estimate cannot be lowered safely.** A cart judge on the heavy model can think for 2,000
  tokens: one such call cost $0.0324, against my assumed $0.0085 of output. Two episodes of the control arm went
  over the ceiling. The plan call has a shorter tail (its largest cost in 2,602 calls is $0.0149).
- **So the guard's estimates are not where runs are lost.** The ceiling itself is another matter: the source at
  its own spend limits passes six points more of the one-item episodes than under the ceiling, through the second
  heavy judgment of a cart, which no estimate can make fit ([phase 1 plan, section 4.3](phase1-plan.md)).

### 6.3 The planner rule H4: keys read only (MEASURED)

[`out/paired_h4_s1_clean.out`](out/paired_h4_s1_clean.out),
[`out/matrix_ctl_k1_seeds0123.out`](out/matrix_ctl_k1_seeds0123.out),
[`out/matrix_v17_v17k1_seeds0123.out`](out/matrix_v17_v17k1_seeds0123.out). The rule of section 3.5 as an arm
([`arms/build_k.py`](arms/build_k.py), `k1`): four sentences of `PLAN` changed, and one check in
`Interview.lanes_in_order` that leaves a name no key read carries out of the question order. On the control arm
and on v17, cells A to D, four seeds: 480 episodes an arm, paired on cell, seed and task.

| | Control | Control with H4 | v17 | v17 with H4 |
|---|---|---|---|---|
| Questions led by a name no key read carries | 121 of 1,440 | **0** | 103 of 1,437 | **0** |
| Episodes with such a name in a question | 89 | 0 | 77 | 0 |
| Names the code had to leave out | | 0 | | 0 |
| Held-back needs heard of 128 | 59 | **71** | 64 | **71** |
| Episodes that heard more / fewer than their pair | | 18 / 6 | | 22 / 15 |
| The need's key in the first two places of the question order | 45 of 128 | 50 | | |
| Episodes passed of 480 | 325 (67.7%) | 342 (71.2%): 50 wins, 33 losses, z = +1.87 | 349 (72.7%) | 348 (72.5%): 41 wins, 42 losses |

The table is the first run of each arm; the arm on the control was run a second time (section 6.5).

- **The rule does what it is for.** With the changed prompt the model wrote no name of its own in any episode of
  any run; the code check never had to act.
- **More needs are heard, on both bases**: 12 and 7 more of 128. The place the question order gives the need's
  key moves up a little (mean place 3.20 to 2.98 on the control).
- **Passes: a small gain on the control, level on v17.** Four runs carry the rule on the control base (two of
  this arm and two of the arm of section 6.4): 342, 328, 326 and 345 passes of 480, against the control's 325. On
  the tasks with a held-back need: 62, 54, 59 and 66 of 112, against 51. Needs heard: 71, 65, 68 and 76 of 128,
  against 59. **Every run with the rule is above the control on hearing and on the tasks with a need**; on all
  tasks the mean gain is 2 points, which a single run cannot show (section 6.5).

### 6.4 Spelling by the model, S1 (MEASURED)

The user's point was that a model should put a spelling right; the instruction was to verify that before building
on it. The race bodies cannot show it: the field asked a misspelt name twice (section 3.6). So a condition was
built ([`scripts/run_typos.py`](scripts/run_typos.py)): in every record shown, the keys of a task's held-back
properties are misspelt the way race catalogues misspell keys ("pack type" as "packtype", "neckline" as
"neckilne"); the shopper, the verdicts and every other key are the replica's own.

**The rule, in the form tested** (`k3` of [`arms/build_k.py`](arms/build_k.py)): H4, and
- `PLAN` asks for the key's name "with an evident misspelling in the key put right";
- a name that spells exactly one key of the item differently stands for that key in the question order, and the
  question says the model's spelling (`lanes_in_order`, `question`, `ask_text`, `told_about`);
- "spells differently" is decided by one helper: the same letters once spaces are dropped, or two neighbouring
  letters swapped, or one letter added or left out. On the keys of the 360 race tasks it joins 14 pairs, each one
  property in two spellings. A first version that also allowed a changed letter joined "frame height" with "frame
  weight", and was dropped before any run.

**On misspelt keys** ([`out/typo_report_k3.out`](out/typo_report_k3.out),
[`out/typo_hearing_k3.out`](out/typo_hearing_k3.out)): the seven tasks with a held-back need, ten seeds of cell A
and four of cell B; 98 episodes and 112 needs an arm.

| Arm | Needs named by the misspelt key | by the proper name | Needs heard | Episodes passed |
|---|---|---|---|---|
| Control (the source's prompt) | 92 | 1 | 32 (29%) | 34 |
| H4, keys only (`k1`) | 85 | 3 | 30 (27%) | 26 |
| H4 and S1 (`k3`) | 50 | **48** | **66 (59%)** | **48** |

- **S1 against H4 alone, paired on cell, seed, task and need: 47 needs heard by S1 only, 11 by H4 only
  (z = +4.73)**; episodes passed by one arm only, 31 and 9. In the cell with a confused shopper as well: 8 and 2.
- **Without the instruction the model copies the misspelt key** (4 proper names in 224 needs): the prompt tells it
  to give "all of the key's words", and it does. A name asked properly was heard 44 times of 48; a need asked by
  the misspelt key only, 13 times of 44.
- **The model puts a swapped letter right more often than a missing space**: "network" 10 of 14, "neckline" and
  "maximum download speed" 8 of 14, "style" 7 of 14, "packaging type" 10 of 14, but "pack type" 4 of 28 and "table
  base" 1 of 14. All 38 respellings the code recorded were of a misspelt key into its proper name.
- **One fault remains in the form tested.** In 6 of 112 cases both spellings were asked, all on one task: when the
  code cannot tell which category belongs to the item, it skips the step that makes the model's spelling stand for
  the key, and the misspelt key comes back as a question of its own. The step should use the same keys the check
  of H4 uses in that case.

**On clean cells** (cells A to D, four seeds, 480 episodes; [`out/paired_h4_s1_clean.out`](out/paired_h4_s1_clean.out)):

| | Control | H4 (`k1`), first and second run | H4 and S1 (`k3`), first and second run |
|---|---|---|---|
| Keys said in another spelling | | | **0 in 960 episodes** |
| Held-back needs heard of 128 | 59 | 71, 65 | 68, 76 |
| The need's key in the first two places of the question order | 45 | 50 (first run) | 49 (first run) |
| Episodes passed of 480 | 325 | 342, 328 | 326, 345 |

- **No key that was spelt properly was respelt**, which was the risk ("neckline" into "neck line" would lose the
  answer).
- Plans and hearing are those of H4. In the first run its passes were 16 lower than H4's on the same pairs; in a
  second run of both arms they were 17 higher. Over both runs the arms are level, 671 passes against 670 of 960
  (section 6.5).

**Verdict on S1: verified where it is meant to act, and harmless on clean cells.** It can be built with H4, with
the fault above and the wording fault of section 6.5 fixed first.

### 6.5 The 16 passes between the two arms on the clean cells: chance (MEASURED)

[`out/gap_k3_k1.out`](out/gap_k3_k1.out), from [`scripts/gap_analysis.py`](scripts/gap_analysis.py).

**The question.** On the clean cells the arm with H4 and S1 (`k3`) passed 326 episodes of 480 and the arm with H4
alone (`k1`) 342. If the spelling rule cost three points where no key is misspelt, it should not be built: its
gain is confined to catalogues with misspelt keys.

**The answer: the difference was chance. Both arms were run a second time on the same cells, seeds and tasks, and
the difference came out the other way round, at the same size.**

| Same cell, seed and task | Pairs | H4 and S1 passed | H4 passed | Outcomes differ | Net |
|---|---|---|---|---|---|
| First run | 480 | 326 | 342 | 86 (18%) | −16 |
| Second run | 480 | 345 | 328 | 87 (18%) | **+17** |
| Both runs | 960 | 671 | 670 | | **+1** |

| The same arm, its second run against its first | Pairs | Passed | Outcomes differ | Net |
|---|---|---|---|---|
| H4 | 480 | 328 against 342 | 90 (19%) | −14 |
| H4 and S1 | 480 | 345 against 326 | 75 (16%) | +19 |

- **One arm differs from itself, between two runs, as much as the two arms differed from each other**: on 16% to
  19% of the pairs, and by 14 and 19 passes in the total. Nothing changes between two runs of one arm but the
  model's own sampling.
- **Over both runs the two arms are level**: 671 passes against 670 of 960. On the tasks without a held-back
  need, 546 against 554 of 736; on the tasks with one, 125 against 116 of 224.
- No key was respelt and no label was left out in the second run either: 960 clean episodes of the S1 arm, none.
- The second run is whole: 960 episodes, every model call answered, none above the ceiling. A first attempt at it
  was cut off by the account's credit after 205 episodes an arm and is not in these figures; on the 181 pairs that
  ran whole in it the arms passed 122 and 122.

**What the first run alone already showed** (the analysis made before the second run):

1. On clean cells the two arms take the same decisions in code: S1's code paths never act. One sentence of the
   plan prompt differs, and it moves the plan a little: the first two questions of two plans for the same cell and
   task have 63% of their labels in common between the arms, and 65% to 67% between two plans of one arm.
2. 13 of the 16 were on the 23 tasks without a held-back need, where the plan cannot reach the verdict: no value
   was taken from an answer in any of the 1,104 episodes of the three arms there, and no requirement was dropped
   after an answer in any episode.
3. On those tasks the control (274 passes of 368) sat between the two arms (280 and 267), with the same searches,
   steps and cost an episode in all three.
4. The 13 were spread over every stage at which an order can go wrong and over thirteen tasks, by one to four
   episodes each.
5. Three paths were looked at and ruled out: the guard (the S1 arm ran more heavy cart judgments, not fewer); a
   reply of "I do not mind" dropping the request's own requirement (the source's `take_changes`; it happened in no
   episode); and questions about a property the request already settles (45 episodes against 32 of 368, worth
   about one pass).

**What this says about every figure in these two documents.** Chance alone gives a standard deviation of 9 passes
for the difference of two arms over 480 pairs, and the two runs show it at work: −16 and +17 for one and the same
pair of arms. A difference under about 18 passes of 480 in a single run (3.7 points) is not a finding. The
statements here that rest on a single run are marked with their z values for that reason, and the ones this study
relies on are larger than that or rest on a mechanism seen in the traces.

**A fault of the H4 wording, found on the way.** With the changed prompt the plan model writes prose before the
JSON in a third of its replies (168 and 165 of 480 in the first run; 26 with the source's prompt): "The request
has nothing under ASK FIRST and no hinted-property sentences, so I rank the listed keys directly…". The reply is
still read, and the call costs $0.0062 against $0.0053. Under the ceiling the dearer plan leaves room for fewer
heavy cart judgments: 79 to 93 in 480 episodes over the four runs of the two arms, against the control's 112. It
is not what separated the two arms, which share it. It is a cost of both, and the build should remove it: the
added sentences invite an explanation where the prompt asks for "ONE JSON object and nothing else".

## 7. Verdict, and phase 2 as it should now read

**Is phase 2 effective?** Not as written. The two items it named are worth too little, and no single rule found
is worth more than about one run a race. What the evidence supports is narrower:

| Rule | Race bodies | Root cause in the source | Local paid test | Status |
|---|---|---|---|---|
| H1, one property per message at a budget of two | single askers heard 67-76% against 61% in the four budget-two worlds | a refused list costs half the budget | +25 and +20 needs of 80 where lists are refused; −12 of 80 where they are not | **works where the shopper paces; costs where it does not.** Needs either a way to know the shopper's kind, or the user's decision that the bet is acceptable |
| D1, an unverifiable requirement does not veto a cart | declines with the accepted listing in hand: 1.75 runs a race for the source | a requirement no record states is checked against records | seen in traces (one task, both arms); no prototype | **cause established, not sized; worth a prototype** |
| K1, the store's category decides the kind | "not the best option" with the accepted listing opened: 0.25 to 1.3 a race | the title is read against common sense | seen in traces (two tasks, both arms); no prototype | **cause seen, not sized; worth a prototype** |
| H4, the planner picks among the keys read only | 0.2 to 0.9 runs a race; all 331 held-back properties are on a key | the prompt allows a property no listing names, and the code keeps the name | such questions fall from 121 and 103 to none; needs heard 65 to 76 of 128 over four runs against 59, and 71 against 64 on v17; passes two points up on the control over four runs, level on v17 | **verified: does what it is for, hearing up, no loss; build it, with the wording fault of section 6.5 removed** |
| S1, spelling by the model | a misspelt name was asked twice in four races and never answered; 2 of 331 held-back properties have a spelling twin | the key's spelling is taken as the property's name | misspelt keys: needs heard 66 of 112 against 30 (z = +4.7), passes 48 of 98 against 26; clean cells: no key respelt in 960 episodes, passes level with H4's over two runs (671 against 670) | **verified where it acts and harmless elsewhere; two faults to fix; build it with H4** |
| H3, a wide last question | 69-70% against 61% for two agents that do it | a short list is kept even when nothing can be lost | +2 and +5 needs of 80, inside the noise | **small; keep as a candidate** |
| H2, ask again after "I did not follow" | 24% heard by the end after such a reply | the reply is read as an answer | −3 and −2 needs of 80 | **not supported** |
| A, open the cheaper unread rows at the finish | 0.25 runs a race | steps are gone by then | not tested | **dropped** |
| The guard's estimates | no measurable cost in races | estimates two to four times the cost | no gain; two ceiling breaches | **not a lever; the judge's estimate must stay** |

**Phase 2, restated.**

1. **First, outside phase 2: the cart judgment under the ceiling** (J1; [phase 1 plan](phase1-plan.md), sections
   4.6.1 and 5). It is the largest effect measured today, it is a parity item, and a prototype of it exists.
2. **Find out whether the shopper's kind can be known before the first message.** It is worth more than any rule
   here: lists are refused 41% to 64% of the time in 7 of 12 worlds, and the source loses a message to learn it.
   Two places to look, both free: the practice world's tasks (decision D44 allows reading them) for request
   sentences that announce how the shopper answers; and race 53's bodies, for agents that lead with one property in
   exactly the pacing worlds, as `XING` and `ghost-v2` did in one world of race 52.
3. **Prototype D1 and K1** as arms on the control, each with a cell that triggers it: requests with a requirement
   no record states (delivery, a use, a service), and cheapest-rule tasks whose accepted listing sits in the
   requested kind's aisle under another name. Judge each on the episodes it touches (70 or more a cell and arm),
   then on the whole matrix for harm.
4. **Build H4 and S1 together** (done as arms: [`arms/control_k3.py`](arms/control_k3.py) and the same on v17),
   with the fault of section 6.4 fixed (both spellings asked when the item's category is not resolved) and the
   wording fault of section 6.5 removed (prose before the JSON in a third of the plan replies).
5. **Decide H1** by point 2, or as a stated bet.
6. **Carry H3 along** with the next hearing test.

**What it adds up to (INFERRED).** If H1 holds where it applies and D1 and K1 work as their traces suggest, one
to two runs a race, with a part of a run from H4; not three to four. The steady leaders are three to four runs
above the source. The rest of that distance has to come from what the fork already does better than its source
(on the replica: baskets, 161 goals of 212 against 127) and from not losing what the source has (the cart
judgment), which is what [phase 1](phase1-plan.md) has to deliver.

## 8. Limits

- **The replica's shoppers are models.** Its pacing shopper refuses every list and its confused shopper every
  third message; race shoppers do less of both. The tests show the sign of a rule by kind of shopper, not its size
  in a race.
- **Hearing is tested on seven tasks and eight needs.** Ten seeds give 80 needs a cell and arm, which resolves
  about 15 points for one cell and 8 for all cells together.
- **Sizes in runs a race come from the race bodies** and rest on readings of public data: which properties a task
  holds back (the field's replies), which reply states a property, which reply is a stock reply.
- **A race cannot confirm any of these rules alone.** One run in 180 is under a race's noise of 2 to 4 runs.
- **Race request texts are not public.** Whether requests announce the shopper's manner cannot be read here, and
  how often a race request hints at a property no listing names can only be read from the questions asked.
- **D1 and K1 rest on single tasks of the qualifying world.** That the race judge treats an unstatable requirement
  and a category the same way is likely (the same generator), not shown.
- **Cut-off episodes are not in any figure.** The first run of the H4 and S1 tests met the key's total limit;
  both were run again whole after the limit was raised. A first attempt at the second run of section 6.5 met the
  end of the account's credit after 205 of 480 episodes an arm, and was run again whole on a new key. Reports read
  only episodes in which no model call was refused
  ([`scripts/paired_valid.py`](scripts/paired_valid.py), [`scripts/typo_report.py`](scripts/typo_report.py),
  [`scripts/gap_analysis.py`](scripts/gap_analysis.py)).
- **The misspelt-key condition is constructed.** It shows what the agent does when a key is misspelt and no
  properly spelt twin stands beside it; race catalogues mostly carry the twin.
