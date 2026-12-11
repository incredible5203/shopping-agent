# fork_2 v8 draft (never frozen): build log

Kept by Kevin's session. The v8 draft is v7 with the fixes for Wesley's
[v7 review](../../notes/review-fork2-v7-2026-12-11/README.md) (F1, F2), within the user's instruction to prepare a
version that fixes R1 and R2 (the [agent_v7 plan](update-plan-agent-v7-2026-12-11.md)). The assessment is in
[build-log-agent-v7.md](build-log-agent-v7.md) (the last section). v6 stays the race-51 candidate.

**Naming.** This working source (`0620bab4…`) was never frozen. The version that replaced it is frozen as `agent_v8.py` (`1dab23ef…`); its log is [build-log-agent-v8.md](build-log-agent-v8.md). This file was renamed from `build-log-agent-v8.md` on December 11 so that log names match frozen versions.

## Changes (December 11, 13:25-13:35 UTC)

| Finding | Change | Where |
|---|---|---|
| F1, code path | "no", "nope" or "nah" opening a reply is a hold only as an interjection: followed by punctuation, the end of the reply, "thanks", "thank you" or "way". The five-word exempt list is gone. | `HOLD_REPLY` |
| F1, model path | A refusal is remembered only from `hold`; a stated requirement (`told`) is a re-check, as in v6. | `gate` |
| F1, model path | The GATE prompt defines `hold` as what a reply refuses, postpones or asks to change before going on. | `GATE` |
| F2 | The audit's item key is read with `_item_number` in `fit_proven` and in `code_rules_out`. | `fit_proven`, `code_rules_out` |

## Checks on the working source

**`authority_r1_r2`, now with the v7 review's cases: 10 of 10** (v7: 7 of 10; v6: 4 of 10).
- **Code path.** Consents worded with "no" are bought with 1 or 3 messages, and asked once, not three times as in
  v6. "No, please don't order it." is not bought.
- **Model path.** "Yes" with a stated requirement the cart meets is bought.
- **F2.** Proven fits keyed "item 1" give a lead.
- **Reported, not judged:** "Hmm, it has to be wool, actually." It needs the real check model, and offline v6, v7 and
  the draft all buy it.

**The hold pattern on single replies.**
- **Read as consent:** "No problem, go ahead.", "No special demand on that matter, madam, so carry on.", "No opinion
  from me.", "No preference, carry on.", "No strong feelings, go ahead.", "Yes, go ahead."
- **Read as a hold:** "No, please don't order it.", "No.", "Nope", "No thanks.", "No thank you, not today.", "No
  way!", "Nah, leave it.", "Wait, not yet.", "Change it to red instead."

**Spend.** D-F2-1 ($8.00) had $0.3708 left. The user approved a raise at about 13:30 UTC ("The budget raise is
approved. Run the paid checks.", translated). It is recorded as +$0.50 to $8.50, leaving $0.8708 at the start of the
smoke.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run48 | 2026-12-11 13:26-13:44 | R20 replica, 30 goals (`replica_eval.py --slots X0 --build a041d55b7 --path X0=forks/fork_2/agent.py --artifact X0=0620bab4… --workers 1 --limit-usd 0.75 --per-episode-calls 120`) | v8 draft, `0620bab4…` | $0.4048 | **27/30 plus 1 unjudged**, inside the range. Lost: `t-6fd2a792df` (needs not found), `t-e622afe641` (request not met); `t-fa3dff6e42` unjudged. Six choose-stage gates, no hold. |
| run49 | 2026-12-11 13:26-13:37 | Six four-goal replica baskets (`fork_eval.py --replica-basket 4`, same build, path and artifact, `--workers 1 --limit-usd 0.70 --per-episode-calls 120`) | v8 draft, `0620bab4…` | $0.1107 | **19/24 goals plus 1 unjudged**, 3 complete, 0 declined. **One choose-stage gate returned `hold` for a consent** (below). |

**Other checks on the working source:**
- every check passes: the review cases, the decision replays, the gate (`ok`, 799,502 bytes, `sasu_v8` 0.798) and
  the team check (at most 0.0124);
- `d123_replay` first failed on run48's folder, which was still being written. The check now skips unfinished run
  folders, and it passes.

## A finding in run49: the draft's prompt change made the gate model read consent as a postponement

- **What happened.** Basket 4 (`t-56b3551396+…`), at the choose stage:
  - the shopper answered "I'll leave that open, because honestly any option suits me.";
  - the gate model returned `hold`: "The shopper postponed the shelf overview".
- **How unusual it is.** Over v1-v7's runs:
  - the gate ran 92 times at the choose stage and 6 at the order stage;
  - its 6 holds were all a stated requirement or a request for fewer questions;
  - none read a no-preference reply as a postponement.
- **The cause.** The draft widened GATE's `hold` to "what a reply refuses, postpones or asks to change". Some of the most
  common race replies leave the choice to the agent (38 of the 67 approval replies in the v7 review's count). The
  widened definition invites reading those as postponing.
- **Why it matters for R1.** The draft remembers a refusal from `hold`. At the order stage, this misreading would turn a
  consent into a veto once the messages run out: the v7 review's F1, through the model.
- **A second path with the same effect.** v7 and the draft changed `finish` to buy only when the gate says "go". A
  persistent `hold` therefore blocked the final buy even when no refusal was recorded. With the fixed gate reader of
  `authority_r1_r2`, the draft does not buy for a consent or a pacing reply that the model marks `hold` (11 of 13).
- **Decision.** This draft is not frozen. The frozen v8 removes the cause ([build-log-agent-v8.md](build-log-agent-v8.md)).

**Spend.** run48 and run49 cost $0.5155. D-F2-1 ($8.50) spend is $8.1447, leaving $0.3553.
