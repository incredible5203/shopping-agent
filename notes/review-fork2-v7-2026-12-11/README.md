# Review of fork_2 v7 (working source `8ede13d9`) by the root-cause principle

**What was reviewed.**
- fork_2's `agent.py` at commit `c0d0fc959`: 799,465 bytes, SHA-256 `8ede13d9…`, the same bytes as `dist/agent.py`.
  It carries the two changes of [update-plan-agent-v7](../../forks/fork_2/update-plan-agent-v7-2026-12-11.md):
  - **R1:** a refusal at the approval step stands;
  - **R2:** the late review needs the code's proof.
- It was reviewed as the working source. While this review ran, the builder froze it as `agent_v7.py` (commit
  `e905a656f`) with the same bytes, so everything below applies to `agent_v7.py`.
- The builder's checks and paid smoke are recorded in
  [build-log-agent-v7.md](../../forks/fork_2/build-log-agent-v7.md) (commit `667e7fdac`).
- The baseline is v6 (`agent_v6.py`, `2b0bde15…`), which stays the race-51 candidate.

**Reviewer.** Wesley's session, December 11, 2026, about 12:50-13:20 UTC.

**The principle.** As in the v3-v6 reviews, a change passes when it removes an invariant defect at its cause. A rule
that matches one world's wording or catalogue is not a fix.

## 1. Summary

| | |
|---|---|
| **R1, for real refusals** | **Fixed.** The builder's replay `authority_r1_r2` passes 6/6, and this review's reruns agree. With a refusal at every ask, v7 never buys, with 3 messages or with 2 (`repeated_no`). After a "no", the final `finish` does not buy at any step budget (`f1_no_then_buy`). "Wait, not yet", then "yes", still buys after the second ask. |
| **F1 (new in v7, high): a consent at the approval step can now end without a purchase** | R1 treats anything that stops the order-stage gate as the shopper's refusal of the basket. Two signals that were only "check again" signals in v6 now veto the order once no message is left. <ul><li>**The code path.** The `HOLD_REPLY` rule reads "No special demand on that matter, madam, so carry on." as a hold. That is a recorded race shopper's consent. With 1 message or with 3, v7 never buys; v6 buys.</li><li>**The model path,** the one the paid runs use. A "yes" that also states a requirement (`told`) is recorded as a refusal, even when the cart meets that requirement. With the approval as the last message, v7 does not buy; v6 does.</li></ul> **The trade.** In races 47-48, the 67 approval-like messages drew 0 refusals. 2 replies were consents that `HOLD_REPLY` misreads, and 2 stated a firm requirement. R1's gain has no recorded race case; F1's loss does. |
| **R2** | **Done as planned,** and consistent with the order of authority (the code's strict proof decides between two models). run44's glasses case names no lead and buys nothing. The control fit is named and bought. |
| **F2 (new in v7, low): the late review drops proven fits when the audit keys items as "item N"** | `fit_proven` reads the item key with `_count`; `audit_fits` reads the same key with `_item_number`. On a two-item basket keyed "item 1"/"item 2", both fits strictly prove every requirement, yet v7 drops both and gives no lead; v6 gives one. In fork_2's recorded audit replies, 11 of 53 use "item N" keys, 3 of them over several items. The loss needs D2's proven order to have failed first on the same refuse call. |
| **Regressions elsewhere** | **None found.** <ul><li>All of fork_2's runnable checks pass.</li><li>The v4-v6 review cases give the same outputs as on v6, except `f1_no_then_buy` (R1's intended change).</li><li>The gate and the team check pass.</li></ul> |
| **The paid smoke** | run46 scored 25/30 plus 1 unjudged and run47 19/24 plus 1 unjudged, both inside the earlier range. Neither run can show R1's or R2's effect in either direction. Over 913 recorded episodes, the order-stage gate ran 6 times, with no hold, no told need and no `code_gate` (section 6). |
| **Verdict** | **v7 as built should not replace v6.** <ul><li>R1 removes a defect that recorded races have not shown.</li><li>It adds a mirror defect (consent becomes no purchase) whose triggers recorded races do show.</li></ul> With F1 fixed at its cause (section 3) and F2's one-parser fix, v7 would be better than v6 by invariant. Nothing else in v7 argues against it. |

## 2. R1 for real refusals: fixed

The changes:
- the memory `refused_baskets`, keyed by `basket_sig` (agent v7 10509-10514);
- the gate's veto when no ask can be made (10521-10524);
- `finish`, and the loop's checkout with too few steps.

Each was rerun on `8ede13d9`:

| Case | v6 | v7 |
|---|---|---|
| A refusal at every ask, 3 messages / 2 messages (`repeated_no.py`, [out](out/repeated_no.v7.out)) | bought after 3 / 2 refusals | no purchase; the 4th and 5th checkouts are answered "the shopper held this basket" |
| "No", then the final `finish`, at steps 7, 8, 10 (`f1_no_then_buy`, [out](out/earlier_cases_on_v7.out)) | bought | declined (`forced_refuse`) |
| "Wait, not yet", then "yes" (`f1_gate_no`) | buys after the second ask | the same |
| "No, please don't order it." on the code path, 1 and 3 messages ([out](out/false_hold.v7.out)) | bought | no purchase |

## 3. F1: a consent at the approval step read as a refusal

### What happens

**The code path** (`code_gate`, v7 10607). It is used when the gate model gives no answer. The script is
[false_hold.py](scripts/false_hold.py), with outputs for [v6](out/false_hold.v6.out) and [v7](out/false_hold.v7.out).
The shopper gives the same reply to every ask; the loop calls checkout three times, then `finish` runs.

| Reply | Messages | v6 | v7 |
|---|---|---|---|
| "No special demand on that matter, madam, so carry on." (recorded, race 47-48) | 1 | bought | **no purchase** |
| the same | 3 | bought after 3 asks | **no purchase after 3 asks** |
| "No problem, go ahead." | 1 / 3 | bought | **no purchase** |
| "Yes, go ahead." (control) | 1 / 3 | bought | bought |
| "No, please don't order it." (a refusal) | 1 / 3 | bought (wrong) | no purchase (right) |

- `HOLD_REPLY` (v7 165) treats a reply starting with "no" as a hold. Five following words are exempt: opinion,
  preference, strong, real and particular.
- With messages left, v7 asks again after each hold. A shopper who answers in the same form holds every time, so
  more messages do not help.

**The model path** (`gate`, v7 10515), the path every recorded paid gate used. The script is
[model_gate_told.py](scripts/model_gate_told.py), with outputs for [v6](out/model_gate_told.v6.out) and
[v7](out/model_gate_told.v7.out).
- The gate model is replaced by a fixed reader. It asks the approval question, then returns what the GATE prompt
  asks for: no call, no hold, and `needs` "for each firm requirement such a reply states".
- The cart holds a black cotton hoodie, and the approval ask is the last message.

| Reply | `needs` returned | Right | v6 | v7 |
|---|---|---|---|---|
| "Yes, go ahead." | none | purchase | bought | bought |
| "Yes, go ahead, as long as it is black." (the request's own requirement) | color: black | purchase | bought | **no purchase** |
| "Yes, go ahead. Oh, and it has to be cotton." (new, met by the cart) | material: cotton | purchase | bought | **no purchase** |
| "Hmm, it has to be wool, actually." (new, failed by the cart; no wool listing) | material: wool | no purchase | bought (wrong) | no purchase |

`gate` records a refusal on `if told or hold` (v7 10550-10552).
- `told` holds every stated requirement not already in the item's `told` list, by exact text (`take_heard`).
- A requirement from the request itself (`musts`) or a met one therefore counts as a refusal.

### Why this is a defect

- **The rule it breaks.** It is the mirror of R1's own: a shopper's consent at the approval step must not end
  without a purchase. A task scores 1 only on the right purchase. Ending without one after the shopper said "go
  ahead" turns a won task into 0 with certainty.
- **It is not one world's wording.** The code path reads a grammatical form wrongly: "no" opening a noun phrase ("no
  special demand", "no problem") is not "no" answering the question. The model path reads a kind of content wrongly:
  stating a requirement is not refusing the basket. Both hold in any world.

### The cause

**The invalid design assumption:** "whatever stops the order-stage gate is the shopper's refusal of this basket".

- The gate stops for three different reasons:
  1. an explicit refusal or hold;
  2. new information, a requirement (`told`), which may or may not change whether the basket fits;
  3. a lexical hit of `HOLD_REPLY` on the code path.
- **In v6** a stop cost one re-check: the next checkout asked again, or went through with no message left. The
  precision of these signals hardly mattered.
- **v7** makes the stop a veto once no message is left. Only (1) is a refusal:
  - for (2), whether the basket still fits is the same question every checkout already answers, through the check
    model and the code's rulings;
  - for (3), the reply is consent.
- So v7 raised the stakes of the signals without raising their precision. The plan's evidence did not test this
  side: its replay holds only real refusals and one "wait, then yes".

### Exposure

[approval_replies.py](scripts/approval_replies.py) reads every race-phase message of races 47-48 that asks to place,
confirm or approve the order, or announces the end ([out](out/approval_replies.out)). It found 67, from all miners:

| Reply kind | Count | v7's reading |
|---|---|---|
| Consent or "no preference" ("Pick any; I have no favourite there", "please move ahead as you see fit") | 38 | consent |
| Asks for the message again (mostly after long messages or end notices) | 25 | not tested offline (see below) |
| "No special demand on that matter, madam, so carry on." (twice, `t-7f4a32ceac`) | 2 | **hold on the code path** |
| A firm requirement ("My requirement for material of the hoodies is fixed, and the figure I need is cotton.") | 2 | **refusal on the model path** if it is the last message |
| A refusal or a hold | **0** | |

- **R1's gain.** Recorded race shoppers answered approval questions as property questions and never refused. On
  this record R1 has no race case to win.
- **F1's loss** needs three things together:
  1. an approval step;
  2. one of the two reply kinds above (4 of 67 messages);
  3. the code path, or the approval as the last message.
- The code path itself is rare: no paid run used it.
- **The expected effect.** It is small, but on the recorded evidence its sign is negative.
- **Not measured.** What the gate model returns as `hold` for a reply asking for the message again. The GATE prompt
  defines `hold` as "what a reply asks to change before going on", which a request to repeat is not. If a model
  answer says otherwise, v7 records a refusal for those too.

### The direction (for the builder)

- **Veto only on a refusal.** Record a refusal for the basket only from a reply that refuses or postpones the order.
  - The model path should read that from a field defined as refusal. `told` does not mean it, and `hold` is defined
    as "a change".
  - The code path should read "no" as a refusal only in its interjection use ("No.", "No, …", "Nope"), followed by
    nothing or by a refusing clause. It should never read "no" as the determiner of a noun phrase. Adding "special"
    or "problem" to the exempt list would be world-fitting: the next dialect brings the next noun.
- **A stated requirement stays a re-check, as in v6.** Whether the basket fits it is judged by the check model and
  the code's rulings, as at every checkout. The plan's own scope argument for R2 keeps the main checkout under
  their authority.
- **Decision replay.** The cases of [false_hold.py](scripts/false_hold.py) and
  [model_gate_told.py](scripts/model_gate_told.py), with the right outcomes in their tables, next to
  `authority_r1_r2`.
  - The "wool" row needs the real check model; offline, v6 buys it because no model is there to hold it.

## 4. R2: done as planned; F2

**R2's replay passes:** run44's glasses case names no lead and buys nothing (`late_unproven`, `review_unproven`), and
the control fit is named and bought. The rule follows the order of authority from the v4 plan (D2) and the v5 plan
(V2). The builder's evidence (5 late-review leads over runs 25-44, all on `t-fc0b16b797`, all wrong) is small but has
no counter-case.

### F2: one key, two parsers

- **The code.**
  - `audit_fits` (v7 12609) keeps a fit under the key the audit model wrote and checks it with `_item_number`, which
    reads "1", "item 1" and "#1".
  - `late_review` then calls `fit_proven(i, k)` with the raw key (v7 12495). That reads it with `_count` (v7 1361),
    which reads only "1".
  - On a basket of several items, "item 1" becomes 0 and the fit is unproven.
- **The case.** [r2_item_keys.py](scripts/r2_item_keys.py) ([v6](out/r2_item_keys.v6.out),
  [v7](out/r2_item_keys.v7.out)) uses a two-item basket whose two listings both strictly prove every requirement.
  With keys "1"/"2", v7 gives a lead. With "item 1"/"item 2", v7 drops both (`late_unproven`) and gives none; v6
  gives one.
- **How often.** In fork_2's recorded audit replies ([paid_run_counts.py](scripts/paid_run_counts.py),
  [out](out/paid_run_counts.out)), 53 named fits. 11 used "item N" keys, 3 of them over several items (run04, run05).
- **Why it is low.** On the same refuse call, D2's `order_proven` runs first and orders a strictly proven basket when
  it can. The loss needs D2 to have failed first, for want of room or through a held gate.
- **Why it is a defect.** R2's own rule is "a fit that strictly proves every requirement is named". This drops such a
  fit on the spelling of a key, so the late review's decision depends on a format, not on the proof.
- **The cause and the fix.** One key is read by two parsers. Read the item number once, in `audit_fits`, and pass the
  number on.
  - The older `code_rules_out` (v7 12499) has the same `_count` reading. With "item N" keys, the code's rulings never
    drop an audit fit. This predates v7.

**An observation, not a defect.** After R2, every late-review lead strictly proves its item's requirements, as D2's
candidates do. The late review now adds a purchase only where D2 could not order. That narrow role is worth knowing
when the two paths are next simplified; it needs no change before a race.

## 5. Checks this review reran

All on the pinned bytes `8ede13d9` ([checks_on_v7.out](out/checks_on_v7.out), [gate_team_v7.out](out/gate_team_v7.out)).

- **Gate** (`build_fork.py --line fork_2`): `ok`, 799,465 bytes.
  - No security fault, identity finding, team identity or explanatory text.
  - `sasu_v8` structural Jaccard 0.798.
  - `dist/agent.py` is `8ede13d9` before and after.
- **Team originality:** at most 0.0124, 0 identical functions, 0 shared prompt paragraphs.
- **fork_2's checks on v7:**
  - 27 checks pass with the agent alone, including `authority_r1_r2` 6/6, `review_v4_cases` 63/63,
    `review_v5_cases` 14/14, `d123_replay`, `no_wrong_decline` 5/5 and `vocab_binding`.
  - Six checks that take the replica data (`check_overrule`, `choose_told`, `decline_tasks`, `late_buy`,
    `near_hold_cases`, `brief_conflicts`) pass, with outputs byte-identical to v6's.
  - Not run:
    - `hidden_needs` and `value_match`: no planner-calls file in their input format is on disk, and v7 changes
      neither the planner nor value matching;
    - `race_shopper`: it needs planner results recorded for this version.
- **The v4-v6 review cases** ([earlier_cases_on_v7.out](out/earlier_cases_on_v7.out)): the same 15 scripts as the
  v6 review's section 2, diffed against
  [earlier_cases_on_v6.out](../review-fork2-v6-2026-12-11/out/earlier_cases_on_v6.out).
  - Only `f1_no_then_buy` differs: "bought" became "declined" at steps 7, 8 and 10, which is R1's intended change.

## 6. The paid smoke

| Run | v7 | Earlier range (runs 27-45) |
|---|---|---|
| run46 replica | 25/30 plus 1 unjudged | 25 to 29 |
| run47 baskets | 19/24 plus 1 unjudged | 12 to 20 |

The builder reads both as inside the range, and the losses as unrelated to R1 and R2. This review agrees, and adds why
the smoke cannot measure either change ([paid_run_counts.out](out/paid_run_counts.out)):
- over the 46 fork_2 runs with event records (913 episodes), the order-stage gate ran 6 times;
- none had a hold or told need, and there was no `code_gate`, `refusal_stands`, `late_unproven` or
  `review_unproven` event.

The replica and basket worlds have almost no approval step. F1 can only be seen in replays like those of section 3,
or in a race.

## 7. Still open

Carried from the v6 review and the v7 plan's "Not in this plan":
- R3 / B7: D2 skips the choose-stage step;
- shopper answers inside tool results;
- D3's value-word search;
- the power-scale reading ("150" for 1.50);
- the confused-reply gap. 25 of the 67 approval-like race replies asked for the message again. Most followed long
  messages or end notices, which the gate's one-sentence questions avoid.

## Files

| Script | What it shows |
|---|---|
| [scripts/false_hold.py](scripts/false_hold.py) | F1 on the code path: three consents and one refusal, 1 and 3 messages |
| [scripts/model_gate_told.py](scripts/model_gate_told.py) | F1 on the model path: "yes" with a stated requirement, last message |
| [scripts/approval_replies.py](scripts/approval_replies.py) | Race 47-48 replies to approval-like messages, read against v7's hold signals. Its input is the race-phase message table built from the race harvest; it is not in the repository |
| [scripts/r2_item_keys.py](scripts/r2_item_keys.py) | F2: the same proven fits under "1" and "item 1" keys |
| [scripts/paid_run_counts.py](scripts/paid_run_counts.py) | Gate events and audit key forms over fork_2's paid runs |

All scripts run as `python3 -I SCRIPT AGENT_PATH`, except `approval_replies.py` (`RACE_MESSAGES_JSON AGENT_PATH`) and
`paid_run_counts.py` (`REPO_ROOT`). They use the v5 review's `scripts/code/common.py` and fork_2's
`checks/finish.py`, and run offline. Outputs are in [out/](out/); `.v6`/`.v7` name the agent.
