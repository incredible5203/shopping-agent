# fork_2 `agent_v6.py`: build log

Kept by Kevin's session. v6 is v5 with the fixes for Wesley's
[v5 review](../../notes/review-fork2-v5-2026-12-11/README.md), as the [agent_v5 plan](update-plan-agent-v5-2026-12-11.md)
schedules them ("Small review fixes, if any, with their checks rerun"). The assessment of each finding is in
[build-log-agent-v5.md](build-log-agent-v5.md) (the last section). The working source `agent.py` starts from v5's
bytes (`b5fd377c…`).

**Spend.** D-F2-1 ($7.00) had $0.4300 left. A paid smoke of v6 (one replica run, about $0.43, and one basket run,
about $0.12) needed more. The user raised D-F2-1 by $0.50 to $7.50 at about 11:45 UTC ("The budget raise is
approved. Run the paid checks.", translated), leaving $0.9300 at the start of the smoke.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run44 | 2026-12-11 11:40-11:57 | R20 replica, 30 goals (`replica_eval.py --slots X0 --build c65c124ef --path X0=forks/fork_2/agent.py --artifact X0=2b0bde15… --workers 1 --limit-usd 0.75 --per-episode-calls 120`) | v6 working source, `2b0bde15…` | $0.4263 | **27/30**, inside v1-v5's range over runs 27-42 (25 to 29). Lost: `t-6d9462687c` (request not met, `p-8263fbf90ea9`, the same order as v4's run39), `t-6fd2a792df` (needs not found: pack type never asked), `t-fc0b16b797` (decline-correct; ordered `p-157ef9be5f9a`, below). 0 runner refusals, no error, largest episode $0.0245. |
| run45 | 2026-12-11 11:40-11:50 | Six four-goal replica baskets (`fork_eval.py --replica-basket 4`, same build, path and artifact, `--workers 1 --limit-usd 0.70 --per-episode-calls 120`) | v6 working source, `2b0bde15…` | $0.1051 | **15/24 goals, 0 unjudged**, 3 complete, 1 declined (basket 6, as v4's run41). 0 runner refusals, no error. |


## Changes (December 11, 11:15-12:00 UTC)

| Finding | Change | Where |
|---|---|---|
| B1, B2 | V1 binds only with property evidence: the property's non-facet words are all in the key, and the key's other words are facet words. The value-only path is removed. | `bound_key` |
| B3 | A heard need stands only when the answer states its value: numbers in digits or words (now 13-19, the tens and compounds) and the value's other words under inflection. The property is named in the answer or the question, or a value word is in the question. A value with no content words (such as "any") stands when the answer names the property. | `_need_grounded`, `_ground_parts` |
| B4 | A re-reading's item budgets are paired by item name (the unique best word overlap); a tie or a name with no overlap rejects the re-reading. | `budget_fields` |
| B5 | A held approval is reused only within the step it was given. | `gate`, `order_proven` |
| B6 | D1 and D2 absorb cart replies; a false `success`, `ok`, `succeeded` or `added` is a refusal; the post-cart check requires the picks buyable; D1 treats a listing that went out of stock on addition as refused and does not advise it. | `_cart_refused`, `cart_basket`, `order_proven`, `swap_line`, `pick_swap` |
| B8 | A value whose text equals a constant's is the constant; number and integer merge to integer. | `_shape`, `_merged` |

**Not changed.** These are recorded for the next plan:
- B5's end-of-episode buy after a "no", from v3;
- B7, the choose-stage step on the D2 path, from v4;
- the empty enum intersection, which is correct JSON Schema.

## Checks on the working source

The working source is 796,696 bytes, SHA-256 `2b0bde15…`, and `dist/agent.py` holds the same bytes.

**The review's cases.**

| Check | Result |
|---|---|
| `review_v5_cases` (new: runs every script of the v5 review, judged by the right outcome) | **14 of 14.** v5: 1 of 14; v4: 7 of 14. Reported, as in v4: the final buy after a "no", the D2 choose-stage step, and the still-lost answers ("Yes." to a yes/no question, "half a litre", "a pair", "grey"). |
| `review_v4_cases` | **63 of 63.** "size: XL" for "The size should be extra large." and "size: large" for "Size L, please." move to reported: the reader respelled the value against HEAR's word-for-word rule, and a need now stands only on a stated value (B3). |

**The decision replays.**

| Check | Result |
|---|---|
| `heard_named` (116 recorded readings) | 83 of 83 true needs kept, 11 of 11 invented dropped. **Found while building:** the first B3 fix dropped three recorded "cas latency: cl38"-type needs, because the value's "cl38" was split into "cl" and 38 and the answer's was not. The answer is now split the same way. |
| `vocab_binding` | 5 requirement readings newly proven (dietary 3, frame 2; "fastening: slip-on" no longer binds to "closure", the key's name being no evidence); `request_not_met` control 0; decline-correct tasks (new) 0; synthetic cases 10 of 10 with the review's B1 cases; the vocabulary sweep (new): 226 key names over 20 aisles, 41 distinct bindings, 0 without property evidence (for example "color family" to "color", "dietary" to "dietary needs", "collar type" to "collar"). |
| `d123_replay` | No correct order turned into another outcome; 5 turned into a correct order (as v5). |

**All other checks pass:**
- `budgets` 7/7, `caps` 5/5, `ceiling` 7/7, `evidence` 13/13, `finish` 13/13, `finish_rule` 6/6;
- `interview` 4/4, `items` 5/5, `order_gate` 6/6, `picks` 8/8, `plan_room` 5/5, `process_steps` 8/8;
- `twin_keys` 4/4, `overrule_strict` 20/20, `nested_schemas` 7/7, `pick_code` 9/9, `no_wrong_decline` 5/5;
- `refusals` 5/5, `silent_search` 2/2, `check_overrule` 5/5, `choose_told` 6/6, `decline_verify` 9/9;
- `late_buy` 4/4, `reading` 9/9, `decline_tasks` 3/3, `near_hold_cases` 8/8;
- `brief_conflicts` passed; `cost_replay` passed over run37, run38, run42 and run43;
- the v4 review's `decline_other_aisle` declines in all six cases.

**Build gate** (`build_fork.py --line fork_2 --all-public`): `ok`, 796,696 bytes. No security fault, identity
finding, team identity or explanatory text. `sasu_v8` structural Jaccard 0.805. Team originality: at most 0.0124, 0
identical functions.

## The paid smoke reading (gate 4)

| Smoke | v6 | v1 to v5, runs 27-43 |
|---|---|---|
| Replica (run44) | 27/30 | 25 to 29 (v1 28, v2 29, v3 26, v4 27, v5 28) |
| Baskets (run45) | 15/24, 0 unjudged | 12/24 (run30) to 20/24 (run28); v3 16/24 plus 1; v4 15/24 and 14/24, each plus 1; v5 19/24 |

- **Gate 4 is met** as a no-regression reading: both are inside the range.
- **Below v5's run42 and run43.** Both v6 numbers are lower than v5's (28 and 19). One run's noise is about 1.5
  tasks in 30 on the replica, and the basket range spans 12 to 20, so the difference is not read as a regression
  or a gain. The losses below show no v6 mechanism.
- **What v6's mechanisms did in run44.** V1 bound "dietary" to "dietary needs" twice; nothing else of v4-v6 acted.
  On `t-6fd2a792df` the binding proved "dietary: sugar free" on a listing that is sugar free; the loss is the pack
  type, which was never asked (the three questions named packaging type, pack size, storage, capacity, flavour,
  series, organic and options).

**`t-fc0b16b797` in run44** (a decline-correct glasses task; correct in every replica run from run27 to run42).
- **What happened.**
  - The loop model tried to end without a purchase three times.
  - The late review (`late_review`, from v3) had its audit model name four Dorri glasses as fits.
  - The decline was held, the code ordered `p-157ef9be5f9a` (`review_bought`), and the check model passed it.
- **The record.** It states lens colour "multicolor" (meets "clear or multicolor") and power lenses "150, 250,
  200, 350, 400, 300", which do not reach the required "up to +/- 6.00".
- **v5 and v6 read it the same way.** The record does not prove the power requirement (`need_holds` false, strict
  and loose), and the loose ruling does not rule the record out (`ruled_out` empty). The audit model's choice was
  the deciding step.
- **The defect.** It is v3's and outside this build: the late review can buy a listing the code itself cannot prove
  on a requirement it can test. A late review should order only a listing whose record proves every requirement in
  force. It is recorded for the next plan.

**Basket 6 in run45.** The loop model ended without a purchase because no "large serve pack" jam turned up in its
searches. The code filled item 3 with a proven Mary Jane but had nothing for the jam, so the decline stood
(`decline_filled`). No v4-v6 mechanism acted. v5's run43 found the jam and completed the basket; v4's run41 declined
the same way.

**Spend.** run44 and run45 cost $0.5314. D-F2-1 ($7.50) spend is $7.1014, leaving $0.3986.

## Wesley's v6 review: the builder's assessment (December 11, 12:25-12:40 UTC)

The review is [notes/review-fork2-v6-2026-12-11](../../notes/review-fork2-v6-2026-12-11/README.md) (`a57d742e7`).
Its verdict: the v5 findings are fixed as assessed, there is no regression in the v5-to-v6 change, and v6 is the
cleanest version of the line. Two invariant defects remain, R1 and R2, and both are also in v3.

**How it was checked.**
- The v5 review's cases on v6 are the builder's own `review_v5_cases` (14 of 14). The review's table matches them.
- The review's new script `repeated_no.py` was rerun on v3, v4, v5 and v6.
- `code_gate`, `late_review`, `audit_call` and `dear_review` were compared between v3 and v6: the function bodies
  are byte-identical.
- The late review's purchases were counted over every recorded run. No paid call was made.

| Finding | Verdict | Evidence |
|---|---|---|
| The v5 findings fixed; no regression | **Agreed.** | `review_v5_cases` 14/14, `review_v4_cases` 63/63; all checks as in this log. |
| **R1** A refusal at approval becomes a purchase once the messages run out, and the final `finish` buys after a "no" (B5) | **Confirmed**, identical in v3-v6. | `repeated_no.py`: with 3 messages the fourth checkout orders after three refusals, with 2 the third. `code_gate` returns "go" when `msg_used >= msg_limit` without consulting the last answer for the same cart; a hold also bumps `version`, so the cart mark alone does not remember the refusal. |
| **R2** A model buys a listing the code cannot prove on a requirement it reads | **Confirmed**, identical in v3-v6 (the build log reported the same case). | **Frequency.** Over every recorded run (replica runs 25-44, baskets 26-45) the late review bought once: run44's wrong order. **The record.** The code read the power requirement as neither proven nor ruled out. Its power values ("150 … 400") are a scale the reach reading compares with 6.00 as numbers, so it never rules the record out. |
| R3, the builder's two findings, the confused-reply gap, the low B3 losses | **Agreed**, as recorded. | |

**On R2's direction.** The review says a purchase decided by a model should be limited to lines whose records prove
every requirement. For the main checkout that would block correct orders: strict proof is stricter than the grade,
and v3's audit counted 191 correct orders that a strict clause would have refused. The defect has a narrower,
exact form. The late review overrules the loop model's own decision to decline, so two models disagree, and the
code's proof is the authority that settles it (the same rule as D2). The late review should therefore order only
lines that strictly prove every requirement in force. On the recorded runs this costs no correct order (the late
review's one purchase was wrong). The power-scale reading ("150" for 1.50) is a separate reading defect.

**Status.**
- v6 stays the frozen candidate.
- R1 and R2 are the first items of the next plan, with the review's script and the run44 case as their checks.
