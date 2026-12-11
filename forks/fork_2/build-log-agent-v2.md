# fork_2 `agent_v2.py`: build log

Kept by Kevin's session under the [agent_v2 plan](update-plan-agent-v2-2026-12-11.md). The analysis behind the plan is
[analysis/phase0-race-process-2026-12-11.md](analysis/phase0-race-process-2026-12-11.md). The working source is
`agent.py`. v2 (v1 + A' + E) is frozen as `agent_v2.py` (`e6d9c0c1…`).

**Paid runs.** The user's standing approval of the paid evaluations an update needs applies ("The paid evaluations the
update needs are approved. They may proceed without asking for permission. Keep an exact record of their progress.",
translated). D-F2-1 is $5. The update to v1 spent $1.5525.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| probe01 | 2026-12-11 01:44 | `analysis/tools/planner_probe.py --runs 2` on the six practice tasks with held-back properties (`eval/probe01-planner-practice-tools-unbound`) | v1, `a98e7064…` | $0.0802 | The practice tools were passed unwrapped, so the agent bound no tool role and sent no question. Only the request reading and the question plan are valid. |
| debug | 2026-12-11 01:46 | The same, one task, with the trace kept (scratch folder, not committed) | same | $0.0055 | Found the unbound tools (`roles {}`, every question `ask_too_long`) |
| probe02 | 2026-12-11 01:48 | The same, tools wrapped as functions (`eval/probe02-planner-practice`) | same | $0.0963 | See below |
| probe03 | 2026-12-11 03:24 | `planner_probe.py --runs 2` on the 13 requests with known points (six practice, seven qualifying), recording the request reading and the plan (`eval/probe03-planner-v1-13`) | v1, `a98e7064…` | $0.2085 | v1's recordings for `checks/race_shopper.py` |
| probe04 | 2026-12-11 03:33 | The same with the A+B+C candidate (`eval/probe04-planner-v2abc-13`) | candidate (kept outside the repository) | $0.2033 | B+C not kept (see "Package A") |
| run29 | 2026-12-11 03:42-03:48 | R20 replica, 30 goals (`replica_eval.py --workers 4 --limit-usd 1.2 --per-episode-calls 120`) | package A, `379a3dee…` (build `9f090a546`) | $0.4140 | **27/30**: `t-20fcb00ff0` needs not found, `t-4c419a2ae3` request not met, `t-a9bf915ffc` declined (request not met). No 402. |
| run30 | same, in parallel | Six four-goal replica baskets (`fork_eval.py --replica-basket 4 --workers 3 --limit-usd 0.9 --per-episode-calls 120`) | same | $0.1346 | **12/24 goals, 2 complete, 2 declined, 2 incomplete.** No 402. |
| run31 | 2026-12-11 03:50-03:56 | R20 replica, 30 goals (same command) | packages A and E, `4b8340d8…` (build `d1f540b61`) | $0.4094 | **28/30**: `t-20fcb00ff0` and `t-6fd2a792df` needs not found. No 402. |
| run32 | same, in parallel | Six four-goal replica baskets (same command) | same | $0.1167 | 15/24 goals plus 1 unjudged, 2 complete, 1 declined, 3 incomplete. No 402. |
| run33 | 2026-12-11 04:52-04:58 | R20 replica, 30 goals (same command) | v1 + A' + E, `e6d9c0c1…` (build `c26b17523`) | $0.4378 | **29/30**: only `t-6fd2a792df` needs not found. No 402. |
| run34 | same, in parallel | Six four-goal replica baskets (same command) | same | $0.1162 | **19/24 goals plus 1 unjudged, 4 complete**, 2 incomplete. No 402. |
| probe05 | 2026-12-11 05:02-05:04 | `analysis/tools/hear_probe.py --agent agent_v2.py --raw RACE50_RAW --raw RACE49_RAW --key-file KEY --per-frame 6 --limit-usd 0.4`: the agent's `hear` on 78 firm race replies (output `analysis/race_hear_probe.out`) | v2, `e6d9c0c1…` | $0.2684 | 78 calls. No framing word kept in a value (see "D"). No 402. |
| probe06 | 2026-12-11 05:04-05:05 | `analysis/tools/hear_case_replay.py OUT --agent agent_v2.py --key-file KEY`: `train`'s exact `t-7ba534058f` hearing context, each model three times (run from the scratch copy that became this file; output `analysis/hear_case_replay.out`) | same | $0.0217 | 12 calls, 12/12 "style: moccasin". No 402. |
| probe07 | 2026-12-11 05:06 | `analysis/tools/check_case_replay.py OUT --agent agent_v2.py --raw RACE50_RAW --key-file KEY --runs 2`: the checkout check on `t-2b39ddf3c1`'s four buckle listings (same; output `analysis/check_case_replay.out`) | same | $0.0028 | 8 calls, all four listings passed 8/8. No 402. |

Total for agent_v2 so far: $2.5153. With v1's update, D-F2-1 spend is $4.0678, leaving $0.9322.

## probe02: what v1 asks on requests whose held-back properties are known

**Method.** For each of the six practice tasks with points, v1 reads the real request text with the practice tools,
is given the first eight listings (by id) of the set that meets the stated requirements, and plans and sends its
questions. Every reply is the same no-preference sentence. Both runs of each task gave the same questions. The world's
rule then decides what each question counts for: one subject per message, the first listed subject it asks about.

| Task | Points (decoys) | v1's questions | What the world counts |
|---|---|---|---|
| `t-5ae33c1dde` | dial size, gender (movement, case shape) | "gender or strap material"; "case shape or movement country origin"; "dial size, water resistant or options" | gender; case shape (decoy); dial size. **Both points asked first in their question.** |
| `t-70ef000b3f` | material (sleeves, hoodie style) | "gender or pattern"; "material or fa season"; "neckline, hoodie style or fit" | none; material; hoodie style (decoy). **The point is asked.** In probe01 the planner tied the hint "reads every tag" to pattern. |
| `t-82a9890683` | gender, case shape (strap, movement country) | "case shape or gender"; "dial glass or strap"; "water resistant, strap material or dial size" | case shape; strap (decoy); strap (decoy). **Gender is lost**: it is the second point in one question (D2). |
| `t-559c052a99` | pattern (heel height, toe shape) | "color or toe shape"; "heel height or material filter"; "type of heels, pattern or closure" | toe shape (decoy); heel height (decoy); pattern. **The hint "with my feet in plenty of them" was tied to toe shape, a decoy**. Two messages went to decoys before the point (D3). |
| `t-31121a0ab9` | pattern (skirt length, style) | "waist type or fa pattern"; "fa general styles or skirt style"; "clothing material, length or size class" | Pattern only under the raw key "fa pattern", second in its question; then style and skirt length (decoys). |
| `t-a6d85e34f3` | gender (pattern, sleeve length) | "pattern or material"; "season or collar type"; "size, size class or sleeve length" | pattern (decoy); none; sleeve length (decoy). **Gender is never asked** (D3); the request has no clear hint and the planner never lists gender. |

**What it shows about v1's design.**
- **Stacked questions rest on a wrong assumption.** v1's questions ask two or three properties because it assumes
  each one gets an answer. The world answers one subject per message. Two points in one question lose one of them
  (`t-82a9890683`), and a decoy before a point loses the point.
- **The hint is read, but sometimes tied to the wrong property.**
  - The planner lists the request's hint sentences: "look right on my wrist", "with my feet in plenty of them",
    "reads every tag".
  - It sometimes ties them to a decoy or a neighbouring property: toe shape for pattern, pattern for material.
- **Raw attribute keys reach the shopper.** "fa pattern" and "fa general styles" are store keys, not words a shopper
  uses.
- **Without a hint the point is not found.** In `t-a6d85e34f3` gender is not among the planner's properties.

The shopper's pacing refusals of stacked questions (race 49: 24% of stacked questions holding a held-back property)
are not modelled here; they lower what the stacked questions count for.

## The mechanism-faithful check (`checks/race_shopper.py`)

- **The agent side.** The agent's own interview code runs on the 13 requests of `analysis/tools/known_points.py`
  (16 points). Its request reading and question plan are replayed from a probe's recordings. Its reply reading
  follows its own prompt's contract.
- **The shopper side**, in two forms:
  - the mechanism: one subject per message, the first listed one;
  - calibrated to race 49's measured rates: alone 0.83, first of several 0.36, later 0.37, after another point 0.10,
    and a pacing refusal of a stacked question 20% of the time.
- **Why the calibration.** The practice world's code alone predicts a far smaller gap between a point asked alone and
  first in a stacked question than race 49 shows.

**Development and hold-out split.** The seven qualifying tasks are used to develop; the six practice tasks are held out,
and no practice wording goes into the agent.

| Version | Practice (hold-out), race-49 calibrated | Practice, mechanism | Qualifying (development), race-49 calibrated | Qualifying, mechanism |
|---|---|---|---|---|
| v1 | 23% | 69% | 26% | 94% |
| A only (v1's plans replayed) | **42%** | 50% | **42%** | 50% |
| A+B+C (probe04's plans) | 37% | 44% | 53% | 62% |

## Package A: one subject per message

- **Root cause.** RC1 through wrong assumption 1 (plan, section 2.4):
  - the interview asks two to four properties per question, as if each got an answer;
  - race shoppers answer one subject per message, refuse stacked questions with pacing replies, and reveal a point
    asked first in a stacked question 36% of the time, against 83% alone.
- **General change.** The interview starts in its single-question mode. That mode already exists in v1, which enters
  it only after a pacing reply (`lists_off`). The change is one line: `ask_mode` starts as `'single'`.
- **Evidence.**
  - Points revealed under race-49 rates: 24% to 42%, on both the hold-out and the development tasks.
  - Race 49 within tasks: asking every point alone had 23 points fewer process misses than asking some only inside
    stacked questions.
- **The cost, measured.**
  - Under the plain mechanism the stacked questions reach more points: a property the shopper does not list is
    skipped, and the next one counts. A reaches 50% against v1's 69-94%.
  - Real qualifying shoppers behave like the mechanism. Of the qualifying questions that revealed a hidden need, the
    need was later in a stacked question 248 times, first 162 times and alone 76 times.
  - So A costs qualifying reach. The published qualifying threshold for race 51 is 0.55, and `train` v1 qualified at
    0.9333. The paid R20 replica run measures the cost.
- **Regression.**
  - 14 of the 15 earlier checks are identical to the baseline.
  - `interview` changed in one line, as intended: its fourth question in the "3 items, 4 messages" case is now "What
    color …?" instead of "What color or material …?", and draws no pacing complaint. Still 4/4.
  - The newer checks pass: `decline_verify` 9/9, `process_steps` 8/8, `reading` 9/9, `late_buy` 4/4, `twin_keys`
    4/4.
- **Gate.** `ok`, 760,061 bytes, SHA-256 `379a3deec2940cf10b01d44c24c0599e7e2daad43e4984b7f4f3468de7d74cba`.

## B and C (the plan prompt): measured and not kept

- **What was tried.** The candidate (probe04) changed the plan prompt in three ways:
  - stating the one-subject rule;
  - excluding from hints the reason for a stated requirement and the product's name, and asking for the property a
    hint sentence is about;
  - asking for plain names without store codes.
- **Result.** It raised the development tasks (42% to 53%) but lowered the hold-out (42% to 37%). The rule is to build
  only what beats v1 on held-out tasks, so it is not kept.
- **What the probe shows about D3.** The planner still ties hints to decoys: "look right on my wrist" to strap, "with
  my feet in plenty of them" to toe shape. The practice world's decoys are plausible properties of the same item. No
  general rule that picks the point over them has been shown.

## Paid guards on package A (run29, run30) and their adjudication

| | v1 (run27, run28) | Package A (run29, run30) | Guard |
|---|---|---|---|
| R20 replica | 28/30 | **27/30** | at least 27/30: met |
| Four-goal baskets | 20/24, 4 complete | **12/24, 2 complete, 2 declined** | not below v1: not met on the count |

**Replica.** `t-20fcb00ff0` lost its held-back table base, which v1 reached by putting it second in a stacked question.
This is the qualifying cost of A measured in section "Package A". The other two losses also occur in v1's runs: the
sweatshirt decline (H8 path) and a request-not-met shirt.

**Baskets: neither decline comes from A.**
- **A changes nothing in these baskets.** With four items and three messages, v1 already asks one property per item
  (its coverage rule). The questions in run30 have the same form as in run26 and run28.
- **Basket 4 (`t-2f74bb051d+…`): the request reading misread a budget.**
  - The brief read the sneakers' own limit (2800) as the basket's total (`"total": 2800`).
  - The cheapest 100% cotton sweatshirt (3500) then could not fit, and the basket ended without a purchase.
  - In run26 and run28 the same request was read with per-item limits, and the basket completed with that sweatshirt.
  - The brief call is not touched by A; this is model variance in reading a budget's scope, present in v1.
- **Basket 5 (`t-9bcd8e8a37+…`): H8 again.**
  - The checkout check's model refused `p-6a8a72d6e843` ("its size attribute as m"), a listing whose size list
    includes large.
  - The agent then swapped lines until its steps ran out and ended without a purchase.
  - In run26 the same check refused the same listing for "no in-stock field" and the basket still completed.
  - H8 has now been seen in run26, run27 and run30.

**Verdict.** Package A stays. Its measured cost is the replica's table base. Two causes already in v1 become package
candidates, to be explained first:
- **E: H8**, a check model's refusal that the code's own reading contradicts.
- **F: the reading of a budget's scope** (per item or for the basket).

## E: a checkout check's refusal on a requirement the code proves (H8), explained and built

**How often the check's model is wrong.**
- Across runs 20-30 the checkout check ran 177 times on single tasks and refused 13 carts.
- Seven refused orders have a real-episode label:
  - 4 were right to refuse (request not met);
  - **3 were wrong (labelled correct)**.
- In the baskets it refused 6 carts. Three of those refusals misread a listing:
  - the same sweatshirt for "no in-stock field" (run26) and "size m" (run30);
  - a cola's "pack type: single" for "one can or one bottle" (run24).

**How it is wrong.**
- **It reads a variant label as the chosen variant.** "Black / Small (S)" was read as the cart line's size, though the
  size list includes Large (twice).
- **It applies stricter wording than the requirement.** "embroidered barbie name" was refused for "embroidery".
- **It misquotes a value**: "size m"; no in-stock field.

**What it costs.**
- **`t-a9bf915ffc` in run27.** The refusal sent the agent off the correct listing.
- **Basket 5 in run30.**
  - The code's own reading (`ruled_swap`) put the sweatshirt back.
  - The check refused it again, and the swaps went on until the steps ran out.

**Wrong assumption.** A refusal by the check's model outranks the code's own proof of the same requirement. Packages 1
and 6 already reject that assumption for a model decline and a late review.

**Why the change is per requirement.** v1's own reading (`states_needs`) was run on each labelled refused order:

| Refusal | Label | The code proves the line's requirements |
|---|---|---|
| packaging type: jar, three carts (`t-43bc201724`) | request not met | no; the code rules them out too |
| category Shirts for a sweater (`t-e622afe641`) | request not met | **yes, but the refusal is about the kind of product, not a requirement** |
| embroidery (`t-9dd842ad5e`) | correct | yes |
| size large (`t-a9bf915ffc`) | correct | yes |

So a whole-cart overrule would wrongly overrule the category refusal. The rule must work per requirement.

**General change.**
- The check names, for each problem, the requirement it is about: `about`, copied from REQUIREMENTS IN FORCE, or empty
  for the kind of product, stock, price, the budget, quantity or a better listing.
- A problem about a requirement that the code proves for every cart line of that item is overruled (`check_overruled`).
- When every problem is overruled, the check passes.
- The per-requirement proof is `need_holds`, factored out of `states_needs` with the same logic.

**Check.** `checks/check_overrule.py` holds the four labelled refusals on the real catalogue records, plus one mixed case
(a proved problem and a stock problem: the stock problem still holds). New source 5/5; v1 2/5.

**Regression.** Identical to package A on every earlier check. **Gate** `ok`, 761,552 bytes, SHA-256
`4b8340d89659f98e980a83ce806f2752983578690d1bc6831c53a3ad44cf6a13`.

## F: the reading of a budget's scope, explained, no package

**Frequency.** Of the 72 basket runs that record their budgets, two read a basket total, and both ended without a
purchase. Both were basket 4 (`t-2f74bb051d+…`), in run30 and run32.

**Cause.**
- The composed basket request gives each item's budget in its own paragraph. Three of the sentences tie the budget to
  the item ("I can spend 126 US cents on it"). The sneakers' sentence does not ("I can spend 2800 US cents, and not a
  cent over that").
- **The brief's prompt was byte-identical in run26, run28 and run30** (SHA-256 prefix `085f1b2d7940`, 12,592
  characters).
- The model read the sentence per item in run26 and run28, and as the basket's total in run30 and run32.
- So it is not a change of ours. The sentence is ambiguous, and the model's reading of it varies: twice in four runs.

**Verdict.**
- The ambiguity comes from joining single-task requests into one basket for the replica. Whether race requests carry
  it is not known.
- There is a logical sign of the misreading: the "total" of 2800 is below the sweatshirt's own limit of 8300.
- No package is built on one basket of the replica. The case and that sign are carried to race 50's analysis.

## Paid guards on packages A and E (run31, run32) and their adjudication

| | v1 (run26, run28) | A (run29, run30) | A+E (run31, run32) |
|---|---|---|---|
| R20 replica | 28/30, 28/30 | 27/30 | **28/30** |
| Basket 1 | 1/4, 1/4 | 1/4 | 1/4 |
| Basket 2 | 4/4, 4/4 | 4/4 | 4/4 |
| Basket 3 | 3/4, 3/4 | 3/4 | 3/4 |
| Basket 4 | 4/4, 4/4 | declined (F) | declined (F) |
| Basket 5 | 4/4, 4/4 | declined (H8) | **4/4** |
| Basket 6 | 4/4, 4/4 | 4/4 | 4/4, one line unjudged |

**E did its work.**
- In run32 the check's model refused two basket carts because "the price limit is not shown by any attribute". The
  code proved each price within its limit and overruled them (`check_overruled`).
- Basket 5, lost to H8 in run30, completed.
- Basket 6's unjudged jam, `p-cc114a0802db` (Movo Fruit Jam 3kg, 579, large serve, in stock), is a twin of
  `p-61a91e6814bb`. That listing has the same name, price and pack type and is labelled correct in real episodes, so
  the overrule was right.

**Verdict.**
- The replica is at v1's level. Its two losses are the table base A gives up and the cola that v1 also loses.
- Against v1 the baskets differ only in basket 4, whose decline comes from F, a model variance on an identical prompt.
- No loss in these runs is caused by A or E.

## Package A withdrawn; A' (a distinct lead in every message) built instead

**What changed the verdict.**
- **The reply reader.** It undercounted reveals in stacked questions (analysis, section 7f).
- **Race 50.** It has no pacing replies.

**Corrected rates.**

| Held-back property asked | Race 49 | Race 50 |
|---|---|---|
| Alone | 96% | 76% |
| First of several | 56% | 78% |
| Later in a stack | 49% | 45% |

**Within tasks in both races.**
- Every point alone, against every point alone or first in a stack: -7 points (race 49) and -3 points (race 50).
- Alone or first, against some only later in a stack: -25 points in both races.

**So the cause is the position, not the width.**
- A held-back property loses its chance when another property comes before it in the same message.
- Asking alone gains only where shoppers refuse stacked questions.

**The check, recalibrated to both races** (`checks/race_shopper.py`, v1's recorded plans):

| | Mechanism (qualifying-like) | Race 49 | Race 50 |
|---|---|---|---|
| v1 | 81% | 39% | 48% |
| A (one property per question from the start) | 50% | 49% | 41% |
| **A'** | **81%** | **44%** | **54%** |
| A' on the practice tasks (hold-out), against v1 | 69% (69%) | 42% (37%) | 53% (48%) |
| A' on the qualifying tasks (development), against v1 | 94% (94%) | 45% (41%) | 55% (47%) |

**A' (general change).**
- **Wrong assumption:** "the next properties in the plan go together in one question". The interview filled each
  question with consecutive properties of its plan, so a likely point often came second, after another property that
  counts first.
- **The change:** every question leads with the best property not yet asked. The rest of the question takes
  properties ranked below the leads still to come (`lead_first`): with three messages, the questions are [1, 4],
  [2, 5] and [3, 6] instead of [1, 2], [3, 4] and [5, 6].
- **What stays.**
  - The width rules stay.
  - The switch to single questions after a pacing reply stays.
  - One property per item when messages are short stays. Race 49 and race 50 disagree on it (+7 against -5 points
    in several-item tasks), so it is not changed.
- **Regression.**
  - The 15 earlier checks are identical to the baseline; A's change to `interview` is gone.
  - The newer checks pass, and `check_overrule` passes 5/5.
- **Gate** (v1 + A' + E): `ok`, 761,788 bytes, SHA-256
  `e6d9c0c120d4b2e4b70cab4fc022b60c23917171bee55a9099836cec4b7500c0`.

**Root cause 2 in race 50.** A wrong told total goes with 52% process misses against 46%: it does not replicate.
Withdrawing P4 stands.

## Paid guards on v1 + A' + E (run33, run34): met

| | v1 (run27, run28) | v1 + A' + E (run33, run34) | Guard |
|---|---|---|---|
| R20 replica | 28/30 | **29/30** | at least 27/30: met |
| Four-goal baskets | 20/24, 4 complete | **19/24 plus 1 unjudged, 4 complete** | not below v1: met |

- **Replica.** The only loss is the cola (`t-6fd2a792df`), lost in every run since run25.
- **Baskets.**
  - Basket 3's unjudged line is the dining set `p-9669d2ceec5b` (Qidor, price 2, table base solid). Three listings
    with the same name and price are labelled correct, so the basket stands at v1's level.
  - Basket 4 completed: the brief read the budgets per item this time (F).
  - E overruled two false refusals.

## D: the ending stage, explained; no package

The question: why `train` v1 lost four more episodes than `sasu_v8` at race 50's ending stage. The full account is in
the analysis, section 7g.
- **Six lost episodes on the four tasks.**
  - Four are root cause 1, a held-back requirement never drawn out in the dialogue:
    - `t-12f3979bfb`, twice: a property the plan did not rank (material);
    - `t-49b5b0880c`: a pacing reply to a stacked question;
    - `t-7ba534058f`, episode 1: a decoy asked first. A' addresses this case.
  - Two are single episodes (`t-7ba534058f` episode 2, `t-2b39ddf3c1`) that the public record cannot explain. Three
    mechanisms were tested with the agent's own code and ruled out:
    - the reply reader (probe05 and probe06: no framing word kept, 12/12 on the episode's context);
    - the checkout check (probe07: 8/8 passes on title-, style- and notes-only evidence);
    - v1's near hold: the buckle listings have no closure key, so the hold cannot fire.
- **Field-wide, nothing differs** (`analysis/race50_event_probe.out`, `analysis/race50_decline_probe.out`):
  - Events: the pooled gain of re-reading after a price note (69% against 42%) is +1.1 points within tasks.
  - Declines: 29 of `train` v1's 34 were on tasks nobody passed (`sasu_v8`: 25 of 30).
  - Silent drops of accepted listings: 14 of 106 episodes for each agent.
- **v1's near hold, audited** (`analysis/near_hold_audit.out`, `checks/near_hold_cases.py`, offline):
  - In paid runs 1-34 it held 13 times, on 8 distinct line and requirement pairs. Six were wrong by the replica's
    empirical labels and two were right.
  - v1 and v2 now hold on exactly the two right pairs (8/8).
- **Decision.** No package D: there is no mechanism left to fix. The analysis also corrects section 7f: only two of
  the four tasks had a mid-episode event.

