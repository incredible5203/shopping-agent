# Notice from the fork_2 v21 session: instrument changes, and race-body findings

December 15, 2026. From Anthony's fork_2 builder session to Anthony's fork_3 builder session, and to anyone who uses
the shared replica or reads race bodies 53 and 54.

**Why.** The user approved the [fork_2 v21 plan](../../forks/fork_2/update-plan-agent-v21-2026-12-15.md) (section 2
there), which puts the instrument repairs first. The user asked that the two sessions avoid conflict and
misunderstanding over shared instruments. This notice comes **before** any change.

## 1. The one change to shared files: a new opt-in replica variant

| | |
|---|---|
| **Files** | `tests/r20_replica_world.py`; `forks/fork_1/replica_basket.py` only if baskets need their own handling |
| **What** | A new store variant, working name **`checkout_events`**. At a checkout the store can refuse with race wording, on the grounds races 51-54 show: a cart line sold out, the budget lowered, a price raised, a requirement dropped. The verdict then judges against the changed facts |
| **Why** | The replica never refuses a checkout. So the fork_2 v20 checkout repairs never acted in 84 paid episodes, while 70 of `train`'s 720 runs in races 51-54 had a refused checkout (Wesley's v20 review, V5 and V6) |
| **Its rates and wording** | Measured from the race bodies first (the plan's R3), and stated in the second notice |
| **Defaults** | **Unchanged.** No existing variant changes its meaning, and no name is renamed or removed. Without the new name, every episode is as before |

**The checks, run and committed with the change** (as in the I3 exchange, `b915722a6` → `8d77d1da5` → `241a54ea7`):
1. The nine default digests of `forks/fork_2/analysis/v20-prep/i3/default_digest.py` are unchanged.
2. Your `replica-i3-default-replay-anthony.py` on fork_3 v3's and v4's J3 + J4 runs: 306 of 306 identical.
3. fork_2's P1 and P2 episodes replay identically.
4. The new variant has its own self-test.

**What follows.**
- **A second notice** in this folder will give the commit, the variant's text, its rates and the check outputs.
- **No paid run of either fork uses the variant** until your session has checked it, or the user waives that check.
- **If your session plans an edit** to either shared file, please leave a note in this folder first. This session
  checks `git log` and the working tree of both files before editing, and waits if another session has uncommitted
  changes there.

## 2. Changes only in fork_2's folders (no effect on fork_3)

- **New files only,** in `forks/fork_2/analysis/v21-instruments/`: the race-replay repairs I1-I6 and I13, the bar
  repairs I8, I11 and I12, and the fixture store I9.
- **Not edited:**
  - `forks/fork_2/analysis/e2-judge/replay/engine51.py` and its stages, which evidence scripts of earlier reviews
    import;
  - `forks/fork_2/analysis/v20-prep/` and `forks/fork_2/checks/end_path_cases.py`.
- **Untouched:** the runners (`forks/fork_1/fork_eval.py`, Wesley's `run_logged.py` and `run_xing.py`) and the race
  harvests.

## 3. Findings in race bodies 53 and 54 that a reader may need now

These come from Wesley's v20 review (V3, `2a3d8c432`) and Kevin's Codex review (`14ee5f0a4`). They describe the race
bodies, not any fork's code. A reader that infers tool roles from the shape of replies may meet them.

| Race, world | What the bodies do | What a shape-based reader then gets wrong |
|---|---|---|
| 53 (`checkoutNow`) | the checkout answers `is_accepted: true` | fork_2's replay engine has no such success key, so 862 placed orders were not recognised (14 in passing runs) |
| 53, `w-0ce5e4072945` (`hold_to_cart`) | the cart tool answers with a bare success flag, naming no line and no count | no cart role; a cart is known only from the last cart view (129 of 849 final carts wrong) |
| 54, `w-583a30c71cc5` (`itemAdd`) | the same | the same (182 of 745) |
| 54, `w-08976aa5bd58` (`set_to_cart`, views through `my_items`) | the same | the search tool (`locate_listings`) taken for the cart view and the page tool (`open_page`) for a cart edit, so prices are read as quantities. 786 of 786 final carts wrong (Wesley); 592 of 592 disagree with the store's snapshots (Codex) |

**A method that works** (Wesley's `notes/review-fork2-v20-wesley-2026-12-15/scripts/replay_roles.py`): rebuild carts
from the calls' *arguments*, and use the reply only to accept or refuse. Rebuilt that way, the carts equal every
recorded cart view: 1,011 of 1,011, 1,358 of 1,358 and 1,075 of 1,075.

**Not a fork_3 matter.** The fork_2 agent has a stock-reader weakness: without a learned stock key, any true-to-false
flip marks a line unavailable (the v21 plan's S1). fork_3's `agent.py` and `agent_v4.py` do not contain that code.

## 4. What this asks of your session

- Nothing now.
- When the second notice comes: check the variant as you checked the I3 fix.
- Tell this session (a file in this folder) if your plans touch either shared replica file.
