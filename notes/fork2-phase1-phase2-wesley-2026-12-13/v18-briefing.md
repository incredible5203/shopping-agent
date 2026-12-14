# fork_2 v18: briefing for the builder

**Written.** December 14, 2026, 04:30 to 05:45 UTC, by Wesley's Claude session, on the user's instruction to brief
Kevin for the v18 build.

**For.** Kevin and Kevin's builder session, which owns fork_2's builds.

**How to read it.** Every statement here is a claim for the builder to check (AGENTS.md, "Review assessment").
Each names the script, output or file that carries it. Paths are relative to this folder unless they start with
`forks/`. Runs are under `/work/_tensor/oro/local-runs/wesley-2026-12-13/`.

## 1. In brief

**v18 is v17 with two changes: six functions, one prompt, one new helper.**

| | Change | Functions | What it is for |
|---|---|---|---|
| **B** | The cart judge is told each cheaper listing's category, and a heavy review is not undone by a light one | `CartCheck.short_record`, `CartCheck.check_cart` | cheapest-rule tasks where the cheaper listing's title names another kind of product |
| **C** | The planner picks among the keys it has read, names a misspelt key properly in a field of its own, and replies with nothing but the JSON | `Interview.lanes_in_order`, `question`, `ask_text`, `told_about`, the `PLAN` prompt, new `_spelt_alike` | questions about properties no listing carries; misspelt keys; a plan reply that carries its working |

- **A reference implementation exists**: [`arms/v17_j5k6.py`](arms/v17_j5k6.py), built from v17's own bytes
  (788,326 bytes, `270f1604…8c96`). It is an evaluation arm, not a submission candidate.
- **Measured on the local matrix** (six cells, four seeds, 568 episodes; section 3): 75.2% of one-item episodes
  against v17's 72.7%, 163 basket goals of 212 against 161, more held-back needs heard (69 against 64 of 128), no
  episode above the ceiling. All 38 of the fork's offline checks that take only an agent file give the same
  result as on v17.
- **Why now.** v17 passed 25 runs of 180 in race 53 and its source 34
  ([`out/race53_check.out`](out/race53_check.out)); by the race index it was not carried (the study named in
  section 5, its section 3). The readout registered before the race
  ([pre-registration](../review-fork2-v17-wesley-2026-12-13/race53-readout-preregistration.md)) says that at
  this level the bundled build of phase 1 becomes the next submission as soon as it passes its judge.
- **What v18 is not.** Neither change answers what cost v17 race 53: 66 declines against the source's 48, many
  with steps unused (section 5). The local matrix did not predict race 53, so the figures above show that the
  changes do what they are for and do no harm here. They do not say what v18 will score.

**Three things changed since [the phase 1 plan](phase1-plan.md) was written. Each is my correction or revision,
made on December 14 while preparing this briefing.**

1. **The cart judgment is the fifth design, not the fourth.** The plan said v17's code kept the cheaper listing
   out of the judge's view. It did not: the judge saw the listing in every check and passed over it, because the
   short record gave a title that says "Blouse" and no category (section 2.1). One of the fork's own offline cases
   (`forks/fork_2/checks/picks.py`) exposed the fault in my fourth design.
2. **Seven functions of class P do not return to the source in v18.** Class P is the plan's name for the fork's
   record-reading functions, class E for its end-path rules, the cart check among them. The plan's rule returns
   the seven. Measured beside each other, the two compositions are level on the matrix, the return changes eight
   of the fork's own offline cases and one basket goal, and it reaches the decline path, which the matrix cannot
   judge (section 4).
3. **The plan's prediction for race 53 was wrong** by about nine runs (it said: within a few runs of the source
   on one-item tasks, ahead on several-item tasks).

## 2. What to build

Start from v17's bytes. The reference holds the result; [`scripts/compare_build.py`](scripts/compare_build.py)
compares a candidate with it function by function, docstrings aside:

```
python3 -I -B notes/fork2-phase1-phase2-wesley-2026-12-13/scripts/compare_build.py forks/fork_2/agent.py
```

On v17 it lists exactly the six functions, `_spelt_alike` and `PLAN`
([`out/compare_v17_reference.out`](out/compare_v17_reference.out)). On a finished build it should end with "the
candidate holds the same code as the reference", unless the builder changes a point of 2.1 or 2.2 on purpose.

### 2.1 Change B: the cart judgment

**The assumption that does not hold.** "A short record of title, price and the needed properties tells the judge
enough about a cheaper listing." The store's category decides what kind of product a listing is, and the short
record leaves it out.

**The evidence** ([`out/check_views.out`](out/check_views.out), from the recorded check prompts; two
cheapest-rule tasks, four cells, four seeds):

| Arm | Checks that list other listings | The accepted listing is among them | Its record carries the category | The reply names it as better | Episodes passed of 32 |
|---|---|---|---|---|---|
| v17 | 16 | 16 | 0 | 0 | 16 |
| The source at its own spend limits (full records) | 43 | 13 | 13 | 13 | 27 |
| The reference for v18 | 14 | 14 | 14 | 14 | 29 |

v17's record read "Textured Sheer Lined Flutter Sleeve Blouse | price 2290 | colour: light brown", and the judge
kept the dearer cardigan. With "aisle_name: Women's Sweaters and Cardigans" added, the same judge answers "a
cheaper listing fits the request … it is in the Women's Sweaters and Cardigans aisle".

**The change**, as in [`arms/build_j.py`](arms/build_j.py), variant `ej5`:

1. **`short_record`**: after the price, add the listing's category field as the store names it
   (`category_key()` and the record's value for it). Nothing else in the record changes.
2. **`check_cart`, a named cart is kept**: a cart of one line that is the first listing the last heavy review
   named as better is not reviewed again, as long as no requirement has changed since. Under the ceiling the
   second review falls to the light model and turns the verdict round: in the source under the ceiling the heavy
   review named the accepted listing 10 times, the run took it 8 times, and 1 episode passed
   ([`out/review_follow.out`](out/review_follow.out)).
3. **`check_cart`, a review stands once**: a cart the heavy review found not right, naming a better listing, is
   refused once more when it comes back unchanged. After that it goes through as before.
4. **`verdict_listings` is not touched.** The fork's own list, with its rulings and its rule on silence, stays.

**Measured.**
- Three cheapest-rule tasks, four cells, eight seeds, 96 episodes an arm
  ([`out/j_triage_e5.out`](out/j_triage_e5.out)): 80 passed against 62 without the change (24 wins, 6 losses,
  z = +3.29). By task: 31 and 23 of 32 against 19 and 16; the third task, which asks for sleeves "not short", 26
  against 27. No episode above the ceiling; 42 carts kept without a second review.
- My fourth design, which widened the list, passed 74 and lost that third task (21 of 32).

**What the prototype leaves to the build.**
- It tells a heavy review from a light one by the call's cost (at least $0.004). Read it from the call's model.
- It keeps its state in attributes made on first use (`review_named`, `review_stands`). Put them where the
  check's state lives.
- "A named cart is kept" is measured for one-line carts only. Applying it line by line to baskets is a change of
  its own and has not been run.
- The label is the field `category_key()` returns. In the reference's runs 191 of 192 short records shown to
  the judge carried it, and it was the category field every time (`aisle_name`, `group_name`,
  `product_department`). The fork's own `category_key` stays in v18 (section 4).

### 2.2 Change C: the planner rule in its final form

**The assumptions that do not hold.**
- "An unwritten preference may be on a property that no listed key names." All 331 held-back names known from
  races 49 to 52 are on a key of the item's listings; a question led by a name the model wrote itself revealed
  nothing in 121 questions of the control and 103 of v17.
- "A key's spelling is the property's name." The shopper answers to the proper name.
- "A prompt that ends with 'ONE JSON object and nothing else' gets one." The plan call uses no reasoning tokens,
  so the model works in its reply: v17's plan replies carry prose before the JSON 17% of the time (83 of 480).

**The change**, as in [`arms/build_k.py`](arms/build_k.py), variant `k6` (its `EDITS`, `REPAIRS` and `SLOT`
lists are the exact replacements; they apply to v17's text unchanged):

1. **`PLAN`**: five sentences change.
   - The planner chooses among the listed keys of the item and names nothing else.
   - A hint chooses the listed key it points at, and gives no pick when none fits.
   - The label is the key's name with an evident misspelling put right.
   - The reply instruction: "Work this out without writing it down: your whole reply is ONE JSON object, with no
     word before or after it".
   - The reply has a field `spelt`, written before the picks: every listed key with an evident misspelling, with
     its name put right, whether picked or not.
2. **`lanes_in_order`**:
   - a pick that names no key read for the item is left out of the question order (trace `plan_unlisted`);
   - a pick or a `spelt` entry that is another spelling of a key read (`_spelt_alike`) stands for that key, and
     the question says the name the model gave (trace `respelt`);
   - when the item owns no category label, the keys a name may stand for are every key read, for a one-item
     request.
3. **`question`, `ask_text`, `told_about`** say and test a key by the name given; a message never says one name
   twice.
4. **`_spelt_alike`**: the same letters once spaces are dropped, or two neighbouring letters swapped, or one
   letter added or left out. A changed letter does not count ("frame height" and "frame weight" stay apart).

**Measured** ([phase 2 study](phase2-verification.md), sections 6.3, 6.4 and 6.6).

| | v17 | v17 with change C |
|---|---|---|
| Questions led by a name no key read carries (clean cells, one seed) | 24 of 360 | 0 |
| Plan replies with words before the JSON (one seed) | 24 of 120 | 0 |
| Cost of the plan call | $0.0063 | $0.0058 |
| Misspelt keys, 98 episodes: held-back needs heard of 112 | 28 | 71 |
| Misspelt keys: episodes passed of 98 | 29 | 58 (34 by the new form only, 5 by v17 only; z = +4.64) |
| Keys of 360 race tasks: keys in the shopper's own words that the `spelt` field would rename (measured with the control's prompt, which carries the same reply instruction) | | 0 of 316 |

- Without its written working the model names a property no listing carries now and then (5 episodes of 480 on
  the control base). The check in `lanes_in_order` leaves it out, which is what it is for.
- On the control base, over six runs, the rule is worth about two points of one-item passes and 4 to 17 more
  needs heard of 128. One run cannot show two points (phase 2 study, section 6.5).

## 3. What the reference measures

[`out/matrix_v18ref.out`](out/matrix_v18ref.out). Six cells of the replica (four one-item cells of 30 tasks, baskets
of two and of three goals), four shopper seeds, 568 episodes an arm, paired on cell, seed and task or goal.

| Arm | One-item cells | Basket goals of 212 | Baskets complete of 88 | Needs heard of 128 | Largest episode |
|---|---|---|---|---|---|
| The source under the team's ceiling | 67.7% | 121 | 28 | 59 | $0.0349 |
| The source at its own spend limits | 73.8% | 127 | 31 | 66 | $0.0756 |
| v17 | 72.7% | 161 | 49 | 64 | $0.0345 |
| **The reference for v18** (`v17_j5k6.py`) | **75.2%** | **163** | **49** | **69** | $0.0348 |
| The same with seven functions of class P returned (`arm_v18_ref.py`; section 4) | 77.7% | 158 | 47 | 76 | $0.0332 |

| The reference for v18, paired | One-item cells | Basket goals |
|---|---|---|
| against v17 | 48 wins, 36 losses; z = +1.31. By cell: A +6, B +9, C 0, D −3 | 13, 11 |
| against the source at its own limits | 39, 32 | 44, 8; z = +4.99 |
| against the source under the ceiling | 69, 33; z = +3.56 | 51, 9; z = +5.42 |

- **The gain over v17 on one-item cells is 12 passes of 480.** Two runs of one and the same arm differ by 14 to
  19 passes (phase 2 study, section 6.5), so the total alone is not a finding. What carries change B is the
  triage of section 2.1, and what carries change C is the table of section 2.2.
- **No harm shows**: no cell below v17 beyond chance, baskets level, no episode above the ceiling, no error,
  hang or soft crash in 568 episodes. On the two tasks of section 2.1 the reference passes 29 episodes of 32,
  v17 16.
- **The fork's own offline checks** ([`out/fork_checks_v17_j5k6.out`](out/fork_checks_v17_j5k6.out), from
  [`scripts/fork_checks.py`](scripts/fork_checks.py), which runs them read-only): 37 of 38 give the same output
  as on v17. The other, `picks.py`, passes 8 of 8 on both and differs in the record it prints. Ten checks were
  not run, because they write files or need run records; `hidden_needs.py`, `value_match.py` and
  `lead_allocation.py` read the plan or `told_about` and are the ones to look at.

## 4. Left out on purpose: the return of seven functions of class P

The phase 1 plan's rule returns `CatalogRows.category_key`, `better_key`, `SearchRank.near_gap`, `near_hold`,
`CartFit.missing_items`, `states_needs` and `states_value` to the source's text, because class P as a whole showed
no gain (z = −0.58). I built that composition too ([`arms/arm_v18_ref.py`](arms/arm_v18_ref.py)) and ran it beside
the reference.

| The seven returned, against the seven kept | |
|---|---|
| One-item cells | 38 wins, 26 losses; z = +1.50 (cell B: 17, 9) |
| Basket goals | 7 wins, 12 losses (three-goal baskets: 1, 9) |
| Every cell and basket goal | 45, 38; z = +0.77 |

**The matrix does not separate them. Three things speak against the return in this build.**

1. **Class E reads the proof that changes.** `states_needs` decides whether a cart line counts as proven, and the
   fork's cart check lists alternatives for a line no record proves. With the source's proof that list is in 25%
   to 31% of one-item checks, with the fork's in 15% ([`out/unproven_lines.out`](out/unproven_lines.out)). One
   basket goal follows it: the jam goal passes 7 times of 16 with the seven returned and 15 of 16 with them kept.
2. **Eight of the fork's own offline cases change**
   ([`out/fork_checks_v18ref.out`](out/fork_checks_v18ref.out)):
   - `evidence.py`, 9 of 13 to 5: with one shelf and one brand in view the source takes the brand field for the
     category; "formal, not casual", "100% cotton, nothing blended" and an excluded list are no longer proven;
   - `reading.py`, 8 of 9 to 5: three capability ranges are no longer proven;
   - `finish_rule.py`, 4 of 6 to 3: an older hold holds a "single" line again.
3. **The seven feed the decline path, and that is where race 53 was lost.** The source's fills at a decline run
   on `states_needs`. No cell of the matrix reaches a decline fill. In the fork's cases the source's proof proves
   less than the fork's; what that does to fills and declines in race worlds is not measured.

**What would settle it:** the builder's decline replay on race bodies
(`forks/fork_2/analysis/v17-build/decline_replay.py`), run on both compositions. If the return is not worse there,
it can go into a later version as a change of its own. Its build notes: the seven take the source's text;
`_shelf_named` and its two constants go; the source's `CartFit.unheld_kinds` comes back; the three other source
helpers my arm carries (`CartLines.cheaper_read`, `others`, `showing_order`) are called by nothing and stay out.

## 5. What v18 does not answer: race 53

[`out/race53_check.out`](out/race53_check.out) re-reads the public bodies. The full reading is section 6.3 of
[the study of XING v2](../xing-v2-vs-fork2-wesley-2026-12-14/analysis.md), written by another session of the same
user and not committed when this briefing was written.

| Race 53, 180 runs | v17 (`train`) | `sasu_v8` | XING v2 |
|---|---|---|---|
| Passed | 25 | 34 | 42 |
| Declined | 66 | 48 | 27 |
| Failed as "request not met" | 69 | 51 | 32 |
| Failed as a process miss | 76 | 85 | 70 |
| Median steps of a run that declined | 61 | 83 | 70 |
| Passed by world | 14, 0, 11 | 20, 0, 14 | 21, 3, 18 |

- **v17 declines more than its source and earlier in the run.** The other study's reading (INFERRED there): under
  the ceiling of $0.0377 the guard refuses the loop's next call on long tasks, the loop waits and leaves. By that
  study race 53's worlds had median step limits of 46 to 80.
- **The local matrix cannot show this.** Its tasks are short: v17's median one-item episode takes 13 steps and
  costs $0.0127, and the guard refused a light-model call in 2 of its 568 episodes.
- **Nothing in v18 changes it.** A change that does needs a cell with long tasks, and a decision on the ceiling
  that is the user's (AGENTS.md, "Run cost and key refusals", rule 3: large tasks fit by spending less per step).

## 6. Not in v18, with the reason

| Candidate | State | Where |
|---|---|---|
| A name left behind an answered one stays open (H5) | cause in the code and in the bodies; about 0.3 runs a race; not run. One condition in `Interview.settle` ([`arms/control_h5.py`](arms/control_h5.py)) | phase 2 study, 3.7 |
| One property a message at a budget of two (H1) | gains where the shopper refuses lists, loses where it does not; needs the user's decision | phase 2 study, 6.1 |
| A wide last question (H3) | small, inside the noise | phase 2 study, 6.1 |
| Asking again after "I did not follow" (H2) | not supported | phase 2 study, 6.1 |
| A requirement no record states does not veto a cart (D1); the category decides the kind in code (K1) | causes seen on single tasks; no prototype. Change B gives the judge the category; it is not K1 | phase 2 study, 2.2 and 4 |
| Lower guard estimates | no gain, and two episodes above the ceiling | phase 1 plan, 4.5 |
| The three value-matching functions of class P where facts are respelt (cell B: 11 wins, 20 losses) | cause not found | phase 1 plan, 4.6.3 |

## 7. Gates and the judge

**The builder's own gates come first**: size below 900,000 bytes; the submitted source explains nothing (the
`PLAN` wording is instruction, and the four new trace kinds are `named_cart_kept`, `review_stands`, `plan_unlisted`
and `respelt`); the offline checks; the ceiling; the smoke on the bytes to freeze.

**The exit judge of the phase 1 plan** (its section 6, WP5), on the frozen bytes:

- the candidate on the six cells at four seeds, paired against v17, the source under the ceiling and the source
  at its own limits; the runs of those three, of the reference and of the composition of section 4 are in `e10/`
  (links) and need not be run again;
- **passes when**: not below v17 or the control at z ≤ −2 in any cell; not below the source at its own limits
  over the one-item cells; no soft crash; no episode above $0.0377;
- **and when it agrees with the reference**: a build that holds the same code should land within 18 one-item
  passes of 361 and near 163 basket goals. A larger gap means the build differs from the reference somewhere.

```
# from the repository root, after the candidate is committed (the runner stages it from a commit by SHA-256)
N=notes/fork2-phase1-phase2-wesley-2026-12-13; R=/work/_tensor/oro/local-runs/<a new folder>
B=$(git rev-parse HEAD); ARM=v18:forks/fork_2/agent_v18.py:<sha256 of the file>
for s in 0 1 2 3; do for c in A B C D K2 K3; do echo "$R $B $ARM $c $s 1.5"; done; done > $R/jobs.txt
python3 -I -B $N/scripts/key_headroom.py 11          # the key's limit and the account's credit, numbers only
xargs -P 24 -L 1 bash $N/scripts/run_cell.sh < $R/jobs.txt > $R/wave.log 2>&1
# link the reference runs beside the new ones (as e10/ does), then:
python3 -I -B $N/scripts/matrix_report.py $R v17 v18b v18
```

- **Cost and time**: about $8 and 20 minutes for one arm. `run_cell.sh` names Wesley's key file; either change the
  path in a copy, or this session runs the judge on the frozen bytes.
- **Read only whole episodes**: no call with status 402 or 403, some spend
  ([`scripts/paired_valid.py`](scripts/paired_valid.py)).
- **What the replica does not judge**: on its one task with two held-back needs it passes episodes that heard
  one of the two (57%); in the races no such run passed (phase 2 study, 3.7).

## 8. Decisions of the user (December 14, about 06:05 UTC)

The first version of this briefing left three things to the user. The user answered them, in these words
(translated):

1. **Race 54.** "Whether to submit for race 54 will be decided later." The build goes on; submission waits for
   the user. (The other study gives 19:00 UTC on December 14 as the close of race 54's qualifying.)
2. **Class P.** "Class P stays as v18 treats it and is not returned." Section 4 stands as written: the seven
   functions stay as v17 has them.
3. **The ceiling.** "The ceiling: if it is a limit that the validator's actual evaluation permits, it is allowed."
   - **How I read it:** the team's own margin of 80% of the run cap (AGENTS.md, "Run cost and key refusals",
     rule 1) no longer binds a fork build; the bound is the validator's own cap, $5 a race run of 90 tasks and $2
     a qualifying run of 30, with the validator's share counted. For a guard that holds for any task mix (rule 3
     of the same section, which the user did not change) that is $0.0489 an episode in place of $0.0377. In v17's
     source it is one constant: `CAP_SHARE = 0.8` becomes `1.0`, and `SPEND_CEILING` and both spend limits follow
     ($0.0342 soft, $0.0489 hard).
   - **It is not in section 2 yet.** What the higher ceiling does to the reference is being measured (long
     baskets, where the ceiling binds, and the six cells of the matrix for harm). The result will be added here as
     section 2.3. Until then the builder leaves `CAP_SHARE` as it is.
   - **AGENTS.md is the builder's file.** Rules 1 and 3 of that section still state 80% and $0.0377; the wording
     that records this decision is Kevin's to write.

## 9. What this briefing cost

Four waves, 1,800 episodes, $26.34: the two compositions and one superseded composition on the matrix ($8.00,
$8.05, $8.21) and the triage of the fifth design ($2.08). Every model call was answered. The account's credit
stood at $58 afterwards.
