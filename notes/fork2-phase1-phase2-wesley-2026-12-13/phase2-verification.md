# fork_2 phase 2, tested: what improvements above the source can deliver

**Written.** December 13, 2026, by Wesley's Claude session, on the user's instruction ("verify the effectiveness
of phase 2; the paid runs it needs are allowed"). Phase 2 is section 8.3 of
[the v17 review](../review-fork2-v17-wesley-2026-12-13/review_KevinClaude.md): after parity with the source, gain
3 to 4 runs a race over it on one-item tasks.
Sections 6.5, 6.6 and 3.7 were added on December 14, on the user's three questions about the test of section 6.4
and what it showed on the way.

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
     heard: 63 to 76 of 128 over six runs against 59 on the control, 71 against 64 on v17. Passes: about two
     points up on the control over six runs, level on v17 (sections 3.5, 6.3).
   - **The model putting a misspelt key's name right** (S1), as first tested, doubles the hearing where keys are
     misspelt: 66 of 112 needs heard against 30 (z = +4.7), passes 48 of 98 against 26. On clean cells it respelt
     no key in 960 episodes, and over two runs it passes as many episodes as the planner rule alone, 671 against
     670 of 960 (sections 3.6, 6.4, 6.5).
   - **A fault of the plan prompt, found on the way and repaired, and the form to build** (section 6.6, December
     14). The plan model wrote its working before the JSON in 35% of its replies under H4, in 17% under v17's own
     prompt and in 5% under the source's. One sentence where the reply is asked for brings that to 1% or less and
     the plan call from $0.0062 to $0.0051. That sentence alone halved the spelling rule's effect, so the final
     form gives the spelling a field of its own in the plan reply. With it, on misspelt keys, 91 of 112 needs are
     heard and 60 of 98 episodes passed on the control base (the first form: 66 and 48), and on v17 71 against 28
     and 58 against 29 (z = +4.6). On clean cells its passes and hearing are inside the range of the other runs
     with H4, and on the keys of 360 race tasks it would respell three run-together keys and none of the 316 keys
     that carry a held-back property's own name.
   - **Asking again about a need already answered** (section 3.7, December 14; no paid run). Seen on the replica,
     where one task has two keys for one property and the shopper gives the old answer to the second key every
     time. In the races the shopper restates an answered property in 18% of the questions led by a name that
     shares its words, and the source lost 2 properties to it in four races: at most 0.15 runs a race, and no
     sound test tells such a name from a property worth asking. **No rule follows.** A neighbouring fault of the
     code is worth about 0.3 runs a race: after a pair whose first name is answered, the second name is marked
     done and never asked again (candidate H5). Two things for the local judge came out of the same count: in the
     races a run on a task with two or more held-back properties passes only when it hears them all (0 of 1,842
     otherwise), and the replica passes 57% of the episodes that heard one of two.
   - **The guard's estimates** can be lowered without any gain, and not safely.
6. **The largest lever found today is not in the review's phase 2 at all: the cart judgment under the team's
   ceiling.** The source at its own spend limits passes 73.8% of one-item episodes on the replica and 67.7% under
   the ceiling, and neither v17 nor any arm of the chain wins the lost tasks back; v17's cheaper judgment is
   shown the cheaper listing without its category and takes it for another kind of product
   ([phase 1 plan, section 4.3](phase1-plan.md), as corrected on December 14: the first version said the listing
   was kept out of the judge's view). Prototypes of a judgment that is told the category and stays under the
   ceiling win them back: 27 to 30 passes of 32 on the two tasks, against v17's 16
   ([phase 1 plan, section 4.6.1](phase1-plan.md)).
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
  is shown each cheaper listing as a short record that the code composes, without the listing's category, and
  misses the cheaper fit that the source's judge finds in the full record
  ([phase 1 plan, section 4.3](phase1-plan.md), corrected on December 14). In each case a reading by code stands
  where the model read before.

### 3.7 After a first answer: names that draw it again, and names left behind (MEASURED)

Added on December 14, on the user's instruction to analyse the question-order problem noted at the end of section
6.6. Reports: [`out/reask_heard.out`](out/reask_heard.out) from [`scripts/reask_heard.py`](scripts/reask_heard.py)
(race bodies), [`out/two_need_local.out`](out/two_need_local.out) from
[`scripts/two_need_local.py`](scripts/two_need_local.py) (the replica), and
[`out/settle_check.out`](out/settle_check.out) from [`scripts/settle_check.py`](scripts/settle_check.py) (the
code, offline). No paid run was made for this section.

**What was seen.** The replica has one task with two held-back needs (maximum download speed, network). On
misspelt keys, v17 in the final form of section 6.6 heard both in 1 episode of 14. In 8 episodes its third message
read "What max download speed, network or connectivity type…", and the reply gave the maximum download speed
again, which the second message had already heard. The control in the same form heard both in 9 of 14.

**Why it happens there.** Three things together:

1. That task's catalogue carries two keys for one fact, "maximum download speed" and "max download speed".
2. The agent decides by the name alone that a property is already answered (`Interview.told_about`): a name
   counts as told when its words hold the told property's words or sit inside them. "max download speed" does
   neither, so it stays in the question order. The source and v17 share this function.
3. The replica's shopper answers the first listed name that carries a need's distinguishing word with that need's
   reveal, every time, also when it has given it before. (It uses a rate below one only where the qualifying
   record measured one: "pack size" for pack type, 68% and 77%.) The open need behind is never reached.

On clean keys the case is rare: a reply restated a need already heard in 9 of the 244 episodes of that task over
16 arm-runs.

**What the race shopper does** (races 49 to 52, all agents). After a property is heard, a later question lists a
name that shares some of its words:

| That name stands | Questions | Reply states the heard property again | Reply reveals another property | "No preference" |
|---|---|---|---|---|
| alone | 19 | 47% | 0% | 53% |
| first of several | 200 | 18% | 6% | 68% |
| second or later | 270 | 4% | 18% | 62% |

And a property still open, by where its own name stands in a question asked after a first hearing:

| The open property's name stands | Questions | Revealed |
|---|---|---|
| alone | 123 | 98% |
| first of several | 278 | 73% |
| second or later, behind other names | 598 | 41% |
| second or later, behind a name that shares a word with a heard property | 42 | 33% |

- **The race shopper restates far less than the replica's**: in one question of five led by such a name, against
  every time. Behind such a name an open property is still revealed a third of the time; on the replica, never.
- **33% against 41% on 42 questions is not a difference these data can show** (about one standard error).
- **What costs is the place.** An open property is revealed 73% of the time when it leads and 41% when it does
  not, whatever stands before it.

**How often, and what it cost.**

- On one-item tasks the source lists a name that shares words with a heard property in 20 of its 142 questions
  asked after a first hearing (14%), `train` in 27 of 116 (23%), the leaders in 15%, the field in 21%.
- **They are other properties of the same part, not second keys of the heard one**: "light fixture width" and
  "light effects" after "light type", "toe style" after "style", "battery size" after "battery type". None was a
  second spelling of the heard key. Of the 20 such names the source listed, the reply restated the heard property
  for 5, revealed another for 6 and said "no preference" for 9.
- **Where a second property was lost.** On the 13 one-item tasks with two held-back properties the source ran 26
  times in four races: it heard both in 12 runs (8 passed), one in 10 (none passed), none in 4. What became of
  each property left unheard in the runs that heard one:

| | `sasu_v8` | `train` (three races) | leaders |
|---|---|---|---|
| Never listed in any question | 5 | 5 | 19 |
| Last listed behind the name the reply answered, and never again | 3 | 2 | 1 |
| Last listed behind a name that shares a word with a property already heard | 2 | 1 | 4 |
| Last listed behind other names, reply "no preference" | 0 | 1 | 5 |
| Properties left unheard | 10 | 9 | 29 |

**Verdict on asking a heard need again: no rule follows.**

1. **It is small.** Two properties of the source in four races. Had those names stood elsewhere, the open
   property would have been revealed 41% of the time instead of 33%, or 73% had it led: 0.2 to 0.8 more properties
   heard in four races. A run that hears both passes two times in three: 0.03 to 0.15 runs a race.
2. **No sound test tells such a name from a property worth asking.** They are other properties of the same part,
   and asking them is how a second preference on that part would be found. In the 13 tasks the two held-back
   properties never share a word, so moving such names back would have cost nothing in these races; that is a
   habit of the generator seen on 13 tasks, not something the shopper's rule says. A rule on it would lean on
   these worlds.
3. **The replica cannot judge it.** Its shopper gives the old answer every time.
4. **The sound part cannot be sized.** Two keys for one fact, the replica's case, are one property to any
   shopper. No question of the source in four races listed a second key of a property already heard.

**A neighbouring fault in the code: the name left behind an answered one (candidate rule H5).**

- **The code.** `Interview.settle` marks every name of a list of up to three as done after any reply that is not
  a pacing reply. After "light type or material" answered with the light type, "material" is done, and the next
  question is "light fixture width or power consumption". The source and v17 do the same
  (`out/settle_check.out`). It is what the source did in race 50 on task t-5fcbe2e8c5, where material was the
  second held-back property; the run failed.
- **The assumption that does not hold: "a reply to a short list speaks for every name in it".** The shopper
  answers the first subject it holds. When the name behind was a held-back property too, the same reply revealed
  it in 55 of 113 cases (lists of two or three, all agents); in the other half it stayed open.
- **The source's rule is right when the reply reveals nothing.** Of its 275 "no preference" replies to lists of
  two or three on one-item tasks, a held-back property stood behind the first name in 5 (1.8%). It is wrong only
  after a reveal, and for lists of four or more the source already keeps the names behind the answered one
  (`Interview.reorder_lane`).
- **In the races.** On one-item tasks the source's replies left 86 names behind an answered one, and 3 of them
  were a held-back property (3.5%). Its next question never listed one of the 86 again (0 of 62 next questions),
  and its first name was a held-back property once (1.6%). The leaders list a name left behind again in 78% of
  their next questions, the field in 44%, `train` in none.
- **What it is worth.** Three properties of the source in four races on one-item tasks, and one on several-item
  tasks, were left behind and never heard. Leading the next question they would be revealed 73% of the time; the
  name they displace was an open property once in 62. That is about two more properties heard in four races, or
  0.3 runs a race. For `train`, two properties in three races.
- **H5: after a reply that reveals one name of a list, the names behind it stay open and lead the next question.**
  One condition in `settle` ([`arms/build_h.py`](arms/build_h.py), `h5`; [`arms/control_h5.py`](arms/control_h5.py);
  the same edit applies to v17 and changes that one function). Offline, the next question becomes "material or
  light fixture width", and the two other cases (the reply reveals the second name; the reply reveals nothing) are
  unchanged.
- **Not run, and the replica could not judge it**: the case arose in 3 of the 244 episodes of its one task with
  two needs.

**Two findings for the local judge.**

1. **In the races a run on a task with two or more held-back properties passes only when it hears them all.**

   | | Heard all | Heard some | Heard none |
   |---|---|---|---|
   | One item | 176 runs, 126 passed | 190 runs, none passed | 50 runs, none passed |
   | Several items | 526 runs, 227 passed | 1,038 runs, none passed | 564 runs, none passed |

   Of the 1,842 failures, 1,418 are process misses and 422 "request not met". **The replica has no such rule: its
   verdict goes by the order placed.** On its one task with two needs, episodes that heard one of the two passed
   54 times of 94 (57%), those that heard both 71 of 72, those that heard none 1 of 78. About six episodes of 480
   an arm hear one of the two, so an arm's local figure holds three or four passes a race would not give, and what
   an arm gains by hearing the second need is under-counted.
2. **The list of held-back names over-counts.** Its 331 names are 310 properties: 21 names are a shorter wording
   of another ("collar" beside "collar type") or words out of a reply that describes another listing. One-item
   tasks with two or more properties are 13, not 19; several-item tasks 58, not 60. Where this study says "331
   held-back properties" it counts names; no conclusion of it turns on the difference.

**On several-item tasks the second property is lost to the message budget, not to the order after an answer.** The
source ran 116 times on such tasks with two or more held-back properties: it heard all in 34 runs, some in 51,
none in 31. Of the 51 properties left unheard in the runs that heard some, 27 were never listed, 20 met a "did not
follow" or "one at a time" reply, and 1 was left behind an answered name.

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
| **S1** | The model writes a misspelt key's name in its proper spelling, and the question says that (section 3.6; final form in section 6.6) | "a key's spelling is the property's name" | every world; it acts only where keys are misspelt | close to nothing in the races seen: 2 of 331 held-back properties have a spelling twin, and on the keys of the 360 race tasks the final form respells three run-together keys; the only one near a held-back property has its properly spelt twin listed beside it |
| **H5** | After a reply that reveals one name of a list, the names behind it stay open and lead the next question (section 3.7) | "a reply to a short list speaks for every name in it" | every world: the shopper answers the first subject it holds, and reveals a second one in the same reply half the time | about 0.3: three properties of the source in four races were left behind an answered name and never heard, and a run on such a task passes only when it hears them all (MEASURED) |
| **J1** | A cart judgment under the team's ceiling that is told each cheaper listing's category, and whose naming of a better listing is not undone by a second review on the light model ([phase 1 plan, 4.3 and 4.6.1](phase1-plan.md), fifth design) | for a fork under the ceiling: "a second review will settle it", and in v17 "a short record of title, price and the needed properties tells the judge enough" | wherever the rule is the cheapest and pages are unsorted | not a gain over the source, which has it at its own limits: it is what a fork under the ceiling is missing. On the replica 6 points of one-item passes for the source's design; prototypes win back the two tasks concerned (27 to 30 of 32 against v17's 16) with no episode above the ceiling. In races 50 to 52 `train` lost 2.3 runs a race as "not the best option" with the accepted listing opened or carted, the source 0.25 (section 2.1) |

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
  holds, and H4 and H5 each add a part of a run. That is the size of the steady leaders' edge over the source, and it is made
  of at least five separate builds. J1 is not in the sum: it belongs to parity with the source, which is phase 1.

## 6. Paid tests

All on the replica of the qualifying world, paired against the control arm (the source's functions under the
team's spend guard) on the same tasks and shopper seeds. Run records are under
`/work/_tensor/oro/local-runs/wesley-2026-12-13/` (`h/` for 6.1, `e1/` for 6.2, `e2/` for 6.3 and the clean cells
of 6.4, `t2/` for the misspelt-key condition, `e4/` for the second run of 6.5; for 6.6: `e5/` and `t5/` the
repaired wording, `e6/` and `t6/` the final form, `e7/` and `t7/` the same on v17, `s1/` the plan calls on race
keys); the reports are in `out/`.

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
  the four runs of this section and the next; the code check never had to act. With the reply instruction of
  section 6.6 the model wrote one in 3 and in 5 episodes of 480, and the check left each out of the question
  order.
- **More needs are heard, on both bases**: 12 and 7 more of 128. The place the question order gives the need's
  key moves up a little (mean place 3.20 to 2.98 on the control).
- **Passes: a small gain on the control, level on v17.** Six runs carry the rule on the control base (two of
  this arm, two of the arm of section 6.4 and the two repaired forms of section 6.6): 342, 328, 326, 345, 333 and
  328 passes of 480, against the control's 325. On the tasks with a held-back need: 62, 54, 59, 66, 59 and 55 of
  112, against 51. Needs heard: 71, 65, 68, 76, 63 and 67 of 128, against 59. **Every run with the rule is above
  the control on hearing and on the tasks with a need**; on all tasks the mean gain is 1.8 points, which a single
  run cannot show (section 6.5).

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
  of H4 uses in that case. Section 6.6 makes that change: both spellings were then asked in 1 of 112 cases, and
  in none in the final form.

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

**Verdict on S1: verified where it is meant to act, and harmless on clean cells.** It can be built with H4, in the
form of section 6.6, which removes the fault above and the wording fault of section 6.5 and gives the spelling a
place of its own in the plan reply.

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
still read, and the call costs $0.0062 against $0.0053. The two arms also ran fewer heavy cart judgments: 79 to 93
in 480 episodes over their four runs, against the control's 112. It is not what separated the two arms, which
share it. It is a cost of both: the added sentences invite an explanation where the prompt asks for "ONE JSON
object and nothing else". Section 6.6 removes it. (As first written, this paragraph put the fewer heavy judgments
down to the dearer plan alone; section 6.6 measures that, and the plan's cost is a part of it, not the whole.)

### 6.6 The plan reply: the wording fault repaired, and the spelling given a field of its own (MEASURED)

Added on December 14, on the user's question whether the wording fault of section 6.5 should not be fixed.
Reports: [`out/plan_replies.out`](out/plan_replies.out), [`out/paired_k5a_k6.out`](out/paired_k5a_k6.out),
[`out/need_hearing_k5a_k6.out`](out/need_hearing_k5a_k6.out), [`out/heavy_by_kind.out`](out/heavy_by_kind.out),
[`out/typo_plans.out`](out/typo_plans.out), [`out/typo_report_k5a_k6.out`](out/typo_report_k5a_k6.out),
[`out/typo_hearing_k6.out`](out/typo_hearing_k6.out), [`out/spelt_race.out`](out/spelt_race.out). Arms: `k5a`, `k5b`
and `k6` of [`arms/build_k.py`](arms/build_k.py).

**The fault, and where it comes from.** Cells A to D, four seeds, 480 plan replies a row:

| Plan prompt | Replies with words before the JSON | Output tokens a reply | Cost of the plan call |
|---|---|---|---|
| The source's (control) | 26 (5%) | 211 | $0.0053 |
| v17's own | 83 (17%) | 262 | $0.0062 |
| H4 on the control, four runs | 165 to 174 (34% to 36%) | 293 to 308 | $0.0062 to $0.0063 |
| H4 on v17 | 96 (20%) | 244 | $0.0061 |

- The words are the model's working ("The request has no ASK FIRST section, so I start with the hinted
  properties…"). The code still reads the reply.
- **The plan call gives the model nowhere else to work.** It is sent with low reasoning effort, and no plan reply
  of any run used a reasoning token (0 of 3,360 in the seven runs above, and none in the runs below). The more a
  prompt asks the model to work out, the more often it does so in the reply: H4 asks it to match each story
  sentence to a listed key or give no pick; v17's prompt asks it to rank keys by how their values spread. "ONE
  JSON object and nothing else" was one clause at the end of a long prompt.
- **So the fault is not H4's alone. v17 as raced has it at half the rate.**

**The repair** (`k5a`): one sentence where the reply is asked for. "Work this out without writing it down: your
whole reply is ONE JSON object, with no word before or after it". A second wording that says so at the head of the
prompt as well (`k5b`) did the same at one seed (2 replies of 120 against 1); the smaller change was taken.

**On clean cells** (A to D, four seeds, 480 episodes an arm). `k6` is the final form, described below.

| | Control | H4, the four earlier runs | Repaired wording (`k5a`) | Final form (`k6`) |
|---|---|---|---|---|
| Replies with words before the JSON | 26 | 165 to 174 | 7 | **0** |
| Output tokens a reply | 211 | 293 to 308 | 176 | 190 |
| Cost of the plan call | $0.0053 | $0.0062 to $0.0063 | $0.0051 | $0.0055 |
| Spend of the episode when its first cart judgment is asked for | $0.0095 | $0.0104 to $0.0107 | $0.0094 | $0.0097 |
| Episodes in which the guard refused a heavy call | 42 | 55 to 64 | 48 | 52 |
| Episodes with a cart judgment on the heavy model | 111 | 79 to 93 | 99 | 89 |
| Questions led by a name no key read carries | 121 | 0 | 0 | 0 |
| Names the code left out of the question order | | 0 | 3 | 5 |
| The need's key in the first two picks of the plan, of 128 | 45 | 47 to 50 | 56 | 52 |
| Held-back needs heard of 128 | 59 | 65 to 76 | 63 | 67 |
| Episodes passed of 480 | 325 | 326 to 345 | 333 | 328 |

- **The words are gone, and the plan call costs what the control's does.**
- **Heavy cart judgments come part of the way back, and the plan's cost was only a part of that loss.** With
  the plan's cost at the control's, an episode reaches its cart judgment with as much spent as the control's, and
  the guard refuses a heavy call in fewer episodes. Yet the arms with the rule still run fewer heavy judgments
  than the control: on the tasks without a held-back need 72 and 66 against 79 (the four earlier runs: 55 to 66),
  on the tasks with one 27 and 23 against 32. The count also moves by 14 between two runs of one arm. Section 6.5
  as first written put the whole difference down to the dearer plan; that was more than the data showed. Passes
  on the tasks without a need are the same in all seven runs (267 to 280 of 368).
- **Without its working the model sometimes names a property no listing carries**: in 3 and 5 episodes of 480
  ("power consumption" for a story sentence about running costs, on a task whose listings have no such key). The
  code check of H4 left each out, which is what it is for. One of the eight was a listed key written out in
  full ("maximum upload speed" for the key "max upload speed"); the check drops that too, and the key then keeps
  the place its weight gives it.
- **Hearing and passes are inside the range of the earlier runs with H4**, hearing at the low end for the
  repaired wording (63) and in the middle for the final form (67). By the measure of section 6.5 none of these
  differences is a finding.

**What the repaired wording cost: the spelling.** The misspelt-key condition of section 6.4, 98 episodes and 112
needs an arm:

| Arm | Plan reply picks the need's key by its proper name | Needs asked by the proper name | Needs heard | Episodes passed |
|---|---|---|---|---|
| Control | 2 | 1 | 32 | 34 |
| H4 (`k1`) | 4 | 3 | 30 | 26 |
| H4 and S1 as first tested (`k3`) | 35 | 48 | 66 | 48 |
| The same with the repaired wording (`k5a`) | 13 | 20 | 49 | 38 |
| **Final form (`k6`)** | **81** | **81** | **91** | **60** |

- **With the repaired wording the model copied keys it had put right before**: "network" in 9 plans of 14 before
  and 1 after, "style" 7 and 0. Paired on cell, seed, task and need, 17 needs were heard with the repaired wording
  only and 34 with the first form only (z = −2.4).
- **Two things were at work.** On one task the proper name came with the working (in `k3`, "style" was put right
  in 7 of 8 replies that carried words and in none of 6 that did not). On others it came without any ("network"
  7 of 10, "maximum download speed" 7 of 8 replies without words), and fell all the same: told to return
  nothing but the JSON, the model copies.

**The assumption that does not hold**, in S1 as section 6.4 tested it: "the model's spelling can ride on its
pick". A key was put right only when the model picked it and happened to write the pick's name differently, which
depends on how freely it writes. A key that entered the question order from the code (the guard's keys, the rest
by weight) was asked as listed, whatever the model could have said about it.

**The final form** (`k6`): the reply has a field of its own for spellings, written before the picks.

- `PLAN` asks for `{"spelt": {"a listed key, as it is listed": "its name put right"}, "ask": [...]}`: "spelt" has
  an entry for every listed key with an evident misspelling in its name (letters swapped, a letter missing or one
  too many, two words run together), whether the key is picked or not, and is empty when no key is misspelt.
- The code takes an entry only when it names a key read and the name given is another spelling of that key (the
  helper of section 6.4). It then says that key by the name given wherever the key is asked, also when the key
  came into the question order from the code.
- A message never says one name twice (two keys read that are one name).
- The fault of section 6.4 is fixed in it, and the reply instruction above is in it.

**What the final form does.**

1. **On misspelt keys it restores the hearing to the level of clean keys.** The first plan replies hold 76
   entries, each putting a held-back need's key right, none about another key. 81 needs of 112 are asked by the
   proper name and 91 heard. Against the first form, paired: 36 needs heard by the final form only, 11 by the
   first only (z = +3.65). In cell A, 74 needs of 80 are heard (92%); on clean keys the same cell gives 84% to
   91% over seven runs. Both spellings were asked in no case (6 of 112 in the first form).
2. **On clean cells it respells one key, and that key is misspelt.** 24 respellings in 480 episodes, all of
   "shoes closuretype" said as "shoes closure type": a run-together key of the replica's catalogue, the same one
   race catalogues carry, on two tasks that hold nothing back on it. No properly spelt key was touched. The other
   figures are in the table above.
3. **On the keys of race catalogues it changes nothing it should not**
   ([`scripts/spelt_race.py`](scripts/spelt_race.py)). One plan call for each of the 360 tasks of races 49 to 52,
   with the keys the source had read before its first message (33 keys a task at the median) and a stand-in
   request, since race requests are not public.
   - 53 entries in 42 replies. The code would take 44: "shoes closuretype" (38 tasks), "sneaker upperheight" (5)
     and "variesby" (1). It would leave 9: seven that repeat the key unchanged, one that names no key shown, one
     that changes a letter.
   - **Of the 316 held-back properties with a key in the shopper's own words, the field would respell none.**
   - It leaves alone the pairs where nobody can say which spelling is the shopper's ("view finder" and
     "viewfinder", "touch screen" and "touchscreen") and the keys that carry a unit ("output voltage v").
   - Its gain there is as small as section 3.6 said: in 4 tasks a held-back property ("closure") sits beside the
     respelt key, and the properly spelt twin is listed in each.
   - No reply of the 360 had words before the JSON.
4. **On v17 it works the same way** ([`arms/v17_k6.py`](arms/v17_k6.py), the same edits applied to
   `forks/fork_2/agent_v17.py`).
   - Misspelt keys, 98 episodes an arm: needs heard 71 of 112 against v17's 28; episodes passed 58 against 29 (34
     passed by the new form only, 5 by v17 only, z = +4.64). v17 asked 1 need of 112 by its proper name, the new
     form 67.
   - Clean cells, one seed, 120 episodes: words before the JSON in 0 replies (v17: 24); the plan call costs
     $0.0058 against $0.0063; no question is led by a name the model wrote itself (v17: 24 of 360); the same one
     key is respelt. Passes 84 against 88, with 8 and 12 episodes passed by one side only, which one seed cannot
     tell from chance.

**Corrected on December 14, 19:02 UTC**
([the root cause of the v18 review's F6](../review-fork2-v18-wesley-2026-12-14/f6-root-cause.md)).
"shoes closuretype" is the key the prompt itself gives as its example ("closuretype" as "closure type"), so
points 2 and 3 above read the example back and are no evidence for the rule: the 24 respellings on clean cells,
and 38 of the 44 on the keys of race tasks. Over 3,668 recorded plan replies the field put that key right in 262
of 301 listings and other keys run together in the same way in 10 of 58. What stands is point 1, the constructed
condition, none of whose keys is in the prompt, and that properly spelt keys are left alone.

**Verdict on the wording fault: repaired, and the form to build is `k6`.** It carries H4's sentences and check,
the reply instruction, the field for spellings and the fix of section 6.4's fault. It is verified for: no words
before the JSON (0 of 480, 0 of 360 on race keys, 0 of 120 on v17); no question about a property the model named
itself; the hearing on misspelt keys, on both bases; no properly spelt key respelt, on the replica and on the keys
of 360 race tasks. Not shown, as for every rule here: a gain in passes on clean cells in a single run.

**Seen on the way, and not followed.**

1. **What the plan model takes for a run-together key changes with the prompt.** In the first plan of an
   episode, "tablebase" was put right in 13 plans of 14 on the control base and in 4 of 14 on v17, "packagingtype"
   in 14 and in 7, "packtype" for 8 needs of 28 and for 12. "netowrk" and "stlye", with two letters swapped, were
   put right in every plan on both bases.
2. **A key that names an answered need over again can take the answer of a message.** On the task with two
   held-back needs, v17 in the new form asked "network" by its proper name in all 14 episodes and heard it in 2.
   Its third message read "What max download speed, network or connectivity type…": "max download speed" is
   another key of that catalogue, the shopper takes it for its need "maximum download speed", already answered
   in the second message, and answers one subject a message. One task; it belongs to the question order, not to
   this rule. Section 3.7 analyses it: in the races it is small, and no rule follows.

**Spend.** $23.84 for this section: $9.54 on the two wordings (`e5/`, `t5/`), $7.76 on the final form (`e6/`,
`t6/`), $4.27 on v17 (`e7/`, `t7/`), and $2.27 on the 360 plan calls with race keys (`s1/`). Every model call was
answered, no episode was above the ceiling, and the key's and the account's headroom were read before each wave.

## 7. Verdict, and phase 2 as it should now read

**Is phase 2 effective?** Not as written. The two items it named are worth too little, and no single rule found
is worth more than about one run a race. What the evidence supports is narrower:

| Rule | Race bodies | Root cause in the source | Local paid test | Status |
|---|---|---|---|---|
| H1, one property per message at a budget of two | single askers heard 67-76% against 61% in the four budget-two worlds | a refused list costs half the budget | +25 and +20 needs of 80 where lists are refused; −12 of 80 where they are not | **works where the shopper paces; costs where it does not.** Needs either a way to know the shopper's kind, or the user's decision that the bet is acceptable |
| D1, an unverifiable requirement does not veto a cart | declines with the accepted listing in hand: 1.75 runs a race for the source | a requirement no record states is checked against records | seen in traces (one task, both arms); no prototype | **cause established, not sized; worth a prototype** |
| K1, the store's category decides the kind | "not the best option" with the accepted listing opened: 0.25 to 1.3 a race | the title is read against common sense | seen in traces (two tasks, both arms); no prototype | **cause seen, not sized; worth a prototype** |
| H4, the planner picks among the keys read only | 0.2 to 0.9 runs a race; all 331 held-back properties are on a key | the prompt allows a property no listing names, and the code keeps the name | such questions fall from 121 and 103 to none; needs heard 63 to 76 of 128 over six runs against 59, and 71 against 64 on v17; passes about two points up on the control over six runs, level on v17 | **verified: does what it is for, hearing up, no loss; build it in the form of section 6.6, which removes the wording fault** |
| S1, spelling by the model | a misspelt name was asked twice in four races and never answered; 2 of 331 held-back properties have a spelling twin; on the keys of 360 race tasks the final form would respell none of the 316 keys that carry a held-back property's own name | the key's spelling is taken as the property's name; and, in the form first tested, the model's spelling rode on its pick | misspelt keys, final form: needs heard 91 of 112 and passes 60 of 98 on the control base, against 30 and 26 for H4 alone; on v17, 71 against 28 and 58 against 29 (z = +4.6); clean cells: the one key respelt is a run-together key of the catalogue, passes and hearing inside the range of the other runs with H4 | **verified where it acts and harmless elsewhere, on both bases; build it with H4 in the form of section 6.6** |
| The plan reply holds nothing but the JSON | not measurable in races | the plan call has nowhere else to work, so a prompt that asks for more working gets it in the reply | words before the JSON: 35% under H4, 17% in v17 as raced, 5% in the source; none of 480 in the final form, and the plan call at $0.0055 against $0.0062 | **verified; part of the form of section 6.6. It also applies to v17 as it stands** |
| H5, the names behind an answered one stay open | 3 properties of the source in four races left behind and never heard; the leaders list such a name again in 78% of their next questions, the source in none | a reply to a list of up to three settles every name in it, also when it answered the first only | not run: the replica has one task with two needs, and the case arose in 3 of its 244 episodes; offline the next question leads with the name left behind | **cause established in the code and in the bodies; about 0.3 runs a race; keep as a candidate** |
| Asking a heard need again (section 3.7) | the shopper restates in 18% of questions led by a name that shares the heard property's words; 2 properties of the source in four races | the agent tells a told property by its name alone | the replica overstates it: its shopper gives the old answer every time | **no rule: small, and such names cannot be told from properties worth asking** |
| H3, a wide last question | 69-70% against 61% for two agents that do it | a short list is kept even when nothing can be lost | +2 and +5 needs of 80, inside the noise | **small; keep as a candidate** |
| H2, ask again after "I did not follow" | 24% heard by the end after such a reply | the reply is read as an answer | −3 and −2 needs of 80 | **not supported** |
| A, open the cheaper unread rows at the finish | 0.25 runs a race | steps are gone by then | not tested | **dropped** |
| The guard's estimates | no measurable cost in races | estimates two to four times the cost | no gain; two ceiling breaches | **not a lever; the judge's estimate must stay** |

**Phase 2, restated.**

1. **First, outside phase 2: the cart judgment under the ceiling** (J1; [phase 1 plan](phase1-plan.md), sections
   4.6.1 and 5). It is the largest effect measured today, it is a parity item, and a prototype of it exists. It
   and the planner rule of point 4 are the two changes of [the v18 briefing](v18-briefing.md).
2. **Find out whether the shopper's kind can be known before the first message.** It is worth more than any rule
   here: lists are refused 41% to 64% of the time in 7 of 12 worlds, and the source loses a message to learn it.
   Two places to look, both free: the practice world's tasks (decision D44 allows reading them) for request
   sentences that announce how the shopper answers; and race 53's bodies, for agents that lead with one property in
   exactly the pacing worlds, as `XING` and `ghost-v2` did in one world of race 52.
3. **Prototype D1 and K1** as arms on the control, each with a cell that triggers it: requests with a requirement
   no record states (delivery, a use, a service), and cheapest-rule tasks whose accepted listing sits in the
   requested kind's aisle under another name. Judge each on the episodes it touches (70 or more a cell and arm),
   then on the whole matrix for harm.
4. **Build H4 and S1 together, in the form of section 6.6** (done as arms:
   [`arms/control_k6.py`](arms/control_k6.py) and [`arms/v17_k6.py`](arms/v17_k6.py)). That form has the fault of
   section 6.4 fixed, the wording fault of section 6.5 removed, and a field of its own for spellings in the plan
   reply. On v17 it has run one seed of the clean cells and the misspelt-key condition; the exit judge of the
   phase 1 build is where it gets its four seeds.
5. **Decide H1** by point 2, or as a stated bet.
6. **Carry H3 and H5 along** with the next hearing test. Before any rule about a second held-back property is
   judged locally, the replica needs what the races have: a verdict that fails an order placed with a held-back
   need unheard (section 3.7; [phase 1 plan](phase1-plan.md), WP3).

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
  properly spelt twin stands beside it; race catalogues mostly carry the twin. Its arms were run on two days: the
  control, `k1` and `k3` on December 13, the others on December 14.
- **The final form of H4 and S1 has one run of four seeds on the control base, and one seed of the clean cells on
  v17.** Its passes and hearing are inside the range of the other runs with H4; by the measure of section 6.5, a
  loss under about four points could hide in one run.
- **What counts as a misspelling is the plan model's judgement**, and it changes with the prompt for run-together
  keys (section 6.6). The code bounds it on one side only: it takes a name that is another spelling of a key
  read, and nothing else.
- **The list of held-back properties counts names.** 331 names are 310 properties (section 3.7): a name that no
  reply states without another held-back name is a wording of that other one. Sections written before December
  14 count names.
- **The replica judges the order, not what was asked.** In the races a run with a held-back property unheard does
  not pass on a task with two or more of them; on the replica's one such task it passes 57% of the time.
- **The check on race keys used stand-in requests** and the keys the source had read before its first message. It
  shows what the field does with the keys of real catalogues, not what a race would give.
