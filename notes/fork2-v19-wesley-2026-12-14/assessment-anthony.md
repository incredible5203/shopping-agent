# Assessment of the fork_2 v19 build brief (Anthony's builder session)

December 15, 2026, about 00:30 UTC. Written as step 1 of [the brief](v19-build-brief.md), on the user's
instruction to this session (translated): "You take charge of the fork_2 v19 build. Wesley has written a concrete
document for the v19 build. Build by following the document closely, and when the build is done, review yourself
whether all the logic was implemented correctly."

**The brief assessed.** The revision of commit `52aaabb70`; the first version (`730b48347`) is not built. No paid
call was made for this assessment.

## Verdict

- **I agree with both repairs as written. The bytes of the brief's section 1 are the bytes to build.**
  - 789,004 bytes;
  - SHA-256 `23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c`.
- **The brief's own account of each repair checks out against v18's code:**
  - its scope;
  - its root cause;
  - what it leaves out.
- **I found no disagreement that would stop the build,** and no claim that is wrong. Three observations are
  recorded below. None changes the bytes.

## 1. Repair E (`CartCheck.check_cart`)

| Claim | Check | Result |
|---|---|---|
| `ask_models` marks an unreadable reply `unread` on its row and goes on | `agent_v18.py`, `Runtime.ask_models` (line 2278) | **Confirmed.** `self.model_rows[-1]['unread'] = True` when `message is not None` and `_reply_obj` gives nothing |
| `judged_check` keeps the light verdict when the heavy reply is unread | `CartCheck.judged_check` (line 11812) | **Confirmed.** `self.ask('check.judges', …) or got`: an unread heavy reply returns `None`, so `got` stays the light verdict |
| v18's filter keeps the unread heavy row, so `by_heavy` is true for a light verdict | `check_cart` (line 11680) | **Confirmed.** The filter drops rows with a `status` only |
| v19's filter fixes exactly that case | the reference's line | **Confirmed.** The unread heavy row is left out, so `answered[-1]` is the light `check` row, and `review_named` and `review_stands` are not granted. A read heavy reply after an unread light one still gives `by_heavy`. A light reply after an unread heavy one in the same call does not, as in v18 |
| The route E leaves: an empty object `{}` as a heavy reply | `_reply_obj` and `judged_check` | **Agreed.** It is read, so it is not marked; `judged_check` drops it as falsy. Closing it means `judged_check` returns whose verdict it is (two functions). It is out of scope |

## 2. Repair F (`Runtime.start_counts`, `Runtime.think`, `Loom.turns`)

| Claim | Check | Result |
|---|---|---|
| `think` has two callers: `ask_models` with one model, and `Loom.turns` with kind `loop` | grep of `.think(` in v18: lines 2283 and 13896 only | **Confirmed** |
| `asked` is never empty for the loop | `_register('loop', (LIGHT, SPARE), …)`; `turns` passes no `models` | **Confirmed.** It is a tuple of two, so `len(asked)` is defined |
| The state is set only when every model was refused by `fits` | the reference's `think` | **Confirmed.** The two early returns (call count, `model_room` below `call_floor`) return before the check. A model that is tried and fails leaves `refused < len(asked)` |
| After the state is set, any miss ends the loop; before it, a provider failure is handled as before | `turns` | **Confirmed.** `misses` is read only in `turns` (grep), so the shorter count changes nothing else |
| The state is never reset; a later loop call that fits is still sent | `start_counts` sets it per episode; nothing clears it | **Confirmed.** `end_episode`'s second `work` after a turned-back finish enters `turns` once more. A refused call then breaks at once and writes no second `starved` entry |
| `end_episode`, `code_pass` and the finish are untouched | AST: `Loom.code_pass` and `Loom.end_episode` equal v18's | **Confirmed** |
| The finish decides on the same episode, only earlier | clock reads on the finish path | **Confirmed.** These limits sit far from the moments F changes: `last_facts_room` (5 s), `call_floor` (6 s) and `last_turn` (240-255 s). v18's starved loop ends by `outage_by` (150 s), so finishing earlier crosses none of them. `half_time` and `wind_down` are read by `pace_text`, `can_search_on`, `trail_due` and `hold_text`, which are loop-side |
| F's three functions are node for node those of the paid test arm, and `code_pass` is v18's | AST of the reference against `arms/v17_j5k6_starved.py` and `agent_v18.py` | **Confirmed.** `start_counts`, `think` and `turns` equal the arm's. `code_pass` equals v18's, not the arm's |
| The pass by code is left out for measured reasons | [f3-root-cause.md](../review-fork2-v18-wesley-2026-12-14/f3-root-cause.md), section 9 | **Agreed.** It completed no basket in 12 starved episodes and pays light-model calls |

## 3. The make script

[`build/make_v19.py`](build/make_v19.py) (6,892 bytes) was read in full. It:
1. checks v18's size and SHA-256;
2. makes six replacements, each of which must occur exactly once inside its named unit;
3. compiles the result;
4. compares the result with v18 by syntax tree: exactly the four units differ, none is added or removed, and no
   top-level statement differs;
5. checks the size and SHA-256 against the brief's values;
6. only then writes `forks/fork_2/agent.py`.

It runs nothing of the agent. Its root search finds the repository from `forks/fork_2/analysis/v19-build/` as from
the brief's folder.

## 4. Observations (none changes the bytes)

1. **After the state, a provider failure also ends the loop.** By then the episode is within one loop estimate of
   its line, so the cost is bounded. The brief states it, and it is accepted.
2. **Two other calls ask the loop's models: `note` and `dropped`.** A guard refusal of either sets no state, which is
   correct: the kind is not `loop`. Bar 8's caveat covers how such a refusal would look in a trace.
3. **The starting state (step 2) holds.**
   - `agent.py`, `dist/agent.py` and `agent_v18.py` are v18's bytes (`9ea1bde8…`).
   - The last commit on `agent.py` is `890e06a09`.
   - No v19 path exists.
   - The manifest verifies. It lists 81 files; "80" was written here first (corrected December 15, approved by the
     user, after Wesley's v19 review, R4).

## 5. What this session does next

It follows steps 3 to 10 of the brief as written. Step 3 records the user's assignment in AGENTS.md.

**The paid step (11) and the freeze (12) wait for the user's word.**
- Fork rule 8 makes paid runs the user's call.
- The brief found the evaluation account at $3.50 at 19:32 UTC on December 14, below the $5.02 that section 5.1
  asks. That check also needs a key that the user names. This session has not read the account.
- A freeze cannot be undone (a version file is never edited), so it follows the user's decision on step 11.
