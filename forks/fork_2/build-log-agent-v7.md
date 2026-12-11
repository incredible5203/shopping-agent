# fork_2 `agent_v7.py`: build log

Kept by Kevin's session under the [agent_v7 plan](update-plan-agent-v7-2026-12-11.md) (R1 and R2 from Wesley's v6
review). The working source `agent.py` starts from v6's bytes (`2b0bde15…`). v6 stays the race-51 candidate.

**Spend.** D-F2-1 ($7.50) had $0.3986 left, and the paid smoke (one replica run, about $0.43, and one basket run,
about $0.11) needed more. The user approved a raise at about 12:55 UTC ("The budget raise is approved. Run the paid
checks.", translated). It is recorded as +$0.50 to $8.00, the step of the earlier raises, leaving $0.8986 at the start.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run46 | 2026-12-11 12:43-13:03 | R20 replica, 30 goals (`replica_eval.py --slots X0 --build c0d0fc959 --path X0=forks/fork_2/agent.py --artifact X0=8ede13d9… --workers 1 --limit-usd 0.75 --per-episode-calls 120`) | v7 working source, `8ede13d9…` | $0.4206 | **25/30 plus 1 unjudged**, at the bottom of v1-v6's range over runs 27-44 (25 to 29). Lost: `t-3254025544` (declined), `t-6fd2a792df` (needs not found, `p-49ac068a9d5b`), `t-b47de9595e` (not the best option), `t-e622afe641` (declined); `t-fa3dff6e42` unjudged. 0 runner refusals, no error, largest episode $0.0280. |
| run47 | 2026-12-11 12:43-12:54 | Six four-goal replica baskets (`fork_eval.py --replica-basket 4`, same build, path and artifact, `--workers 1 --limit-usd 0.70 --per-episode-calls 120`) | v7 working source, `8ede13d9…` | $0.1072 | **19/24 goals plus 1 unjudged**, 3 complete, 0 declined. 0 runner refusals, no error. |


## Build (December 11, 12:30-12:50 UTC)

| Plan rule | State | Where |
|---|---|---|
| R1: a hold or refusal at approval is remembered for its basket (cart contents and requirements in force) | Built: `refused_baskets`, keyed by `basket_sig()`; recorded by `code_gate` and by the gate's model path on a hold; cleared when a later ask at the order stage passes | `gate`, `code_gate`, `basket_sig`, `refusal_stands` |
| R1: while it stands and no ask can be made, the gate says "no" with the reason | Built (`refusal_stands` trace) | `gate` |
| R1: `finish` buys only on "go"; with too few steps to ask, not a basket whose refusal stands | Built; the path then goes on to the proven-basket order (which asks again if it can) or ends without a purchase | `finish` |
| R1: the loop's checkout with too few steps to ask is held when the refusal stands | Built (no step used) | `call_reply` |
| R2: the late review names only fits that strictly prove every requirement of their item | Built (`fit_proven`, `late_unproven` trace) | `late_review` |
| R2: the review purchase buys only lines that strictly prove every requirement of their item, except the listing the shopper confirmed | Built (`review_unproven` trace), checked after the lines' records are filled and before the check model | `complete_cart` |

## Checks on the working source

The working source is 799,465 bytes, SHA-256 `8ede13d9…`, and `dist/agent.py` holds the same bytes.

| Check | Result |
|---|---|
| `authority_r1_r2` (new) | **6 of 6** (v6: 1 of 6). R1: no purchase after refusals at every ask with 3 or 2 messages, nor after a "no" and the final `finish` at any step budget, nor with "no" at every ask through the loop; the control "wait, not yet", then "yes", buys after the second ask. R2: run44's late review rebuilt on the replica's glasses aisle with the recorded audit reply names no lead and buys nothing (`late_unproven`, `review_unproven`); the control fit that states every requirement is named and bought. v6 names the unproven glasses as a lead. |
| The review cases | `review_v4_cases` 63/63, `review_v5_cases` 14/14 |
| The decision replays | `d123_replay` passed (0 correct orders lost, 5 gained); `vocab_binding` passed; `heard_named` passed; `no_wrong_decline` 5/5 |
| All other checks | pass, as in the v6 log (26 checks), plus `brief_conflicts` and `cost_replay` (run37, run38, run44, run45); the v4 review's `decline_other_aisle` declines 6 of 6 |

**Build gate:** `ok`, 799,465 bytes. No security fault, identity finding, team identity or explanatory text.
`sasu_v8` structural Jaccard 0.798. Team originality: at most 0.0124, 0 identical functions.

## The paid smoke reading (gate 4)

| Smoke | v7 | v1 to v6, runs 27-45 |
|---|---|---|
| Replica (run46) | 25/30 plus 1 unjudged | 25 to 29 (v3 26, v4 27, v5 28, v6 27) |
| Baskets (run47) | 19/24 plus 1 unjudged | 12 to 20 (v3 16 plus 1, v4 15 and 14 plus 1, v5 19, v6 15) |

- **Gate 4 is met** as a no-regression reading: both are inside the range. The replica is at its bottom.
- **What v7's changes did.** No `refusal_stands`, `late_unproven` or `review_unproven` event occurred in either run.
  R1 and R2 did not act; no approval step was refused and no late review ran.
- **The losses, read in full.** None involves v7's changes:
  - **`t-b47de9595e`.** D1 swapped the 4290 cardigan for the cheaper 2290 listing, which the replica labels
    correct. The loop model put the dearer one back, objecting that the cheaper one's record names a blouse. A
    kind-of-product objection stands under the order of authority (V2), so the swap-back was allowed.
  - **`t-3254025544`.** The open explanation-value defect: the reading's "pack type: one can or one bottle" made the
    code refuse a listing stating "single", and the episode ended in `ruled_decline`.
  - **`t-e622afe641`.** The check model held a cart on an arrival date no record states, and the loop then found
    only blouses under the sweaters label and declined.
  - **`t-6fd2a792df`.** The pack type was never asked (as in run44).
- **The replica's 25** is one run's reading at the bottom of the range. v3 reached 26 and v6 27 on the same runner.

**Spend.** run46 and run47 cost $0.5278. D-F2-1 ($8.00) spend is $7.6292, leaving $0.3708.

## Wesley's v7 review: the builder's assessment (December 11, 13:20-13:40 UTC)

The review is [notes/review-fork2-v7-2026-12-11](../../notes/review-fork2-v7-2026-12-11/README.md) (`1845f825f`,
`40d121faa`). Its verdict: R1 works for real refusals and R2 works as planned, but v7 as built should not replace v6.
F1 turns a consent at the approval step into no purchase.

**How it was checked.**
- `false_hold.py`, `model_gate_told.py` and `r2_item_keys.py` were rerun on v6 and v7.
- `paid_run_counts.py` was rerun on the repository.
- `HOLD_REPLY`, `gate`, `fit_proven` and `code_rules_out` were read.
- `approval_replies.py` was not rerun: its input, the race-phase message table, is not in the repository. Its counts
  are taken as reported.

| Finding | Verdict | Cause |
|---|---|---|
| R1 fixed for real refusals; R2 done as planned | **Agreed.** | |
| **F1** A consent at approval ends without a purchase | **Confirmed, on both paths, a regression from v6.** <ul><li>Code path: "No special demand on that matter, madam, so carry on." and "No problem, go ahead." are not bought with 1 or 3 messages (v6 buys).</li><li>Model path: "Yes, go ahead, as long as it is black." and "Yes, go ahead. Oh, and it has to be cotton." as the last message are not bought (v6 buys).</li></ul> | R1 records whatever stops the order-stage gate as a refusal. <ul><li>`HOLD_REPLY` reads any "no" that opens a reply as a hold, except before five listed words.</li><li>The model path records `told`, a stated requirement, as a refusal.</li><li>The GATE prompt defines `hold` only as "what a reply asks to change". A pure refusal therefore has no field of its own.</li></ul> |
| **F2** The late review drops proven fits keyed "item N" | **Confirmed.** | `fit_proven` read the key with `_count`, while `audit_fits` uses `_item_number`. `code_rules_out` has the same mismatch, from v3. |
| The exposure (gate at the order stage 6 times in 913 recorded episodes; no hold; 0 refusals among 67 race approval replies) | **Agreed**, with `paid_run_counts.py` reproduced. | |
| Still open (B7, answers inside tool results, D3's value-word search, the power scale, confused replies) | **Agreed.** | |

**Fixes, in the working source (v8):**
- **"No" is read as a refusal only as an interjection:** followed by punctuation, the end, "thanks", "thank you" or
  "way". As the determiner of a noun phrase ("No problem", "No special demand", "No opinion") it is consent. One
  grammatical rule replaces the five-word exempt list, so no dialect word needs adding.
- **A refusal is remembered only from the model's `hold`,** never from `told`. A stated requirement is a re-check
  again, as in v6.
- **The GATE prompt's `hold`** is "what a reply refuses, postpones or asks to change before going on", so a refusal
  has a field that means it.
- **`fit_proven` and `code_rules_out` read the item key with `_item_number`,** the same parser as `audit_fits`.
