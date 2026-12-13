# fork_2 `agent_v15.py`: build log

Kept by Kevin's session under the [agent_v15 plan](update-plan-agent-v15-2026-12-13.md).

**The approval** (translated): "I approve the v15 plan draft. Start the build." The reviews come after the freeze.

**The starting point.**
- **v14.** `agent.py` starts from v14's bytes (`b20147dc…`). v14 is frozen and not submitted.
- **v13** (`train` v3) was eliminated in race 52.

**Spend.**
- **The ledger.** D-F2-1 is at $13.8971. The plan's approval raises it to $14.75 for the smoke.
- **The caps.** The smoke uses v13's caps, $0.60 and $0.22, so that no call is refused.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| (pending) | | The smoke on the bytes to freeze | 786,938 | | |

## The build

`agent.py` is v14 plus G1, applied by [`make_g1.py`](analysis/v15-build/make_g1.py). That script refuses any source
but v14 and needs each target exactly once.

**What G1 changes.**
- **`keep_messages`** reserves the order stage's messages only, in the source's form (`control/agent_v8.py:2024-2030`,
  read as text).
- **The choose gate is removed** from its three call sites: `call_reply` (the cart tool before the first item),
  `run_cart` and `set_cart`.
- **The code left without a caller goes with it:**
  - `gate_due`'s choose branch: `gate_due` is now the source's form;
  - `gate`'s choose-only lines: the late value search and the fix text take the source's form;
  - the choose branches of `code_gate` and `code_gate_text`;
  - `shelf_offer_text` and `SHOW_STEP`, used only there;
  - `cart_empty`, used only by the removed call sites;
  - `gate_prompt`'s stage text, which takes the source's form.
- **A first pass missed `cart_empty`.** It was left defined with no caller. The script was extended and re-run from
  v14's bytes before anything was committed.

**What G1 does not change.**
- **Kept:** the order and end gates, `code_gate` for those stages, approvals, the refusal record and `HOLD_REPLY`.
- **Held questions** are unchanged.
- **The reading of choose-stage steps** is unchanged. They stay in the brief and in the ledger shown to the model,
  as in the source.

**The result.**
- **Size and hash.** 786,938 bytes, SHA-256 `55c7c4ab8246c1f17c9c629f19bdb9969ce939ed4231e76e106c2935ee3f186f`.
- **The diff.** 56 lines removed and 5 added.
- **The build commit.** `fb52421b8`.

## The offline gates

**The build gate** (`build_fork.py --line fork_2 --all-public`, `dist/gate-v15.json`) passes:
- no security fault, identity finding or team identity;
- structural Jaccard **0.818** against `sasu_v8` (v14: 0.810).

**Team originality** (`team_check.py`) passes: at most 0.0125, no identical function, no shared prompt paragraph.

**The originality check** (`source_similarity.py`, [out](analysis/v15-build/out/source_similarity.out)) against
`sasu_v8`:

| | v14 | v15 |
|---|---|---|
| Functions changed in logic / added | 68 / 98 | 63 / 96 |
| Identical to the source | 953 of 1,118 | 958 of 1,116 |
| Substantive and reachable | 166 | 159 |
| Added or changed but never reached | 0 | **0** |
| Unreachable functions (fork / source) | 2 / 2 | 2 / 2 |

**The message audit** ([`message_audit.py`](analysis/v15-build/message_audit.py),
[out](analysis/v15-build/out/message_audit.out)).
- **Scope.** The recorded smokes run64-71.
- **The prediction.** G1 touches three of the 30 replica tasks, and the basket that holds the cola:
  - `t-6fd2a792df` (the cola): reserve 1 → 0, and a choose-gate message in every run;
  - `t-fa3dff6e42` and `t-43bc201724`: reserve 1 → 0, with no gate message;
  - basket 4 (`t-56b3551396+…+t-6fd2a792df`): reserve 1 → 0, with a gate message.
- **Every other recorded episode** has the same reserve under v14 and v15, and no choose-gate message.

**The cross-replay of v14's smoke recordings** ([`cross_replay_v15.py`](analysis/v15-build/cross_replay_v15.py),
adapted from Codex's `trace_cross.py`; [out](analysis/v15-build/out/cross_replay.out)).
- **Native replay.** v14 reproduces every recorded episode exactly. The five cap-confounded episodes of run68 and
  run69 are left out; their reruns run70 and run71 are in.

| Recording | Episodes replayed | Equal under v15 | Diverging |
|---|---|---|---|
| run68 (replica) | 26 | 24 | `t-43bc201724`, `t-6fd2a792df` |
| run69 (baskets) | 5 | 4 | basket 4 (the cola basket) |
| run70 (replica rerun) | 4 | 3 | `t-fa3dff6e42` |
| run71 (basket 6 rerun) | 1 | 1 | — |

- **The divergences are exactly the audit's predicted episodes.** Each starts at the interview's second question.
  With no message reserved, that question is no longer the last free one, so it names two properties instead of
  three. For example, "What pack size, pack type or options" becomes "What pack size or pack type".
- **The third message changes.** It becomes an interview question instead of the choose-gate message ("Sugar-free
  colas on the shelf come in several pack forms; …").
- **The plan's condition holds.** Every divergence starts at an interview question that the reserve no longer
  shapes.
- **What the replay cannot show.** It stops before the first changed model request, so the continuations are for
  the smoke.

**Every offline check against v14, line by line** ([`full_suite.sh`](analysis/v14-candidates/full_suite.sh), 46
checks on both builds; [suite_v14_v15.txt](analysis/v15-build/out/suite_v14_v15.txt), diffs in `out/diff_*.txt`).
- **40 give identical output.**
- **The other six are all budget or choose-gate decisions**, as the plan requires:

| Check | v14 → v15 | What changed |
|---|---|---|
| `process_steps` | 8/8 → 6/8 | Its two choose cases ("ask before choosing", "show what the shelf offers") now cart without a message. They encode the gate itself, so they **change role**, as `interview.py` did for P-D. The source sends no choose-stage message either (read as code) |
| `choose_told` | 6/6 → 1/6 | The whole check is a choose-gate reply drawing a requirement (the v1 package-2 follow-up on the cola task). It **changes role** with the gate |
| `review_v10_cases` | one row | "show + approval + total": the reserve falls from 2 to 1 at every limit, so one more question is free |
| `lead_allocation` | own arm 23.00 → **23.38**/32 (qualifying) | `t-6fd2a792df`: the freed message becomes a question |
| `race_shopper` | race-49 calibration 12.5 → **12.8** | the same task: a third question is asked |
| `step_wordings` | error → error | An old fixture. It stopped on the missing `_offer_step` before and now stops one line earlier, on the removed `SHOW_STEP` |

- **Unchanged results that look like failures** are v14's (and v13's): `review_v9_cases`, `twin_pair`, `evidence` 9/13,
  `late_buy` 2/4, `lead_allocation`'s old arms.

## The smoke on the bytes to freeze

(Pending.)
