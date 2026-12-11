# Review of fork_2 v3: our miner's weaknesses and their root causes (December 11, 2026)

For: the user and Kevin.

**The user's principle for this review** (translated): "Updating to fit an environment that changes every race can
never raise performance. Work out what our miner's weaknesses are and where their root causes lie, and remove the
defects. Review v3 on that principle."

**What was reviewed.**
- **The version.** [`forks/fork_2/agent_v3.py`](../../forks/fork_2/agent_v3.py) (build U3: E', A'', H, P-cost,
  P-gate), SHA-256 `d16586b82345581c…`. It was frozen in `a303b76d5`, with its plan, build log and post-v3 notes as
  committed at `6f537903f`.
- **What the measurements use:**
  - fork_2's 17 paid R20 replica runs, 490 episodes of fork_2 builds, control slots excluded;
  - its basket runs;
  - the race data already harvested.
- **What was not done.** No fork_2 file was changed, and no paid call was made.

**How a root-cause fix is told from an environment fit.**
- **A root-cause fix** names an assumption in our code that is false in every world, or a contradiction that our own
  code can detect. Example: "the check model's refusal outranks the code's proof".
- **An environment fit** leans on a regularity seen in some worlds: a race's reply rates, a shopper dialect, reply
  phrasing, a catalogue or a replica artefact. If the next world differs, the fit does nothing, or does harm.

## 1. Summary

| | Finding |
|---|---|
| **v3's packages** | E', P-cost, P-gate and A'' remove real defects of our own code. They are root-cause fixes, and the v2 review's F1-F7 no longer reproduce. **H is an environment fit.** It keeps a heard requirement only if the shopper's reply contains the property's words. That holds for the reply templates of the races seen so far. It drops true requirements when a shopper answers with the value alone ("Cotton only, please.": section 2). |
| **What v3 does not touch** | The miner's largest measured weakness: **the same agent wins and loses the same task from run to run.** In 17 replica runs, 10 of 30 tasks were sometimes right and sometimes wrong, and no task was always wrong. Every loss is on a task the line also wins. v3's own guards failed on exactly this (run37 26/30, run38 16/24), and the adjudication called it "model variance". |
| **Where that comes from** | **Decisions the code can compute are left to a model, and two judges are left without a rule.** In 13 of 40 losses, a listing the replica labels correct, and whose record states every stated requirement, was in the agent's own prompts. In 4 of the 5 not-the-best-option losses, the code itself named the cheaper correct listing in the checkout check's prompt, and the check model passed the dearer cart (section 3). |
| **Other invariant weaknesses** | **Reading.** The request reading is adopted without a consistency check (section 4). **Search.** Lines silent on a stated requirement are ordered without the item's listings being searched for a proven one (section 5). |
| **The update loop itself** | It measures on recorded environments with too much noise to see the changes it makes (section 6). |

## 2. v3's packages, judged by the principle

| Package | What it fixes | Root cause or environment? | Evidence |
|---|---|---|---|
| **E'** (strict overrule) | E dropped a check refusal with a loose, wrong item, or on malformed output | **Root cause.** "A loose match is proof" is false in every world. | v2-review cases rerun on v3: 17 of 18 refused, as v1 does. The 18th, a variant list, is kept on purpose (D20 audit). `case1_full` no longer orders. |
| **P-cost** (two-part projection) | The per-character projection ignored output cost and passed the ceiling | **Root cause.** Output cost does not scale with input in any world. | Kevin's `cost_replay`: 0 overshoots on runs 25-34 (v2's rule: 1) |
| **P-gate** | The choose gate re-sent its question after a hold | **Root cause.** A code defect. | `choose_hold`: one message |
| **A''** (leads in plan order, per item) | A''s lead order was undone in wide mode, and leads were counted over all messages | **Root cause** for these two code defects. A' itself rests on the shopper's one-subject rule, read in the world generator's code (D44) and seen in both races 49 and 50 (position -25 points in each). That is a property of the generator, not of one race. | `lead_sim`: case D leads ranks 1, 2, 3; case F asks ranks 1-4 of the first item |
| **H** (drop a need whose property words are not in the replies) | The reply reader invented "speed: quick" and "season: fall/winter" from no-preference replies | **Environment fit.** See below. | [out/h_value_only.out](out/h_value_only.out) |

### H depends on the reply template

**What it does.** `named_needs` (agent_v3.py 8112-8125) keeps a heard need only when every word of its property
appears in the shopper's answers. The question text is not consulted.

**Reproduced** ([`scripts/h_value_only.py`](scripts/h_value_only.py)):
- these true requirements are dropped:
  - "What material would you like for the shirt?" → "Cotton only, please.";
  - "What colour …" → "Navy, nothing else.";
  - "What size …" → "It has to be a large.";
  - "What pack type …" → "Singles only, no multipacks.";
- only "I'm firm on material: cotton." is kept.

**Why it holds today.** The race shoppers of races 47-48 name a property in their firm replies. Of 253 replies
matched as firm, 203 named the property asked. The others named the property they revealed instead ("pack size"
asked, "pack type" answered), or were not firm replies at all. Kevin's replay (78 needs, races 49-50) agrees.

**Why it is still a problem.**
- **It is the template, not the requirement.** H works because ORO's reply template is "… on PROPERTY …", not
  because a requirement needs its property named.
- **Shopper phrasing is part of what changes.** Race 50 brought a new dialect. A world whose shopper answers with the
  value alone loses every revealed requirement without any sign, and the order then misses it.
- **The real defect is elsewhere.** The reader writes a need that the reply does not state.

**Root-cause direction.** The reader cites the reply's words that state each requirement. Code keeps a need only
when that quote is in the reply and states a value, whatever the template.

## 3. Weakness 1: computable decisions are left to a model, and two judges have no rule

**Measured** ([`scripts/loss_classes.py`](scripts/loss_classes.py), [out](out/loss_classes.out)). All fork_2
replica runs give 490 episodes: 40 losses and 3 unjudged orders.

| What the agent had | Losses | How it ended |
|---|---|---|
| A correct listing that states every stated requirement was in its prompts | **13** | 5 not the best option; 5 no order (wrong decline); 2 ordered a line silent on a stated requirement; 1 other |
| No correct listing ever in its prompts, order states the requirements | 20 | 10 needs not found, 10 request not met (hidden needs: the dialogue) |
| No correct listing ever in its prompts, order silent on a stated requirement | 6 | Section 5 |
| A correct listing in its prompts whose record does not state every requirement | 1 | No order |

- **Every lost task is won in other runs.** 20 tasks were always right, 10 sometimes right, and none always wrong.
- **The task outcome is a draw for a third of the tasks.** Examples:
  - `t-3254025544` 8/17;
  - `t-6fd2a792df` 8/16;
  - `t-a9bf915ffc` 12/17;
  - `t-b47de9595e` 13/16;
  - `t-32cbbe307e` 14/16.

### 3a. The pick rule is left to the check model

**Measured** ([`scripts/cheaper_in_check.py`](scripts/cheaper_in_check.py), [out](out/cheaper_in_check.out)). In 4 of
the 5 not-the-best-option losses, the code wrote the cheaper correct listing into the checkout check's prompt, under
"OTHER LISTINGS THAT COULD CHANGE THE VERDICT", as "cheaper than [the cart line] and stating nothing against item 1".
The check model answered `{"ok": true, "problems": [], "better": []}`.

| Run | Task | Ordered | Named as cheaper | Notes |
|---|---|---|---|---|
| run23 | `t-b47de9595e` | 4290 | 2290 | |
| run25 | `t-32cbbe307e` | 4818 | 3500 | |
| **run37 (v3)** | **`t-32cbbe307e`** | **4161** | **3500** | The cheaper listing's record says "material: 100% cotton", exactly the stated requirement |
| **run37 (v3)** | **`t-b47de9595e`** | **4290** | **2290** | |

**The wrong assumption.** "The check model will apply the pick rule to the listings the code shows it."

**Why it is false in every world.** The pick rule (cheapest, most, least) over listings the code has proven is
arithmetic. The model does it only sometimes, and the same task flips between runs (`t-32cbbe307e`: 14/16,
`t-b47de9595e`: 13/16).

**Where E and E' stand.** They touched only the other direction, a refusal of a good cart. A pass of a bad cart has
no backstop.

**Direction.** At checkout, under a pick rule, the code itself compares the cart line with every read listing of the
item that proves every requirement in force (the strict proof E' already has). When one beats the line by the pick
measure, code swaps it, or refuses with that listing named. No model is asked.

### 3b. Wrong declines from two disagreeing judges

**Measured.** The six wrong declines with a correct listing in view (five of them provable) all end at the step
limit (34-38 of 38), after `ruled_swap`, `late_ruled_decline` and `forced_refuse`, or after a model review's hold:

| Task | Runs |
|---|---|
| `t-a9bf915ffc` | run27, run29, and **run35 (v3)** |
| `t-3254025544` | run12, run14 |
| `t-e622afe641` | run16 |

**The wrong assumption.** "When the code's proof and a model's verdict disagree, alternating between them converges."
Each swap costs steps, and the finish rule then declines what neither judge ruled out.

**Why it is false in every world.** Steps are finite in every world, and two judges that disagree on the same
evidence will disagree again.

**Where E' stands.** It settles one form of the disagreement: a refusal the code proves wrong. The others remain, so
`t-a9bf915ffc` declined again under v3.

**Direction.** One stated order of authority over the same evidence:
- the code's strict proof of a requirement outranks a model's opinion on that requirement;
- a model's objection that the code cannot test (the kind of product, for example) stands;
- a line once settled is not swapped again without new evidence.

Under Kevin's scoring rule C, no decline is made while a proven candidate exists for every item.

## 4. Weakness 2: the request reading is adopted without a consistency check

**Evidence** (build logs v2 and v3; fork_1's run28/29 analysis):
- **A per-item budget read as a basket total.**
  - Basket 4 (`t-2f74bb051d+…`) was read with a total of 2800 in run30, run32 and run38 (basket 2 there). The
    request's sweatshirt limit is 8300. Each time the basket ended without a purchase.
  - The same prompt was read correctly in other runs; Kevin found it byte-identical in run26, run28 and run30.
- **A stated requirement dropped.** run38 basket 6's reading dropped the jam's "pack type: large serve pack".
- **A requirement written under another property** (fork_1, same replica). "occasion: formal" became "style: formal",
  so a contradicting listing passed.

**The wrong assumption.** "One model reading of the request is the task." Its output is used as the source of every
budget and requirement, with no check against the text it came from.

**Why it is false in every world.** A per-item limit above the basket's total is a contradiction the code can see,
whatever the store. A sentence of the request that states a constraint but maps to no need is detectable by its
words.

**Why it was left.** It was not packaged because it is "model variance on an ambiguous sentence, on one replica
basket". That is the symptom view: the variance is the defect, and the check is invariant.

**Direction.** Code checks of the reading against the request:
- budget arithmetic (a total below any item's own limit, or a total equal to one item's limit, is read per item);
  **Correction (v4 review, December 11).** This is not a contradiction in every world: a request may cap the whole order
  below one item's own limit. Use it to prompt one re-reading with the sentence quoted, never to drop a total by code
  ([v4 review](../review-fork2-v4-2026-12-11/README.md), section 4);
- every number with a currency unit lands in a budget;
- every "has to / must / only / at least" sentence lands in a need.

On a failed check, re-read once with the conflict named.

## 5. Weakness 3: a line silent on a stated requirement is ordered without searching for a proven one

**Measured** (section 3 table):
- **No proven listing ever found.** 6 losses ordered a line whose record does not state a stated requirement, with no
  correct listing ever in the prompts.
- **A proven listing in view.** 2 more did so with one in view.
- **v3, run37, `t-3254025544`.** It ordered `p-49ac068a9d5b` (18 cents, no pack type stated) for "pack type:
  single". The four correct listings (59-71 cents, single cans) never appeared in any prompt, and the check passed
  the cart.

**The wrong assumption.** "When the shelf shows no proof, a silent line is the best available." The search that would
show proof was never made.

**Why it is false in every world.** Whether a proven listing exists is a question code can put to the store, by
searching the item with the required value and paging its results before it settles for silence. It is not a
property of the world.

**Direction.** Before ordering a line silent on a stated requirement, code searches the item's listings for that
value and pages them while steps allow. The line is ordered silent only when none states it.

## 6. The update loop measures the environment, not the defect

**What the loop measures with:**
- **Paid guards.** Single runs, at about 92% correct with binomial noise of about 1.5 tasks per 30-goal run. 10 of 30
  tasks flip from run to run. A guard of "27/30" cannot see a change of one or two tasks, which is the size of every
  package.
- **A race-shaped check.** `race_shopper.py` is calibrated to race 49 and race 50 reply rates. Its numbers move with
  the calibration (A': 44% against 54%). Optimising against it tunes to the last two races.
- **The replica.** It carries known artefacts: its pacing counter refuses any question with "or" (v2 review, F10).
  It has no process check, and the process check is the race's first failure class.

**What happened under this loop:**
- **v0 (`train` v1)** was built from replica packages. It scored **0.3389 in race 50**, rank 108, below its own source
  `sasu_v8` (0.3778, rank 32). The paired comparison: dialogue -4, ending -4.
- **v3.** Its guards failed (26/30, 16/24). The adjudication found no v3 mechanism in the losses, which is correct.
  But the losses are the instability of section 3, which no package addresses.

**Why this is a root cause too.** A loop that judges changes by recorded environments and noisy single runs rewards
whatever fits the last environment. It cannot show that a defect was removed.

**Direction.** Judge invariant fixes by replaying decisions, deterministically, on recorded evidence:
- given the observations an episode had, does the code now pick the proven cheapest?
- does it decline while a proven candidate exists?
- does it order a silent line before searching?

These replays need no model and no calibration. They hold in any world, and they are exact for the decision changed.
The `loss_classes` and `cheaper_in_check` tools here are a start.

## 7. What this means for the submission decision

- **v3 against v2.** v3 is the better version: it removes F1-F7 and the run-cost overshoot. H's risk is low in the
  worlds seen, but it is a template dependence that should be replaced, not kept.
- **What v3 leaves.** The largest invariant weaknesses: the pick rule left to a model, judges without a rule, an
  unchecked request reading, and silent lines ordered without search. They are what moves the same task between win
  and loss, and race 50 showed this line below its source.
- **What the next update should be.**
  - Remove those defects (sections 3-5), each measured by an exact decision replay (section 6).
  - Leave out further world-dependent tuning: stacking per world, calibrated rates, reply phrasing.
