# Review of fork_2 v8 (`agent_v8.py`, `1dab23ef`) by the root-cause principle

**What was reviewed.**
- `forks/fork_2/agent_v8.py`, frozen at commit `c1a74c231`: 799,695 bytes, SHA-256 `1dab23ef…`, the same bytes as
  `agent.py` and `dist/agent.py`.
  - It is v7 with the fixes for the [v7 review](../review-fork2-v7-2026-12-11/README.md) (F1, F2), plus the
    builder's own fix for run49's finding.
- The builder's record is [build-log-agent-v8.md](../../forks/fork_2/build-log-agent-v8.md), renamed in `853d0f994`
  to match the frozen version.
  - These bytes were built under the working name "v9".
  - The earlier working source called "v8" (`0620bab4…`) was never frozen. Its log is
    [build-log-agent-v8-draft.md](../../forks/fork_2/build-log-agent-v8-draft.md). This review judges the frozen bytes
    and uses the draft only to explain them.
- The baseline is v7 (`8ede13d9…`) for the change, and v6 (`2b0bde15…`, the race-51 candidate) for the verdict.

**Reviewer.** Wesley's session, December 11, 2026, about 14:05-14:35 UTC.

**The principle.** As in the v3-v7 reviews, a change passes when it removes an invariant defect at its cause. A rule
that matches one world's wording or catalogue is not a fix.

## 1. Summary

| | |
|---|---|
| **The change from v7** | Four edits, 21 diff lines. <ul><li>`HOLD_REPLY` (v8 165) reads "no", "nope" or "nah" as a refusal only as an interjection: followed by punctuation, the end, "thanks", "thank you" or "way".</li><li>The gate (10550-10553) remembers a refusal only when the model returns a hold or a stated requirement **and** the shopper's last reply matches `HOLD_REPLY`.</li><li>`finish` (12914) buys after a gate "no", as v6 did, unless a refusal stands.</li><li>`fit_proven` and `code_rules_out` read the item key with `_item_number`.</li></ul> The GATE prompt is v7's. |
| **v7 review F1, code path** | **Fixed at its cause.** "No" opening a noun phrase is no longer a refusal, and the five-word exempt list is gone. Over all 10,943 race 47-48 shopper replies, v7's rule matched 86 (all "No special demand on that matter, madam, so carry on."); v8's matches 0. Real refusals in the rule's forms still stand. |
| **v7 review F1, model path** | **Fixed for the reviewed cases.** A "yes" with a stated requirement is bought, as in v6. The veto now needs two independent readers to agree: the gate model and the reply's grammar. |
| **v7 review F2** | **Fixed at its cause:** one parser for the item key, also in the older `code_rules_out`. |
| **run49's finding (the builder's)** | **Fixed.** <ul><li>The draft widened GATE's `hold`, and the model then read "I'll leave that open, because honestly any option suits me." as a postponement.</li><li>v7's `finish`, which bought only on "go", would also have turned such a hold into no purchase. This review's v7 report did not separate that path.</li><li>v8 reverts the prompt, reads the refusal from the reply itself, and restores v6's `finish` unless a refusal stands.</li></ul> |
| **G1 (low, an accepted trade): refusals worded outside `HOLD_REPLY` are not remembered** | "Please hold off for now.", "Cancel that, I changed my mind.", "I'd rather you didn't place it.", "Not now, maybe later." and "Let's not order that one." end in a purchase, as in v6. v7 stopped all five. Race records hold no refusal to lose this way, and the opposite error would cost certain wins (section 3). |
| **G2 (low): "no" read without the question's polarity** | The grammar is right only for a question like "Shall I order?". On the model path, the gate model writes the question itself. To "Is there anything you would like to change before I place the order?", the consent "No, just make sure it is black." is vetoed, because its stated requirement opens the lexical test. |
| **Regressions** | **None found.** <ul><li>Every runnable fork_2 check gives v7's output, except `authority_r1_r2` (13/13; v7 8/13, v6 6/13).</li><li>The 15 earlier review cases give v7's output.</li><li>The gate and the team check pass.</li></ul> |
| **The paid smoke** | run50 29/30, run51 20/24, the top of the range. Not read as a gain: v8's changes act only at the approval step, which did not occur in either run. |
| **Verdict** | **v8 removes every finding of the v7 review at its cause and adds no defect with a recorded case.** Against v6, the candidate: <ul><li>on the record v8 is nowhere worse, and better on R2's wrong glasses orders (run25, run44) and on refusals in the rule's forms;</li><li>G1 and G2 are low and need no fix before a race.</li></ul> **v8 is fit to replace v6 as the race candidate.** The choice is the user's. |

## 2. The v7 review's cases, rerun on v8

The scripts are the [v7 review's](../review-fork2-v7-2026-12-11/scripts/), run as `python3 -I SCRIPT AGENT_PATH`.

| Case | v6 | v7 | v8 |
|---|---|---|---|
| "No special demand …, so carry on." / "No problem, go ahead." on the code path, 1 and 3 messages ([out](out/false_hold.v8.out)) | bought | no purchase | **bought, one ask** |
| "Yes, go ahead." on the code path | bought | bought | bought |
| "No, please don't order it." on the code path, 1 and 3 messages | bought | no purchase | **no purchase** |
| "Yes" with the request's own or a met new requirement, model path, last message ([out](out/model_gate_told.v8.out)) | bought | no purchase | **bought** |
| "Hmm, it has to be wool, actually." (the cart fails it) | bought | no purchase | bought (needs the real check model; reported, not judged) |
| Proven fits keyed "item 1"/"item 2" in the late review ([out](out/r2_item_keys.v8.out)) | lead | no lead | **lead** |
| A refusal at every ask, 3 and 2 messages ([out](out/repeated_no.v8.out)) | bought | no purchase | **no purchase** |

The builder's `authority_r1_r2` now runs these cases, plus run49's two model-path misreadings
([v6](out/authority_r1_r2.v6.out) 6/13, [v7](out/authority_r1_r2.v7.out) 8/13, [v8](out/authority_r1_r2.v8.out) 13/13).

**The race population.** [hold_on_race_replies.py](scripts/hold_on_race_replies.py)
([out](out/hold_on_race_replies.out)) reads every race-phase shopper reply of races 47-48 (10,943; 663 distinct) with
each version's `HOLD_REPLY`.
- **v6 and v7:** 86 matches, all "No special demand on that matter, madam, so carry on.".
- **v8:** none.
- **Why this population.** Race shoppers answered approval questions as they answered property questions (the v7
  review: 0 refusals in 67 approval-like replies). Every recorded reply is therefore one the approval step can draw.

## 3. G1: refusals outside the rule's words

**The case.** [refusal_paths.py](scripts/refusal_paths.py) ([v6](out/refusal_paths.v6.out),
[v7](out/refusal_paths.v7.out), [v8](out/refusal_paths.v8.out)).
- A fixed gate reader asks the approval question and returns `hold` for the reply, as GATE asks.
- The approval ask is the last message; the loop calls checkout three times, then `finish` runs.
- **v8 does not buy** after "No, please don't order it.".
- **v8 buys**, as v6 does, after five refusals in other words: "Please hold off for now.", "Cancel that, I changed my
  mind.", "I'd rather you didn't place it.", "Not now, maybe later.", "Let's not order that one.". v7 stops all five.
- The loop cannot message the shopper itself ("Aura's interviewer handles every message to the shopper."), so the
  gate's asks are the only approval asks. There is no second path to check.

**Why it is a defect.** R1's rule is that a refusal stands. In v8 it stands only when the refusal is worded in
`HOLD_REPLY`'s forms. Any other wording falls back to v6, which buys once the messages run out.

**Why it is accepted, not to be fixed now.**
- **The cause.** Neither reader of a refusal is reliable alone:
  - the model reads consent as a hold when `hold` is defined widely (run49);
  - the grammar cannot read paraphrase.
- **v8's choice.** It vetoes only when both agree. When they disagree, it re-checks, as v6 did. The two errors have
  different costs:
  - a missed refusal loses a task only when the shopper refuses in other words;
  - a false veto loses every consent it misreads, and no-preference consents are the most common race reply.
- **The record.**
  - Race refusals: 0 of 67 approval-like replies.
  - No-preference or consent replies: 38 of 67.
  - Paid runs: the order-stage gate ran 6 times in 913 episodes, and never asked for approval.
- **Extending the word list** would trade recall for false vetoes, with no recorded case on either side. It is not a
  root-cause step. The cause, two imperfect readers, is handled by requiring both to agree.

## 4. G2: "no" without the question's polarity

**The case.** [polarity.py](scripts/polarity.py) ([v6](out/polarity.v6.out), [v7](out/polarity.v7.out),
[v8](out/polarity.v8.out)).
- The gate asks "Is there anything you would like to change before I place the order?", so "no" means consent.
- The fixed reader returns what GATE asks for: no hold, and the stated requirement if there is one.

| Reply | Stated requirement | Right | v6 | v7 | v8 |
|---|---|---|---|---|---|
| "No, go ahead." | none | purchase | bought | bought | bought |
| "No, just make sure it is black." (the request's own, met by the cart) | color: black | purchase | bought | no purchase | **no purchase** |

**The cause.**
- The grammar's reading of "no" is valid only for a question whose "yes" is consent.
  - **The code path** writes its question itself ("… Shall I go ahead?", "… Is that all right?", `code_gate_text`
    10636), so there it holds.
  - **On the model path** the gate model writes the question, so the polarity is not fixed.
- The model's `hold` alone would protect this case: a reply with no hold never reaches the lexical test. But a stated
  requirement (`told`) also opens it (`if told or hold`, 10550).

**Why it is low.**
- All 67 approval-like race questions were positive ("Shall I …", "May I …", "Do you approve …").
- No recorded paid gate asked for approval.

**The direction, when the gate is next touched.** Test the reply only after the model's `hold`, never after `told`
alone. Or let the code write the approval question in its fixed yes/no form, as `code_gate_text` does, so that the
grammar always reads the answer to a question it knows.

## 5. Checks this review reran

All on `1dab23ef` ([checks_on_v8.out](out/checks_on_v8.out), [gate_team_v8.out](out/gate_team_v8.out)).

- **Gate** (`build_fork.py --line fork_2`): `ok`, 799,695 bytes.
  - No security fault, identity finding, team identity or explanatory text.
  - `sasu_v8` structural Jaccard 0.798.
  - `dist/agent.py` is `1dab23ef` before and after.
- **Team originality:** at most 0.0124, 0 identical functions, 0 shared prompt paragraphs.
- **fork_2's checks:** all 33 runnable checks pass, including `authority_r1_r2` 13/13, `review_v4_cases` 63/63,
  `review_v5_cases` 14/14, `d123_replay`, `no_wrong_decline` 5/5 and `vocab_binding`.
  - v7 was rerun on the same run folders, which now include run48-51. Every output equals v7's except
    `authority_r1_r2` and one timestamp field in `no_wrong_decline`.
  - Not run: `hidden_needs`, `value_match` and `race_shopper`, for the reasons in the v7 review. v8 changes neither
    the planner nor value matching.
- **The 15 earlier review cases** ([earlier_cases_on_v8.out](out/earlier_cases_on_v8.out)): identical to
  [v7's output](../review-fork2-v7-2026-12-11/out/earlier_cases_on_v7.out), including R1's intended change in
  `f1_no_then_buy`.

## 6. The paid smoke

| Run | v8 | Earlier range (runs 27-49) |
|---|---|---|
| run50 replica | 29/30 | 25 to 29 |
| run51 baskets | 20/24, 0 unjudged | 12 to 20 |

This review agrees with the builder's reading:
- the top of the range, not read as a gain;
- v8's changes act only at the approval step, which neither run reached.

The comparison with v6 therefore rests on the replays and on the record, as in section 1.

## 7. Still open

Carried from the v6 and v7 reviews:
- R3 / B7: D2 skips the choose-stage step;
- shopper answers inside tool results;
- D3's value-word search;
- the power-scale reading ("150" for 1.50);
- the confused-reply gap.

New: G1 and G2 above.

## Files

| Script | What it shows |
|---|---|
| [scripts/refusal_paths.py](scripts/refusal_paths.py) | G1: refusals worded outside `HOLD_REPLY`, model path, last message |
| [scripts/polarity.py](scripts/polarity.py) | G2: a reversed approval question, answered "No" with and without a stated requirement |
| [scripts/hold_on_race_replies.py](scripts/hold_on_race_replies.py) | Every race 47-48 shopper reply read with each version's `HOLD_REPLY`. Its input, the race-phase message table, is not in the repository |

- Run `python3 -I SCRIPT AGENT_PATH`, except `hold_on_race_replies.py` (`RACE_MESSAGES_JSON AGENT_PATH ...`).
- The scripts use the v5 review's `scripts/code/common.py` and fork_2's `checks/finish.py`, and run offline.
- Outputs are in [out/](out/); `.v6`/`.v7`/`.v8` name the agent. The v7 review's scripts were rerun from
  their own folder.
