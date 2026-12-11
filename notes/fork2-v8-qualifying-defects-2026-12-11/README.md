# fork_2 v8 after qualifying: remaining defects, their causes and countermeasures

**Written.** December 11, 2026, about 16:00-17:00 UTC, by Wesley's session, for the next fork_2 plan (Kevin's builder
session) and the user.

**Sources.**
- v8's qualifying record ([submission README](../submissions/fork2-v8-emerald-hot2-2026-12-11/README.md),
  [feedback summary](../submissions/fork2-v8-emerald-hot2-2026-12-11/observations/qualifying-feedback-summary.json)):
  - the 7 failed episodes with their questions and answers;
  - v0's questions on the 3 tasks v8 lost.
- The qualifying replica's data (`notes/qualifying-replica/data`): for the 7 tasks with held-back properties, the
  qualifying shopper's recorded answers to questions from many agents (`shopper.qa`, 2,744 question and held-back
  property pairs, weighted by recorded count), and the labelled orders.
- v8's code (`forks/fork_2/agent_v8.py`, `1dab23ef`) and its replica runs (run48, run50).
- The replica's shopper (`tests/r20_replica_world.py`).

**The principle.** Every countermeasure here removes a false assumption that holds in any world. None is a rule fitted
to the three tasks lost. Section 6 lists what is deliberately not proposed.

## 1. Summary

**The result.** v8 qualified with 0.8834 (26/30 and 27/30), above the 0.55 gate and below v0's 0.9333.
- **Gained on v0:**
  - the decline-correct glasses task `t-fc0b16b797` in both runs, the R2 and D-series target;
  - `t-108fbf1075` (v0 lost run 1).
- **Lost on v0:** three tasks with a held-back property, each in both runs. Every loss is a held-back property that
  was never answered.
- **Lost by both:** `t-6d9462687c` in run 0.

| # | Defect | False assumption (the root cause) | Countermeasure | Judged by | Priority |
|---|---|---|---|---|---|
| **Q1** | The replica, which judged every version before submission, credits stacked questions the qualifying shopper does not answer. v8's three losses were invisible to it: run50 scored 29/30. | "A question that touches a held-back property's words reveals it at an average rate, wherever it stands." | Rebuild the replica's shopper on the measured rule (section 3): one subject per message, the first listed property the shopper holds (held-back or decoy). | It must reproduce the record's reveal rates by position, and v8's three losses from v8's own questions. | **First:** no interview change can be judged without it |
| **Q2** | A no-preference reply to a question of up to three properties settles all of them. A held-back property placed behind a decoy is never asked again. | "Each property a question names gets its own answer." | One settle rule for every question: only what the reply tested is settled. This is the rule `reorder_lane` already applies to longer lists. | Exact decision replay (`settle_replay.py`), then Q1's replica. | High |
| **Q3** | The interviewer spends every message's lead on the plan's top three ranks. Lower ranks only follow a lead. | "The plan's rank tells which property is held back." The record shows it does not (D6, and section 4.3). | Choose the lead allocation by expected yield under the measured rule, on all requests with known points and decoys, held out by world. **Not** by the three lost tasks. | Q1's replica, across worlds | High, after Q1 |
| **Q4** | A message that names no property is sent (cola: the shelf overview). Under the rule it cannot reveal anything, and it cost one of three messages. | "A process-step message is separate from the interview." | A step message that asks for the shopper's choice names the property the choice is about. | Decision replay on the cola step | Medium |
| **Q5** | Twin keys: the plan named "pack size" (more listings) where the shopper's subject is "pack type". | "The key most listings carry is the shopper's name for the property." | Name both twins in one question, the categorical twin first. | Recorded answers: "pack type" first 8/8 revealed, "pack size" first 52/82 | Medium |
| **Q6** | `t-6d9462687c` (run 0): a listing whose record states the requirement was labelled `request_not_met`. | Not established | Collect a trace first | — | Low, open |

**Why this matters more in the race.**
- Race shoppers follow the same rule. It was read in the practice world's code (D44) and measured in race 49.
- They also answer stacked questions with pacing replies: in race 49 a held-back property was revealed 36% of the
  time as the first of several, against 88% here.
- The race also checks the ask log: an order placed without every held-back property asked is
  `process_requirement_missed`, whatever was bought.

## 2. The qualifying result against v0

| Task | v8 run 0 | v8 run 1 | v0 | What decided it |
|---|---|---|---|---|
| `t-fc0b16b797` glasses (decline-correct) | passed | passed | failed both (ordered) | R2 and the D-series proof |
| `t-108fbf1075` cola (held back: pack type) | passed | passed | failed run 1 | — |
| `t-20fcb00ff0` dining set (held back: table base) | `needs_not_found` | `needs_not_found` | passed both | table base listed behind material (section 4.2) |
| `t-0040fbe66b` router (held back: download speed, network) | `needs_not_found` | `needs_not_found` | passed both | run 0: both held-back properties in one message; run 1: network behind max upload speed |
| `t-6fd2a792df` cola (held back: pack type) | `needs_not_found` | `needs_not_found` | passed both | named "pack size"; the third message named no property |
| `t-6d9462687c` dining set ("solid" base) | `request_not_met` | passed | failed run 0 | open (Q6) |

v8's and v0's questions on the lost tasks:

| Task | v8 | v0 |
|---|---|---|
| Dining set | "style or set pieces"; **"material or table base"** → "Nothing in particular comes to mind"; "shape, table height or pack size" | "style or material"; "shape or set pieces"; **"table base, table height or pack size"** → "I'm firm on table base coming in as trestle" |
| Router, run 1 | **"maximum download speed or ports"** → download speed; **"max upload speed or network"** → "I've no real opinion there"; "power consumption, plug type or wifi standard" | "maximum download speed or maximum upload speed" → download speed; "power consumption or plug type"; **"ports, network or wifi standard"** → network |
| Router, run 0 | "max upload speed or plug type"; "power consumption or ports"; **"maximum download speed, network or wifi standard"** → download speed only | (passed with network only) |
| Cola | "packaging type or storage type"; **"pack size, capacity or flavor"** → "Any of them will do"; "The shelf has 44 sugar free colas in stock; which would you like?" | "packaging type or storage type"; **"pack size or capacity"** → "Please keep pack type locked to single"; "flavor, series or organic" |

v0 and v8 drew from much the same property lists. The difference is where the held-back property stood.

## 3. The shopper's rule, measured on the qualifying record

[position_law.py](scripts/position_law.py) ([out](out/position_law.out)) reads every recorded question on the seven
qualifying tasks with held-back properties, weighted by its recorded count. A listed property names the held-back one
when it contains its distinguishing word ("pack", "base", "download", "network", "packaging", "style", "neckline").

| The held-back property in the question | Asked | Revealed |
|---|---|---|
| Named alone | 105 | **99.0%** |
| Named first of several | 242 | **87.6%**, and 100% for every property whose name is the shopper's own word; "pack size" for pack type: 52/82 |
| Named after other properties | 564 | **45.4%** |
| Not named | 1,833 | 14.2% (questions naming it in other words, such as "serving format" or "connectivity type") |

**What decides the "after others" row is the property in front.** Part 3 of the output:

| The property in front | Revealed | Reading |
|---|---|---|
| material, before table base | **0/13** | a decoy |
| set pieces / number of pieces in set, before table base | 0/6, 0/6 | a decoy |
| max upload speed / maximum upload speed, before network | 0/10, 0/4 | a decoy |
| capacity / flavor, before packaging type | 0/26, 0/20 | a decoy |
| table height, before table base | 18/22 | passed over |
| ports, before download speed | 20/21 | passed over |
| occasion, before style | 26/31 | passed over |

**The rule.** This is the practice world's rule (D44), now confirmed in a second world:
- each message is classified to one subject, the first listed property the shopper holds;
- the shopper holds the held-back properties and some decoys, which are plausible properties of the same product;
- a held-back property gets its reveal, a decoy a no-preference reply, and a property the shopper does not hold is
  passed over.

**Its consequences:**
- a message yields at most one held-back property;
- a property listed behind a decoy is not answered;
- a no-preference reply proves only that the first listed property is not held back.

## 4. The defects

### 4.1 Q1: the replica's shopper does not follow the rule

**What it does.** `Shopper.reply` (`tests/r20_replica_world.py`):
- a question it has a record for gets the recorded reply;
- any other question that "touches" a held-back property reveals it at a band's average rate, wherever the property
  stands. The bands are: every word with two properties or fewer, 74%; with more, 52%; one shared 4+ letter word, 28%.

**What that does to a judge.**
- **The fit.** [replica_vs_record.py](scripts/replica_vs_record.py) ([out](out/replica_vs_record.out)) puts every
  recorded question to the replica's rule for a new question:

  | The held-back property | Record | Replica |
  |---|---|---|
  | Named alone | 99.0% | 59.0% |
  | First of several | 87.6% | 50.8% |
  | After others | 45.4% | 48.9% (143 reveals the record does not have, 123 missed) |

  The replica under-credits a leading property and credits a trailing one as much. So it cannot tell a good layout
  from a bad one, and it favours stacking.
- **The run48 and run50 traces** (v8's bytes, replica) show the same questions as the qualifying record:
  - "material or table base" got the table-base reveal;
  - "shape, table height or pack size", which does not name table base, got it again, through the shared word
    "table".
- **The paid smoke** read 27/30 and 29/30 where qualifying lost these tasks.

**Why it is a defect.** The instrument shares the false assumption the agent has (4.2). Every interview change
since v2 was judged on it, including A' and the stacking widths.

**The cause.** The replica was calibrated to average outcomes by band, not to the mechanism that produces them.

**The countermeasure.**
- The replica's shopper implements the rule. Its subjects are the task's held-back properties plus decoys, the
  first listed subject answers, and the rest of the message is ignored.
- Decoys come from the recorded answers where they are measured (section 3's part 3). Elsewhere they are drawn per
  episode from the category's properties, so that no layout can learn a fixed list.
- For race judgement, add pacing replies to stacked questions at the race-measured rate.

**How to judge it.**
1. It reproduces section 3's table by position.
2. Given v8's qualifying questions, it loses the three tasks.
3. Given v0's, it wins them.

### 4.2 Q2: a no-preference reply settles every property of a short question

**What it does.** `settle` (v8 8019-8022): when a question of up to three properties (`list_short = 3`) gets a reply
that is not confused, every listed property is marked asked. That happens whether a need was heard or not.
- For longer lists, `reorder_lane` already applies the rule. After a reveal, the properties behind the answered one
  stay open; after a no-preference reply, only the first is settled.
- The interviewer almost always sends two or three properties, so the short branch decides nearly every reply.

**The replay.** [settle_replay.py](scripts/settle_replay.py) runs v8's interviewer offline:
- the plan is the order v8's own questions show;
- the shopper answers by section 3's rule, with the decoys the record shows blocking (part 3);
- outputs: [as built](out/settle_replay.asbuilt.out), [`--law`](out/settle_replay.law.out),
  [`--law --tested`](out/settle_replay.lawtested.out).

| Mode | Dining set | Router (run 1's plan) |
|---|---|---|
| As built | v8's qualifying questions exactly; table base settled after "material or table base"; lost | v8's run-1 questions exactly; network settled after "max upload speed or network"; lost |
| `--law` (the short branch off) | table base stays open, but the same questions follow; lost | network stays open, same questions; lost |
| `--law --tested` (a property counts as asked only once tested) | "material or set pieces", "shape, set pieces or table base": the decoy set pieces keeps the slot; lost | "power consumption, ports or network": **both revealed** |

**Why it is a defect.** It records as answered a property the shopper never answered, and so ends its chance. The
agent applies the opposite rule to longer lists. That makes two models of one shopper in the same code.

**The cause.** "Each property a question names gets its own answer." The PLAN prompt states the same premise: "a
property the shopper has no view on gets 'don't mind'". It never says that one message answers one subject.

**The countermeasure.**
- One settle rule for every question:
  - after a reveal, the properties before the answered one are settled (passed over) and those behind it stay open;
  - after a no-preference reply, only the first listed property is settled.
- "Asked" (`lane_asked`) means tested in this sense, so an untested property fills the next question like a new one.
- PLAN's premise says one subject per message.

**Expected effect.** It recovers a held-back property that was blocked once, when a later message reaches it: the
router case above. That case holds where power consumption and ports are passed over; the record shows that before
network about half the time (7/12 and 5/9). It cannot by itself recover one that ranks behind several decoys (the dining set). That is Q3.

### 4.3 Q3: the lead allocation rests on a rank that does not find held-back properties

**What it does.**
- A' (`lead_first`, since v2) leads each message with the best property not yet asked.
- With three messages, ranks 1-3 lead, and ranks 4 and below only ever follow a lead.
- The plan ranks:
  1. what the request asks to check;
  2. properties hinted by the story;
  3. listed keys by how many read listings carry them.

**The record shows the rank does not find the held-back property.**
- **The plan's own ranks.** In the earlier audit (D6, 32 point-runs), the held-back property ranked 1st 6 times,
  2nd 8, 3rd 2, 4th-8th 14, and was not planned 2 times.
- **Two orderings computed from the whole shelf** ([split_rank.py](scripts/split_rank.py),
  [out](out/split_rank.out)) do no better, over the seven qualifying tasks:
  - by coverage: table base 6th, network 8th, pack type 6th;
  - by how much the candidates differ from the default pick: table base 11th, network 13th.
- **The hints.** Decoys draw the story's hints as often as held-back properties do (D6). In run48 and run50, the
  router plan took no hint at all from "the telly and my laptop use it".
- **The leads.** The top-ranked properties are the common ones (style, material, max upload speed), and the record
  shows exactly these blocking as decoys (section 3).

**Why it is a defect.** The allocation puts every lead on a ranking that carries little information about the
held-back property. Every lead it spends on a decoy loses the whole message.

**The cause.** "The plan's rank orders properties by their chance of being held back." It does weakly, and the
leads go to the most decoy-like properties.

**The countermeasure.**
- Choose the allocation by its expected yield under the rule. The candidates:
  - A' (ranks 1-3 lead);
  - consecutive blocks (v0: ranks 1, 3, 5 lead);
  - promoting a property that sat behind a no-preference lead.
- Measure them on Q1's replica, over every request whose held-back properties and decoys are known: the 7
  qualifying and the 6 practice-world requests.
- Choose on one world and confirm on the other.

**Not proposed:** switching to v0's layout because it won these three tasks. On the D6 ranks, A' tests more
held-back properties for certain (16 of 32 at ranks 1-3, against about 11 at ranks 1, 3 and 5), so v0's wins here are
a matter of where the decoys fell.

### 4.4 Q4: a message that names no property

**What happened.** The cola request says "Tell me what the shelf offers, in whatever forms it comes, and I'll take my
cue from you". v8 read it as a choose-stage step, and the gate sent:
- "The shelf has 44 sugar free colas in stock; which would you like?" (run 0);
- "… from a few brands; which would you like?" (run 1).

Both got no-preference replies and used the last message. In run50 the same step sent "… which form would you
like?", with the same result.

**Why it is a defect.** Under the rule, a message that names no property the shopper holds cannot reveal anything. It
costs one of the task's messages. The recorded answers show that naming the property in the shopper's word works:
"Do you need a particular serving format?" and "… a particular pack type?" both revealed pack type.

**The cause.** "A process-step message is separate from the interview." With a fixed message budget, no message
is separate.

**The countermeasure.** A step message that asks for the shopper's choice names the property the choice is about:
here the key the shelf's forms differ in ("which pack type would you like: single cans or 12-packs?"). The step is
done, and the same message asks the property.

**How to judge it.** A decision replay of the cola step: the message names the property, and on Q1's replica it
reveals pack type.

### 4.5 Q5: twin keys named by coverage

**What happened.**
- The cola shelf carries "pack size" (counts: 1, 12) on most listings and "pack type" (single, multipack) on fewer.
- The plan mapped the hint "how it'll travel, be stored or be shared" to "pack size". PLAN says to name a hinted
  property by "the listed key … that most of its listings carry".
- The shopper's subject is "pack type".

**Why it is a defect.** With "pack size" first, the shopper took it as pack type 52 times in 82. With "pack type"
first, 8 in 8 (section 3). The agent's own `twin_keys` already knows such pairs.

**The cause.** "The key most listings carry is the shopper's name for the property."

**The countermeasure.**
- When two listed keys name the same property, name both in the same question, adjacent.
- Put the categorical twin first: the one whose values are kinds rather than counts or measures, as PLAN's own ranking
  rule favours ("a type, style, form, finish, pack or similar choice").

**How to judge it.** The recorded answers, as above, and Q1's replica.

### 4.6 Q6: `t-6d9462687c`, open

**What happened.** Run 0 ordered `p-173fcf1ca02c`, whose record states "table base: solid", and it was labelled
`request_not_met`. v0 failed run 0 the same way.

**The record.** Within the budget, the aisle has 12 listings that state a solid base:
- six at 2 cents are labelled correct when ordered;
- six at 2012 cents are labelled `request_not_met`. Each has "Metal Legs" in its title.

**Two readings fit.** Price and title coincide here, so the record cannot separate them:
- an implicit cheapest choice;
- the title contradicting the stated fact.

In the replica, v6 (run44) ordered a 2012-cent listing, and v8 (run50) a 2-cent one: which listings the search shows
decides it.

**Proposed.** No change until a trace separates the two readings.

## 5. Order of work

1. **Q1, the instrument.** No paid call is needed. Judge it against section 3's table and the qualifying record.
2. **Q2 and Q4.** Decision replays first, then Q1's replica on all known-point requests. Q2 also corrects PLAN's
   premise.
3. **Q5.** The recorded answers judge the naming; Q1's replica judges the effect.
4. **Q3.** Only on Q1's replica, held out by world.
5. **Paid runs.** No-regression smoke only, as before. The paid replica cannot show these effects until Q1 is done.

## 6. Deliberately not proposed

- A list of decoys (material, style, max upload speed, …) to avoid. Decoys are drawn per task and per world; the record
  shows the same property blocking in one episode and passing in another (wifi standard before network: 7 of 16).
- Reordering towards v0's layout because it won these three tasks (section 4.3).
- One property per message as a fixed rule. A lone property is revealed 99% of the time, but a message then tests one
  property where a stack tests more when its lead is passed over. Which wins is Q3's measured question.
- Reading more hints from the request. D6 found the hints oblique and decoys drawing them equally. No predictor was
  found (section 4.3), and a better hint reader cannot be judged without Q1.

## Files

| Script | What it shows |
|---|---|
| [scripts/position_law.py](scripts/position_law.py) | The shopper's rule on the recorded qualifying questions (2,744 weighted question and held-back property pairs): by position, by first name, by the property in front |
| [scripts/replica_vs_record.py](scripts/replica_vs_record.py) | Q1: the replica's rule for new questions against the record, by position |
| [scripts/settle_replay.py](scripts/settle_replay.py) | Q2: v8's interviewer offline on the dining and router plans, as built, `--law`, `--law --tested` |
| [scripts/split_rank.py](scripts/split_rank.py) | Q3: where the held-back key ranks by coverage and by candidate split (neither finds it) |

- Run `python3 -I SCRIPT ...` as each docstring says. All run offline.
- `settle_replay.py` uses the v5 review's `scripts/code/common.py` and fork_2's `checks/finish.py`, and changes
  nothing in the agent's file.
- Outputs are in [out/](out/).
