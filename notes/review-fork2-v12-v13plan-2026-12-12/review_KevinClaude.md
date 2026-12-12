# Review of fork_2 v12 and the v13 update plan draft (Claude review)

**Written.** December 12, 2026, about 09:35-10:20 UTC, by Wesley's Claude session (marked `_KevinClaude`).

**For.** The user and Kevin's builder session. This is one of the three reviews the
[v13 draft](../../forks/fork_2/update-plan-agent-v13-2026-12-12.md) asks for.

**What was reviewed.**
- **v12.** `forks/fork_2/agent_v12.py` (`4569ca72…`, 798,660 bytes), with its
  [plan](../../forks/fork_2/update-plan-agent-v12-2026-12-12.md) and
  [build log](../../forks/fork_2/build-log-agent-v12.md).
- **The v13 draft,** read against the race-51 analysis it rests on
  ([failure-mechanisms-race51](../../forks/fork_2/analysis/failure-mechanisms-race51-2026-12-12.md)).

**The principle.** As in every review: a change passes when it removes a defect seen in two or more worlds at its
cause, or returns a departure from the source that has a measured cost. A rule fitted to one race's wording or
catalogue does not pass.

**The source.** `sasu_v8` (`control/agent_v8.py`) was read as text only. Nothing here ran it or made a paid call.

## 1. Summary

| | |
|---|---|
| **v12** | **Sound, and the best-founded candidate the line has.** The v8-to-v12 diff is exactly C1 (P-D removed) and C2 (A' reverted), in five places. 39 of 41 checks give v8's output line for line, and the other two change as intended. In the race-51 root-cause review's terms, v12 removes RC3 and RC4. |
| **What v12 does not change** | The width and lead functions now equal the source's. **Which properties are planned, and in what order, still differ from the source:** the PLAN ranking rule (P-G), the shelf-order lead in `lanes_in_order`, and `reorder_lane` after misses. Two of `train`'s race-51 dialogue losses on the shared validator were ordering within a stack ("depth after width (a decoy)", "led with two decoys"), not P-D. |
| **Expected race effect** | Small and real: the race-51 analysis puts it at a few runs per 180. On the shared validator, `train` passed 22 of 90 and `sasu_v8` 27, so v12 alone is not expected to close the gap, and a race result cannot confirm it. Two agents differ on a median of 13 of 90 tasks. |
| **The v13 draft** | **The direction is right.** It measures before building, pairs every candidate against the source's control copy, judges on a held-out race, subtracts before it adds, and returns a dropped layer only on race incidence. |
| **Its defects** | <ul><li>**D1 (high): A1's R4 cannot be learned or judged.** Race 51's 90 tasks share **no** main store category with races 49 and 50: 0 of 90. Across the three races, 4 of 166-260 categories per pair recur, none of them a race-51 task's own. A per-category prior is a fit to one race's catalogue by construction.</li><li>**D2:** M1 is calibrated on races 49-51, which uses up race 51 as the hold-out the plan relies on.</li><li>**D3:** M1's several-item tasks must be synthesised from single-item tasks. Every known-point task is single-item, so fidelity conditions are needed.</li><li>**D4:** M1 judges the dialogue only.</li><li>**D5:** two candidates are missing: the remaining interview-content departures from the source, and reading a pacing reply as information.</li><li>**D6:** E3 calls v12's next race "the real test" of C1 and C2, but the race's noise floor is larger than their effect.</li></ul> |
| **Recommendation** | <ul><li>Keep v12 as the submission candidate. If a version is submitted, v12 rather than v8 or v11, with the operational checks first.</li><li>Confirm the v13 draft with R4 dropped or recast (section 3.1), M1 calibrated on races 49-50 and validated on race 51, and the two missing candidates added.</li></ul> |

## 2. v12

### 2.1 The diff and the checks

- **The diff** (`diff agent_v8.py agent_v12.py`) is exactly the build log's table:
  - P-D's branch in `list_now`;
  - `uncovered` and `coverage_short`;
  - the follow-up guard in `ask_next`;
  - `lead_first` and its call in `next_ask`.

  Nothing else changed.
- **The checks.** Every fork_2 check was rerun on v12 and v8 side by side, with outputs compared line by line
  ([out/checks_v12_vs_v8.out](out/checks_v12_vs_v8.out)).
  - **Identical:** 39 of 41.
  - **Different, as intended:** `interview` (4/4 → 1/4: its pass mark was P-D's premise) and `source_width`
    (0/10 → 10/10).

### 2.2 How close v12 now is to the source

[out/source_equivalence.out](out/source_equivalence.out) compares functions and prompts as text:

| | Against the source |
|---|---|
| `list_now`, `ask_next`, `lists_off`, `ask_text`, `finish_ask` | identical |
| `next_ask` | the same decision (it filters lanes before sorting; the source sorts and skips empty lanes) |
| `lanes_in_order` | **differs:** v12 puts the shelf-ordered keys (`shelf_order`, P-G's code ordering) at the head of each lane |
| `reorder_lane` | **differs:** after an even number of misses the source re-centres the remaining labels; v12 re-sorts by plan rank |
| `plan_lanes`, PLAN prompt | **differ:** the source ranks "the properties a buyer chooses between first (type, style, form, fit, size, material, colour, pattern …)"; v12 ranks "keys carried by most read listings whose values repeat in a handful of values" (P-G) |
| BRIEF, CHECK prompts | differ (the request reading and the checkout check) |
| HEAR, GATE prompts | identical |

**What this means.** "v12 asks as the source does" holds for how many properties a question names and which ranked
property leads. It does not hold for which properties are ranked first.

**This is relevant to the race.** Two of `train`'s six dialogue losses on the shared validator in race 51 were
orders within a stack:
- `t-3b44b6a7d6`: depth placed after width, a decoy;
- `t-e0bc813fa3`: led with two decoys.

That is single-case evidence, not a defect. These departures are the natural next source-ward candidates (section
3.5).

### 2.3 The draft's questions about v12

**1. Does the diff change anything beyond the intended functions?** No.
- **`lane_asked`** is still written by `settle` and no longer read. It is harmless.
- **The single-question mode after a pacing reply.** `lists_off` sets `ask_mode = 'single'` for the rest of the
  episode and for every item. It is identical to the source's.
  - **In race 51's dialect**, where a question naming two or more subjects gets a pacing reply, v12 now asks one
    stacked question and then single ones. That is the source's behaviour, which drew out more held-back properties
    than v8 in race 51 (4.98 against 2.70 distinct properties per run in several-item tasks).
  - **It is not a defect, but it is a lever.** See section 3.5, candidate R5.

**2. Do the v8 defects v12 brought back carry a race risk large enough to restore before submission?** No, on the
present evidence.
- **Approval.** Approval duties are rare in races: one or two approval messages per agent in 180 runs of race 51.
- **Endings and choices.** On the shared validator, `train`'s ending and choice stages are not worse than the
  source's (ending 7 against 7, choice 4 against 6).
- **The one group to count first in A3** is the purchase boundary: `finish` buying a held line over the budget, or
  with excess units (Codex C1). When it fires, the order is always wrong. Its race incidence is the question A3 should
  answer first.

### 2.4 Expected effect, and what a race can show

- **The expected effect.** The race-51 analysis estimates one to four more passes per 180 runs from C1. C2 acts
  only where questions name two or more properties.
  - Our subject-rule measurement: 23/32 against v8's 19-20.
  - The race-calibrated model reads it the other way. Neither has several-item tasks.
- **The noise.** Two agents on one validator differ on a median of 13 of 90 tasks, so a race score cannot confirm or
  refute an effect of this size.
- **What a race can show is the mechanism.** If v12 races, "distinct properties asked per run in several-item tasks"
  and "held-back properties never asked" against the source are sensitive enough to see whether C1 did what it should
  (`properties_per_run.py`, `field_divergence.py`).

## 3. The v13 draft

### 3.1 D1 (high): R4's per-category prior has nothing to learn from or be judged on

[scripts/category_overlap.py](scripts/category_overlap.py) ([out](out/category_overlap.out)) reads the store
categories shown to runs in the public feedback harvests:

Each world names the field differently (`category`, `ShelfLabel`, `productAisle`, `item_section`, `productDepartment`,
`itemDepartment`, or a text record's "category: …"), and the scan reads all of them.

| | Categories |
|---|---|
| Race 49 (78 of 90 tasks with a category read) | 152 |
| Race 50 (90 of 90) | 54 |
| Race 51 (90 of 90) | 112 |
| Shared, races 49 and 50 | **0** of 206 |
| Shared, races 49 and 51 | **4** of 260 |
| Shared, races 50 and 51 | **0** of 166 |
| Race-51 tasks whose main category was seen in races 49-50 | **0** of 90 |

**What this shows.**
- **No race-51 task reuses a category from races 49-50.** A prior keyed by category learned on races 49-50 has no
  race-51 task to act on.
- **The hold-out cannot test it.** It could only act in race 52 if that race repeated a category, which none has done
  so far.
- **It contradicts the principle.** The draft's own guard ("a store-category statistic, not one race's wording")
  does not hold: here the category is the race's catalogue.

**Direction.**
- Drop R4, or recast it without categories, as a property-type prior: for example, kinds against measures.
- Before investing in either, read the practice-world generator (D44, as text) for how it chooses held-back
  properties. If it chooses uniformly among a category's attributes, no prior exists to learn.

### 3.2 D2 (medium): M1 calibrated on race 51 leaves no hold-out

**The conflict.** The draft calibrates M1's reveal rates to races 49-51. Its principle is "built on races 49 and 50
and judged on race 51". Any candidate judged on M1 has then seen race 51 through the instrument.

**Direction.** Calibrate M1 on races 49 and 50 only. Make M1's validation reproduce race 51 before M1 judges anything:
- the confused share by task shape;
- v8 against v12 on never-asked held-back properties;
- the control copy and v12 asking alike.

This is M1's own hold-out test, and it is cheap.

### 3.3 D3 (medium): M1's several-item tasks are synthetic

**The constraint.** All 13 known-point requests are single-item: the six practice-world point tasks each have one
aisle, and the qualifying tasks are single-item. So M1 must combine single-item tasks, as the draft says.

**What the combination must preserve to be race-shaped:**
- **Shared property names.** Include combinations where two items share a property name, such as two clothing items
  with "material". Section 10a's rule (a held-back property asked of another item draws a confused reply) only acts
  there.
- **Message limits.** Use 2, 3 and 4, as in the races. The draft lists 2 and 3.
- **Validation targets.** Add to M1's validation:
  - the share of confused replies to questions that named a held-back property of the item that holds it (race 51:
    34% of several-item questions naming a held-back property);
  - the pacing incidence per dialect.

### 3.4 D4 (medium): M1 judges the dialogue only

M1 reports points drawn out, messages and reply classes. In races 49 and 50, 57-59% of several-item failures after
every known held-back requirement was heard were still process misses. Endings and choices are outside M1 as well.

**Direction.** State this limit in the plan. A stage-two change judged on M1 is judged as a dialogue change. Its
effect on passes is not claimed from M1.

### 3.5 D5: two missing candidates

**R5 (for A1): read a pacing reply as information.**
- **The observation.** In race 51's dialect, a pacing reply means the question named two or more of the shopper's
  subjects (points or decoys).
- **What the source does.** It, and v12, switch to single questions for the whole episode.
- **The candidate.** Ask the paced question's properties one by one next, before new ones. Those properties hold at
  least two subjects; elsewhere stacking continues.
- **How to judge it.** On M1 in both dialects, against v12 and the control copy. In the one-answered dialect there is
  no pacing, so it cannot lose there.

**R6 (source-ward): the interview-content departures.** These are the remaining differences from the source in what
is asked first:
- PLAN's ranking rule (P-G);
- `lanes_in_order`'s shelf-order lead;
- `reorder_lane`.

They are departures with no measured benefit. Race 51's matched cases show two dialogue losses to stack order. Each
can be judged on M1 against the control copy, with the control's own planner recordings, which the draft already
budgets.

### 3.6 D6 (low): what E3 can show

E3 calls v12's race "the real test of C1 and C2". By section 2.4 a race cannot test an effect of a few runs per 180
at its noise floor. It can test the mechanism: distinct properties per run and never-asked held-back properties.

**Direction.** Rename E3's measure accordingly. Do not read the pass rate as the test.

### 3.7 The draft's questions

**3. Is M1 faithful, and are the two dialects the right bracket?** Mostly yes.
- The (item, property) subject, the confused reply for no subject, and the two dialects match races 49-51.
- Race 50 was a mix, about 50% one answered and 45% pacing. The two pure dialects bracket it only if outcomes are
  monotone in the mix, so run the measured mix as a third setting.
- D2 and D3 are the conditions.

**4. Is the hold-out design adequate?**
- **R4:** no (D1).
- **A2:** seven development requests and six held-out ones are too few to accept a rule on their own. The draft
  already also requires M1, which is right; keep both.
- **Everything else:** adequate once M1 is calibrated without race 51 (D2).

**5. Is A3's triage the right test?** Yes: a dropped layer returns only on race incidence. Count the purchase-boundary
group first (section 2.3).

**6. What is missing?**
- R5 and R6 (D5).
- The power statement (D6).
- **The budget.** Stage one's estimates ($0.40-0.70) meet the remaining $0.6586, so the first raise request is likely
  before A2. The draft already says it will ask with the measured cost.

## 4. What this review ran

- **Checks.** Every fork_2 check on v12 and v8, with outputs compared ([checks_v12_vs_v8.out](out/checks_v12_vs_v8.out)).
- **The source comparison.** Function and prompt equivalence with the source, as text
  ([source_equivalence.out](out/source_equivalence.out)).
- **The category scan.** The store-category overlap of races 49-51 from the public harvests
  ([category_overlap.py](scripts/category_overlap.py), [out](out/category_overlap.out)).

No paid call was made, and the source was not run.
