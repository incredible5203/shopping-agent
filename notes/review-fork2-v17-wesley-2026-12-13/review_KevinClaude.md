# fork_2 v17 review, the two parallel reviews, and what a consistent mixed-world miner requires

**Written.** December 13, 2026, finished about 14:58 UTC, by Wesley's Claude session (marked `_KevinClaude`). Race
53's qualifying closes at 19:00 UTC.

**For.** The user, for the race-53 submission decision and the direction of the line after it; Kevin's builder
session; Anthony.

**What was reviewed.** [`forks/fork_2/agent_v17.py`](../../forks/fork_2/agent_v17.py) (`2b23198a…`, 784,154
bytes; v16 + DF + V1c + SR), the reviews by [Anthony](../review-fork2-v17-2026-12-13/review_Anthony.md) and
[Kevin-Claude](../review-fork2-v17-kevinclaude-2026-12-13/v17-review_KevinClaude.md), and the question Wesley put:
races mix worlds with different stores, so first place needs a miner that is good in every condition; measured
against that, what are our miner's defects, their root causes and the countermeasures, and what is the update plan.

Every number below comes from a script in [`scripts/`](scripts/) with its output in [`out/`](out/), or from a
record named beside it (the fork's README and build log, the two parallel reviews, the builder's cost study, the
race harvest). Statements are marked **MEASURED** (read from code, records or public race data) or **INFERRED** (my
reasoning from them). An independent pass checked the numbers against the outputs before the commit; its 23
findings are applied, and two of them changed a conclusion (the role of the seeds, section 6 M3; the winners'
windows, section 4.2).

## Verdict in brief

1. **v17 is what its build log says, and I found no blocking defect.** DF returns five fill functions to the source
   (equal by syntax tree), V1c and SR are as described, VR is gone. I confirm the findings of both parallel reviews
   and add two qualifications (section 3).
2. **For race 53: v17, by a small margin, if its dated addendum is committed first; otherwise v16.** This agrees
   with Anthony. The margin is DF's. V1c is the part to watch: it is not a return to the source, it lets fork-only
   code buy at a decline in more cases (section 2.3). The choice has no measurable effect on passes. Neither
   version can place first in race 53, and race 54 would take about 9 runs over the anchor twice (point 3). The
   submission buys two things: a chance to survive the cut, and the first race measurement of the line since v13.
3. **First place has gone only to versions with races behind them.** The score is the race's anchor plus the mean
   of a version's last three deltas, and a race the version did not run counts as −0.02, which is 3.6 runs under
   the anchor. The four winners had run 2, 3, 3 and 3 races of their window. Each carried one very high race (+7.9
   or +13.1 runs) and survived the others. A first-race version would have needed +15 to +22.5 runs; the best seen
   was +13.1. The cut is separate: it follows the raw score of the one race, and it has sat 1.9 to 2.4 runs under
   the anchor in all four races (section 4.1).
4. **The standard, measured.** With a full window, a steady +5 runs over the anchor in every race would have won
   three of the four races and come level in the fourth. Two agents are at that level without a very high race:
   `emerald` and `Pinnacle` scored +4.6 to +5.7 in both of their races, and neither has had a world more than one
   run below the harvested median (`Pinnacle` none in six worlds, `emerald` one). Our source `sasu_v8` is at +0.1
   to +1.7. Our line (`train`) was at −4.4 to −9.3, under the cut every time, and **one world of every race was 6
   to 7 runs below the median** (section 5.1).
5. **Defects and root causes** (section 6):
   - **M1. Fork-only rules decide from the conditions of one world.** The fork is the source plus 94 functions
     (1,040 lines), 61 changed functions and three changed prompts. In the last six versions seven of its rules
     have gone back to the source and two were loosened, each after race data showed where its assumption failed;
     the three open findings of the v17 reviews are the same kind.
   - **M2. Every judge lives in one world.** The local judge is 30 one-item tasks in one store, and four-goal
     baskets. It holds no two- or three-item task, although those are 44% of race tasks and carry 11 of the 24 runs
     the line lost to its source in three races. The line's qualifying score is 0.93 against the source's 0.82, and
     it loses 8 runs a race.
   - **M3. No version of the line has reached the cut.** Its three raced versions were 2 to 7 runs short of it, so
     none could start a window. The seeds did not lower its rank; its own scores were below them.
   - **M4. Hearing on several-item tasks**: the fork hears 41% of the held-back properties where the source hears
     49%, on the tasks where both plan on the heavy model. It is the largest loss with one named mechanism (about
     3 runs a race), and the question count does not explain it.
   - **M5. The spend guard** moves the plan call to the light model on an estimated 21-28% of race tasks (in the
     recorded four-goal episodes, every heavy call). It is a clear design difference from the source, but its
     measured cost is small (at most 2 runs in three races).
   - **M6. The source's own limits**: the consistent leaders beat `sasu_v8` by 3 to 4 runs a race, all on one-item
     tasks, in several small pieces.
6. **Four explanations I tested and reject** (section 7): the spend ceiling as the main cause; a price-capped
   search the leaders use and we do not; search volume; finishing too early. The data refute each.
7. **Update plan** (section 8): parity with the source in every condition first, decided by one rule over the whole
   fork-only surface and built as one bundle, judged by instruments that vary the conditions; then two improvements
   over the source from root-cause studies; then hold the version.

**Decisions that are Wesley's:** which version goes to race 53; whether the next version is the bundled parity build
rather than another one-change version; paid local runs for the new judges, which go beyond the standing rule for
paid judgement (section 8.2 gives the size); and the hold rule (section 8.4).

## Terms

- **Run**: one task attempt. A race gives each agent 180 runs: 3 worlds × 30 tasks × 2 validators.
- **Anchor**: the race's reference score as the race index publishes it (in these four races 0.011 to 0.012
  below the mean of the 50 highest raw scores). **Delta**: a version's raw score minus the anchor. One run is
  0.0056 of raw score.
- **Seed**: the delta of −0.02 (3.6 runs under the anchor) that stands in for a race the version did not run.
- **The cut**: the versions not carried into the next race.
- **World**: one store with its own tool names, argument shapes, record style, cart behaviour and limits.
- **Held-back property**: a preference the shopper states only when asked. **Hearing share**: the share of a
  task's held-back properties the run heard.
- **Wall task**: a task no harvested run passed by ordering.
- **Passable task**: a task some harvested run passed by ordering; its **accepted listing** is what those runs
  ordered.
- **Harvested agents**: the agents whose race bodies are in our harvest (13 to 24 per race, mostly from the top of
  the table). "Median" below is the median of these, so it is a strict yardstick.
- **`train`**: the line's agent name in races (v1 in race 50, v2 in race 51, v3 = fork v13 in race 52).
  **`sasu_v8`**: the source, racing unchanged as v1 since race 48.
- **Leaders**: `emerald`, `Pinnacle`, `XING`, `MINATO`, `Star`, `Cooooool`, `sk8`, `Curlew2`, `kittiwake2`. The race
  agent named `emerald` is another miner's; it has nothing to do with our wallet of that name.

## 1. Scope: what I checked and what I did not

| Checked | How | Result |
|---|---|---|
| v16 → v17 diff | `diff`, syntax trees of both files | 72 changed lines; 13 functions differ; nothing outside DF, V1c, SR |
| DF's five functions against the source | syntax trees of `control/agent_v8.py` (read as text) and v17 | `cart_holding`, `cart_stated_fits`, `fill_at_decline`, `fill_empty_cart`, `fill_short_cart` equal the source's |
| V1c's callers | text | `cart_sound()` is called at lines 4641 (`decline_hold`), 12629 and 12637 (`sound_end`) |
| P-A remnants | text | `ranked_fits` is still called from `verdict_listings` (11721), `proven_picks` (12620), `trim_surplus` (12658), `rebuild_cart` (12673) |
| What still differs from the source | [`source_distance.py`](scripts/source_distance.py) | section 6, M1 |
| Race ranking and elimination | [`ranking.py`](scripts/ranking.py) on the public index of races 49-52 | section 4.1 |
| World conditions, per-world results | [`conditions.py`](scripts/conditions.py), [`consistent_agents.py`](scripts/consistent_agents.py) | sections 4.3, 5.1 |
| Where failed runs were lost | [`anatomy.py`](scripts/anatomy.py), [`anatomy_agents.py`](scripts/anatomy_agents.py), [`by_items.py`](scripts/by_items.py), [`one_item.py`](scripts/one_item.py), [`full_information.py`](scripts/full_information.py), [`left_on_screen.py`](scripts/left_on_screen.py) | sections 5.2-5.5 |
| The spend guard | [`ceiling_local.py`](scripts/ceiling_local.py), [`model_use_local.py`](scripts/model_use_local.py), [`ceiling_reach.py`](scripts/ceiling_reach.py), [`hearing_by_plan_model.py`](scripts/hearing_by_plan_model.py) | sections 6 (M5), 7.1 |
| Search behaviour | [`coverage.py`](scripts/coverage.py), [`price_cap_use.py`](scripts/price_cap_use.py), [`found_how.py`](scripts/found_how.py), [`reach.py`](scripts/reach.py) | section 7 |

**Not re-run by me:** the 46-check suite, the decline and end replays, the smoke recount and Kevin-Claude's new
whole-cart fixture. Both parallel reviews re-ran the suite and the syntax-tree comparison, and Anthony reproduced
the race-51 decline replay count for count. I rely on them for those and say so where I use them.

**No paid run was made.** No source original was executed: the control copy was read as text only.

## 2. v17 itself

### 2.1 The three changes (MEASURED)

| Change | What it does | My check |
|---|---|---|
| **DF** | The decline fill and `finish`'s fills take the source's `stated_fit` only; `first_affordable` and `unruled` are removed | The five fill functions equal the source's by syntax tree. `finish` and `whole_cart` changed and still differ from the source, in their fork-only parts |
| **V1c** | `ruled_out(..., absent=True)`; `cart_sound` and `proven_picks` pass `absent=False`, so a clause about a key the record does not carry no longer rules a listing out there | As described. `cart_sound` has three callers, not two (section 3). The effect is that fork-only code buys at a decline in more cases (section 2.3) |
| **SR** | After a failed swap in `silent_hold`, a listing in `proven_refused` is not advised again, and it is dropped if it sits in the cart beside the old line | As described; the condition is `best in self.cart_ids() and line in self.cart_ids()` |
| **VR** | Built, failed its pre-registered race judge, removed | No trace of it in v17 |

### 2.2 The builder's four questions

**Q1. DF's reach, and what of P-A is left.** Nothing the source keeps was removed. One path keeps P-A's rule:
`rebuild_cart` (fork-only since v0) rebuilds the cart from `ranked_fits` after a refused last checkout. Both reviews
found it; I confirm the caller. It has never fired in the line's recorded runs, and no replay can reach it, because
the replay store never refuses a checkout. That last fact matters more than the remnant: in races the first
finishing call is refused with a store note in 0% to 41% of runs, depending on the world (section 4.3), so the path
is reachable in exactly the conditions the judge does not hold.

**Q2. V1c against the cola.** The evidence is thin, as both reviews say: in race 51 five rescues against one harm,
which is two tasks against one, with four of the five rescues one listing on one task. I add a bound on what V1c
can gain at all. A decline can turn into a pass only where the run had already opened or carted the accepted
listing. Of `train`'s declines on passable tasks, that is 4 of 4 in race 50, 6 of 20 in race 51 and 0 of 6 in race
52 ([`reach.out`](out/reach.out)). In the other 20 the accepted listing was never shown (16) or shown and not opened
(4), and no rule at the decline can help. So V1c's ceiling is a few runs a race, and it is reached only if the fill
picks the accepted listing among those opened.

**Q3. SR's sold-out drop.** Keeping the old line is right. Kevin-Claude's fixture shows SR does nothing in a world
whose cart tool sets the whole basket in one call; I did not re-run it and take it as measured by them. The case
has not been seen in a race. The general point is in section 6 (M1, M2): cart behaviour is one of the conditions
that change from world to world, and the suite had no fixture for the other value until this review round.

**Q4. VR's failure and a revision.** I agree with Kevin-Claude's asymmetry: a test that is too strict moves passing
orders off accepted listings (10 and 23 orders in races 51 and 52), while a test that is too loose only skips a
hold. I add this: VR's rule was a fixed list of text keys, which is a table of names from the worlds seen so far.
That is the pattern of M1, and no revision built on a list can pass a judge over worlds it has not seen. Before a
revised VR, judge **D3-out** (Anthony's suggestion): `silent_hold`'s whole gain since F1 is five failing orders
moved onto accepted listings in four races. A rule with that yield and a measured way to do harm is a candidate
for removal, not refinement.

### 2.3 v16 or v17 for race 53

**v17, by a small margin, on the condition that its dated addendum is committed before the upload; v16 otherwise.**

- **DF is a return to the source.** It puts five fill functions back as the source has them. That is the direction
  section 6 argues for, and it removes the fill behind race 52's two decline-fill endgame runs.
- **V1c is not a return to the source.** It loosens a fork-only test: `cart_sound()` no longer counts a property
  the record does not name as a contradiction. `cart_sound()` gates two fork-only code decisions, both fork-only
  since before v16. After V1c, (a) `sound_end` turns the model's decline into a checkout in more cases ("every
  requested item has a cart line that no record contradicts"), and (b) `decline_hold` skips the model's own check
  of the cart in more cases. As I read `ruled_out` and `near_need`, a listing whose record names none of the needed
  properties is now ruled out by its price only. So in a world whose records do not name the properties the
  request uses, the test passes by default. This is a rule of the kind M1 describes.
- **V1c still passes the best judge there is.** The decline replay runs over the recorded bodies of all four races,
  so it reaches every world's records: five rescues and one harm in race 51, no change in races 50 and 52 (the
  build log's count, reproduced by Anthony). Its limits are the ones both reviews name: a silent model and a
  per-line cart. So I keep v17 ahead, for DF, and the addendum should carry Anthony's bar for V1c: purchases on
  decline-correct tasks 3 or more above `sasu_v8` falsify it.
- The expected difference in passes is inside one race's noise (0 to +1 run by Anthony's estimate; the noise of a
  180-run score is 2 to 4 runs, section 4.1).
- Neither version can win race 53, and race 54 would take about 9 runs over the anchor twice (section 4.2). What
  race 53 can give is survival and a measurement.

**What the addendum should add to the two reviews' bars** is the readout that answers whether the line has come
closer to its source, which no endgame count can show:

| Readout, `train` against `sasu_v8` in the same race | Races 50 / 51 / 52 | Reading for v17 |
|---|---|---|
| Passes, total | −7 / −11 / −6 | −6 or lower: the fork-only rules still cost; start phase 1 at once. Between −5 and +5: not decided by one race; hold. +6 or higher: the line beats its source |
| Passes in the worst world of the race | −6 / −5 / −9 | −5 or lower in any world is the inconsistency of section 5.1, still there |
| Hearing share on several-item tasks whose plan stays on the heavy model (two items, and three with an ordinary step limit) | −10.6 / −5.5 / −5.3 points | G1 predicts the gap closes where fewer questions were asked (races 51, 52); a gap that stays with equal question counts points at the question choice (M4) |
| Runs ending with no order | 0 / 0 / 4 against 0 | 0 or 1 expected after D1-out and DF |
| Raw score against the anchor | −6.9 / −9.3 / −4.4 runs | the lowest score carried over was −1.9 / −2.3 / −2.4, and only some versions at that score were carried; the anchor or better is safe |

[`conditions.py`](scripts/conditions.py), [`consistent_agents.py`](scripts/consistent_agents.py),
[`hearing_by_plan_model.py`](scripts/hearing_by_plan_model.py) and [`anatomy.py`](scripts/anatomy.py) produce these
from a race harvest. One race decides little: the thresholds sit at about one and a half standard deviations of
the difference between two agents' totals.

## 3. The two parallel reviews

Both are sound. Each finding below is one I checked or can place against the race data.

| Finding | From | My check | Status |
|---|---|---|---|
| v17 is exactly DF + V1c + SR; five fills equal the source | both | diff and syntax trees | confirmed |
| `rebuild_cart` keeps P-A's rule | both | caller at 12673 | confirmed |
| V1c reaches `decline_hold` through `cart_sound()`; no replay sees it | Anthony | caller at 4641 | confirmed |
| V1c's evidence is two tasks against one | both | not re-run | accepted; bounded further in section 2.2 |
| SR does nothing in whole-cart worlds | Kevin-Claude | not re-run | accepted |
| `cart_basket` does not read a sold-out-on-add reply | Anthony | read the code | confirmed as described |
| The replays use a per-line cart, no budget, pick "any", a store that never refuses | Kevin-Claude | read `decline_replay.py`, `finish_replay.py` | confirmed |
| Do not revive VR without a measured cost of the loose test | Kevin-Claude | — | agreed |
| Judge D3-out beside any VR revision | Anthony | — | agreed; I would judge D3-out first |
| v17 over v16 by a small margin, addendum first | Anthony | — | agreed |

**Two qualifications.**

1. **"123 of `train`'s 127 declines failed" does not measure what buying instead would gain.** `sasu_v8`'s declines
   fail at the same rate (114 of 120), and so do the leaders' (95% for each; [`declines.out`](out/declines.out)),
   because most declines fall on wall tasks, where no order passes either. The number that bounds the gain is the
   declines on passable tasks: 4, 20 and 6 for `train` in races 50 to 52 (`sasu_v8` 3, 20, 11; leaders 2.0, 13.4,
   9.2), and of those only the ones where the accepted listing was already in hand (section 2.2).
2. **Both reviews judge v17 against v16, inside the fork's own frame.** That is the right frame for "is v17 fit to
   race". It cannot answer whether the line meets the standard of a race. Both conclude that the difference between
   v16 and v17 is inside one race's noise; the gap to the source was 8 runs a race, and no change from v14 to v17
   has a measured share of it. The pre-registered bars count endgame shapes of 0 to 4 runs. They can show a
   mechanism is gone; they cannot show the version is closer to its source. Sections 4 to 8 are about that.

## 4. The standard: how a race is won

### 4.1 Ranking and the cut (MEASURED on the public index, races 49-52)

[`ranking.out`](out/ranking.out).

- **Weighted score = the race's anchor + the mean of the version's last three deltas.** The formula reproduces
  every scored qualifier of the four races with no mismatch.
- **A race the version did not run counts as a delta of −0.02**, which is 3.6 runs under the anchor. The window
  belongs to the version, not the hotkey: `train` v3 carried two seeds in race 52 although `train` v1 and v2 had
  raced.
- **Rank and winner follow the weighted score.**
- **The cut follows the raw score of that one race.** The lowest raw score carried into the next race was 2.1,
  1.9, 2.3 and 2.4 runs under the anchor in races 49 to 52. At that score some versions were carried and some were
  not; below it none was. From race 52 to 53, 58 of 164 versions were carried: every version with 57 passes or
  more, except one that its own hotkey replaced with a newer version; 3 of 7 at 56 passes; none of 101 at 55 or
  fewer. Rank does not decide it: the highest rank not carried was 12 and the lowest carried was 86. (Race 49 is
  less sharp: a few versions up to 1.9 runs over the anchor were not carried.)
- **Noise.** From the two validators' halves, the standard deviation of a 180-run raw score was 0.012 to 0.024 in
  the four races, which is 2 to 4 runs ([`consistent_agents.out`](out/consistent_agents.out), part 2).
- The index also records a challenge margin for the top position of 0.011 with a half-life of 3.5 days. I did not
  verify how it is applied.

The four winners, in runs over the anchor:

| Race | Winner | Mean of its window | Its window, newest first | Races run of the three |
|---|---|---|---|---|
| 49 | sasu_v8 v1 | +2.7 | +7.9, +3.7, seed | 2 |
| 50 | sasu_v8 v1 | +3.9 | +0.1, +7.9, +3.7 | 3 |
| 51 | sasu_v8 v1 | +3.2 | +1.7, +0.1, +7.9 | 3 |
| 52 | Curlew2 v2 | +5.1 | −0.4, +2.7, +13.1 | 3 |

Race 52's top windows, as deltas (s = seed):

| Rank | Version | Mean delta | Race 52 | Race 51 | Race 50 |
|---|---|---|---|---|---|
| 1 | Curlew2 v2 | +0.0284 | −0.0020 | +0.0148 | +0.0726 |
| 2 | XING v2 | +0.0179 | +0.0702 | +0.0037 | s |
| 3 | MINATO v30 | +0.0136 | +0.0035 | +0.0203 | +0.0171 |
| 4 | emerald v8 | +0.0123 | +0.0257 | +0.0314 | s |
| 5 | Pinnacle v4 | +0.0105 | +0.0257 | +0.0259 | s |
| 7 | sasu_v8 v1 | +0.0062 | +0.0090 | +0.0092 | +0.0004 |
| 100 | train v3 | −0.0215 | −0.0243 | s | s |

### 4.2 What that demands of a version (INFERRED from 4.1)

- **Every winner so far carried one very high race.** `sasu_v8` won three races on the +7.9 of race 49, and
  `Curlew2` won race 52 on the +13.1 of race 50. Their other races were between −0.4 and +3.7. Our source held
  first place for three races and is seventh now that race 49 has left its window.
- **A steady level reaches the same mean without the high race.** The winning means were 2.7, 3.9, 3.2 and 5.1
  runs a race. `emerald` scored +5.7 and +4.6 and `Pinnacle` +4.7 and +4.6, so with a third such race either holds
  a mean near +5. That is 3 to 4 runs a race above our source, which scored +0.1, +1.7 and +1.6 in races 50 to
  52. `MINATO`, third, is steady at a lower level (+3.1, +3.7 and +0.6 in the same races).
- **Going into race 53**, the sums of the last two deltas are: XING +0.074 (one race of +12.6 runs), emerald
  +0.057, Pinnacle +0.052, four agents near +0.029, MINATO +0.024, sasu_v8 +0.018, Curlew2 +0.013. The race-53
  winner will hold a mean delta of about +0.025 to +0.035: **4.5 to 6.3 runs over the anchor a race.**
- **What a new version needs.** In its first race, +15 to +22.5 runs to match the four winning means; the best
  first-race results were +5.9, +13.1, +8.7 and +6.6, and first-race versions in the top ten numbered 0, 1, 1 and
  0. In its second race, two deltas that sum to 11.6 runs for the lowest winning mean (as `sasu_v8` had in race
  49) and to 18.9 for the highest. From its third race, the mean itself.
- **A seed is 3.6 runs under the anchor.** It lowers the score of a version whose level is above that and raises
  the score of one below it. For a version at the source's level (+1.1), the two seeds cost 3.1 runs of mean in
  its first race and 1.6 in its second. So replacing a good version is expensive, and replacing a poor one costs
  nothing.
- **Survival comes first, and the worst race decides it.** The cut sits about 2 runs under the anchor, and the
  noise of one race is 2 to 4 runs. Taking the noise as normal with a standard deviation of 3 runs, a version at
  the anchor survives a race about three times in four, one at the source's level about five times in six, and
  one at +5 nearly always. Over three races in a row that is about 4 in 10, 6 in 10, and nearly always. A bad
  race loses the window whatever the mean: the version ranked 12th in race 52 was 6.4 runs under the anchor that
  race and was not carried.

### 4.3 What the worlds vary (MEASURED)

[`conditions.out`](out/conditions.out), twelve worlds of races 49 to 52.

| Condition | Range over the worlds |
|---|---|
| Shopper-message budget | 2, 3 or 4 |
| Step limit | median 35 to 60 per world; 22 to 159 over tasks |
| First finishing call refused with a store note | 0% to 41% of runs (w-fd20e8 41%, w-9cae65 20%, w-0a1d70 18%, w-796213 1%) |
| Tasks of one item (one world counts two tasks with no order here) | 8 to 17 of 30 |
| Wall tasks | 9 to 20 of 30 |
| Tasks with a held-back property | 11 to 24 of 30 |
| Cart tool | sets one line per call, or the whole basket (from the reviews' reading of the bodies; not tabulated here) |
| Listing records | key-value structures, or text (as above) |
| Tool and argument names | new in every race |
| A price cap on the search | found in 4 of the 9 worlds of races 50-52 ([`price_cap_use.out`](out/price_cap_use.out)) |

The field's pass rate per world runs from 16% to 39%. The best harvested agent differs from race to race (race 50
Curlew2 81 of 180; race 51 kittiwake2 57; race 52 XING 71). Curlew2, the best of race 50, was at the median in race
51 and below it in race 52.

## 5. Where the line stands against that standard

### 5.1 Consistency by world (MEASURED)

Passes per world minus the harvested median of that world; "worst" is the lowest of a race's three worlds
([`consistent_agents.out`](out/consistent_agents.out), part 1).

| Agent | Race 50: total, worlds, worst | Race 51 | Race 52 | Mean total | Mean worst |
|---|---|---|---|---|---|
| Pinnacle | — | +2.5 [0, +1.5, +1.0] **0.0** | +2.0 [+1.0, 0, +2.0] **0.0** | +2.2 | **0.0** |
| emerald | — | +3.5 [0, +2.5, +1.0] **0.0** | +2.0 [+3.0, +1.0, −1.0] **−1.0** | +2.8 | **−0.5** |
| Curlew2 | +13.0 [+4.0, +2.5, +6.0] +2.5 | +0.5 [−1.0, +3.5, −2.0] −2.0 | −3.0 [−4.0, +1.0, +1.0] −4.0 | +3.5 | −1.2 |
| sasu_v8 | 0.0 [0, −0.5, 0] −0.5 | −0.5 [+1.0, +0.5, −2.0] −2.0 | −1.0 [0, +2.0, −2.0] −2.0 | −0.5 | −1.5 |
| MINATO | +3.0 [−2.0, −1.5, +6.0] −2.0 | +1.5 [0, +0.5, +1.0] 0.0 | −2.0 [−3.0, 0, +2.0] −3.0 | +0.8 | −1.7 |
| sk8 | — | +4.5 [0, +1.5, +3.0] 0.0 | −4.0 [+3.0, −6.0, 0] −6.0 | +0.2 | −3.0 |
| **train** | −7.0 [−2.0, −6.5, +1.0] **−6.5** | −11.5 [−4.0, −1.5, −6.0] **−6.0** | −7.0 [0, −7.0, +1.0] **−7.0** | **−8.5** | **−6.5** |

- **The two agents that are steady across races are steady across worlds.** `Pinnacle` was never below the median
  in any of six worlds, `emerald` once, by one run. Their totals are modest (+2 to +3.5 over the median); what sets
  them apart is that they have no bad world. That is Wesley's thesis, in numbers.
- **Agents with a large best world also have a bad one** (Curlew2, MINATO, sk8), and their rank moves with the draw
  of worlds.
- **`train` had a world at or above the median in two of the three races, and one world 6 to 7 runs below it in
  every race.** The line is not uniformly weak; it is inconsistent. Against `sasu_v8`, world by world, it was +1,
  0 and +3 in three worlds, −2 in two, and −6, −5, −4 and −9 in four ([`conditions.out`](out/conditions.out),
  part 2).
- **I did not look for the world feature that explains the bad worlds.** With nine worlds and five features, any
  feature would fit some of them, and a fix built on it would be fitted to these worlds. The stable facts are at
  the level of mechanisms, below.

Paired on the same tasks against `sasu_v8` (part 3 of the same output): `train` −8.0 runs a race (23 tasks better,
39 worse, p = 0.06); `emerald` +3.5; `Pinnacle` +3.0; `Curlew2` +4.0; `MINATO` +1.3; `Star` +0.7.

### 5.2 Where runs are lost (MEASURED)

Each failed run on a passable task is put at the first stage where it lost the accepted listing. Mean per race,
per 180 runs ([`anatomy.out`](out/anatomy.out)):

| Group | Passed | Wall | Never shown | Shown, not opened | Opened, not carted | Carted, dropped | Cart accepted, still failed |
|---|---|---|---|---|---|---|---|
| train | 51.3 | 70.0 | 26.3 | 13.7 | 8.7 | 2.7 | 7.3 |
| sasu_v8 | 59.3 | 69.3 | 21.0 | 13.0 | 8.3 | 2.3 | 6.7 |
| leaders | 62.7 | 69.5 | 25.4 | 9.6 | 7.1 | 1.7 | 4.2 |
| field | 56.1 | 69.6 | 29.1 | 11.0 | 6.5 | 1.8 | 5.8 |

- **About 70 of 180 runs fall on wall tasks for everyone**, and 66 of those are several-item tasks.
- **The leaders do not see more listings than the source.** They lose more runs at "never shown" (25.4 against
  21.0). They gain at all four stages after it: reading the rows on screen, choosing among opened listings,
  keeping the right line in the cart, and passing with the right cart.
- **`train` loses to its source mostly at "never shown"** (+5.3), and 3.7 of that is on several-item tasks.

### 5.3 By number of items (MEASURED)

Races 50 to 52 pooled, two runs a task ([`by_items.out`](out/by_items.out)):

| Items | Tasks | Passable | train | sasu_v8 | leaders | train − sasu_v8 |
|---|---|---|---|---|---|---|
| 1 | 108 | 103 | 115 | 127 | 139.9 | −12 |
| 2 | 54 | 32 | 23 | 28 | 26.4 | −5 |
| 3 | 64 | 18 | 10 | 16 | 14.2 | −6 |
| 4 | 27 | 10 | 5 | 7 | 7.2 | −2 |
| 5 or more | 17 | 3 | 1 | 0 | 0.2 | +1 |

- **One-item tasks are 40% of the tasks and 70% to 75% of the passes** of every group.
- **The leaders' whole edge over the source is on one-item tasks** (+12.9 in three races, about +4.3 a race); on
  several-item tasks they are slightly below it.
- **`train` loses to its source on every kind up to four items**: 12 runs on one-item tasks, 11 on two- and
  three-item tasks, 2 on four-item tasks.
- **Tasks of four or more items are 16% of the tasks and 4% of the passes.** The local judge spends 24 of its 54
  goals on four-goal baskets.

### 5.4 Hearing (MEASURED)

Share of held-back properties heard, races 50 to 52 pooled
([`hearing_by_plan_model.out`](out/hearing_by_plan_model.out), [`one_item.out`](out/one_item.out)):

| Tasks | train | sasu_v8 | leaders | train − sasu_v8: hearing, passes |
|---|---|---|---|---|
| 1 item | 63% | 62% | 63% | +0.6 points, −12 |
| 2 items | 43% | 48% | 48% | −4.8 points, −5 |
| 3 items, plan on the heavy model | 38% | 51% | 43% | −13.1 points, −5 |
| 3 items, plan moved to the light model | 25% | 37% | 37% | −11.7 points, −1 |
| 4 or more items | 24% | 19% | 26% | +4.8 points, −1 |

The split of the three-item tasks is the estimate of M5: on tasks with long step limits the fork's spend guard
moves the plan call to the light model.

- **On one-item tasks the fork hears as much as its source and still passes 12 fewer.** With everything heard, or
  nothing held back, `train` failed 17.3 one-item runs a race against the source's 14.7
  ([`full_information.out`](out/full_information.out)): more process misses, more runs with no order, more
  "needs not found". Those are failures of the end path with full information.
- **On two- and three-item tasks the fork hears less**, and that is where 11 of its lost runs sit (10 of them
  where the plan stays on the heavy model).
- In race 50 both agents sent the same number of property questions (2.95 and 2.96 a run) and the fork still heard
  10 points less on several-item tasks. In races 51 and 52 it also asked slightly fewer (2.45 against 2.59; 2.18
  against 2.29), which G1 has since returned to the source's rule.

### 5.5 What the consistent leaders do better than the source (MEASURED, small samples)

One-item runs with full information, mean per race ([`full_information.out`](out/full_information.out)):

| | Runs | Passed | Failed | of which "not the best option" | of which declined |
|---|---|---|---|---|---|
| sasu_v8 | 54.0 | 39.3 | 14.7 | 6.0 | 5.0 |
| leaders | 51.3 | 39.2 | 12.1 | 4.4 | 3.3 |
| train | 53.3 | 36.0 | 17.3 | 5.7 | 4.3 |

Almost every leader shows the same two differences from `sasu_v8`: 1 to 5 fewer "not the best option" runs a race
(3 or more for eight of the nine) and 1.7 to 7 fewer wrong declines
([`consistent_agents.out`](out/consistent_agents.out), part 3). Two stages carry them
([`left_on_screen.out`](out/left_on_screen.out)):

- **A cheaper accepted row was on screen and never opened.** `sasu_v8`: 6 runs in three races, 2.0 per race;
  leaders 0.58 per agent and race. In `sasu_v8`'s six runs the median was **1.5 steps left at the first finishing
  call, 128 listings shown and 11 opened.** The run paged wide, could open one row in ten, and reached the limit
  with the cheaper row unread.
- **The accepted listing was opened and the run declined.** `sasu_v8`: 4 runs, 1.33 per race; leaders 0.47. All
  four had 3 steps or fewer left.

Each piece is about one run a race. The leaders' edge of 3 to 4 runs is the sum of several such pieces, not one
mechanism.

## 6. Defects, root causes, countermeasures

| | Defect | Root cause: the assumption that does not hold | Countermeasure | Judge |
|---|---|---|---|---|
| **M1** | One world 6 to 7 below the median in every race; 8 runs a race behind the source | A rule that is right in the development world is right in every world | One test for the whole fork-only surface, applied in one bundle | Syntax-tree identity for what returns; the condition matrix for what stays |
| **M2** | Changes that win locally lose in races | The local score orders versions as a race does | Judges that vary the conditions and match the race's task mix | — |
| **M3** | No version of the line has reached the cut, so none has started a window | None of its own: the level follows from M1 and M2 | Survival first; then replace a held version only by a better-judged one | The race readout of section 2.3 |
| **M4** | Hearing 5 to 13 points below the source on two- and three-item tasks | Not yet established; candidates named | A plan-stage judge on race tasks; return to the source unless better in every race | Plan-stage judge |
| **M5** | The plan call moves to the light model on an estimated 21-28% of race tasks | The first heavy call costs its prior bound, and every step left must be reserved before it | Calibrate the guess to measured costs, inside rule 3 | Recorded runs; no ceiling breach |
| **M6** | The source's level is 3 to 4 runs a race under the steady leaders' | (the source's design) | Two studies, then builds, after parity | Condition matrix and race bodies |

### M1. Fork-only rules decide from the conditions of one world

**MEASURED** ([`source_distance_v17.out`](out/source_distance_v17.out)). Of the source's 1,067 functions, 1,002 are
unchanged in v17. The fork adds 94 functions (1,040 lines), changes 61, drops 4, and changes three prompts
(`PLAN`, `BRIEF`, `CHECK`). By area, the fork-only functions are:

| Area (class) | Fork-only functions | What they decide |
|---|---|---|
| Ending (`Ending`) | 17 (`order_proven`, `silent_hold`, `swap_line`, `cart_basket`, `rebuild_cart`, `sound_end`, `proven_basket`, `trim_surplus`, …) | when the code may finish, hold, swap, rebuild or buy without the model |
| Cart fill and fit (`CartFill`, `CartFit`) | 19 (`ruled_out`, `cart_sound`, `ranked_fits`, `bound_key`, `need_stated`, `need_holds`, …) | whether a record proves or rules out a need |
| Cart check and gate (`CartCheck`, `CartGate`) | 9 (`check_overruled`, `overrule_barred`, `verdict_listings`, `code_gate`, …) | when code overrules the model's check |
| Request reading (`Request`) | 10 (`item_limits`, `budget_fields`, `checked_brief`, `item_pick`, …) | budget and pick rule per item |
| Interview (`Interview`) | 3 (`shelf_order`, `spread_text`, `grounded_needs`), with eight functions and `PLAN` changed | which property is asked first |
| Model calls and spend (`Runtime`) | 6 (`call_guess`, `fits`, `heavy_plan_fits`, …) | which model a call may use (required by the team's cost rule) |
| Episode loop (`Loom`) | 2 (`code_pass`, `scale_calls`) | a code pass before the loop; the call allowance per item |
| Module-level helpers | 28 (`_resolved`, `_merged`, `_need_clauses`, `_reach_state`, `_quoted_keys`, …) | how a stated need is read into clauses, and text helpers for the areas above |

**The pattern (MEASURED from the line's own record, [`forks/fork_2/README.md`](../../forks/fork_2/README.md)).**
Since v12, each version returned one or two fork-only rules to the source, or loosened one, after race data showed
where it failed. That is seven returned and two loosened in six versions:

| Version | Returned to the source, or loosened | The recorded reason |
|---|---|---|
| v12 | P-D (one property per question on several-item tasks); `lead_first` | the one defect race data confirmed in two races; the source's lead rule |
| v13 | the `ruled_out` veto's checkout actions | net −64 orders on the field replay of races 49-51 |
| v14 | `silent_on` also reads the facts block (loosened) | a record stating the value under a differently named key (race 50) |
| v15 | the message budget; the gate before the first cart write | runs leaving a message unused: 14 against 5 and 10 against 2 in races 51 and 52 |
| v16 | `pick_swap` | a swap the model reverts, pushing the first checkout to the last step (race 52) |
| v17 | the decline fill; key-absent clauses in `cart_sound` and `proven_picks` (loosened, which widens `sound_end`'s code purchase: section 2.3) | fills no record proves; records that lack the key |
| open | `rebuild_cart`, SR, `cart_basket` | a refused checkout; a whole-cart tool; a sold-out-on-add reply |

**Root cause (INFERRED).** These are one defect, met again in every version. Each fork-only rule was shaped and
accepted in one world, and each takes one of that world's conditions as given:

- **its record conventions**: how a record states a property, under which key, in which form (the veto,
  `silent_on`, the fills, the key-absent clauses);
- **its tool behaviour**: that a code swap stands, that the cart tool sets one line, that an add succeeds, that a
  checkout is accepted (`pick_swap`, SR, `cart_basket`, `rebuild_cart`);
- **its shopper and budgets**: how wide a question may be, which item leads, how many messages to keep back (P-D,
  `lead_first`, the message budget).

A race draws three worlds that set these conditions three other ways. Each rule is then right in some worlds and
wrong in others, and the sum is a world 6 to 7 runs below the median in every race. The assumption that does not
hold: **a rule that is right in the development world is right in every world.**

Returning the rules one race at a time is itself the pattern the team's rule forbids: fixing observed failures one
by one, at the level of rules. Each return waited for a race to show the failing world, and each new version
started a new window.

**The fork also has two measured gains over its source**, in the same races: 2.3 fewer "not the best option" runs a
race and 1.3 fewer wrong declines ([`consistent_agents.out`](out/consistent_agents.out), part 3). Those are the two
classes where the leaders beat the source. So the fork-only code is not worthless; the line loses more elsewhere
(process misses +4.7, "request not met" +3.0) than it gains there. Which rule earns the gain is not known, and
public data cannot tell; that is what the control arm of M2 is for.

**Countermeasure.** Apply one test to every fork-only rule at once:

1. **A fork-only rule stays if it reads only evidence that means the same in every world**: listing ids and
   prices the agent was shown, the store's own acceptance or refusal of a call, the count of steps and messages.
2. **A rule that reads record content, or assumes tool behaviour or a shopper's manner, stays only if a judge that
   varies those conditions shows it is not negative in any of them.**
3. **Everything else returns to the source**, in one version, verified by syntax-tree identity.

This is the same test the builder already applies to each change (DF: "the source's stated fits only"); the
difference is applying it to the whole surface before the next race instead of to one rule after each.

### M2. Every judge lives in one world

**MEASURED.**

- The local replica is one store. Its 30 tasks are one-item tasks: the agent read one item in 184 of 184 single
  episodes of runs 64 to 76 ([`ceiling_reach.out`](out/ceiling_reach.out)), and all 154 correct orders in those
  runs have one line. The other local run is four-goal baskets.
- **Two- and three-item tasks are 44% of race tasks (118 of 270) and a quarter of the source's passes. The line
  lost 11 of its 24 runs there. No local judge holds one.**
- Four-goal baskets are 24 of the local judge's 54 goals; tasks of four or more items are 16% of race tasks and 4%
  of passes.
- The suite's replays use a per-line cart, no budget, pick "any" and a store that never refuses a checkout
  (Kevin-Claude, section 6; confirmed).
- The line's official qualifying score is 0.93 (28 of 30 on the replica too) and the source's is 0.82 (race 52's
  selection record in the harvest: 0.9334 and 0.8167). In races the order is the reverse, by 8 runs a race. The
  steady leaders qualify at 0.90 and 0.93 as well, so a high qualifying score is not the fault; that it says
  nothing about the race is.

**Root cause (INFERRED).** A change is accepted when it wins in the replica and its fixtures. All of them share the
replica's conditions, so they reward exactly the rules of M1. The race then reports, once a day and with a noise of
2 to 4 runs, whether the change holds elsewhere; a single race cannot attribute a difference to one change. The
assumption that does not hold: **the local score orders versions the way a race does.**

**Countermeasure: four instruments** (section 8.2 gives sizes).

1. **A control arm that can be run**: a build of our own holding the source's functions unchanged, plus the spend
   guard the team's cost rule requires and nothing else. Every local comparison is the candidate against this arm
   on the same tasks. (The source's own file is not executed; the standing rule on originals stays.)
2. **A condition matrix** for local runs: the replica's store variants set along the axes of section 4.3 (cart tool
   per line or whole basket; records as structures or text; message budget 2, 3, 4; first finish refused or not),
   with tasks in the race's mix (about 40% one item, 20% two, 24% three, 16% four or more).
   `replica_eval.py --store-variants` already passes variants to the store.
3. **The race readout** of section 2.3, run after every race: per world, by items, by stage, paired against
   `sasu_v8`, which races unchanged and so is a control inside every race.
4. **A plan-stage judge** for hearing (M4).

### M3. No version of the line has reached the cut

**MEASURED** ([`ranking.out`](out/ranking.out)). `train` v1, v2 and v3 scored 6.9, 9.3 and 4.4 runs under the
anchor. The lowest score carried into the next race was 1.9, 2.3 and 2.4 runs under it. So the three versions were
5.0, 7.0 and 2.0 runs short of the cut. v1 and v2 were replaced before the next race, and v3 was not carried.
Their ranks were 125, 132 and 100. **The seeds did not cause those ranks.** Each version's own delta was below the
seed value, so the seeds raised its weighted score (v3: −0.0243 of its own, −0.0215 with the seeds).

**Root cause.** None of its own: the level follows from M1 and M2. I list it for two reasons. It sets the order of
the work. And my first reading was wrong: I took the two seeds in v3's window for the reason it stood at rank 100,
and called that "version churn". The fact-check showed the arithmetic says the opposite.

**What follows (INFERRED from section 4.2).**

- **Survival is the first bar**: a raw score at the anchor or better. Until a version clears it there is no window
  to protect, and replacing it costs nothing.
- **From then on a replacement is expensive** (3.1 runs of mean in the first race, for a version at the source's
  level). A held version is replaced only by one whose judged level is above the held version's window mean.
- **A version's worst race decides whether it keeps its window**, so the bad world of section 5.1 matters more
  than the mean.
- One line per hotkey, as the rules already require.

### M4. Hearing on several-item tasks

**MEASURED** (section 5.4). On two- and three-item tasks with ordinary step limits, where both agents plan on the
heavy model, the fork hears 41% and the source 49%; the fork passes 29 and the source 39 in three races. On
one-item tasks hearing is equal. In race 50 the gap was 10 points with equal question counts.

**Root cause: not established.** What differs in the code between the two agents on this path
([`source_distance_v17.out`](out/source_distance_v17.out)): the `PLAN` prompt text; three fork-only functions,
`shelf_order` (orders the question lanes by how values spread among the listings read), `spread_text` and
`grounded_needs`; eight changed ones, `reorder_lane`, `next_ask`, `lanes_in_order`, `plan_lanes`, `set_lanes`,
`ask_for_plan`, `hear` and the class's state; and, until v14, the message budget (returned by G1). With a budget
of two to four messages and two or three items, which item's property is asked first decides the hearing share,
and most of these act on that order.
Kevin-Claude's review lists "the hearing gap (the `PLAN` rule 2 group)" as waiting for race 53.

**Countermeasure.** Do not wait for a race to decide it; a race cannot separate it from the rest. Judge the plan
stage directly: for each several-item task of races 49 to 52, give the fork's planner and the source's planner the
same request and the same listing keys, and score the questions each would send first against the properties the
field's runs found held back on that task. The judge is one model call per task and planner (section 8.2). Return
the question choice to the source unless the fork's is at least as good in each of the four races.

### M5. The spend guard

**MEASURED.**

- In the line's recorded runs the guard's arithmetic reproduces the model choice of the plan call in 221 of 221
  episodes ([`ceiling_reach.out`](out/ceiling_reach.out)). Single-task episodes: the plan ran on the heavy model in
  188 of 192 calls and the cart judge in 59 of 60. Four-goal baskets: **0 of 37 plans and 0 of 6 cart judges on the
  heavy model** ([`model_use_local.out`](out/model_use_local.out)).
- When it denied the plan, the guard's guess for the call was $0.0275 to $0.0293. The heavy plan calls that did
  run, on the smaller one-item prompts, cost $0.0059 on average and $0.0118 at most; the builder's cost study puts
  a four-item heavy plan at $0.0121 a call ([`basket_cost.out`](../../forks/fork_2/analysis/basket_cost.out)). Of
  221 episodes none reached the hard cap, and 30 of the 38 with a denied heavy call ended under half the ceiling
  ([`ceiling_local.out`](out/ceiling_local.out)).
- The guard has had this form since v0, so all three raced versions carried it.

**INFERRED, with its assumptions stated.** Applying the same arithmetic to the item counts and step limits of the
270 race tasks, with the prompt size of the recorded runs scaled from 0.8 to 1.3, the plan moves to the light model
on **21% to 28% of race tasks: every task of five or more items, nearly every four-item task, a quarter to a half
of the three-item tasks, and none of the one- or two-item tasks.** The prompt size in a race world is not public.

**Its measured cost is small.** On the tasks the estimate moves, `sasu_v8` passed 12 and `train` 10 in three
races, and the hearing gap there (−4.9 points) is smaller than on the tasks it does not move (−7.5 points)
([`hearing_by_plan_model.out`](out/hearing_by_plan_model.out)). So the guard is not what costs the line its
hearing or its 8 runs (section 7.1).

**Root cause (INFERRED).** The guess takes the heavy model's output at a prior of $0.012 plus 25%, and reserves
$0.00015 for every step left before allowing the plan. Rule 3 of the cost rules asks the guard to add "that call's
expected cost, or its max_tokens bound"; the guard uses something near the bound where the rule allows the expected
cost. The builder's cost study shows the other half: a four-item episode with the heavy plan and the heavy cart
judge costs about $0.05, so under a ceiling of $0.0377 it cannot have both. One of them fits.

**Countermeasure.** Calibrate the guess to the recorded costs of each call kind, keep the hard cap check before
every call, and let a several-item episode have the one heavy call that fits. This stays inside rule 3 and needs no
change to the ceiling. **Priority: low.** It belongs in the parity bundle because it makes the fork behave like its
source on a quarter of the tasks, not because of the runs it returns.

### M6. The source's own limits

**MEASURED** (section 5.5): `sasu_v8` leaves a cheaper accepted row unread at the step limit about twice a race,
and declines with the accepted listing opened about 1.3 times a race; the leaders do each a third as often.

**Root cause: to be studied, not assumed.** The first has a clear shape in the data: 128 rows shown, 11 opened,
1.5 steps left. That suggests the order in which rows are opened does not follow the pick rule when steps run
short, which would be a property of the design in any world. It is six runs; it needs the code path traced before
anything is built.

**Countermeasure.** After parity, two studies on the source's own path, each over all twelve worlds' bodies: (a)
under a cheapest rule, which shown rows were left unread at the finish and why; (b) declines made with a fitting
listing opened. Each becomes a build only if the study names an assumption that fails in every world, and each is
judged on the condition matrix. The fork's two measured gains (M1) are in these same classes, so the study should
start from what the fork already does there.

## 7. Explanations I tested and reject

### 7.1 "The spend ceiling is the main cause"

I held this for part of the analysis. It predicts that the fork's hearing gap sits on the tasks where the guard
moves the plan to the light model. It does not: the gap is −7.5 points where the plan stays on the heavy model and
−4.9 where it moves, and the lost passes are 10 against 2
([`hearing_by_plan_model.out`](out/hearing_by_plan_model.out)). The ceiling changes the agent on a quarter of the
tasks and costs at most 2 runs in three races. **Changing the ceiling rule would not close the gap.**

### 7.2 "The leaders find listings through a price-capped search that we do not use"

One race-52 case suggested it: 22 passing runs first saw an accepted listing through a capped category search,
while the source's run used phrases only ([`found_how_52.out`](out/found_how_52.out)). Measured over all worlds it
fails ([`price_cap_use.out`](out/price_cap_use.out)): only 4 of 9 worlds offer a cap, and in those `sasu_v8` and
`train` use it about as often as the leaders (one-item tasks: 89% and 72% against 83%; 78% and 75% against 82%;
27% and 32% against 25%; 67% and 39% against 40%). The source uses it more often than the leaders in three of the
four worlds. Building on that case would have been fitting to one world.

### 7.3 "The leaders search more"

They search less: 51.9 distinct listings shown per one-item run against the source's 61.8, with the same number
opened (11.0 against 11.8) and fewer steps ([`coverage.out`](out/coverage.out)). Their gain is in what they do with
the rows on screen (section 5.2).

### 7.4 "The line finishes too early"

`train` leaves more steps unused than its source, but so do five of the nine leaders (median 7 to 13 steps left
at the first finishing call against the source's 3 to 5), while `emerald`, `Pinnacle`, `Star` and `sk8` match the
source at 4
([`consistent_agents.out`](out/consistent_agents.out), part 3). Steps left is not what separates them.

## 8. Update plan

### 8.1 Phase 0: race 53 (today, before 19:00 UTC)

1. Submit v17 if its dated addendum is committed first, v16 otherwise (section 2.3). Wesley decides.
2. Put the readout of section 2.3 in the addendum, with its readings, beside the two reviews' bars.
3. After the race: run the readout. Its result picks the path:
   - **eliminated, or −6 or lower against `sasu_v8`, or a world at −5 or lower**: the parity build of phase 1 is
     the next submission, as soon as it passes its judge. A version at that level is not worth holding, so nothing
     is lost by replacing it.
   - **survived and within 5 runs of `sasu_v8`**: hold v17, and build phases 1 and 2 offline.

### 8.2 Phase 1: parity with the source in every condition (one bundled version)

**Goal:** no condition in which the line is below its source. In race terms, on average over races: within 3 runs
of `sasu_v8` in total and no world more than 3 below it. That alone moves the line from the anchor minus 4 to 9
runs to about the anchor plus 1, which is rank 7 to 10 with a full window.

**Build the instruments first** (M2):

| Instrument | Size | Paid |
|---|---|---|
| Control arm: source functions + spend guard | a mechanical build; judged by syntax-tree identity of everything outside the guard | no |
| Condition matrix on the replica: 4 to 6 cells × 30 tasks in the race's item mix, candidate and control | about $0.014 an episode at recorded costs: about $0.85 per cell for the pair, $3 to $6 per comparison | yes |
| Plan-stage judge: the 225 several-item tasks of races 49 to 52 (162 in races 50 to 52) × 2 planners (the candidate's and the control arm's), one plan call each | about $0.006 to $0.012 a call: $3 to $5 | yes |
| Race readout | the scripts of this folder | no |
| Suite fixtures for the other value of each condition: whole-cart tool, refused checkout, sold-out-on-add, a budget, text records | extends the 46 checks; Kevin-Claude's `sr_whole_cart.py` is the first | no |

**These paid runs go beyond the standing rule for paid judgement** (decision D10: the 30 public goals, once, after
integration and green gates). They need Wesley's explicit decision. They keep the rule's intent: each candidate's
matrix is one batch, run once, after its offline gates, with no smaller trial stage before it.

**Then decide the whole fork-only surface by the test of M1**, area by area:

| Area | Proposed decision | Why |
|---|---|---|
| Ending: `rebuild_cart` | return to the source | P-A's rule; unreachable by any judge |
| Ending: `silent_hold`, `silent_on`, `swap_line` (D3) | judge D3-out on four races' bodies; keep only if not negative in each | 5 orders gained in four races; VR showed how it can lose |
| Ending: `sound_end` with `cart_sound` (a decline turned into a checkout when no record contradicts the cart) | judge it by race on the decline replay and on the matrix, with decline-correct tasks counted apart; keep only if not negative in each | "not contradicted" is weaker than "stated", and passes by default on records that name nothing; in race 51, 27 of the decline path's 33 harms were on one decline-correct task (Anthony, section 7) |
| Ending: `order_proven`, `proven_basket`, `cart_basket` (D2), `trim_surplus` | keep only what passes the matrix against the control | reads record content; `cart_basket` assumes the add reply |
| Cart check: `check_overruled`, `overrule_barred` | same | code overruling the model on record content |
| Interview: `PLAN` text, `shelf_order`, `reorder_lane`, `next_ask`, `lanes_in_order` and the other changed interview functions | the plan-stage judge decides (M4) | the largest loss with one named mechanism |
| Request reading, need grounding | keep; add text-record and budget fixtures | reads the request, which does not change with the world; needs a check in the other record style |
| Spend guard | calibrate (M5) | required by the cost rule |

**Exit judge for the version:** returned functions equal the source's by syntax tree; the suite passes with the new
fixtures; on the matrix the candidate is not below the control in any cell, paired on the same tasks.

### 8.3 Phase 2: above the source (after parity)

**Goal:** +3 to +4 runs a race over the source, on one-item tasks, in every world.

1. The two studies of M6, on the source's path, over twelve worlds.
2. An inventory of where the fork's two measured gains come from (M1), now that the control arm can isolate them.
3. Each improvement is built only on an assumption shown to fail in every world, and judged on the matrix and on
   the race bodies.
4. No work on tasks of four or more items.

### 8.4 Phase 3: hold

Race the phase-2 version without change. Replace it only if it is cut, or by a version whose judged level is above
its window mean.

**Timeline (INFERRED).** A version submitted today can win at the earliest in its second race (race 54), with
about 9 runs over the anchor in both races, and more plausibly from its third (race 55), with about 5 runs over
the anchor in each. Nothing measured puts v17 at either level. If phase 1 replaces it for race 54 or 55, that
version's third race is race 56 or 57; a phase-2 version comes later still. The plan is the shortest path I can
see to a version worth holding.

## 9. Limits

- **The race evidence on the line is for v13 and earlier.** F1, G1, D1-out, DF, V1c and SR have not raced. They
  plausibly recover part of the gap: race 52's four runs with no order (D1-out, DF) and the hearing lost to the
  message budget (G1). How much is unmeasured, and race 53 will measure it only to within 2 to 4 runs.
- **Attribution to single rules is not possible from public data.** Sections 5 and 6 locate the losses by task
  kind and stage, not by function. The control arm exists to close that.
- **The leaders group is the harvest's, and small.** `emerald` and `Pinnacle` have two races each. Their
  steadiness is the best evidence available for what a consistent agent looks like, not proof it will last.
- **Stage and hearing measures are role-free readings of public bodies** (the classifiers of
  `forks/fork_2/analysis/tools/g1_race_measures.py`). A held-back property the whole field failed to hear is not
  counted.
- **The estimate of the guard's reach in races** rests on prompt sizes from one world.
- **The cost figures of section 8.2** come from the line's recorded episodes and are estimates.

## Appendix: scripts and outputs

| Script | Output | What it gives |
|---|---|---|
| [`build_runs.py`](scripts/build_runs.py) | (cache) | per-run records of races 49-52 from the public bodies |
| [`bodies.py`](scripts/bodies.py) | (cache) | per-run first step at which each listing was shown, opened, carted |
| [`ranking.py`](scripts/ranking.py) | [`ranking.out`](out/ranking.out) | the score formula, seeds, the winners' windows, the cut after each race |
| [`declines.py`](scripts/declines.py) | [`declines.out`](out/declines.out) | declines per group: how many failed, how many fell on passable tasks |
| [`conditions.py`](scripts/conditions.py) | [`conditions.out`](out/conditions.out) | world features; passes, outcome classes and mechanism measures per world |
| [`consistent_agents.py`](scripts/consistent_agents.py) | [`consistent_agents.out`](out/consistent_agents.out) | per-world consistency; validator noise; task-paired comparison with `sasu_v8` |
| [`anatomy.py`](scripts/anatomy.py), [`anatomy_agents.py`](scripts/anatomy_agents.py) | [`anatomy.out`](out/anatomy.out), [`anatomy_agents.out`](out/anatomy_agents.out) | stage of loss per group and per agent |
| [`by_items.py`](scripts/by_items.py) | [`by_items.out`](out/by_items.out) | passes by number of items and step-limit band |
| [`one_item.py`](scripts/one_item.py), [`full_information.py`](scripts/full_information.py) | [`one_item.out`](out/one_item.out), [`full_information.out`](out/full_information.out) | one-item and several-item detail; failures with nothing hidden |
| [`left_on_screen.py`](scripts/left_on_screen.py) | [`left_on_screen.out`](out/left_on_screen.out) | one-item failures with the accepted listing on screen |
| [`coverage.py`](scripts/coverage.py), [`reach.py`](scripts/reach.py) | [`coverage.out`](out/coverage.out), [`reach.out`](out/reach.out) | search volume; reach by failure class |
| [`price_cap_use.py`](scripts/price_cap_use.py), [`found_how.py`](scripts/found_how.py) | [`price_cap_use.out`](out/price_cap_use.out), [`found_how_52.out`](out/found_how_52.out) | price-capped search by world; how passing runs first saw a listing |
| [`ceiling_local.py`](scripts/ceiling_local.py), [`model_use_local.py`](scripts/model_use_local.py) | [`ceiling_local.out`](out/ceiling_local.out), [`model_use_local.out`](out/model_use_local.out) | the spend guard in the line's recorded runs |
| [`ceiling_reach.py`](scripts/ceiling_reach.py), [`hearing_by_plan_model.py`](scripts/hearing_by_plan_model.py) | [`ceiling_reach.out`](out/ceiling_reach.out), [`hearing_by_plan_model.out`](out/hearing_by_plan_model.out) | the guard's estimated reach over race tasks; the hearing gap split by it |
| [`source_distance.py`](scripts/source_distance.py) | [`source_distance_v17.out`](out/source_distance_v17.out) | function-level differences between v17 and the source |

The scripts read the harvests under `/work/_tensor/oro/harvest/` and cache per-run records in a scratch directory
given on the command line. `build_runs.py` must run first.
