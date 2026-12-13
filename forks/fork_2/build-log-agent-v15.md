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
| run72-f2v15-subject-replica | 07:25-07:42 Dec 13 | Smoke on the bytes to freeze (`55c7c4ab`, build `fb52421b8`): the subject-shopper replica, 30 tasks (`replica_eval.py ... --limit-usd 0.60 --workers 1 --per-episode-calls 120 --store-variants subject_shopper`) | 786,938 | $0.4143 | **26/30** (1 unjudged); no call refused |
| run73-f2v15-basket4-subject | 07:25-07:34 Dec 13 | The same bytes: six four-goal baskets (`fork_eval.py --replica-basket 4 --replica-variants subject_shopper --limit-usd 0.22 --workers 1 --per-episode-calls 120`) | same | $0.0902 | **18/24 goals** (1 unjudged), 2/6 complete, none declined; no call refused |

**Spend after run72-73.** $14.4016 of $14.75, leaving $0.3484.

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

## The smoke on the bytes to freeze, and the stop condition

Both parts ran on the exact bytes with v13's caps. No call was refused and no episode erred. Against v14, the
confounded episodes are replaced by their reruns (run70, run71).

| Measure | v15 (run72, run73) | v14 (run68-71) | v13 (run66, run67) |
|---|---|---|---|
| Correct of 30 | 26 (+1 unjudged) | 29 | 26 |
| Basket goals of 24 | **18** (+1 unjudged) | 16 | 15 |
| Baskets declined | **0** | 1 (basket 2) | 1 (basket 6) |
| Choose-gate events | **0** | 7 | |
| Property questions (36 episodes; corrected December 13) | 108 | 106 (+1 message naming no property) | |

**G1 acts as built.** The choose gate never runs, and the freed messages become interview questions. On the replica
few episodes have a choose-stage step (section "The message audit"), so the property-question count moves by two
(+3 by Wesley's classifier). This first said "by one": the 107 counted a choose-gate message as a question.

**Against v14, task by task.**
- **Gained:** basket 2 (`t-2f74bb051d`…). v14 declined it at the step limit; v15 bought three goals right, as v13
  did. The cola goal is request-not-met, as in v13.
- **Lost: four goals, so the stop condition applies.** All are traced below.

| Goal v14 bought right | v15 | Cause | G1's part |
|---|---|---|---|
| `t-3254025544` (replica) | bought `p-49ac068a9d5b`, request not met | This run's request reading has no choose-stage step, so the reserve and the gates are v14's. **Corrected December 13 (v15 reviews):** v15 carted the Pepsi listing `p-69b1d52e8e6e` (`pack type: single`, labelled correct). The checkout hold, `unstated_need` (AST-identical to the source), held it because "single" does not literally state "one can or one bottle". The model then swapped to the Vexbelvo can, request not met. This first said the cause was an unsplit "X or Y"; `unstated_need` already splits it | **None.** The episode has no choose-stage step; a source-shared statement hold on a paraphrase |
| `t-6fd2a792df` (replica, the cola with held-back "pack type: single") | bought `p-49ac068a9d5b`, needs not found | v14 heard "pack type: single" from its **first** question ("pack size or storage type"). Its choose-gate message ("…would you like me to go through the single-pack options?") drew nothing. v15's first question led with a decoy ("packaging type or pack size") and drew "anything works". Its two later questions did not name pack type. That is the capture path | **None** (corrected December 13, after the v15 reviews). The planner gets `max(msg_limit − msg_used, list_cap())` (`agent_v15.py:7631-7632`); the reserve does not enter its input. The different first question is sampling. This first said "indirect at most: its input now shows three free messages instead of two", which is wrong. The loss is the capture path |
| `t-fa3dff6e42` (replica) | bought `p-1984f9244b19`, **unjudged** (no real episode ordered it) | v15 asked three property questions (v14: two and a gate). The listing meets the request (`closure: slip-on`, 107 against a 550 budget). It is a near twin of `p-0bebc2462d68`, labelled correct in 45 real episodes: same price, same attributes apart from age and decoration | **Not a loss on the evidence.** Most likely correct |
| `t-dea5de2a48` (basket 6) | bought `p-cc114a0802db`, **unjudged** | The listing states `pack_type: large serve` at 579 against a 665 budget. It is a same-name, same-price sibling of a listing labelled correct (one label). (Corrected December 13: this first said it "meets the task's validated rule"; the validated rule abstains on it.) Basket parts are judged by empirical labels only | **Not a loss on the evidence.** Most likely correct |

**The stop condition is traced.**
- **No G1 defect.** No loss is caused by a defect in G1. G1 has no part in any of them (corrected December 13:
  `t-6fd2a792df` was first called "possibly indirect, through the plan's input").
- **Unjudged orders.** With the two unjudged orders counted as likely correct, the smoke reads 27/30 and 19/24.

## Frozen

The bytes are frozen as `agent_v15.py` ([record](agent_v15.json)):
- **Label:** "U16 (v15 plan: v14 with G1, the shopper-message budget returned to the source)".
- **Build commit:** `b1a4116752d6411be2222c83becdc01080765559`, as the record gives it. The source bytes are
  unchanged since `fb52421b8`, the build the smoke (run72, run73) measured.
- **Size:** 786,938 bytes.
- **SHA-256:** `55c7c4ab8246c1f17c9c629f19bdb9969ce939ed4231e76e106c2935ee3f186f`.
- **Gate report:** `dist/gate-v15.json`, rewritten by the freeze run, which passed again.

**Not yet reviewed.** The three reviews have not seen v15.

**Submission.**
- **The decision** is the user's.
- **Where.** Only `emerald`/`hot2`: v15 is a near copy of v13 and v14.
- **When.** The hot2 window opens at 08:04:30 UTC on December 13. Race 53's qualifying closes at 19:00 UTC.
- **The race measures.** Restated after the v15 reviews and committed before any submission:
  [the race-53 pre-registration](analysis/race53/preregistration-race53.md), with LS as the primary measure.

## For the reviews of v15

**What to review.**
- **The diff.** `agent_v15.py` (`55c7c4ab…`) against `agent_v14.py` (`b20147dc…`): 56 lines removed, 5 added.
  Applied by [`make_g1.py`](analysis/v15-build/make_g1.py).
- **The evidence.** This log, [analysis/v15-build/](analysis/v15-build/), and
  [the v14 review assessment](../../notes/review-fork2-v14-2026-12-13/assessment-kevin.md), sections 1 and 4.

**The questions this session most wants checked.**
1. **G1's scope.** Is everything the choose gate did now gone, with nothing unreachable left? Is anything that was
   not the gate's removed with it? The remaining `'choose'` references are the source's two: the process reading
   and the ledger text.
2. **What the reserve did for order-stage steps.** v14 reserved `choose + max(order, end)`. With no choose step this
   equals v15's `order` only when no end-stage step needs more messages than the order stage. Does any race or
   replica task have an end-stage step with messages, which the source also leaves unreserved?
3. **`t-6fd2a792df`.** Is the attribution right? v14's gate message drew nothing, and its first question did. Is the
   plan's changed input (three free messages instead of two) a likely cause of the different first question?
4. **The race measures G1-1 to G1-4.** Are they the right judge for a change whose pass effect is below one race's
   noise? Are the thresholds fair, given race 52's figures?
