# fork_2 `agent_v8.py`: build log

Kept by Kevin's session. v8 is the draft working source with the cause of run49's finding removed
([build-log-agent-v8-draft.md](build-log-agent-v8-draft.md), the last section), within the user's instruction to prepare a version
that fixes R1 and R2. v6 stays the race-51 candidate.

**Naming.** These bytes (`1dab23ef…`) are frozen as `agent_v8.py` ([record](agent_v8.json), label "U9 (R1, R2
with the v7 review's fixes)"). They were built under the working name "v9", because an earlier working source called
"v8" came first. That source was never frozen; its log is [build-log-agent-v8-draft.md](build-log-agent-v8-draft.md).
The freeze tool numbers frozen versions in order, so these bytes are version 8. The log files were renamed to match
on December 11.

## The rule

**A refusal is read from the shopper's own words, by one grammar, on both paths.**
- **What vetoes an order.** Only a recorded refusal. The model's `hold` and `told` are re-check signals, as in v6.

## Changes from the draft (December 11, 13:45-13:55 UTC)

| Change | Where |
|---|---|
| GATE's `hold` is back to v7's definition ("what a reply asks to change before going on"). | `GATE` |
| On the model path, a refusal is remembered only when the shopper's last reply to the gate's ask matches `HOLD_REPLY`, the same reading as the code path: an interjection "no", "don't order", "not yet", "wait", "hold on", "stop", "instead" or "change it". | `gate` |
| `finish` buys after a "no" from the gate, as v6 did, unless a refusal stands for the basket. | `finish` |

## Checks on the working source

**`authority_r1_r2`, now with the model path: 13 of 13** (the v8 draft 11 of 13; v7 8 of 13; v6 6 of 13).
- **The model path,** replayed with a fixed gate reader and the approval as the last message:
  - "No, please don't order it." with `hold` set: no purchase. v6 buys.
  - "I'll leave that open, because honestly any option suits me." with `hold` set at every gate (run49's
    misreading): bought. v7 and the v8 draft do not buy.
  - "Kindly ask only one thing at a go." with `hold` set at every gate: bought. v7 and the v8 draft do not buy.
- **The v7 review's cases and R1/R2's own cases** pass as in v8.

**Spend.** D-F2-1 ($8.50) had $0.3553 left. The user approved a raise at about 13:58 UTC ("The budget raise is
approved. Run the paid checks.", translated). It is recorded as +$0.50 to $9.00, leaving $0.8553 at the start of the
smoke.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run50 | 2026-12-11 13:47-14:05 | R20 replica, 30 goals (`replica_eval.py --slots X0 --build a50e257d4 --path X0=forks/fork_2/agent.py --artifact X0=1dab23ef… --workers 1 --limit-usd 0.75 --per-episode-calls 120`) | v8 working source, `1dab23ef…` | $0.4118 | **29/30**, at the top of the range over runs 27-48 (25 to 29). Lost: `t-e622afe641` (request not met). 0 runner refusals, no error, largest episode $0.0244. No gate hold. |
| run51 | 2026-12-11 13:47-13:57 | Six four-goal replica baskets (`fork_eval.py --replica-basket 4`, same build, path and artifact, `--workers 1 --limit-usd 0.70 --per-episode-calls 120`) | v8 working source, `1dab23ef…` | $0.1063 | **20/24 goals, 0 unjudged**, 4 complete, 0 declined. One choose-stage hold: "Ask the shopper only one thing at a time." (a pacing reply, as in v1-v7). |

**All checks on the working source pass:** `authority_r1_r2` 13/13, `review_v4_cases` 63/63, `review_v5_cases`
14/14, `d123_replay` (0 lost, 5 gained), `vocab_binding`, `heard_named`, `no_wrong_decline` 5/5, and the 26 earlier
checks, `brief_conflicts`, `cost_replay` and the v4 review's `decline_other_aisle` (6 of 6).

**Build gate:** `ok`, 799,695 bytes, SHA-256 `1dab23ef…`. No security fault, identity finding, team identity or
explanatory text. `sasu_v8` structural Jaccard 0.798. Team originality: at most 0.0124, 0 identical functions.

## The paid smoke reading (gate 4)

| Smoke | v8 | v1 to v7 and the v8 draft, runs 27-49 |
|---|---|---|
| Replica (run50) | 29/30 | 25 to 29 (v6 27, v7 25 plus 1, v8 draft 27 plus 1) |
| Baskets (run51) | 20/24, 0 unjudged | 12 to 20 (v6 15, v7 19 plus 1, v8 draft 19 plus 1) |

- **Gate 4 is met.** Both runs are at the top of the range.
- **Not read as a gain.** One run's noise is about 1.5 tasks in 30, and v8's changes act only at the approval step:
  the order-stage gate ran 6 times in 913 recorded episodes, and not at all here.
- **The choose stage behaved as in v1-v7.** Its one hold was a pacing reply, not a consent read as a postponement.

**Spend.** run50 and run51 cost $0.5181. D-F2-1 ($9.00) spend is $8.6628, leaving $0.3372.

## Wesley's v8 review: the builder's assessment (December 11, 15:25-15:40 UTC)

The review is [notes/review-fork2-v8-2026-12-11](../../notes/review-fork2-v8-2026-12-11/README.md) (`ff6b6482c`).
Its verdict: v8 removes every finding of the v7 review at its cause and adds no defect with a recorded case. It is fit
to replace v6 as the race candidate. Two new findings are low: G1 and G2.

**How it was checked.**
- `refusal_paths.py` and `polarity.py` were rerun on v6, v7 and v8. v8's outputs equal the review's saved outputs,
  apart from a header line.
- The gate code at line 10550 was read.
- `hold_on_race_replies.py` was not rerun: its input, the race-phase message table, is not in the repository. Its
  counts are taken as reported (v6 and v7: 86 matches over 10,943 race replies, all "No special demand on that
  matter, madam, so carry on."; v8: none).

| Finding | Verdict | Note |
|---|---|---|
| The v7 review's F1 and F2, and run49's finding, fixed at their cause; no regression | **Agreed.** | `authority_r1_r2` 13/13 (v7 8/13, v6 6/13); the earlier review cases unchanged from v7. |
| **G1** Refusals worded outside `HOLD_REPLY` ("Please hold off for now.", "Cancel that, I changed my mind.", and three more) are not remembered; v8 buys, as v6 does | **Confirmed. Accepted as the review says, not fixed.** | This is v8's design: a veto needs the model's signal and the reply's grammar to agree. A missed refusal costs a task only on a paraphrased refusal, of which the race record holds none (0 of 67). A false veto costs every consent it misreads, and those are the most common race reply (38 of 67). Extending the word list would trade one for the other with no recorded case. |
| **G2** "No" is read without the question's polarity on the model path. To "Is there anything you would like to change before I place the order?", "No, just make sure it is black." is vetoed | **Confirmed, low.** | A stated requirement (`told`) alone opens the lexical test (`if told or hold`, line 10550). The 67 race approval questions were all positive, and no recorded paid gate asked for approval. **Next plan:** test the reply only after the model's `hold`, or let the code write the approval question in its fixed yes/no form. |
| The paid smoke (29/30, 20/24) is not read as a gain | **Agreed.** | |
| Still open (B7, answers inside tool results, D3's value-word search, the power scale, confused replies, G1, G2) | **Agreed.** | |

**Decision.** The user made v8 the current submission candidate at about 15:30 UTC ("The current submission
candidate is v8.", translated). v8's bytes are unchanged by this assessment; G2 goes to the next plan.
