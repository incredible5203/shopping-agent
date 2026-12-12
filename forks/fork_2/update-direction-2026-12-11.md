# fork_2: direction of the next update (confirmed)

**Status.** Confirmed on December 11, 2026, about 07:20 UTC.
- **The draft.** It was written at about 07:05 UTC under the user's principle.
- **The review.** It was revised with Wesley's review of v3,
  [notes/review-fork2-v3-2026-12-11/README.md](../../notes/review-fork2-v3-2026-12-11/README.md) (commit
  `850caa17d`).
- **The user's instruction.** "Wesley's review is finished. Check its content, then confirm the update direction."
  (translated)
- **What it decides.** What the next update works on, and how each change is judged. A build plan follows per
  package and is confirmed before code.

**The principle (binding).** The user's words: "Updating to fit an environment that changes with every race can never
raise performance. Examine what our miner's weaknesses are and where their root causes arise, and remove the
defects." (translated)
- **A weakness.** It shows in two or more worlds: different races, the qualifying replica, the practice world.
- **A root-cause fix.** It names an assumption in our code that is false in every world, or a contradiction our own
  code can detect.
- **An environment fit.** It leans on a regularity of some worlds: reply rates, a shopper dialect or reply
  template, a catalogue or a replica artefact. It is not built. Wesley's review states the same test.

**Baseline.** v3 (`agent_v3.py`, `d16586b8…`), the submission candidate.

## 1. Wesley's review of v3: assessment

The review's scripts were read and rerun on v3. All three outputs match his byte for byte (`h_value_only`,
`loss_classes`, `cheaper_in_check`). The code behind each claim was read.

| Finding | Verdict | How it was checked |
|---|---|---|
| E', P-cost, P-gate and A'' are root-cause fixes | **Agreed** | The v2 review's cases no longer reproduce (`overrule_strict` 20/20, `cost_replay`, `choose_hold`, `lead_sim`) |
| **H is an environment fit.** It keeps a need only if the reply names the property, so value-only replies lose true requirements. | **Confirmed** | `h_value_only`: "Cotton only, please." to "What material …?" and three more value-only replies drop the true need. Kevin's validation (78/78) used only reveal templates that name the property, so it could not see this. |
| The largest invariant weakness is that the same task flips between runs: 10 of 30 replica tasks sometimes right, none always wrong | **Confirmed** | `loss_classes`: 17 runs, 490 episodes |
| **In 13 of 40 losses a proven correct listing was in the agent's prompts.** In 4 of the 5 not-the-best losses the code named the cheaper correct listing to the check model, which passed the dearer cart. | **Confirmed** | `cheaper_in_check`, including run37 (v3) `t-32cbbe307e` (3500 named, 4161 ordered) and `t-b47de9595e` (2290 named, 4290 ordered). The code: `verdict_listings` (agent_v3.py, `CHECK_OTHERS`) computes the cheaper fits and only reports them to the model. |
| Wrong declines from two judges with no rule (`ruled_swap`, `late_ruled_decline`, `forced_refuse` at the step limit) | **Confirmed** | Six cases (`t-a9bf915ffc` three times, including v3's run35; `t-3254025544` twice; `t-e622afe641`). Kevin's run35 trace of `t-a9bf915ffc` shows the same path. |
| The request reading is adopted without a consistency check | **Confirmed** | The budget scope misread as a total in run30, run32 and run38, each ending without a purchase. "pack type: large serve pack" dropped in run38. Kevin's F, which was left without a package as "model variance", is withdrawn as a verdict: the variance is the defect, and the check is invariant. |
| A line silent on a stated requirement is ordered without a search for a proven one | **Confirmed** | 8 losses. `t-3254025544` in run37 ordered `p-49ac068a9d5b` (no pack type), and the four correct single-can listings never appeared in a prompt. |
| The update loop measures recorded environments with noisy single runs | **Confirmed** | The v3 guards (26/30, 16/24) moved by variance that no v3 mechanism caused. `race_shopper`'s numbers move with the race calibration. |

**What the review adds to Kevin's draft:**
- three decision-stage defects that the draft listed only partly (D1, D2) or framed as search (D3);
- H, which is reclassified;
- the method.

**What the draft adds to the review:** the race-side dialogue weakness (D6). In races 49 and 50, the replica,
which has no process check, cannot show it.

## 2. The update: defects to remove, in order

Each item names the wrong assumption, the general change, and the **exact decision replay** that judges it.

| # | Defect | Wrong assumption | General change | Judged by |
|---|---|---|---|---|
| **D1** | Under a pick rule a dearer line is ordered while a proven cheaper (or better) one was read | "The check model applies the pick rule to the listings the code shows it." The pick over proven candidates is arithmetic. | At checkout the code compares each line with every read listing of its item that strictly proves every requirement in force (E''s proof). When one beats the line by the pick measure, the code swaps it in, or refuses with it named. No model decides it. | Replay of every not-best order in the recorded runs (`cheaper_in_check`): the code's choice given the observations the episode had. Race 50's not-best orders where the cheaper listing was read. |
| **D2** | Wrong declines when the code's proof and a model's verdict disagree | "Alternating between two judges converges." | One order of authority over the same evidence. The code's strict proof of a requirement outranks a model's opinion on it. A model objection the code cannot test (the kind of product, for example) stands. A settled line is not swapped again without new evidence. No decline while a proven candidate exists for every item. | Replay of the six recorded wrong declines: no decline, and the proven line ordered |
| **D3** | A line silent on a stated requirement is ordered without searching for one that states it | "When the shelf shows no proof, a silent line is the best available." | Before ordering a silent line, the code searches the item's listings with the required value and pages the results while steps allow. Silence is accepted only when none states it. | Replay on the recorded silent orders. The cola tasks (9 of 22 task-runs lost, 8 on `p-49ac068a9d5b`) are the main case. |
| **D4** | The request reading is used unchecked | "One model reading of the request is the task." | Code checks of the reading against the request text. Budget arithmetic: a total below an item's own limit, or equal to one item's limit, is read per item. Every amount with a currency unit lands in a budget. Every constraint sentence ("has to", "must", "only", "at least") lands in a need. On a failed check, the request is read once more with the conflict named. | The recorded readings (run30, run32, run38 baskets; the practice world's 30 requests): the checks fire on the misreadings and stay silent on correct readings |
| **D5** | H depends on the reply template (replaces H) | "A requirement's property is named in the reply." | A heard need stands when its value words are in a reply and its property is named in that reply or in the question that reply answers. Each need is grounded in one question and answer pair. | The recorded readings (probe05, probe08, probe09: 78 true needs kept, the invented "speed: quick" and "latency: quick" dropped) plus Wesley's value-only cases (all kept) |
| **D6** | The held-back property is never asked: 59-66% of the requirements our line missed in races 49 and 50 | To be established: (a) hint not read, (b) read but mapped to the wrong property, (c) ranked below store keys, (d) outside the plan's vocabulary | First the analysis: the agent's own reading and plan on all 30 practice-world tasks, whose points and decoys are known (D44). A package only for a cause the audit shows on several tasks, as a general ranking or reading rule. | The practice-world audit: each point's rank and the failing step, against ground truth, not a race calibration |
| **D7** | Our questions draw more confused replies than the field (race 50: 18% against 14%) | "Store keys are fit to show the shopper" (raw keys, values in the property slot) | Plain property names in questions (package C), measured on its own | Our question labels against the practice world's subject names; within-task confused rates in races 48-50 |
| **D8** | Nested tool schemas are not handled (`_shape`: no `$ref`, `anyOf` or `oneOf`) | "Tool parameters are flat or simple arrays" | Schema handling for these constructs | D43's held-out interface set, run by someone who does not build fork_2 (asked of Wesley or the coordinator) |

**Order of work.**
1. **D1, D2, D3.** They act on the 13 losses where a proven correct listing was in view, and on the silent orders.
   They need no paid call to build or judge.
2. **D4, D5.** They correct the reading of what the shopper wants. Their checks replay recorded readings.
3. **D6.** It needs the practice-world audit, the one paid analysis (about $0.3 of the $0.77 left in D-F2-1).
4. **D7.** Offline audit first.
5. **D8.** Asked of Wesley or the coordinator.

## 3. How changes are judged (the method)

- **Primary: exact decision replays.** Given the observations an episode recorded, does the changed code now make
  the right decision?
  - D1: pick the proven cheapest.
  - D2: no decline while a proven candidate exists.
  - D3: search before ordering silent.
  - D4: the reading check fires.
  - D5: the need stands or falls.

  These need no model and no calibration, they hold in any world, and they are exact for the decision changed.
- **Ground truth for the dialogue (D6, D7).** The practice world's points and subject names, read as data under D44.
  Not a race-calibrated simulation.
- **Paid guards: no-regression smoke only.**
  - They are read over several runs, because one 30-goal run varies by about 1.5 tasks and 10 of 30 tasks flip.
  - A single run's threshold is not a gate for an invariant fix.
  - Paid runs still need the user's word on budget.
- **Retired as a target.** `race_shopper.py`'s race-49 and race-50 calibrations stay as a description of those races.
  No package is optimised against them.

## 4. Not built (world-dependent or field-wide)

- stacking questions in several-item tasks (+4.8 points in race 50, -3.1 in race 49);

  > **Superseded (December 12; [assessment](../../notes/review-fork2-v12-2026-12-12/assessment-kevin.md)).** This split runs on a post-treatment variable, the pacing reply.
  > Neither figure excluded zero, and no agent ever stacked again after a pacing reply. Classed by the first
  > question, stacking hears more held-back properties: +11.5 (race 50), +8.6 (race 51), a null in race 49, and
  > +12.6 to +15.0 in worlds that never pace. fork_2 v12 returned to stacking (C1).
- item names with "or" (the race 47-48 effect not repeated in races 49-50);
- the not-best grade after a price note when the cheapest listing was not carted first;
- declines on tasks nobody passes;
- several-item tasks where points outnumber messages.

## 5. Open

- **v3 and race 51.** The decision is separate from this direction. Wesley's review judges v3 better than v2: it
  removes F1-F7 and the run-cost overshoot. H's template risk is low in the worlds seen, and D5 replaces it.
- **The first build plan** covers D1-D5 and D8 ([update-plan-agent-v4-2026-12-11.md](update-plan-agent-v4-2026-12-11.md)).
  The user asked why it first covered only D1-D3 ("Why do you plan to cover only D1-D3 and not build the rest?",
  translated) and approved the wider scope ("Proceed that way.", translated). D4, D5 and D8 have established causes
  and offline judges. D6 and D7 needed their analyses first; both are done (section 6).

## 6. D6 and D7: the analyses (no package)

**D6, the held-back property never asked.**
- **Ground truth.** Only 6 of the practice world's 30 tasks have points; the other 24 have decoys only. With the 7
  replica tasks that have hidden needs, that is 13 requests and 16 points.
- **The plan already recorded for them** (probe03, two runs each; the reading and plan prompts are unchanged from v1
  to v3). Each point's rank in the plan, over 32 point-runs:
  - 1st: 6;
  - 2nd: 8;
  - 3rd: 2;
  - 4th to 8th: 14;
  - not in the plan: 2 ("gender", which no read listing's key names).
- **Why several-item tasks lose most.** With one question per item, only the first rank is asked. That is why the
  never-asked class dominates there.
- **Why the plan cannot rank the point first.** The requests show it:
  - The point's hint sentences are oblique: "photos will go from the church steps ... with my feet in plenty of them"
    points at pattern; "I pulled someone I've only met twice" points at gender.
  - The decoys draw the same kind of hint. "every photo's look" fits style, a decoy, as well as pattern, the point.
  - The plan took decoys (toe shape, style) as hinted properties.

  This matches the earlier findings: no general predictor (7c), and B (points first from hints) lowered the
  hold-out.
- **Verdict.** The ranking is limited by the information the request gives, not by a false assumption in our code.
  No package. The width trade-off (more properties per item) depends on the world's pacing replies and stays
  excluded (section 4).
- **Revisit when** more ground truth exists, for example the race tasks' revealed points over several races.

**D7, plain property names.**
- **The tool and outputs.** `analysis/tools/label_form_probe.py` (`analysis/race49_label_form_probe.out`,
  `analysis/race50_label_form_probe.out`).
- **Raw labels are rare in our questions:** 3 of `train` v0's 281 one-property messages in race 50, and 2 of
  `sasu_v8`'s 76 in race 49.
- **Within tasks the comparison is small and inconsistent:** +16.7 points of confused replies in race 49 (6 tasks),
  -50 in race 50 (2 tasks).
- **Verdict.** Raw labels do not explain our line's higher confused rate (18% against the field's 14% in race 50).
  No package. The cause of the excess stays open.
