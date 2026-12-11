# fork_2 update plan: `agent_v3.py` (draft)

**Status.** Draft, written on December 11, 2026, about 05:40 UTC.
- **Origin.** It writes down the recommendation from the inspection of v2. The findings are in
  [build-log-agent-v2.md](build-log-agent-v2.md), section "Inspection of v2 before submission".
- **The user's instruction.** "Keep the current recommendation as a draft plan. When Wesley's review of v2 is
  finished, review it, strengthen the plan, build and verify, then submit to race 51. I will tell you when Wesley's
  review is finished." (translated)
- **Nothing is built from this draft** until Wesley's review of v2 has been read and the plan has been revised with it.

**Builder and author.** Kevin's session. Reviewer: Wesley (review of v2 pending).

**Version names.**
- v2 (`agent_v2.py`, `e6d9c0c1…`, build `c26b17523`) is v1 + A' + E. It is frozen and **not submitted**.
- This plan builds `agent_v3.py` = v2 + the packages below. It becomes `train` v2 if submitted.

**Method.** The binding method of the [v2 plan](update-plan-agent-v2-2026-12-11.md), section 1, applies unchanged:
- every package starts from an exactly explained root cause;
- candidates are tested within tasks;
- the build rules hold (run-cost ceiling, size, no identity or explanatory text, D44).

## 1. Packages

| Id | Root cause (evidence) | Since | General change | Offline check |
|---|---|---|---|---|
| **E'** | E's `need_named` matches a check's "about" text against live needs as substrings both ways, without word boundaries, keeping the longest need and, on a tie, the first item. A right refusal can be dropped and a wrong cart accepted. Independent review, confirmed by code reading: a need shared by two items, "color: black" resolving to "frame color: black", "red" inside "shredded", empty problems accepted, "None" and "price" matching needs, a better listing thrown away. | v2 | A problem is overruled only when its "about" names one live need **exactly** (normalized whole text, an "item N:" prefix allowed). Every item that owns that need is tested, and every cart line of each owner must hold it. There is no overrule when the problem list is empty, when an entry is not a string, or when the check names a better listing. The v1 path is kept for everything else. | `checks/check_overrule.py`: the five current cases plus each review scenario as a case that must keep the problem. |
| **A''** | A' leaves two of v1's assumptions in place. (1) `reorder_lane` assumes a question's labels are the next ranks; under A' they are deep fillers, so after an answer with a pacing reply, or after a question of four or more properties, a rank-5 to rank-8 property leads the next message. (2) `lead_first` counts every free message as a lead for this item, so in several-item tasks the fillers come from too deep and middle ranks are never asked. Independent review, simulated with the agent's code. | v2 | (1) In lead mode, an asked but unanswered label goes back to its plan rank, not to the front, and the lane stays in plan order. (2) The leads still to come for an item are the messages left for it, not all free messages. | Interview simulations of the review's scenarios (single item with 8 and 12 properties; 2 and 3 items with 6 and 7 messages). Leads must follow the plan order, and no rank may be skipped that v1 asked. `race_shopper.py` unchanged or better. |
| **H** | The reply reader invents a requirement from a no-preference reply. "... just as long as it's quick." gives "speed: quick" in 14/14 readings, and an item name gives "season: fall/winter". HEAR's own rule is that a need is named by the property the answer itself names. Every true reveal names its property: 78/78 race-49 and race-50 needs (probe05), and 64/64 practice-world point reveals (task data, D44). | v1 | After hearing, drop a need whose property the reply does not name, using the agent's own spelling rules (`_spelled`, `_names`). A need pointing at another listing follows the same rule. The drop is traced. | Replay of the recorded readings (probe05, probe08, probe09): all 78 true needs kept and all 3 invented ones dropped. |

**Recorded, not built.** `not_the_best_option` after a price note. The note changes the price of the first listing in
the cart. On cheapest tasks, only episodes that held the cheapest acceptable listing at the note passed
(`analysis/race50_price_note_probe.out`). Whether those requests asked for the cheapest cannot be checked, because
the race request texts are not public. It stays open.

## 2. Gates

1. **Build gate:** size, `agent_main`, security, identity, explanatory text, cost and refusal rules.
2. **Offline:**
   - the checks above;
   - `checks/check_overrule.py`, `checks/near_hold_cases.py`, `checks/interview.py` and `race_shopper.py`;
   - every other existing check, identical to v2's baseline or with each change adjudicated.
3. **Paid no-regression guards** (as for v2):
   - R20 replica: at least 27/30, with no new contradicted order (v2: 29/30);
   - four-goal baskets: not below v2's 19/24 goals plus 1 unjudged, 4 complete.
4. **Freeze** with `build_fork.py --freeze` as `agent_v3.py`.

## 3. Submission

- **Target.** Race 51 qualifying, closing at 19:00 UTC on December 11, if every gate has passed.
- **Before upload.** The wallet and hotkey check for `emerald`/`hot2`.
- **Decision.** The author decides, and the user uploads.

## 4. Budget

- **Left.** D-F2-1 has $0.7310 left (build log).
- **Planned.**
  - Paid guards: about $0.56 (replica about $0.44, baskets about $0.12).
  - H needs no paid run: its check replays the recorded readings.
- Anything beyond this needs the user's word.

## 5. Open before building

- **Wesley's review of v2.** Its findings are read independently against the v2 bytes, as AGENTS.md "Review
  assessment" requires, and the plan is revised with them.
- **The timeline.** It must still fit before 19:00 UTC; the paid guards take about 10 minutes.
