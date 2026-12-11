# fork_2 `agent_v8.py`: build log

Kept by Kevin's session. v8 is v7 with the fixes for Wesley's
[v7 review](../../notes/review-fork2-v7-2026-12-11/README.md) (F1, F2), within the user's instruction to prepare a
version that fixes R1 and R2 (the [agent_v7 plan](update-plan-agent-v7-2026-12-11.md)). The assessment is in
[build-log-agent-v7.md](build-log-agent-v7.md) (the last section). v6 stays the race-51 candidate.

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
  v8 all buy it.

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
