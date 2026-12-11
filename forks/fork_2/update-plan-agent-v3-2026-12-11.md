# fork_2 update plan: `agent_v3.py` (confirmed)

**Status.** Confirmed by the user on December 11, 2026, about 05:50 UTC ("The v3 plan is confirmed. Start the
implementation.", translated). The build is recorded in [build-log-agent-v3.md](build-log-agent-v3.md).
- **Written** on December 11, 2026, about 05:40 UTC, from the inspection of v2: [build-log-agent-v2.md](build-log-agent-v2.md),
  section "Inspection of v2 before submission".
- **Revised** about 05:55 UTC with Wesley's review of v2:
  [notes/review-fork2-v2-2026-12-11/README.md](../../notes/review-fork2-v2-2026-12-11/README.md), commit `267016017`,
  verdict "not ready to submit as it stands".
- **The user's instructions.**
  - "When Wesley's review is finished, review it, strengthen the plan, build and verify, then submit to race 51."
    (translated)
  - "Wesley's review is finished. Check its content again and strengthen the plan with it." (translated)

**Builder and author.** Kevin's session. **Reviewer.** Wesley.

**Version names.**
- v2 (`agent_v2.py`, `e6d9c0c1…`) is v1 + A' + E. It is frozen and **not submitted**.
- This plan builds `agent_v3.py`. It becomes `train` v2 if submitted.

**Method.** The binding method of the [v2 plan](update-plan-agent-v2-2026-12-11.md), section 1, applies unchanged:
- root causes, not symptoms;
- tests within tasks;
- the build rules (the $0.0377 run-cost ceiling, size, no identity or explanatory text, no code from other lines, D44).

## 1. Assessment of Wesley's findings

Each finding was checked independently against the v2 bytes, as AGENTS.md "Review assessment" requires:
- **Scripts.** His reproduction scripts were read, then rerun on v1 and v2. Their outputs match his byte for byte
  (`e_cases`, `case1_full`, `lead_sim`, `choose_hold`, `cost_projection`).
- **Code.** The code behind each claim was read.
- **The second review.** Kevin's own independent review had found the same defects as F1, F3, F6 and F7.

| # | Finding | Verdict | How it was checked | Plan |
|---|---|---|---|---|
| F1 | E overrules a refusal about one item with another item's proof | **Confirmed** | `need_named` (11411-11418) matches substrings both ways and keeps the longest need, the first item on a tie; nothing ties a problem to its line | E' |
| F2 | E's proof is looser than the check | **Confirmed** | `prop_pairs` falls back to keys that contain the property ("strap color" for "color"). `_words_held` (834) accepts a word prefix of four letters or more ("leatherette" for "leather", "silky" for "silk"). Variant lists prove a number limit. | E' (variant lists stay allowed: see E') |
| F3 | E passes a cart on malformed check output | **Confirmed** | Line 11386 accepts "no problems, a non-empty about". "None" and "price" match needs. A better-listing problem is dropped. | E' |
| F4 | The pre-call spend check underestimates large-output calls; one episode passed the ceiling | **Confirmed** | Replay over runs 25-34: 768 of 2,759 calls cost more than their projection. run25 `t-19e695ad40` call 23 was projected to $0.0377 and cost $0.027, ending the episode at $0.0414. `call_guess` and `heavy_guess` are unchanged since v0. | P-cost |
| F5 | After a hold reply, the choose-stage code gate re-sends its question on every cart attempt | **Confirmed** | `code_gate` (10337-10356) returns on a hold reply without recording the stage. The reproduction sends the same question three times and carts the fourth time with no message left. | P-gate |
| F6 | A' is undone in wide mode | **Confirmed** | `reorder_lane` (7792-7804) puts a question's unanswered tail first, which under A' holds the deepest ranks | A'' |
| F7 | A' counts leads over all free messages | **Confirmed** | `lead_first` (7711-7715) uses `msgs_free()` for one item | A'' |
| F8 | The plan's submission bar is unsupported | **Confirmed** | No estimate against `sasu_v8`'s level exists. The archived `sasu_v8` cannot be run (AGENTS.md), so the bar cannot be measured as written. | Section 4 restates the decision basis |
| F9 | D43's shared gates are not applied | **Confirmed** | The v2 plan and build log do not mention D43 | Section 3 |
| F10 | Item names with "or" in questions | Not rechecked (low) | — | Deferred, section 5 |
| F11 | Raw or ill-formed property names reach the shopper | **Confirmed** | run33 asks "packaging type or organic" and "style or set pieces" | Deferred, section 5 |

## 2. Packages

| Id | Root cause | Since | General change | Offline check |
|---|---|---|---|---|
| **E'** | **F1, F3, and Kevin's review.** E ties a check problem to a requirement by loose text, not to the item or line it concerns, and accepts output that breaks the check's contract. **F2.** E's proof reuses ranking readings (related keys, word prefixes) that are looser than the refusal it overrules. | v2 | A problem is overruled only when all of these hold. **(a)** Its "about" is a string that equals exactly one live need after normalising (an "item N:" prefix may name the item). **(b)** Every item that owns that need is tested, on every one of its cart lines. **(c)** The proof is strict: a key named exactly for the property, never a related key; whole words, never a prefix; the agent's exact equivalences (units, size letters) still count. A list of selectable variants counts: under D20's audit that clause blocked 191 correct orders against 3 wrong ones. **(d)** There is no overrule when the problem list is empty, when the check names a better listing, or when the code's own stock, budget or quantity faults are present. Everything else keeps v1's path. | `checks/check_overrule.py`: its five cases, plus every case in Wesley's `e_cases.py` and `case1_full.py` and in Kevin's review as a case that must keep the problem. |
| **A''** | **F6.** `reorder_lane` assumes a question's labels are the next ranks; under A' they are deep fillers. **F7.** `lead_first` counts the whole task's free messages as this item's leads. | v2 | **(1)** In lead mode, an asked but unanswered label goes back to its plan rank, and the lane stays in plan order. **(2)** The leads still to come for an item are the messages the interview will give that item. | Wesley's `lead_sim.py` cases and Kevin's review's cases: leads follow plan order and no rank that v1 asked is skipped. `checks/interview.py`. `race_shopper.py` not below v2. |
| **H** | The reply reader invents a requirement from a no-preference reply: "... just as long as it's quick." gives "speed: quick" in 14/14 readings, and an item name gives "season: fall/winter". HEAR's own rule is that a need is named by the property the answer names. | v1 | After hearing, drop a need whose property the reply does not name, by the agent's own spelling rules. The drop is traced. | Replay of the recorded readings (probe05, probe08, probe09): all 78 true needs are kept and all 3 invented ones dropped. |
| **P-cost** | **F4.** The pre-call projection scales the episode's average cost per character. Output tokens do not scale with input, early heavy calls are small, and `heavy_guess` has no margin. | v0 | Project a call as two parts: input from the model's input price per uncached character, and output from the largest output seen for that model and call kind, or the call's output cap when none has been seen. Give `heavy_guess` the same rule and margin. The method is re-implemented, not copied from fork_1. | `cost_projection.py` replay over runs 25-34: no call passes the check and takes its episode over the ceiling. The calls the new rule would have refused are counted, as the cost of the change. |
| **P-gate** | **F5.** The choose-stage code gate does not record that it asked when the reply holds. | v1 | After a hold reply, the gate counts as asked for the current cart. It asks again only after the cart changes. | Wesley's `choose_hold.py`: one message, the order-stage message kept. `checks/order_gate.py` and `checks/process_steps.py` unchanged. |

**E' fallback.**
- **The test.** If the strict proof no longer overrules any of E's labelled wrong refusals (`check_overrule.py`
  cases 1 and 2), E has no measured benefit left.
- **Then.** E is withdrawn, and v1's handling of check refusals returns in v3.

## 3. D43's shared gates (F9)

- **The veto audit (D20's method).**
  - **The near hold.** It was audited on paid runs 1-34 against the replica's labels (build log, section D):
    8/8.
  - **E'.** It decides when a check refusal stands. Its strict proof follows D20's audited result on variant lists,
    and its labelled cases are the audit set.
  - **Other vetoes.** No other veto changes in v3.
- **The held-out interface set.**
  - **Who may run it.** The builder may not open it: builders see only per-feature counts. Its harness has
    responders for X0 and X2 only.
  - **What is asked.** Wesley's session (or the coordinator) is asked to build a fork_2 responder and run v3 on it.
    If that cannot finish before the race 51 decision, the gate is recorded as not applied.
  - **The known risk.** v3 does not change `_shape`, which has no `$ref`, `anyOf` or `oneOf` handling. In race 50,
    v0 finished all 180 of its episodes (no `did_not_finish`), so race 50's tools were handled.
- **The real-output check (D37).** The paid guards below are real-output runs on the replica, as for v2.

## 4. Gates and the submission decision

**Gates.**
1. **Build gate:** size, `agent_main`, security, identity, explanatory text, cost and refusal rules, and the team
   originality check.
2. **Offline:**
   - every check named in section 2;
   - all 21 existing fork_2 checks (Wesley's review: v2 passes all of them; rerun on v3);
   - `race_shopper.py` not below v2 (44% and 54% under the race-49 and race-50 calibrations).
3. **Paid no-regression guards** (one run each, as for v2):
   - R20 replica: at least 27/30, with no new contradicted order (v2: 29/30);
   - four-goal baskets: not below v2's 19/24 plus 1 unjudged, 4 complete;
   - every episode within the $0.0377 ceiling.
4. **Freeze** with `build_fork.py --freeze` as `agent_v3.py`. Wesley is asked for a short review of the v2-to-v3
   change before the decision.

**The submission decision (F8).**
- **What cannot be measured.** The v2 plan's bar ("a race score at least at `sasu_v8`'s level") cannot be measured.
  The archived `sasu_v8` may not be run, and the replica does not model the race's process check. It is replaced by
  an explicit record that the user decides on:
  - **What v3 changes in `train` v1's race-50 losses.** The losses in the classes v3 addresses are counted from
    race 50's records:
    - RC1 messages where a held-back property was not asked first (A', kept by A'');
    - the invented requirement (H: 2 episodes);
    - the check-refusal paths (E');
    - the gate repeat (P-gate).
  - **What it leaves.**
    - Several-item tasks keep one property per item when messages are short. Race 49 and 50 disagree on it within
      tasks (+7 and -5 points), and it was the main dialogue difference from `sasu_v8`.
    - The ending stage has no package (section 7g).
    - The not-the-best-option losses after a price note are open.
  - **The gates' results.**
  - **The stake.** A version below the top 35% by raw score is excluded from later races; a new version re-qualifies.
- **Before upload.** The wallet and hotkey check for `emerald`/`hot2`.
- **Decision.** The author decides, and the user uploads.

## 5. Deferred (not in v3)

| Item | Why deferred |
|---|---|
| **Several items: stacked questions by default, with v1's switch to single questions after a pacing reply** (F8's dialogue part) | **The mechanism is unknown.** The practice world has no several-item task, so the race's several-item mechanism cannot be read there. Within tasks the two races disagree, by world. A measurement needs the race-shaped check extended to several items, under stated assumptions, before a build. |
| **Item names with "or" in questions** (F10) | **Low severity.** Race 47-48 within tasks: +2.2 and +4.8 points of confused or pacing replies. It changes every question text. It goes into the next plan with its own measurement. |
| **Plain property names in questions** (F11, package C) | **Low severity.** It was never measured alone, and it should be. |
| **The not-the-best-option losses after a price note** | **Not measurable.** Whether a request asked for the cheapest cannot be checked: the race request texts are not public. |

## 6. Budget and schedule

- **Budget.** D-F2-1 has $0.7310 left.
  - **Paid guards.** About $0.56.
  - **E', A'', H, P-cost and P-gate.** None needs a paid run: their checks are offline or replay recorded runs.
  - **More money.** A rerun after a failed guard would need the user's word on more budget.
- **Schedule (target, UTC, December 11):**

  | Time | Step |
  |---|---|
  | By 09:00 | Build E', A'', H, P-cost and P-gate, with their offline checks |
  | By 10:00 | Offline gates |
  | By 10:30 | Paid guards |
  | Then | Freeze, Wesley's short review, the decision record |
  | 19:00 | Race 51 qualifying closes |
