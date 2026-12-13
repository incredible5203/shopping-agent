# Curlew2 v2 against fork_2 v14: what is worth adopting (Claude review)

**Written.** December 13, 2026, about 04:10-05:10 UTC, revised after a fact-check about 06:00 UTC, by Wesley's Claude session (marked `_KevinClaude`).

**For.** The user, who asked whether race 52's winner has advantages worth adopting, and how to adopt them without
features conflicting and with a real gain. Also for Kevin's builder session.

**The companion document.** The v14 review is [review_KevinClaude.md](review_KevinClaude.md). It covers v14 itself and
where race 52 was lost.

**What was compared.**
- **Curlew2 v2.** Agent version `06b0998b-85f8-7f0a-8000-20bc63d2e41d`, public since 2026-12-02 14:50 UTC. Fetched for
  this review with two public API reads and archived under
  [`winners/agents/06b0998b-85f8-7f0a-8000-20bc63d2e41d/`](../../winners/agents/06b0998b-85f8-7f0a-8000-20bc63d2e41d/)
  (660,001 bytes, sha256 `ddb4a13f…`).
- **fork_2 v14**, the working source (`b20147dc…`).
- **Its source `sasu_v8`**, `forks/fork_2/control/agent_v8.py`.
- **Their races.** The public feedback of races 50, 51 and 52, with 180 runs per agent per race.

**How.**
- Curlew2's code and the source were read as text and parsed with `ast` only. Neither was run.
- No paid call was made.
- One review workflow did the work: a code map, the race behaviour, an adoption design, and an adversarial verifier
  who re-checked each candidate (it could not re-check the search-call counts). The verdicts here are the verifier's.
  The race-52 tables in section 3 come from this folder's own scripts. The workflow's scripts and outputs are in
  [evidence_curlew2/](evidence_curlew2/).
- A separate fact-check compared this document, claim by claim, with its evidence files and the code.

## 1. Summary

| | |
|---|---|
| **Verdict** | **Nothing to adopt now.** The workflow tested six candidate advantages. The verifier refuted two (the re-ask of skipped properties, and the price-rise re-search). The race data reject the other four: wider questions, the several-item hearing gain, fewer declines, and leaner search. None shows a pass gain that holds across races. |
| **Why Curlew2 is "first"** | Race rank comes from the score across several races, not from race 52. Curlew2's raw race-52 score was 0.322, below `sasu_v8`'s 0.333; XING had the top raw score, 0.395. **Curlew2's lead over `sasu_v8` was +13, +1 and −2 runs in races 50, 51 and 52.** Almost all of it is race 50. |
| **What Curlew2 is** | **A sibling of fork_2's own source, not a different design.** It says it is "built on the public Big Ben v1 agent" (line 1). That base shares `sasu_v8`'s timing and spend constants, interview algorithm, `settle` branches, misses-based reorder and note reader (the same JSON keys in the same order). On top of that base it adds nine thin layers (about 47 KB). The structural Jaccard of 0.017 measures renamed identifiers, not logic. **fork_2 already has most of what Curlew2 has.** |
| **The bigger lever** | **fork_2's own gap to its source.** fork_2 trailed `sasu_v8` by 7, 11 and 6 runs in races 50-52. Curlew2's net difference to `sasu_v8` over races 51-52 is −1. Returning fork_2 to its source where its departures cost runs is worth more than any graft. |
| **The lesson to take** | **Subtract before adding.** fork_2, the source plus 208 departures, trailed its source in all three races. Curlew2, a base plus nine small layers, is level with the richer `sasu_v8` out of sample (−1 run over races 51-52). Neither comparison shows layers gaining runs, which supports the v14 review's rule: subtract before adding. |
| **If anything is tried later** | One change per version, judged against v14 as control. Replace a branch rather than add a parallel one. Keep the message budget, the $0.0377 ceiling and the call count unchanged. No runtime flags. Never combine a width change with a `settle` change. Each change needs a pre-registered race-shaped judge that has not already failed on races 50-52 (section 5). |
| **Strategy** | **Stay on the `sasu_v8` line and graft nothing now** (option 1). A new fork on Curlew2 (option 2) is not recommended: its evidence is one race, its cost policy is about twice the team ceiling, and its logic may not count as meaningfully different from fork_2's. Re-decide after races 53-54 (option 3). |

## 2. What Curlew2 v2 is

**Shared with `sasu_v8`** (Curlew2 line numbers CW, source V8):
- **Constants:** timing 165/190/210/255 s, spend $0.055/$0.078, 60 calls, 42 turns (CW:14-35, V8:1329-1355).
- **The interview:** the same readiness rule (CW:3230 = V8:7071), the same `settle` branches (CW:3764-3790 = V8:7463-7482),
  and the same middle-out reorder after a second miss (CW:3805-3816 = V8:7494-7506).
- **Prompts:** paraphrases of each other (plan CW:295 / V8:73; reply reading CW:306 / V8:74).
- **The checkout holds:** the same sequence, and fork_2 v14 is a superset. **The decline holds** share the skeleton,
  but Curlew2 adds a forced order of the closest cart after 215 s (CW:117, CW:7656) and a "try untried kinds of search"
  push, which v14 lacks (see A5).

**Curlew2's own nine layers** (CW:7892-9094):

| Layer | What it does | Already in fork_2? |
|---|---|---|
| Bill, Wader | Learn whether the store matches any or all query words; one-word sweeps | Yes, as `judge_store` / `mode_verdict` (V14:4159, 4208) |
| Ebb | A price rise on a carted line re-arms the cheaper search | No. v14 logs the price move only (V14:3933-3938) |
| Roost | Switches off two-product messages | Not needed: v14's group asks are never called |
| Ration | Tightens spend gates as the basket grows | v14 has a stricter ceiling with a check before each call |
| Spoor | Rewrites "nothing like" as "unlike" | v14's `NEGATED` already covers "unlike"; no race text uses the other phrasings |
| Dip | Sizes comparison calls | Yes, as `compare_room` (V14:3885) |
| Rill | Strips glue words from search text | No; no race evidence |
| Eddy | Sends store notes beside a reply to the note reader | Partly; such notes occur in 2-4 of 180 runs per race |

**The one behavioural difference that matters** comes from change C01 of Curlew2's own base, Big Ben v1 (CW:96-103),
which `sasu_v8` does not have, not from Curlew's nine layers:
**question width.**
- Curlew2's first question names 2 properties (one item) or 3 (several items), its middle questions 3, and its last free
  message up to 8 when the previous reply told nothing (CW:96-98, 3625-3632).
- `sasu_v8` and v14 ask 2, 2, then 3 (`list_now`, V8:7364 = V14:7877).
- After any unpaced reply to a list of 3 or fewer, `sasu_v8` and v14 mark every listed property as asked (`list_short`,
  V8:7483-7486, V14:7997-8000). Curlew2 keeps some of them queued.

**What Curlew2 lacks** and fork_2 has:
- the forbidden-step reader;
- the second reading of the shopper's replies;
- "don't mind" relaxing a request requirement;
- a message held for the approval step;
- parallel model calls;
- P-A to P-C, the ceiling's check before each call, and the v13/v14 checkout fixes.

**Cost.** Curlew2's hard gate is $0.078 ($0.063 for three or more products), with no check before a call. Its
post-finish loops can reach the hard gate plus $0.02. That is 1.7-2.6 times fork_2's $0.0377 ceiling.

## 3. The race record

| | Race 50 | Race 51 | Race 52 |
|---|---|---|---|
| Curlew2 / `sasu_v8` / train, passed runs of 180 | 81 / 68 / 61 | 51 / 50 / 39 | 58 / 60 / 54 |
| Curlew2 − `sasu_v8` | **+13** (task level 17 vs 6, p = 0.035) | +1 (9 vs 10) | **−2** (10 vs 11) |
| Where Curlew2's edge sits | one-item tasks: 67/82 vs 54/82 | the ending stage: fewer wrong declines (12 vs 20) | none |
| Several-item tasks, Curlew2 vs `sasu_v8` (shape from each run's placed order in races 50-51, from the field's passing orders in race 52) | 14/98 vs 14/98 | 19/118 vs 20/118 | 17 vs 17 runs |

**Race 52 was a partly blind test.** The design agent wrote its predictions from races 50-51 before reading any
race-52 mechanism output, but after seeing the race-52 totals (Curlew2 58/180, `sasu_v8` 60/180)
([predictions52.txt](evidence_curlew2/design/predictions52.txt)). Two of the four failed:
- **P1** predicted that Curlew2 names more than 2 more distinct properties per run than `sasu_v8` in both shapes. It
  came out at +0.97 on one-item tasks.
- **P3** predicted one-item pass, Curlew2 ≥ `sasu_v8`. It came out at 46/110 against 50/110.
- P2 (several-item hearing) and P4 (several-item pass within 3 points) passed.

**Race 52 behaviour** ([out/race52_dialogue.out](out/race52_dialogue.out),
[out/race52_declines.out](out/race52_declines.out), [out/race52_shapes.out](out/race52_shapes.out)):

| | Curlew2 | `sasu_v8` | train (v13) |
|---|---|---|---|
| Properties per question | 2.84 | 2.04 | 2.09 |
| Distinct properties asked per run | 5.58 | 4.20 | 4.16 |
| Replies stating a requirement | 17% | 17% | 15% |
| Pacing replies ("one at a time") | 16% | 12% | 10% |
| Runs ending without an order | 46 | 30 | 37 (33 declines, 4 with no final order) |
| Declines on tasks some run passed | 17 | 11 | 6 |
| Passed runs, one-item / several-item tasks (shape from the field's passing orders) | 41 / 17 | 43 / 17 | 39 / 15 |

**Curlew2 asked more and heard no more.** All three race-52 worlds paced:
- 16.5-23.6% of the field's stacked questions drew a pacing reply (`world_split.txt`, computed before train's race-52
  feedback was harvested);
- 12-20% of the three compared agents' (`verify/out_width.txt`).

Both counts use the same `shopper_replies.py` classes, which under-count race-52 pacing (section 7).

In races 50 and 51 exactly one world paced. There, Curlew2's 6+-property last messages drew a pacing reply 88% and 56%
of the time (8 and 18 messages). In race 52 they drew one 27% of the time (51 messages), with 28-56% of their replies
unclassed.

## 4. The candidates, one by one

| | Candidate | Race evidence | Verdict | Conflict with v14 if forced in |
|---|---|---|---|---|
| A1 | **Re-ask the listed properties the shopper did not answer** (the "capture path") | After a requirement reply, Curlew2's next question leads with an unanswered listed property of the same item in 68%, 49% and 62% of one-item cases (races 50-52) and in 0% of several-item cases; `sasu_v8` does so in 0% (`verify/out_carry_item.txt`). But re-asks yield less than new properties in every race, pooled within agent (agents with at least 8 such leads): after a no-requirement reply 3.7% vs 15.9% (race 50), 7.9% vs 13.5% (race 51), 0 of 61 vs 7.9% (race 52). Not every agent shows it: in race 51 Curlew2's own re-asks yielded 19.2%, against 13.6% for its fresh leads. **The shopper reads the whole list.** It states the property at position 2 or 3 in 27-34% of stacked requirement replies. A no-requirement reply therefore mostly means that none of the listed properties is a subject. | **Refuted.** Expected effect negative, not zero. The earlier re-ask counts were inflated: property names were matched across items, pacing follow-ups that v14 already has were counted as re-asks, and a re-ask question was credited with its new properties' yields | The `list_short` branch is the capture path itself; it must be replaced, not shadowed. It returns before `reorder_lane`, so `clear_quiet` would never undo kept labels after a pacing reply. `lane_rank` is a fork_2 v3 change (A''), not the source's |
| A2 | **Wide questions with a wide last sweep** | Calm worlds, last message of 6+ properties: requirement 25% / 20% (races 50 / 51), against 17% / 21% for `sasu_v8`'s 3-property last message. Pacing worlds: 0% / 0% / 6%, with pacing 88% / 56% / 27%. Race 52: questions naming 4 or more properties yielded 1 held-back property, against 26 and 22 in races 50 and 51 | **No.** Its only edge is in race 50's calm worlds (25% vs 17%). Race 51's calm worlds are level (20% vs 21%), and in pacing worlds it draws almost nothing | Fights `lists_off` / `clear_quiet` and HEAR's crowded handling. Would undo v12's C1, which returned v14 to the source's width. Changing only `list_last` / `list_wide` is a configuration-only change, which ORO flags |
| A3 | **A price rise re-arms the cheaper search** (Ebb) | Price notes were not a race-50-only event, as first thought. A dialect-robust detector finds them in races 49 (11 runs, field), 50 (595), 51 (441) and 52 (92). In race 51 Curlew2 has no edge after them (`not_the_best_option` 2 vs 1). In race 50 Curlew2 did not search again or change its cart more than `sasu_v8` after a note (11/41 vs 12/42 searched), so Ebb's re-arm does not explain its race-50 edge | **Refuted** | `pick_swap` already swaps a cheapest-pick line for a cheaper proven listing it has read. A re-search on top of it costs steps and can swap twice |
| A4 | **Several-item hearing gain** | Held-back heard per several-item run: −0.02 and +0.10 in races 50 and 51; in race 52, +8.7 points of the held-back share over 23 tasks. Passes, with shape taken from each task's most common final cart: 14 vs 14, 17 vs 18 and 12 vs 10 (section 3's shapes give 14 vs 14, 19 vs 20 and 17 vs 17). Hearing gains do not convert | **No** | As A1 and A2 |
| A5 | **Fewer declines, forced order at the end** | 28 vs 30 (race 50), 47 vs 60 (race 51), **46 vs 30 (race 52)**. The race-51 edge reversed | **No.** v14 already leans toward buying. In race 52, train (v13, which v14 equals apart from F1) had the fewest wrong declines of the three (6) | — |
| A6 | **Leaner search** (word-mode probes, one-word sweeps, glue-word stripping) | 8-17 fewer steps per run. But in race 51 the accepted listing was never shown in 23 of 98 Curlew2 runs, against 14 for `sasu_v8` | **No.** It duplicates `judge_store` / `mode_verdict`, and its paging was shallower | — |

**Not adoptable for other reasons.** Curlew2's prompts and messages carry its identity: "Curlew" occurs 103 times on 97
lines, 38 of them as "[Curlew]" markers. It also has 264 comment lines and 126 docstrings of design notes, and 44 of
the comment lines name races or rival agents (Big Ben, Markkefir, SPIRIT). No text
can be copied; any idea must be re-implemented as fork_2's own reachable logic.

## 5. If a Curlew2 idea is tried later: how to avoid conflicts

Today no candidate passes. These rules apply to any later attempt, and to fork_2's own changes as well.

**1. Close the source gap first.** fork_2 trails its own source by 6-11 runs per race. A graft that gains 1-2 runs
cannot be seen against that, and it may hide the cause. The v14 review's section 8 comes first.

**2. One change per version, against the previous version as the control.**
- The version itself is the switch. A dormant flag is unreachable code, which ORO flags.
- The change must leave execution traces, so ORO can see it run.

**3. Replace, do not add.**
- The fork's gap to its source stayed after P-D, A' and the veto were removed. The v14 review places part of the cost
  in fork-only layers the three versions share, such as the shopper-message reserve (v14 review, sections 6.5 and
  7.3).
- Where Curlew2 differs, it differs inside a function fork_2 already has (`settle`, `list_now`). Change that branch in
  place. Do not add a second queue or a second width rule beside it.

**4. Keep these fixed:**
- the message budget (`msgs_free`, `keep_messages`);
- the number of model calls;
- the $0.0377 ceiling with its check before each call;
- the shopper-facing text, apart from the change itself.

**5. Never combine coupled changes.**
- Width and `settle` are coupled. Curlew2's one-item rule moves the second label to lane slot 7, and that only makes
  sense with its 8-wide last sweep.
- A width change also moves the position where the shopper's first subject is captured.
- Each is judged alone or not at all.

**6. Judge on race-shaped evidence that could have failed.**
- **Pre-register** the measure, and use one that has not already failed on races 50-52. For A1 the right measure is
  a lead-specific, within-agent yield, and it already fails on races 50-52, so A1 has no judge it could pass today.
- **Judge on the next race,** out of sample.
- **Mix of regimes.** Include several-item tasks, pacing and calm worlds, and confused reply pools.
- **Control.** Keep `sasu_v8` as the standing control.
- **The qualifying replica checks the pass mark only.** It has no several-item task and no pacing world.

**7. Watch the downstream couplings in v14.**
- Every extra heard requirement can make `silent_hold` search once more, which costs steps.
- Every extra code-initiated swap meets `pick_swap`'s swap-once guard and the model's own cart review.
- In race 52, 4 of train's runs ended at the step limit without an order after the finishing call was refused. On 2
  of them `sasu_v8` passed the same task on the shared validator (v14 review, section 6.4). Any change that adds steps
  has a direct cost there.

## 6. Strategic options

**Option 1 (recommended). Stay on the `sasu_v8` line; graft nothing now.**
- **The evidence for Curlew2's edge** is one race (50), mainly in one-item runs. It did not repeat in races 51 and 52.
- **What fork_2 keeps.** Its validated packages, its offline checks and replay tools, and its originality record.
- **Its weakness.** The `sasu` line itself scored about 0.33 in race 52, and fork_2 trails it. Closing that gap is the
  best-evidenced lever.

**Option 2 (not recommended now). A new fork on Curlew2 v2.** The team rules allow it: the code is public and up to
three forks are allowed. The costs:
- **The evidence** that its base beats `sasu_v8` rests on one race.
- **Its cost policy** breaks the team ceiling. Imposing $0.0377 would change its behaviour in ways nobody has measured.
- **Its identity and design text** must be removed. That is formatting and identity churn, not strengthening, and it
  invites a near-copy finding.
- **Its logic may not be meaningfully different** from fork_2's. It is a renamed sibling of the `sasu` base, which
  bears on the team's fork rule 10.
- **fork_2's improvements** could only be re-implemented in it, never copied (AGENTS.md fork rule 10), and only after
  their versions are public (v8 on 2026-12-16 15:38 UTC, v13 on 2026-12-17 14:04 UTC).

**Option 3. Re-decide after races 53-54.** Re-open option 2 only if both hold:
- Curlew2 again beats `sasu_v8` on raw score in calm and pacing worlds alike;
- fork_2's gap to its source is closed.

## 7. Measurement notes

**The race-52 shopper speaks a new dialect.**
- `shopper_replies.py` classes 34-40% of race-52 replies as "generic other". At least 1,427 of them are pacing
  replies, out of 2,659 pacing replies in all (v14 review, section 6.6). A phrase patch on the earlier, partial harvest
  found 471.
- Pacing is therefore under-counted here. The harm of wide questions in race 52 is a lower bound.

**Task shape changes the one-item/several-item split.**
- **By the field's passing orders** (this review's definition, also used by the race-52 workflow's verifier), race
  52's fork deficit is −4 runs on one-item and −2 on several-item tasks.
- **By each task's most common final cart** (the Curlew2 workflow verifier's definition), it is −9 and +3.
- **Under both, the deficit sits in world `w-8e8aeb57598c`.**

**Held-back properties are estimated from the whole field.** The requests themselves are not public.

## 8. What was run

**In this folder.**
- [scripts/race52_dialogue.py](scripts/race52_dialogue.py) and [scripts/race52_declines.py](scripts/race52_declines.py),
  with outputs in [out/](out/).
- [scripts/race52_shapes.py](scripts/race52_shapes.py) and [scripts/race52_results.py](scripts/race52_results.py).

**The workflow's evidence** is in [evidence_curlew2/](evidence_curlew2/), with the large data pickles left out:
- `map/`: the code map;
- `beh/`: race behaviour in races 50-51;
- `design/`: the adoption design and the race-52 predictions;
- `verify/`: the adversarial check.

The pickles can be rebuilt from the public harvests with the `load*.py` scripts there.
