# Review of fork_2 v14 (Claude review)

**Written.** December 13, 2026, about 03:50-05:30 UTC, revised after a fact-check about 06:00 UTC, by Wesley's Claude session (marked `_KevinClaude`).

**For.** The user, for the v14 decision after v13's elimination in race 52, and Kevin's builder session.

**What was reviewed.**
- `forks/fork_2/agent.py`, the v14 source (`b20147dc…`, 790,153 bytes). Kevin's session froze it unchanged as
  `agent_v14.py` at 05:06 UTC (commit `dd8a7bea`) while this review was being written. It was compared with
  `agent_v13.py` (`e40decee…`).
- The [v14 plan](../../forks/fork_2/update-plan-agent-v14-2026-12-12.md), the
  [build log](../../forks/fork_2/build-log-agent-v14.md) and the
  [v14 candidates README](../../forks/fork_2/analysis/v14-candidates/README.md).
- Race 52's public results: scores, per-task verdicts and feedback bodies, from the second harvest
  (`/work/_tensor/oro/harvest/race52-2026-12-13/raw2`).

**The companion document.** The comparison with Curlew2 v2, the race-52 winner, is in
[curlew2-v2-comparison_KevinClaude.md](curlew2-v2-comparison_KevinClaude.md).

**A parallel review.** Kevin's Claude session wrote
[v14-and-curlew2-review_KevinClaude.md](../review-fork2-v14-curlew2-2026-12-13/v14-and-curlew2-review_KevinClaude.md)
on the same request, at about the same time. The two agree on F1, on where Curlew2's first place comes from, and on
grafting no Curlew2 code. They differ in four places:
- that review does not find the shopper-message budget mechanism (section 6.4, part 1);
- it counts the four unfinished runs as 4 of the 6-run gap, puts their cause in the endgame step reserve, and makes
  them the first v15 candidate. This review counts 2 shared-validator runs, leaves the code path open, and puts the
  message budget first (section 6.4, R1, R2);
- it takes Curlew2's leaner search as a step-budget lever, which the companion document rejects (A6);
- it calls Curlew2 "not a `sasu` derivative" on code similarity, where this review finds that Curlew2 shares the `sasu`
  base's constants and interview algorithm ([companion document](curlew2-v2-comparison_KevinClaude.md), section 2).

**The principle.** As in the v11-v13 reviews: a change passes when it removes a defect at its cause in more than one
world, or returns a departure from the source that has a measured cost. A departure with no race evidence of a gain
returns to the source by default.

**The source.** `sasu_v8` was read as text only. No paid call was made. No agent code was run except the fork's own
offline checks and probes, with `python3 -I`.

## 1. Summary

| | |
|---|---|
| **The diff** | **One hunk, as stated.** `silent_on` now also tests each value of the facts block. The build gate passes (790,153 bytes, structural Jaccard 0.810 against `sasu_v8`, team check at most 0.0124). **40 of 41 offline checks give v13's output line for line.** The 41st, `d123_replay`, changes only in its D3 rows, as the plan says: searches on ordered lines labelled correct fall from 20 to 6; searches on lines labelled wrong are unchanged. |
| **F1, correctness** | **Right where it was aimed, and monotone.** Both motivating cases now read as not silent. At identical state `silent_on` is True in v14 only where it is True in v13 (0 exceptions in 1,500 random pairs), and F1 changes no other decision. **But the value test it applies is loose.** `_near_holds` accepts "Waterproof: No" for "waterproof", "10 oz" for "size: 10", "faux leather" for "leather", and "256-bit aes" for "2.5". In real race-50 records, the last one turned four laptop and SSD listings from silent to not silent. **The looseness is not new.** v13's own text test (titles, descriptions, flat records) already applies the same loose value-only match, and gives about 11 times as many value-only "not silent" verdicts as F1 adds (623 against 56 in races 49-51). The fix belongs to the whole value-only fallback, and the agent's own GUIDE text, which the source shares, gives its rule (section 3). |
| **F1, race effect** | **About zero.** At the step counts the runs had, `silent_hold` would have changed 0 passing orders in races 49-51, so F1 cannot change any. With 20 steps left, F1 removes possible losses in 0, 1 and 1 tasks. **v14 is not a remedy for the race-52 elimination, and should be expected to race like v13.** |
| **Gate 3, the race-52 check** | **As first written it would have passed without measuring anything.** The replay's tool-name map covered only the race 49-51 worlds, so `final_buy` found none of race 52's placed orders, and `field_silent.py` printed empty tables with exit 0. Kevin's session extended the map before running the gate (`MODE_ROLE`, two success keys, `line_count`; commit `b1b0d9021`, build log "Gate 3"). Gate 3 then passed with non-empty tables: v13 and v14 identical. On the current engine `final_buy` finds every placed order. An empty table would still exit 0. **It also covers only half of `silent_hold`.** 13 of 14 `silent_search` events in the paid smokes were on requirements stated in the request, which the replay cannot see. The README's "`silent_hold` acts only on heard requirements" is false (section 5). |
| **Race 52** | train (v13) **54/180 (0.300)**, `sasu_v8` **60/180 (0.333)**, Curlew2 **58/180 (0.322)**. Survival needed about 56-57 runs, so v13 missed by 2-3. **The deficit sits in one world.** In `w-8e8aeb57598c` train passed 15 of 60 runs, against 24 for `sasu_v8` and 23 for Curlew2; the other two worlds come out 22 vs 22 and 17 vs 14. It shows on both of train's validators. **It is not the cart tool and not a checkout layer.** The whole-cart tool shrank none of train's carts in that world (0 shrinks in 111 `hold_item` calls). In train's several-item runs no accepted line was swapped for a non-accepted one; its 4 such swaps in one-item runs followed "none left" stock notes. **The runs part at the dialogue.** On the field-estimated held-back requirements, every order placed without hearing one failed (1,226 of 1,226; another classifier finds 9% of passing runs missing one). Of train's 8 dialogue-stage losses there, about 3 are shopper or sampling noise, 2 lost a question to a non-question message, and 3 asked other properties. **Overall the race-52 gap is inside noise:** on the shared validator train won 7 and lost 13 tasks (p = 0.26). |
| **Three races** | **The gap to the source is lasting.** fork_2 trailed `sasu_v8` in races 50, 51 and 52 with three different versions (v0, v8, v13): −3.5, −5.5 and −3.0 task-equivalents, pooled −12.0 over 270 tasks (train better on 23, `sasu_v8` on 39; sign-flip p = 0.024). Each race alone is inside the noise. Together they are not. |
| **What remains of the fork** | **208 fork-only items.** All but one were in v8, and 201 of the 209 shared with v8 (counting two docstring-only changes; 207 without them) are byte-identical to v8 (as AST). Only 11 have been returned to the source since v8. The qualifying replica cannot rank them: it has no several-item task, and qualifying and the race rank fork_2 and the source in opposite orders (section 7). |
| **Recommendation** | <ul><li>**Keep F1** (now frozen as `agent_v14.py`). It is correct where it was aimed and has no measured race cost. Its loose value test can drop a rescue (section 3), and it is not a reason to submit.</li><li>**Gate 3 has since been run with race-52 tool roles, and passes.** Still make an empty table an error, and remember that it covers only requirements heard in the dialogue.</li><li>**The next version should subtract, not add.** First, return the shopper-message budget to the source: the order-only reserve and no choose-stage message (section 8, R1). It is the one fork-only mechanism race 52 shows acting systematically (in races 51 and 52; the code has been in place since v1), though its size in passes is unproven. Then return the other departures in the stages with race excess to the source, each judged on race-shaped evidence, with `sasu_v8` as the standing control.</li><li>**Curlew2: nothing to graft now.** Its wider questions paid only in race 50's calm worlds and failed out of sample in race 52, where every world paced. The rules for any later attempt are in the companion document.</li></ul> |

## 2. The diff and the checks

**The change** (`agent.py` around line 12945, in `silent_on`):

```diff
-        return not _near_holds(value, text)
+        if _near_holds(value, text):
+            return False
+        return not any((_near_holds(value, str(v)) for v in (_fact_block(record) or {}).values()))
```

**Callers.** `silent_on` is called only by `silent_hold` (line 12960), and `silent_hold` only by `buy_holds` (line
13639). There is no other reference, dynamic or otherwise.

**The gates** ([out/gate_team_v14.out](out/gate_team_v14.out)):
- the build gate passes: no security fault, identity finding or explanatory text;
- structural Jaccard 0.810 against `sasu_v8` and 0.788 against `sasu_v1`;
- the team check passes at 0.0124 at most, with no shared function or prompt paragraph.

**The checks** ([out/checks_v14_vs_v13.out](out/checks_v14_vs_v13.out)): 41 checks were run on both versions and
their outputs compared line by line.
- **40 are identical.** The three that stop with an `AttributeError` (`review_v9_cases`, `step_wordings`,
  `twin_pair`) do so on v13 too.
- **`d123_replay`** changes only in its D3 rows:
  - "D3 would search on the ordered line (correct)": 20 → 6;
  - "D3 would not fire on the ordered line (correct)": 537 → 551;
  - the searches on lines labelled wrong are unchanged.

## 3. F1: correctness

### What holds

- **Monotone at identical state** (F1-C). For any line and requirement, v14's `silent_on` is True only where v13's
  is. A random test over 1,500 pairs found 0 exceptions, and 70 pairs that change from silent to not silent
  ([out/f1/t7_mono.out](out/f1/t7_mono.out)). F1 changes no other decision at the same state.
- **Both motivating cases are fixed.** Race 50 `t-bea985d140` ("light effects: flashing" against
  `light_features=flashing`) and race 51 `t-b6ef554be8` ("water resistance: no waterproof" against
  `Water resistant: no waterproof`) now read as not silent.
- **Text-record worlds are covered.** The agent turns "facts: k=v; …" text into a nested dict, so F1 acts there too.
- **F1 is general.** It acts in 5 of the 8 race worlds the replay covers, in all three races, and on the qualifying
  replica.

### What does not hold

**1. "Every behaviour change is a v13 hold or swap that no longer happens" holds per (line, requirement) pair, not
per episode** (F1-B).
- `silent_hold` returns at the first silent pair. When F1 clears an earlier pair, v14 acts on a later pair of the
  same line, with a note and a search v13 never logs.
- When `pick_swap() or silent_hold()` returns nothing, v14 goes to the model's cart review in the same checkout
  call, on the original line. v13 reviews one call later, on the swapped line.
- So after the first difference, the two versions' episodes can diverge in either direction. It is still a small
  effect.

**2. The value test is loose, and F1 applies it under any key** (F1-A, verified in part).
`_near_holds` was written to compare a value with a property's own value. Applied to any value of the facts block,
its loose paths count as evidence that the record states the property ([out/f1/near_holds_probe.out](out/f1/near_holds_probe.out)):

| Wanted | Fact value | `_near_holds` | Why |
|---|---|---|---|
| waterproof | "Waterproof: No" | True | negation after the value is not seen |
| 10 (size) | "10 oz" | True | a bare number matches a number of another kind |
| leather | "faux leather" | True | a prefix word is not seen |
| silk | "silky" | True | prefix matching |
| 1000 watts | "10000 watts" | True | number prefix |
| 2.5 (form factor) | "256-bit aes", "25°C to 70°C", "12.5", "256gb ssd" | True | `_words` splits "2.5" into "2" and "5", and the joined-substring path (`agent.py:838`) then finds "25" |
| 2.5 | '3.5"' | False | |

In each such case `silent_hold` no longer searches or swaps, and the line is bought.

**Where it occurs in real records.** Without the category filter the first reviewer used, F1 changes 56 (record,
heard requirement) pairs in races 49-51 (13, 23 and 20). 4 are clearly wrong: race 50 `t-68a35115f7`, "form factor:
2.5" matched through "25" in two SSD and two laptop listings. None of those was ordered. The rest are right, or are
ambiguous variant text in `options` fields.

**3. The looseness is not new with F1** (verifier's missed-1).
- v13's `silent_on` already ran the same `_near_holds` over every top-level string field joined together: titles,
  descriptions, and every fact of a record with no facts block.
- A record whose description says "Waterproof: No", "Pack of 10" or "Microwave safe: yes" already reads as not
  silent in v13 ([out/f1/t3_text_preexisting.out](out/f1/t3_text_preexisting.out)).
- On real race records, v13's text test gives 109, 342 and 172 such value-only verdicts in races 49-51, against 13,
  23 and 20 that F1 adds.

**So the design assumption that fails** is the whole value-only fallback of `silent_on`: "the value's words occur
somewhere in the record" is taken to mean "the record states this property". A fix of only F1's new line would leave
the two paths inconsistent.

**The rule a fix should follow is already in the agent** (missed-3). GUIDE (`agent.py:89`, the same text in the
source) says:
> When the listing has no attribute for that property, the wanted value stated under another attribute … or in the
> title or description counts. A number of another kind does not (a weight is not a capacity), nor a bare figure
> whose text does not say what it measures.

F1 follows the first sentence and breaks the second. A fix along that text is source-ward and is not tied to one
world:
- accept value-only evidence only when a fact value, or one element of a list value, is the wanted value as a whole,
  matched strictly (whole words, no prefix);
- not for values that need their key to mean anything: yes/no/true/false/none and bare amounts;
- parse "K: V" pairs inside a value string as key and value before matching;
- apply the same rule to the text test, not only to the facts test.

**Its priority is low.** No race loss has been traced to either path (section 4).

**4. The same key-name assumption remains in the shared proof predicate** (F1-GEN-1, verifier's missed-2).
- `need_holds`, `need_stated` and `prop_pairs` (used by `states_needs`, `line_proven`, `proven_candidates` and
  `check_overruled`) still assume a fact is filed under the property's own name. So does a separate copy in
  `ruled_out`'s shelf test (`agent.py:12073` and `12083`), which `ranked_fits` and `unruled` use.
- On passing orders in races 49-51 there are 30 (line, heard requirement) pairs on accepted lines, 8 distinct
  cases, where the facts state the value under another key: "tea format: loose leaf" under `model`/`options`,
  "material: leather" under `color`, "lens function: anti radiation" under `lens type`. All 30 read as unproven,
  and `ruled_out` returns the requirement for 27 of them.
- No loss has been measured, and widening the shared predicate the same way would not be safe in the proof gates,
  which must stay strict. Record it, do not change it in v14.

**5. Smaller points.**
- `X or Y` values are not split by F1's test (or by v13's text test), while `need_stated` splits them. No heard
  requirement in races 49-51 had one; the replica does ("pack type: one can or one bottle").
- Lines never opened carry no facts block in any world, so F1 cannot act on them. In live checkout `fill_facts`
  reads such lines just before `silent_hold` when there is room.
- The build log misstates the cap mechanism for run69: the refused calls there were Haiku loop calls, not Sonnet
  plan calls (those were run68's). Three of the five "confounded" episodes still ended correct.

## 4. F1: race effect

**At the steps the runs had: zero.** `silent_hold` in v13 would have changed 0 of the 494, 901 and 1,093 passing
placed orders in races 49, 50 and 51. F1 can only make it fire less, so it changes none of them either.

**With 20 steps left at checkout** (closer to fork_2's own checkout timing): F1 removes possible losses in 0, 1 and 1
tasks.
- Race 50 `t-bea985d140`: 16 passing orders from 9 agents would be moved off accepted listings by v13. Of the fork's
  own 180 runs, 2.
- Race 51 `t-b6ef554be8`: 1 passing order.
- Every one of these targets is unverified for the fork's own trajectory.

**Two caveats.**
- The zero is a proxy: v13's code applied to other agents' final carts. On the replica v13's `silent_hold` fires in
  about 17% of episodes (5 of 30 in run66, 2 of 30 for v14 in run68), mostly as holds that cost steps without a
  swap.
- The replay sees only heard requirements (section 5).
- The "steps the runs had" are an estimate: the largest step count any run of the task reached. With 5 more steps,
  v13 would move 2 passing orders in race 50 and 1 in race 51, and v14 none.

**Scale.** The fork's deficits against the source were −7 runs (race 50), −11 (race 51) and −6 (race 52). Surviving
needed +4, +7 and +2 to +3. F1's expected effect is about one task per race or less, and none at the step counts the
races showed. **F1 does not touch any measured or suspected race-loss mechanism.**

## 5. The evidence: gate 3 and the replay

### Gate 3 as first written would have passed without measuring anything

**The pre-registered check** (plan, gate 3) runs `field_silent.py` on race 52, v13 against v14. It reuses the E2
replay engine (`analysis/e2-judge/replay/engine51.py`).

**The defect (fixed before the gate ran).** Until 04:55 UTC the engine's tool-name map `ROLE` covered only the race
49-51 worlds. Race 52's three worlds use other names. This table is from the engine before the fix
([out/r52_tools_engine_before_b1b0d90.out](out/r52_tools_engine_before_b1b0d90.out)):

| World | Search / open / cart / finish tools | `final_buy` finds |
|---|---|---|
| `w-0a1d70c91597` | `ItemsQuery`, `ItemDescribe`, `HoldToBasket`, `TaskWrapUp` | 0 of 1,075 placed orders |
| `w-8e8aeb57598c` | `query_listings`, `show_item`, `hold_item`, `order_item` | 0 of 1,205 |
| `w-b8a5cf662217` | `listings_query`, `item_examine`, `stash_to_basket`, `order_end` | 0 of 1,168 |

`field_silent.py` and `field_own.py` then drop every order without an error, exit 0, and print empty outcome tables.
Gate 3's prediction ("no added moves, no lost gains") and E2-2's "net ≤ 0" would both have passed.

**What happened.** Kevin's session found the same gap, extended the map (race-52 roles, `MODE_ROLE` for the two
finish tools with a mode argument, two success keys, `line_count` preferred; commit `b1b0d9021`), checked that races
49-51 give the same output as before, and then ran gate 3. It passed: v13 and v14 give identical tables
([race-52 judgement](../../forks/fork_2/analysis/race52-judgement-2026-12-13.md), section 4). Rerun on the current
engine, `scripts/r52_tools.py` finds every purchase: 1,075, 1,205 and 1,168 ([out/r52_tools.out](out/r52_tools.out)).

**What is still worth doing:**
- derive roles from each world's tool schemas, as the agent does, instead of a name table that each new world breaks;
- make the scripts fail when a world's placed orders produce no purchase (`field_silent.py` still exits 0 on empty
  tables);
- print the count of orders read per world beside each table.

### The replay cannot see requirements stated in the request

- `silent_hold` iterates over `needs_now()`, which is `item.musts` plus `item.told`; `musts` come from the request.
- `field_silent.py` installs only requirements heard in the dialogue.
- **In the paid smokes, 13 of 14 `silent_search` events were on request requirements**: v12 2 of 2, v13 8 of 8, v14
  3 of 4. Both recorded rescues were request requirements ("sleeve length: not short", "occasion: formal, not
  casual").

**So** the README line "`silent_hold` acts only on heard requirements, so the race replay can judge it"
([v14-candidates README](../../forks/fork_2/analysis/v14-candidates/README.md), line 68) and the plan's "When it
acts. A cart line is silent on a heard requirement" are false. Gate 3 covers the dialogue half only. The request half
has only the replica's empirical labels (`d123_replay` and the cross-replay).

## 6. Race 52

### 6.1 Scores

From [out/race52_results.out](out/race52_results.out):

| Agent | Raw score | Passed runs | Rank (overall) | Qualifying |
|---|---|---|---|---|
| train (fork_2 v13) | 0.300 | 54 / 180 | 100 (eliminated) | 0.9334 |
| `sasu_v8` (the source, incumbent) | 0.333 | 60 / 180 | 7 | 0.8167 |
| Curlew2 v2 (winner by overall score) | 0.322 | 58 / 180 | 1 | 0.85 |
| XING (highest raw score) | 0.395 | | 2 | 0.8667 |

- **The cut** fell at about 56-57 runs: 57 was safe and 56 partly kept. v13 missed by 2-3 runs.
- **`sasu_v8` was the incumbent,** so it was exempt. Its score would have cleared the cut anyway.
- **The winner is not the best raw score** of race 52. Rank comes from the score over several races (Curlew2 0.45 in
  race 50, 0.283 in race 51, 0.322 in race 52).

### 6.2 Per world and per validator

**Passed runs per world:**

| Agent | `w-0a1d70c91597` | `w-8e8aeb57598c` | `w-b8a5cf662217` | Total |
|---|---|---|---|---|
| train | 22 / 60 | **15 / 60** | 17 / 60 | 54 |
| `sasu_v8` | 22 / 60 | 24 / 60 | 14 / 60 | 60 |
| Curlew2 | 18 / 60 | 23 / 60 | 17 / 60 | 58 |

**Task-paired on the validator both agents ran** (same validator, same 90 tasks):

| Pair (validator) | `w-0a1d…` | `w-8e8a…` | `w-b8a5…` | All |
|---|---|---|---|---|
| train vs `sasu_v8` (5FRa6j) | 11 vs 11 | **7 vs 12** (only train 2, only sasu 7) | 7 vs 8 | 25 vs 31 |
| train vs Curlew2 (5CAQAg) | 11 vs 8 | **8 vs 11** (only train 0, only Curlew2 3) | 10 vs 6 | 29 vs 25 |
| `sasu_v8` vs Curlew2 (5Et5W6) | 11 vs 10 | 12 vs 12 | 6 vs 11 | 29 vs 33 |

- **Everywhere except `w-8e8a…`, train is level with or ahead of both in the per-world totals.** On the shared
  validator it trails `sasu_v8` by one run in `w-b8a5…` (7 vs 8). Against Curlew2 on 5CAQAg, train is +4 overall.
- **In `w-8e8a…` it is behind both, on both validators.** That is the whole race-52 deficit.
- **By task shape** (verifier's split, shape from the field's passing orders): in `w-8e8a…` train passed 13 vs 17
  runs on one-item tasks and 2 vs 7 on several-item tasks.

### 6.3 Where train's runs part from the source's

**How.** Each task's runs were paired with the source's, on the shared validator and across both validators. The first
stage where the two runs differ was classed as dialogue, search, choice or ending. Held-back requirements were
estimated from the whole field, and carts were rebuilt from each world's cart replies. A review workflow did this with
three lenses (dialogue, baskets, stages), each checked by an adversarial verifier who rebuilt the numbers with an
independent loader and reply classifier ([evidence_r52/](evidence_r52/)). Only verified or corrected figures are kept
here.

**The grader's rule decides the stage.** Held-back requirements are estimated as properties heard as requirements in
two or more runs of a task. On that estimate, every placed order in race 52 that left one unheard was graded
`process_requirement_missed`: 1,226 of 1,226 across the field, even when the line happened to fit. The estimate is
noisy: under the baskets verifier's classifier, 121 of 1,344 passing runs also miss a held pair. So hearing is close
to a precondition of a pass, not a proven rule.

**First stage where the runs part** (tasks train won / lost against `sasu_v8`):

| | Dialogue | Search | Choice | Ending | Total |
|---|---|---|---|---|---|
| Shared validator 5FRa6j | 2 / 8 | 1 / 2 | 3 / 2 | 1 / 1 | 7 / 13 (p = 0.26) |
| All pairs, both validators | 6 / 12 | 2 / 2 | 5 / 6 | 2 / 1 | 15 / 21 (p = 0.41) |

- **The non-dialogue stages are level** in race 52. In race 51 (v8) they were not: choice was −4. The v12-v13
  removals (P-D, A', the veto) were followed by parity there; one race does not show which removal, if any, caused
  it.
- **The dialogue loss sits in `w-8e8a…`**, the only race-52 world with three shopper messages (the others allow two).
  Train won 0 of the 5 tasks that part there (p = 0.06), and over all stages 3 tasks better against 10 worse
  (p = 0.09). The world was picked after the fact, so this is weak.
- **Noise floor.** `sasu_v8`'s own two validators disagree on 16 of 90 tasks, train's on 12, and same-validator agent
  pairs in the field on a median of 17 of 90. Train and `sasu_v8` disagree on 20.

**The 8 dialogue losses in `w-8e8a…`:**
- **About 3 are noise.** In `t-bc24d70fa8`, `sasu_v8`'s own other run asked the same question and failed with the same
  cart. In `t-315f89e286` on 5CAQAg, both agents asked the same "processor or memory": train got "one at a time",
  `sasu_v8` an answer. `t-9a097c8485` is a cross-validator pair in which each agent heard storage on one validator only.
- **2 lost a question.** In `t-fa91401549`, on both validators, train's planter question drew a pacing reply ("Could we take your questions in single file…"). Its last
  message then went to a choice explanation ("I chose the business laptops in your cart because …"). `sasu_v8`
  re-asked the colour, heard "white", and passed both. Field runs that sent such an explanation in this task passed 0
  of 7; the others passed 18 of 39. The message came at the order stage, which the source also reserves for. Public data
  cannot tell whether the fork-only part of the reserve caused it.
- **3 asked other properties.** In `t-57f5196283`, on both validators, train paired two properties the shopper did not
  hold (colour, style) and drew a pacing reply ("I'll answer better if each of your questions arrives on its own"). It then spent its two remaining messages on colour and style alone, and
  never asked the shape. `sasu_v8` paired colour with material, got "no preference", and heard "shape: round" next. The
  third case is `t-315f89e286` on 5FRa6j.

**Checked and rejected as causes:**

| Hypothesis | What rejects it |
|---|---|
| The whole-cart tool drops lines | 0 shrinks in train's 111 `hold_item` calls in `w-8e8a…` ([out/cart_tool_shape.out](out/cart_tool_shape.out)); 0 swaps and 0 shrinks in its 28 writes in that world's several-item runs ([evidence_r52/baskets/cart_writes.out](evidence_r52/baskets/cart_writes.out)) |
| A fork-only checkout or choice layer undoes baskets | 0 changes from an accepted to a non-accepted line in train's 52 several-item runs. `sasu_v8` lost 2 runs that way (`t-82e79274bb`), which train passed |
| The 3-line baskets are built wrong (0/12 against 6/17 passed) | 5 of train's 8 three-line carts on 3-item tasks held at least 2 of 3 accepted lines. All 8 failed on an unheard requirement or one line choice |
| Search depth | The accepted listing was shown in all 12 several-item failures on tasks `sasu_v8` passed |
| The first property asked | A held-back property is listed first in message 1 as often: 28% vs 24% (race 52), 26% vs 26% (race 50), 22% vs 22% (race 51) |
| Question width, a P-D residue | Properties per question 1.89 vs 1.85 in `w-8e8a…`; distinct properties per several-item run 4.07 vs 4.02 (E3-1 passes) |
| `PLAN` rule 2, `spread_text`, `shelf_order` as the race-52 cause (across races, rule 2 remains a live candidate, section 7.3) | Train's excess of never-asked held-back properties sits on keys with few or middling numbers of values (30% vs 20%, 29% vs 17%). On the many-valued keys that rule 2 demotes it is 48% vs 52%. `shelf_order` was active before the first question in 6 of 60 `w-8e8a…` runs and 0 of 120 elsewhere |
| `reorder_lane`'s `lane_rank` | Lists of 3 or fewer settle without calling it (`list_short` = 3 in both), and a 3+-label question was followed by one on the same item 2 times in 120 |
| Over-declining | Declines on tasks some run passed: 6 against 11 |
| General step hunger | Train uses fewer steps than `sasu_v8`: −3.25 per task (p = 0.002) |

### 6.4 Two fork-only mechanisms race 52 shows

**1. Shopper messages withheld, or spent on messages that ask nothing.**

*The code.*
- **The reserve.** `keep_messages` (`agent.py:2441-2447`) reserves `min(choose + max(order, end), limit)` messages for
  process steps. The source (`control/agent_v8.py:2024-2030`) and fork v0 (`agent_v0.py:2216-2219`) reserve only the
  order-stage messages. The interview runs only while `msgs_free()` is above zero (`agent.py:7641`), so the reserve is
  taken from the interview. The fork rule entered at v1.
- **The choose gate.** Before the first cart write, the fork calls `gate('choose')`: `set_cart` 10772-10777,
  `run_cart` 4500-4505, `call_reply` 13572-13577, and `gate_due` 10428-10431. Its prompt (`GATE`, identical in the
  source) asks for one short message "naming no product properties or values the step does not need". The source
  never calls this gate before the first cart write.

*The race evidence* (both measures reproduce independently):

| | Race 50 (v0) | Race 51 (v8) | Race 52 (v13) |
|---|---|---|---|
| Runs leaving a shopper message unused, train vs `sasu_v8` | 3 vs 1 | 14 vs 5 (tasks 8-0, p = 0.008) | 10 vs 2 (tasks 7-0, p = 0.016) |
| Property-free messages before the first cart write | 0 vs 0 | 10 vs 0 | 10 vs 0 |

- **In race 52, 19 train runs asked fewer property questions than every `sasu_v8` run of the same task.** The reverse
  happened 0 times (14 tasks, p = 0.0001). In all, train asked 393 property questions to the source's 413.
- **Held-back requirements heard, task-paired:** −4.0 on all runs (train lower on 14 tasks, higher on 9), and +1.0 on
  full-budget runs (higher on 10, lower on 9). So the hearing gap is the lost questions.

*The pass cost is not established.*
- On the gate tasks both agents passed 2 of 10.
- On the unused-message tasks train is +1.
- Race 51 nets −3, from 2 tasks.
- A pass effect of 0.5-3 runs per race is inside one race's noise.
- One gate message did draw a held-back requirement: `t-ab4b7d1c62` on 5CAQAg, "style", and the run passed.

*The design assumption that fails:* "a choose- or end-stage process step must be served by a held shopper message, so
it is worth an interview question." `sasu_v8` passes the same tasks without these messages. Meanwhile the grader fails
every order placed without hearing a held-back requirement.

**2. Four runs ended at the step limit without an order.**

*The runs.*
- `t-2a1f5b1683` on both validators (50 steps), and `t-427b025a79` and `t-88b1a1a9da` on 5FRa6j (46 steps).
- In each, an order or decline call in the last two steps was refused, because the shopper changed a requirement or
  the budget. 3 of the 4 had no call left after it. `t-427b025a79` made one more call: an order on the cart it had just
  emptied, answered with error `E49`.
- `sasu_v8` had 29 runs with such an end-time refusal and at least one step left in every one. Neither agent had such
  a run in races 50 or 51, although train had 48 and 25 runs with an end-time refusal there.

*The direct cause is cart changes right before the end.*
- In `w-0a1d…` train carted a listing and emptied the cart again just before declining, which cost 2 steps.
  `sasu_v8` declined directly at step 44.
- In `t-2a1f…` train swapped lines out and back (4 writes) before checking out at step 50. `sasu_v8` checked out at 45.
- Train made 94 cart writes just before its first checkout, against 65 for `sasu_v8`.

*The code is not isolated from public data.* The P-A decline path is a candidate (`sound_end`, `agent.py:12690`: on a
decline, build a proven basket and try to check out). It adds cart writes at the end. It was in v0 and v8 too, though,
and they had no such runs.

*The cost.* `sasu_v8` passed `t-2a1f…` and `t-427b…` on 5FRa6j: 2 shared-validator runs.

### 6.5 Three races, three versions

From [out/fork_vs_source.out](out/fork_vs_source.out) (task-equivalents: per task, train's pass share minus the
source's, summed):

| Race | fork_2 version | train − `sasu_v8` | Tasks train better / source better | Sign-flip p |
|---|---|---|---|---|
| 50 | v0 | −3.5 | 8 / 11 | 0.33 |
| 51 | v8 | −5.5 | 5 / 13 | 0.05 |
| 52 | v13 | −3.0 | 10 / 15 | 0.43 |
| **Pooled** | | **−12.0** over 270 tasks | 23 / 39 | **0.024** |

**What this means.**
- No single race shows a significant cost; the three together do.
- v0 and v8 both carried P-D. v12 and v13 then removed P-D, A' and the veto, and the gap stayed in race 52. **Part of
  the cost likely sits in what the three versions share.** Race 51's choice-stage −4 (section 6.3) sat in layers that
  have since been removed.

### 6.6 The pre-registered race-52 measures

Kevin's pre-registration (`analysis/m1/preregistration-race52.md`) fixed E3-1 to E3-5 and M1-1 to M1-6 before the race.

**The official record** is Kevin's session's
([race-52 judgement](../../forks/fork_2/analysis/race52-judgement-2026-12-13.md), 04:59 UTC). It pairs all runs with
the unadapted tools, which read every `w-8e8a…` task as one-item (see the defects below). It reports:
- E3-1 +0.07 pass, E3-2 17% pass, E3-3 +4 fail, E3-4 −11.0 fail, E3-5 +2.0 pass;
- M1-1 fail (baseline −1.732), M1-4 fail, M1-6 fail; M1-2 and M1-3 not evaluable; M1-5 pass.

**This review's check.** The review workflow recomputed them read-only from copies of the frozen tools, on the
pre-registered shared-validator pairing ("on the shared validator if there is one"), with race-52 tool-role maps
(departures D1-D4, recorded in `evidence_r52/paired/`). It is a check, not that record.

**E3, on the pre-registered pairing (the shared validator 5FRa6j):**

| Measure | Frozen tools with race-52 role maps | Also with race-52 requirement replies read correctly | Note |
|---|---|---|---|
| E3-1 distinct properties per several-item run | −0.02, **pass** | same | width is at the source's level |
| E3-2 share of single-property several-item questions | 22.2%, **fail** (≤ 20%) | same | `sasu_v8` itself is at 24.2%; the threshold was set from races 50-51 |
| E3-3 "dialogue, held-back never asked" vs `sasu_v8` | +3, **pass** at the threshold | +4 to +6, **fail** | one misread reply decides the frozen pass |
| E3-4 held-back heard, one-item tasks | −5.0, pass | −4.2 to −6.2, pass | every interval spans the ±8 band |
| E3-5 held-back heard, several-item tasks | −9.0, **fail** | −9.2, **fail** | −3.2 (pass) on all runs |

**M1** fails M1-1 (log-likelihood −2.070 against the baseline's −1.678) and M1-4 (pacing rates 16-31% against the
predicted 31-67%). M1-2 and M1-3 cannot be judged, because every race-52 world paces. M1-5 passes. M1-6 needs at least one pacing world
and every other below 2%; since all three pace, the official record counts it a fail. The pre-registration then requires a refit on races 49-52 and a judgement on race 53.

**Three measurement defects found on the way:**
- `field_divergence.load` reads all 476 passing `w-8e8a…` orders as empty, because it does not read `hold_item`'s
  `contents_lines`. As a result `heard_by_shape.py` classes all 30 of that world's tasks as one-item.
- The dialect-free `shopper_replies.py` still classes 1,427 of 2,659 race-52 pacing replies as "generic other". It also
  reads 158 of 220 cross-reference requirements ("… the same as whatever the listing for X …") as "no preference",
  because the old phrase list contains "whatever".
- The E2 replay's tool-role map (section 5), which Kevin's session fixed before gate 3 ran.

## 7. What the three versions share

### 7.1 The inventory

Function by function (AST, docstrings removed), v14 against the source:
- **69 functions changed** (71 counting two docstring-only changes), **98 added, 4 removed**;
- **3 prompt constants changed** (`BRIEF`, `PLAN`, `CHECK`) and 34 constants added;
- about +1,341 and −158 normalized lines.
- `HEAR`, `GATE`, `AUDIT`, `NOTE`, `TRAIL`, `CHECK_POINTS`, `SENSE` and the other long prompts are identical to the
  source.

**208 fork-only items remain.** 116 were already in v0, which lost race 50, and 207 in v8, which lost race 51. 201 of
the 209 shared with v8 (counting two docstring-only changes) are byte-identical to v8. Only 11 have been reverted since v8: P-D (`ask_next`,
`coverage_short`, `list_now`, `uncovered`), A' (`lead_first`, `settle`) and the veto (`ruled_hold`, `ruled_note`,
`swap_ruled`, `settled_back`, `RULED_HOLDS`).

| Stage | Functions changed / added / removed | Items in v0 / v8 |
|---|---|---|
| Request reading | 7 / 13 / 0 | 14 / 23 |
| Planning | 6 / 2 / 0 | 14 / 15 |
| Interview | 3 / 0 / 0 | 0 / 3 |
| Reply hearing | 1 / 7 / 0 | 0 / 11 |
| Search and fill | 6 / 5 / 0 | 11 / 11 |
| Choice and checkout checks | 10 / 40 / 4 | 33 / 59 |
| Ending and decline | 9 / 9 / 0 | 11 / 18 |
| Gates and process steps | 8 / 8 / 0 | 0 / 19 |
| Cost and limits | 12 / 8 / 0 | 26 / 33 |
| Tool-schema handling | 7 / 6 / 0 | 7 / 15 |

### 7.2 Why the qualifying replica cannot rank them

| | Qualifying replica (30 tasks) | Races 49 / 50 / 51 (90 tasks each) |
|---|---|---|
| Several-item tasks (2-5 items) | **0** | 63 / 49 / 59 |
| Decline-correct tasks | 3 | 0 / 1 / 2 |
| `process_requirement_missed` share of runs | 0 of 3,922 labelled episodes | 49% / 39% / 38% |

**The two instruments rank the lines in opposite orders.** Qualifying: fork 0.9333, 0.8834 and 0.9334 against the
source's 0.8167. Races: 61 vs 68, 39 vs 50, then eliminated against survived. v13 kept 0.9334 after dropping both
P-D and the veto, so qualifying did not register the race-relevant changes.

**What the departures measured as qualifying gains act on.** One-item tasks with stated requirements: value matching
(P-B), fills (P-A), R-O1/R-O2, the veto on decline-correct tasks, and D1 (9 of 30 replica goals ask for the
cheapest). On one-item race tasks the fork is at or below the source: 52 vs 54 (race 50), 14 vs 16 on race 51's
shared validator, and in race 52 again below.

### 7.3 Where the race excess can come from

Ranked by the race evidence, including race 52:

| Stage | Fork-only content | Race evidence | Standing |
|---|---|---|---|
| **Shopper-message budget** | The reserve `choose + max(order, end)` against the source's order-only (v1+); a property-free choose-stage message before the first cart write | Systematic in races 51 and 52 and absent in v0: unused-message runs 14 vs 5 and 10 vs 2; property-free gate messages 10 vs 0 in each; 19 race-52 runs with fewer questions than every source run of the task, 0 the other way. The pass cost is unproven, about 0 to −3 per race (section 6.4) | **First to return to the source.** Fork-only, systematic, and no gain shown |
| **End-of-episode steps** | Not isolated. A candidate is the P-A decline path (`sound_end`), which adds cart writes at the end | 4 race-52 runs ended at the step limit after an end-time refusal, against 0 for `sasu_v8` (29 runs at risk); 2 shared-validator runs lost | **Open.** Find the step accounting before changing anything |
| **Which properties are asked** | `PLAN` rule 2 (keys ranked by value statistics) and `spread_text`, in v0, v8 and v13 alike | Held-back properties never listed favour the source in all three races: 15/9, 20/5 and 16/9 tasks (pooled 51/23, p = 0.0015; on full-budget runs 39/22, p = 0.04). Races 50-51 are confounded by P-D. Race 52 alone is not significant (p = 0.23), it does not yet reduce hearing (+1.0 on full-budget runs), and the key-cardinality test contradicts rule 2 as the race-52 cause | **A live candidate, unproven.** A separate later version, judged on never-listed held-back properties pooled over races |
| **Ending** | P-A/D2: a decline turned into a purchase (18 items, 239 lines); `ruled_out` still gates `plan_holds` | Declines 34 vs 30 (race 50), 60 vs 60 (race 51); ending-stage failures 3 vs 2 and 15 vs 16. **Race 52: declines 33 vs 30, but wrong declines (on tasks some run passed) 6 vs 11**, and 0 vs 2 in `w-8e8a…` ([out/race52_declines.out](out/race52_declines.out)); ending-stage pairs 2 won / 1 lost | **No measured cost or gain.** Wrong declines (6 vs 11) and ending pairs (2/1) are within noise, and the same P-A decline path is a candidate for the four step-limit runs (section 6.4). Keep, and measure again |
| **Choice and checkout checks** | 60 items, 588 lines (`pick_swap`, `silent_hold`, `order_proven`, refusal memory, …) | Race 52: choice-stage pairs 5 won / 6 lost; 0 accepted-to-non-accepted swaps in train's several-item runs, against 2 lost runs for `sasu_v8`. Race 51 (v8) was −4 at this stage | **No race-52 cost.** Judge each by its own replay, not by default here |
| **Ceiling and plan route** | $0.0377 ceiling; Haiku plan in long several-item tasks; a skipped heavy judge; code overruling the light judge | On the tasks this route reaches, the fork is at or near the source (race 50: 2 vs 2; race 51: 3 vs 5), and those tasks are nearly unpassable. Not measurable from race-52 public data | **Low.** Mechanism real, no measured cost. The ceiling itself is the user's decision |

## 8. Recommendations

**What race 52 says, in short.**
- v13 was eliminated by 2-3 runs, inside one race's noise.
- That miss sits on a lasting gap to the source: −12 task-equivalents over three races and three versions (p = 0.02).
- Race 52 locates the rest of that gap in the dialogue of `w-8e8a…`. The shopper-message budget is the one fork-only
  dialogue mechanism that race 52 shows acting systematically, but it spends its messages mostly in the other two
  worlds: train asked 175 property questions to the source's 178 in `w-8e8a…`, and 106 to 116 in `w-b8a5…`. It is a
  systematic cost of unproven size, not the located cause.
- The checkout and choice layers that the last versions worked on show no race-52 cost.

**R1. Return the shopper-message budget to the source (v15 = v14 + this, and nothing else).**
- **The change.**
  - `keep_messages` reserves only the order-stage messages, as in `control/agent_v8.py:2024-2030` and fork v0.
  - The choose-stage gate before the first cart write is removed (`set_cart`, `run_cart` and the `call_reply` path).
  - Both are removals toward the source, with no new constant and no flag.
- **The root cause it addresses.** The fork assumes that a choose- or end-stage process step needs a held shopper
  message. In 2-3 message budgets, a held message is a question lost.
- **How to judge it.**
  - Lost-slot tasks against `sasu_v8`, task-paired, should fall from 14-0 toward 0.
  - Unused-message runs should come down to the source's level.
  - Held-back requirements heard on all runs should match those heard on full-budget runs.
  - Paired outcomes on tasks with a process step.
  - Do not demand a pass change from one race: the expected effect is 0.5-3 runs per race.
- **Offline.** Every check identical to v14 except budget and gate decisions, each listed. The replica serves as a pass
  mark only. It will still show the change executing: 147 of the 151 process steps the fork extracted in its local runs
  are choose-stage steps, and its reserve exceeds the source's in 147 of 1,372 traced runs.
- **What it may cost.** The rare useful gate message (`t-ab4b7d1c62`). The source does without it.

**R2. Find the end-of-episode step accounting before changing it.**
- **Count it.** Add a measure, not a patch: calls left after the first end-time refusal. Train had 3 runs with 0 left;
  the source's minimum was 1. Also count `no_final_order` runs, which should be 0.
- **Trace it.** Run the fork's own smoke traces on tasks with end-time refusals to see which path adds the last cart
  writes. `sound_end` is a candidate; the model's own cart clearing is another.
- **Then return that path to the source.** Do not reserve extra steps on top: that would be one more layer.

**R3. Repair the instruments before they judge anything.**
- **Gate 3 / E2:** the race-52 role map is in (`b1b0d9021`). Still derive roles from each world's schema, fail on zero
  purchases, and print orders read per world (section 5).
- **`field_divergence`:** read `hold_item`'s `contents_lines`. **The reply classifier:** take pacing pools by spread, and
  read cross-reference requirements as requirements. Record both as departures from the frozen tools, and report frozen
  and corrected verdicts side by side, as section 6.6 does.
- **M1:** refit on races 49-52 and judge on race 53, as pre-registered.

**R4. Then continue to subtract, in this order, one version at a time.**
1. The message budget (R1).
2. `PLAN` rule 2 and `spread_text` back to the source's buyer-choice rule.
   - Judge on held-back properties never listed, pooled over at least two races, task-paired, on full-budget runs.
   - Its signal is persistent but unproven.
3. The remaining choice and checkout layers, each by its own replay (as E2 did for the veto). Keep those the race
   data favour, such as D1 if its replica record holds.
4. The ending (P-A/D2) stays for now. Race 52 shows neither a cost nor a gain beyond noise, and R2 traces its decline
   path first.

**R5. v14 itself.**
- v14 is v13 plus a correct, race-neutral fix, so it should be expected to race as v13 did.
- Submitting it is the user's decision. On this evidence it is not a remedy for the elimination; v15 with R1 is the
  smallest change with a race-shaped reason behind it.

**R6. Curlew2.**
- Nothing to graft now (companion document).
- Its one lesson agrees with R1-R4: a lean base with few layers.

## 9. What this review ran

All scripts are in [scripts/](scripts/), all outputs in [out/](out/). Nothing was run against a model.

| Script | Output | What it shows |
|---|---|---|
| (the fork's `run_checks.sh` checks, both versions) | [out/checks_v14_vs_v13.out](out/checks_v14_vs_v13.out) | 40 of 41 identical; `d123_replay`'s D3 rows |
| (the build gate and team check) | [out/gate_team_v14.out](out/gate_team_v14.out) | gate pass; Jaccard 0.810; team 0.0124 |
| [scripts/f1/t7_mono.py](scripts/f1/t7_mono.py) | [out/f1/t7_mono.out](out/f1/t7_mono.out) | monotone: 0 exceptions in 1,500 pairs |
| [scripts/f1/t1_f1a.py](scripts/f1/t1_f1a.py) | [out/f1/t1_f1a.out](out/f1/t1_f1a.out) | F1-A's synthetic over-matches through the checkout |
| [scripts/f1/t3_text_preexisting.py](scripts/f1/t3_text_preexisting.py) | [out/f1/t3_text_preexisting.out](out/f1/t3_text_preexisting.out) | v13's text test already over-matches |
| [scripts/f1/near_holds_probe.py](scripts/f1/near_holds_probe.py) | [out/f1/near_holds_probe.out](out/f1/near_holds_probe.out) | the loose paths of `_near_holds` |
| [scripts/r52_tools.py](scripts/r52_tools.py) | [out/r52_tools_engine_before_b1b0d90.out](out/r52_tools_engine_before_b1b0d90.out), [out/r52_tools.out](out/r52_tools.out) | race-52 tool names against the replay engine: before Kevin's fix `final_buy` found nothing; on the current engine it finds every purchase |
| [scripts/race52_results.py](scripts/race52_results.py) | [out/race52_results.out](out/race52_results.out) | scores per agent, world and validator; task-paired comparisons |
| [scripts/cart_tool_shape.py](scripts/cart_tool_shape.py) | [out/cart_tool_shape.out](out/cart_tool_shape.out) | cart calls in `w-8e8a…` per agent |
| [scripts/fork_vs_source.py](scripts/fork_vs_source.py) | [out/fork_vs_source.out](out/fork_vs_source.out) | train vs `sasu_v8` in races 50-52, pooled |
| [scripts/race52_dialogue.py](scripts/race52_dialogue.py) | [out/race52_dialogue.out](out/race52_dialogue.out) | questions, width and reply classes per agent and world |
| [scripts/race52_declines.py](scripts/race52_declines.py) | [out/race52_declines.out](out/race52_declines.out) | declines and wrong declines |
| [scripts/race52_shapes.py](scripts/race52_shapes.py) | [out/race52_shapes.out](out/race52_shapes.out) | passes by task shape and world |
| [scripts/w8e8_tasks.py](scripts/w8e8_tasks.py) | [out/w8e8_tasks.out](out/w8e8_tasks.out) | `w-8e8a…` task by task, all three agents |
| [evidence_r52/](evidence_r52/) | (same folder) | the race-52 root-cause workflow: dialogue, baskets and stage lenses, each with its verifier's scripts and outputs |
| [evidence_curlew2/](evidence_curlew2/) | (same folder) | the Curlew2 comparison workflow |

**Where other figures come from.** The race-replay figures (sections 3 and 4), the inventory (section 7.1) and the
instrument comparison (section 7.2) come from the v14 review workflow. Its agents' findings were checked by
independent verifiers, who re-ran them from the public harvests or, for the inventory, from the code. This review
cites their verified, corrected claims. Their scripts and outputs are in [evidence_v14/](evidence_v14/), with the large
data pickles left out: `f1/`, `gen/`, `ev/` and `root/` hold the findings, and the `*-verify/` folders the checks.
