# fork_1: fork of VENUS v10

| | |
|---|---|
| Forked miner | VENUS v10, agent version `06b14521-bc31-7f42-8000-069331c82c0b` (miner hotkey `5EyEmEooFbqLokpWP1GTsYXZJN8vUVVKx7fDHSSXymZeN97A`) |
| Source bytes | 999,730 bytes, SHA-256 `d987470bc3691a268a11897b1cf980e71d35b012490a1b2e051026c7bbf86cb4` |
| Release observation | `released_at` 2026-12-08 01:20:00 UTC on the public agent-version API; downloaded about 14:57 UTC that day through `/v1/public/artifacts/download-url` |
| Unmodified original | [`winners/agents/06b14521-bc31-7f42-8000-069331c82c0b/agent.py`](../../winners/agents/06b14521-bc31-7f42-8000-069331c82c0b/agent.py), kept byte-for-byte and never executed by the fork |
| Working source | `forks/fork_1/agent.py`. `build_fork.py` writes the working artifact `dist/agent.py` (no transform) and runs the gates; with `--freeze --label BUILD`, after every gate passes and the source is committed, it writes the next `agent_vN.py` and `agent_vN.json`. `dist/` stays as working output only: submissions and paid evaluations stage a version file by hash. |
| Former path | `forks/venus/` until 2026-12-09. Historical records (submission ledgers, earlier analyses, run plans and summaries under `eval/`) keep that path; read it as this directory. |

Rules: [AGENTS.md, "Version directories for forks and X agents"](../../AGENTS.md#version-directories-for-forks-and-x-agents-user-december-9-2026)
and ["Public-winner fork submissions"](../../AGENTS.md); mapping confirmed in the
[version-directory briefing](../../notes/wesley-version-directories-briefing-2026-12-09.md).

**Status (D41, December 10, 2026).**

- v8 is proposed as the next `cruz` version on emerald/`hot1`, after the hotkey check. The user decides the upload.
- No v9 is built before v8's first race score. Then:

  | v8 race raw score | Action |
  |---|---|
  | at least 0.17 | Continue. |
  | 0.12 to 0.17 | At most one more cycle, on a cause already solved in fork_2. |
  | below 0.12 | fork_1 freezes. |

## Versions

Each `agent_vN.py` holds the exact deliverable bytes of one completed version;
`agent_vN.json` records its build commit, source, bytes, SHA-256, gates and the
evaluations and submissions known when it was written. Version files and their
records are never edited; later evaluations and submissions are added to this
table and to their own ledgers, which name the version file.

| Version | Completed | Build | Commit | Bytes | SHA-256 | Gates | Paid evaluations | Submissions | Status |
|---|---|---|---|---|---|---|---|---|---|
| [v0](agent_v0.py) ([record](agent_v0.json)) | 2026-12-09 | R4.6 | `2688d8cd0` | 85,138 | `0b255e6361e36e428523f49221b06c26a97949bfef97b95583da5d099c02c14f` | `check.json` at `e1b9a43ff`: pass (rules of the time) | run18: default 29/30 (0 wrong orders), direct 10/10, nested 10/10, second page 5/5, confusion 6/7 | emerald/hot1, agent `cruz`, version `06b193ab-a24d-7710-8000-63ad31080bf3`, 2026-12-09 11:25:46 UTC, accepted; qualifying ELIGIBLE 0.70 ([ledger](../../notes/submissions/fork-venus-r4-emerald-hot1-2026-12-09/ledger.json)) | Submitted, accepted. Public from 2026-12-14. Carries its design header and docstrings, as submitted. |
| [v1](agent_v1.py) ([record](agent_v1.json)) | 2026-12-09 | R5 | `724365c03` | 130,170 | `f8247ff8156675f6fa9bd9faa2b61be03c9e216f86dc0481acdccf26ba497932` | `check-r5.json` at `724365c03`: pass | run19: default 28/30, 1 wrong order | none | Not submitted; superseded by v2 |
| [v2](agent_v2.py) ([record](agent_v2.json)) | 2026-12-09 | R5.1 | `aa9ca40bc` | 134,154 | `34b5e97f28672f605d1f2617c0604972d753460eb784d592cc172c598a241e65` | `check-r5.json` at `aa9ca40bc`: pass | run20: default 30/30, 0 wrong orders ($0.326) | none | Not submitted; superseded by v3 |
| [v3](agent_v3.py) ([record](agent_v3.json)) | 2026-12-09 | R6 | `416572b4b` | 156,247 | `0ba8afd08d1d5482efb37641003f2f356d624da52d2824917c476343802e894e` | `check-v3.json` at `416572b4b`: pass | run21: default 30/30, 0 wrong orders ($0.340); run22: 2-goal baskets 15/15 ($0.249); run23: 3-goal baskets 9/10, 1 incomplete ($0.198) | none | Not submitted; superseded by v4 |
| [v4](agent_v4.py) ([record](agent_v4.json)) | 2026-12-09 | R6.1 | `85faa294f` (source of `4223addc2`) | 156,775 | `7af59090766f22cbde1d4e5c8c77d4e0ba191f2c357bca439a4c70e3490c980e` | record: pass | run24: 3-goal baskets 10/10, 0 wrong orders ($0.203); run25: default 30/30, 0 wrong orders ($0.339) | none | Not submitted; superseded by v5 (run-cost rules 3 and 4) |
| [v5](agent_v5.py) ([record](agent_v5.json)) | 2026-12-10 | R6.2 | `f76c3fe4e` | 158,317 | `c8b2cf10e2ba93a748d2d09930d8ce3a3d9049c76e79596ee70a43a1c6614e0c` | record: pass | run26, R20 qualifying replica (on the user's instruction): 19/30, 7 wrong orders, 3 wrong declines, $0.0198 per episode ($0.595). Replaying run26's outputs on v4 ([`replica_replay.py`](replica_replay.py), [output](analysis/replica_replay_run26_v4.out)) diverges only at the last call of the two dearest episodes, with the same verdicts: v5's change moved no verdict. The replica scored v0 (R4.6) 22/30 against its real 0.70. run27, six four-goal replica baskets (on the user's instruction): 0/6 complete, 13/24 goals, $0.0389 per episode ($0.234). In 5 of 6 episodes the new spend cap ($0.0377) was reached at the last model call, after 32-62 of 128 steps; fork_2 on the same baskets: 16-18/24 goals, 2-3 complete. | none | Frozen; the candidate until run28 judges v6. Expected to pass the 0.55 qualifying gate; the race score is the objective. v4 with the run-cost rules: spend cap $0.0377 from the run caps less the validator's share, a reserve of each model's dearest call, key refusals read as the validator reads them |
| [v6](agent_v6.py) ([record](agent_v6.json)) | 2026-12-10 | R6.3 | `e22491236` | 160,965 | `6fe23513038e6939e4d38f1d889347242c76fa911f0830470ee4332481589dde` | record: pass | run28, the six four-goal replica baskets of run27 (on the user's instruction): 0/6 complete, 12/24 goals (v5 run27: 13/24), $0.0331 per episode ($0.198), every episode within the cap (max $0.0359). The light reading misread one renamed contract (one item instead of four, the finishing tool taken as the detail tool), which ordered one line; the other five read as the strong model had. The plan's savings went to the loop, whose calls grow from about $0.0005 to $0.0035 as the transcript grows: episodes ended at steps 45-99 of 128 (section "Version 6") | none | Frozen; not better than v5 on baskets. Not proposed for submission. v5 with the cap spent where the basket needs it: pre-call projected cost, strong request reading only when it fits, a code-only pass once the cap is spent, no partial basket (section "Version 6") |
| [v7](agent_v7.py) ([record](agent_v7.json)) | 2026-12-10 | R7 | `aec7f8d7a` | 162,947 | `b5dd9cf4947c693a6ca3eab84d5d70c97e70c4f600cba68c0bd92e1c5cc8c857` | record: pass | run30, 30-goal R20 qualifying replica (on the user's instruction): **23/30**, 6 wrong orders, $0.0139 per episode (max $0.0191); v5 run26: 19/30, 7 wrong orders, $0.0198. run29, the six four-goal replica baskets (on the user's instruction): 0/6 complete, 14/24 goals (v5 13, v6 12), $0.0363 per episode; one episode ended at $0.0405, above the $0.0377 cap (section "Version 7"). Loop prompts 86% read from cache in both runs | none | Frozen; superseded by v8 (R7.1), which fixes the cap overshoot after a trim (run-cost rule 3). v6 with the v7 root-cause changes C1-C5 (section "Version 7") |
| [v8](agent_v8.py) ([record](agent_v8.json)) | 2026-12-10 | R7.1 | `66b946a6c` | 164,407 | `165c112e7f58ab96d94122a522be3ee312ade9e15494df0ccb86352eb36a27a5` | record: pass | No paid run of its own. Its changes act only near the cap and in the finish. Replaying v7's paid runs: run30 23/30 with no divergence; run29 14/24, every basket within the cap (max $0.0360; v7 $0.0405) (section "Version 7.1") | `emerald`/`hot1`, agent `cruz`, version `06b1abc7-5543-7253-8000-081956469e1a`, 2026-12-10 14:51 UTC: accepted; qualifying ELIGIBLE 0.6833 (22/30, 19/30), active qualifier for race 50 ([ledger](../../notes/submissions/fork1-v8-emerald-hot1-2026-12-10/README.md)) | Submitted (Kevin, after the handover). Frozen; the current fork_1 candidate and the handover point to Kevin. It is v7 with the cap overshoot and two finish defects fixed. Open for the next update: the basket root causes in section "Version 7" **Race 50 (completed 01:40 UTC on December 11), as `cruz` v2: raw 0.1389, rank 167 of 171; anchor 0.3776 (delta -0.2387); weighted 0.2847; eliminated in race 50.** Under D41 (raw score 0.12 to 0.17), at most one more cycle, only on a cause already solved and measured in fork_2. |

## Version 7.1 (build R7.1, frozen as [agent_v8.py](agent_v8.py); the fix of v7's cap overshoot)

R7.1 corrects the defect run29 found in v7 under run-cost rule 3, and two defects its validation found in C4. The
question, reading and aisle behaviour of v7 is unchanged.

| Change | Root cause | What it does | Evidence |
|---|---|---|---|
| Pre-call projection that allows for the cache | The projection priced a call at the model's average paid rate per character. With the transcript cached that is a cached rate, so a call whose prefix is not cached cost up to six times its projection. This happens after a trim, or when the provider misses the cache. | Each call's recorded cost is split, from its usage record, into input cost per uncached-equivalent character (a cached prompt token counted at 0.1) and output cost. The next call is projected as if nothing were cached: input rate times size times 1.25 for an Anthropic cache write, plus the dearest output seen, all times 1.25. Without cost details in the usage record, the total cost per uncached-equivalent character is used instead. | [`checks/costs.py`](checks/costs.py) 12/12: after cached loop calls, an uncached call is projected at no less than its cost, with or without cost details (v7 fails both). Run29 and run30 call by call ([`tools/cap_projection.py`](analysis/tools/cap_projection.py), [output](analysis/cap_projection.out)): calls costing more than their projection fall from 55 and 145 (v7) to 1 and 6, all small calls. |
| The finish keeps its steps | C4's reading kept only one step per item plus checkout. In the run29 replay, `t-b47d…` read for 76 steps, and the finish then had no step to take an old line out, so it ordered five lines for four goals. | Proving and seeking reads stop at the steps the finish may need: take every held line out, cart one line per item, check out. | `checks/budget.py` 7/7 |
| The finish keeps its time | 76 reads take real time on a live store. | Proving and seeking reads stop 30 seconds before the episode's time limit. | `checks/budget.py` |

**Offline (no cost):**
- **Checks:** `checks/v7.py` 16/16; `checks/budget.py` 7/7; `checks/costs.py` 12/12; the other checks give v7's output.
- **smoke:** single goals 30/30 in three worlds; two-goal baskets 15/15 and three-goal baskets 10/10.
- **Replays of v7's paid runs:**
  - run30: no divergence, 23/30;
  - run29: three baskets diverge where a call near the cap is now skipped. All six end within the cap (max
    $0.0360; v7 $0.0405), with 14/24 goals as in v7.
- **Gate:** `build_fork.py` passes on 164,407 bytes, with no fault or finding.

**Cost of the guarantee:** about $0.003-0.005 of a four-goal basket's budget is left unspent (3-5 cached loop calls).
Single goals are unaffected, because they stay far below the cap.

## Version 7 (R7, frozen as [agent_v7.py](agent_v7.py))

v7 implements the scope of the [root-cause analysis](analysis/v7-rca-2026-12-10.md). It keeps V6-1 (projected
call cost) and V6-4 (no partial basket at the code finish), reverts V6-2 and replaces V6-3.

| Change | What it does | Offline evidence |
|---|---|---|
| C1. Transcript cache | A loop call to an Anthropic model marks the system head and the transcript's last message for caching. If the provider refuses the marked request's shape (400/422), it is sent again unmarked and marking stays off for the episode. Trimming, when the transcript passes 110,000 characters, cuts to 70% in one step, so the cached prefix stays stable between trims. | [`checks/v7.py`](checks/v7.py): marking, unchanged transcript, the unmarked retry |
| C2. One short question per message | Every message asks one property, in a plain noun phrase, for the item's own short name, with no listed values and no extra clause, for example "What sleeve length would you like for the women's sweater?". A property is not asked if its plain name is not a short noun phrase, or if its values are long free text. The two-property form, the request and reply flags for pacing and the store examples are removed. | `checks/v7.py`; the interview checks show only the changed wording |
| C3. Strong reading; role checks | The request is read by the strong model again (V6-2 reverted). A reading that names no checkout tool, or that gives a tool described as ending the task a role other than checkout or decline, is read again by the next model. Such a mapping is never adopted. The code's own role guess also reads "checks out" as checkout. | [`checks/budget.py`](checks/budget.py), `checks/v7.py` |
| C4. Prove before the finish | Whenever the loop ends with steps left, for any reason, code reads each item's held line and its unread candidates, three at a time, until a read eligible line exists or none is left. A held line is swapped for a better-standing candidate. The code finish reads its basket the same way. | `checks/budget.py` |
| C4a. Search on before declining | At the code finish, an item none of whose read candidates stands clear of a contradiction gets two things while steps remain: its unread candidates are read, and its own search is paged on (`cover`, now paging and allowed with listings present). The run28 replay found the jam this way. | `checks/v7.py` |
| C4b. Decline through a shared finishing tool | The reading may name one tool for both checkout and decline, with different arguments (for example `ConcludeTask` with `KindType` commit or no_order). The code finish then ends without buying through that tool, using its no-purchase arguments; before, the decline was dropped and the episode stayed unfinished. | `checks/v7.py` |
| C5. Aisle questions after the item's listings | In a basket, an item's aisle is asked about only once a listing named like the item is on the shelf. | `checks/v7.py` |

**Regressions (offline, no cost).**
- **Checks:** `checks/v7.py` 16/16 and `checks/budget.py` 5/5. `costs` gives 10/10; `compat` and `values` give the
  same output as v6; the interview checks differ only in the new wording.
- **smoke:**
  - single goals 30/30 in the default, pacing, and text-record-with-confused-shopper worlds;
  - two-goal baskets 15/15 and three-goal baskets 10/10.
- **Replays.** The v7 reading prompt differs from the recorded one, so every replay diverges at the first call and
  later served outputs answer other requests:
  - run25 gives 30/30;
  - run26 gives 19/30 with 7 wrong orders, the same verdicts as v5;
  - run27 gives 11/24 and run28 10/24, one basket complete. These are not comparable with the paid results.

  No replay errors or hangs.
- **Gate:** `build_fork.py` passes on 162,947 bytes. It found no security fault, identity finding or explanatory
  text; the accepted collision is "free". The structural Jaccard is at most 0.0078 (fork_2's dist), with no identical
  function.

**Not measurable offline:**
- what C2's questions draw from shoppers;
- C1's cache use, which needs `cached_tokens` in a paid run's usage records.

**Paid results** (on the user's instruction; $0.634 in all):

| | run30: 30 single goals, R20 qualifying replica | run29: six four-goal baskets |
|---|---|---|
| v7 | **23/30**, 6 wrong orders, $0.0139 per episode (max $0.0191) | 0/6 complete, **14/24** goals, $0.0363 per episode (max $0.0405) |
| Before | v5 run26: 19/30, 7 wrong orders, $0.0198 (max $0.0391) | v5 run27: 13/24; v6 run28: 12/24 |

Each change's target was met:
- **C1.** 86% of loop prompt tokens were read from cache. The basket loop cost $0.078 for 85 calls; run28's cost
  $0.176 for 74 calls.
- **C2.** 1 of 18 basket messages drew a pacing reply (run27: 16/16, run28: 17/18). The one paced message was a long
  report, not a question.
- **C4.** No order line was unread at the order (run27 and run28: 2 each).
- **C3.** No reading was rejected, and no finishing tool was misused.
- **Single goals.** Against v5 run26, 7 tasks were gained and 3 lost.

**Defect found by run29 (run-cost rule 3).**
- **What happened.** In `t-b47d…` the transcript passed 110,000 characters and was trimmed. The next loop call
  found only the 2,001-token system head in cache and cost $0.0049, so the episode ended at $0.0405.
- **Why the check missed it.** The pre-call projection (V6-1) prices a call at the model's average paid rate per
  character. With the cache that average is a cached rate, so it underestimates any call whose prefix is not cached.
- **Fix (next version).** Project the cached and the fresh part of each call separately. The prefix sent in the
  previous call is cached; after a trim, nothing is.

**What still loses basket goals (run29, [analysis](analysis/basket_rca_run29-v7-longbasket4.out)):**
- **`needs_not_found` (4).** The questions are now answered, but they go to the wrong places:
  - one basket spent all three messages on one item, the router, asking "connectivity speed" twice under two names
    and "model";
  - its cola and table never got a question;
  - properties are ranked by how evenly their values spread, which does not find where hidden needs are.
- **`request_not_met` (4):**
  - requirements written under a property the store does not use: "style: formal" for occasion, "type: large serve
    pack" for pack type;
  - an unstated fit (`t-a38af7fbd2`);
  - a hidden need (`t-4c419a2ae3`).
- **Budget.** The strong reading still costs about $0.02 of a basket's $0.0377, and the episodes ended at
  $0.033-0.036.

## Version 6 (R6.3, frozen as [agent_v6.py](agent_v6.py))

**Root cause of the four-goal result (run27, v5).** v5 has one spend cap per episode ($0.0377, run-cost rule 3), but
two parts of the design ignore it. The invalid assumptions are:
- **The strong reading of the request fits every episode.** v5 reads the request with the strong model whatever the
  basket's size. On the six four-goal baskets that one call cost $0.0135-0.0228: half of all spend (34-61% per
  episode). The loop was left about $0.019 at a median $0.0004 per call, so the cap was reached after 16-25 calls,
  at steps 32-65 of 128.
- **A call's cost is known before it is sent.** The pre-call guard reserved the dearest call seen so far, not this
  call's own size. Four of the six episodes ended above the cap ($0.0393-0.0398), and the last calls were pushed to
  the backup model.

Once the cap was spent, v5 had no way to use the remaining steps. Its finish ordered whatever lines it held, so all six
baskets were ordered and none was complete (13/24 goals). Under Kevin's scoring answer (every task scores 0 or 1, never
order a partial basket), such an order is worth nothing.

| Change | What it does | Offline evidence |
|---|---|---|
| V6-1. Expected cost before each call | Each call's cost is projected before sending: its request size times the model's paid rate so far in the episode, falling back to a prior rate before the first paid call, times a 1.25 margin. A model whose projected call would pass the cap is skipped. | [`checks/costs.py`](checks/costs.py): v6 10/10, v5 8/10 |
| V6-2. Strong reading only when it fits | The request is read by the strong model only when its projected cost, plus a room of $0.0004 for every step left, fits under the cap. Otherwise the light models read it. `PLAN_CHAR` 1.5e-06 per prompt character sits between the measured strong-plan rates: single goals have a median of 1.22e-06 (max 1.86e-06), four-goal baskets 2.2e-06. | [`checks/budget.py`](checks/budget.py): a 38-step single goal keeps the strong reading; a 128-step basket reads light |
| V6-3. Code-only pass when the budget is spent | When the cap is spent and steps remain beyond the terminal reserve, code reads up to three unread candidates per item whose cart line is not proven. If a proven candidate appears, it replaces the held line. | `checks/budget.py`: the open line is swapped for the proven candidate; nothing happens while budget remains |
| V6-4. No partial basket | If an item has no candidate at the code finish, the episode ends without a purchase. | `checks/budget.py`: no order and no cart line |

**Regressions (offline, no cost).**
- **Checks:** compat, interview, interview_deferred, interview_multi and values give the same output as v5.
- **smoke:** 30/30 for both v5 and v6.
- **run25 replay** (single goals, v4's recorded output; [`replay.py`](replay.py)): 30/30, no divergence.
- **run26 replay** (R20 qualifying replica; [output](analysis/replica_replay_run26_v6.out)): 19/30 with 7 wrong
  orders, the same verdicts as v5. Only the last call of the two dearest episodes changes.
- **run27 replay** (four-goal baskets, new [`replica_basket_replay.py`](replica_basket_replay.py);
  [v6 output](analysis/replica_basket_replay_run27_v6.out), [v5 output](analysis/replica_basket_replay_run27_v5.out)):
  - **v5 itself:** replays exactly, with 13/24 goals and $0.2335 spent, matching the paid run.
  - **v6:** reads every basket light and the later calls keep the light model where v5 fell back to the backup. Spend
    falls from $0.0389 to $0.0203 per basket.
  - **Limit:** the recorded responses end where v5's budget ended. The replay therefore cannot show what v6 does with
    the remaining budget and steps (13/24 is v5's outcome). That needs a paid run.

**Paid result (run28, on the user's instruction, $0.198).**

| Basket | v5 run27 goals | v6 run28 goals | v6 steps | v6 spend | v6 ending |
|---|---|---|---|---|---|
| `t-0040…` | 1 | 1 | 99 | $0.0351 | the model's order, 4 lines |
| `t-2f74…` | 3 | 2 | 61 | $0.0345 | code finish, 4 lines |
| `t-38ed…` | 3 | 3 | 62 | $0.0340 | the model's order, 4 lines |
| `t-56b3…` | 3 | 1 | 45 | $0.0264 | one line, by the misread finishing tool |
| `t-9bcd…` | 1 | 3 | 52 | $0.0359 | the model's order after the code-only pass, 4 lines |
| `t-b47d…` | 2 | 2 | 58 | $0.0326 | code finish, 4 lines |

What run28 shows:
- **Cost.** The cost aims hold: no episode passed the cap, and the strong reading's half of the spend is gone.
- **Score.** The score did not rise, because the run disproved two further assumptions of the design:
  - **The loop costs a flat amount per step.** It does not. The loop sends the whole transcript with every call:
    - requests grow to 60-100k characters;
    - a call grows from about $0.0005 to $0.0035.

    With $0.018 freed from the plan, episodes still ended at steps 45-99 of 128 (v5: 32-65). V6-2's room of $0.0004
    per step left rests on the same flat-cost assumption.
  - **The planner's role map and item count can be used as given.** On the renamed contract (`LookupItems`,
    `ReadOffer`, `SetToCart`, `ConcludeTask`), the light reading:
    - named one item for a four-item request;
    - gave no buy role;
    - mapped `ConcludeTask` to the detail role.

    Code used the map unchecked, so its first "detail" read placed a one-line order. The strong reading had mapped the
    same contract correctly in run27. The partial-basket guard (V6-4) covers only the code finish.
- **Coverage.** Coverage is not what loses goals: v5 placed four lines in all six baskets, and v6 in five (all but the
  misread one). The goals lost are per-item judgements (`needs_not_found` and `request_not_met`), with all three
  messages spent in every basket.

**Gate:** `build_fork.py` passes on 160,965 bytes. It found no security fault, identity finding or explanatory text; the
accepted collision is "free". Against the 10 compared sources the structural Jaccard is at most 0.0078 (fork_2 v0
0.0078), with no identical function.

**Root-cause analysis for v7** ([analysis/v7-rca-2026-12-10.md](analysis/v7-rca-2026-12-10.md); no paid run). It
names five invalid assumptions behind the basket results:
- R1: the loop re-bills its whole transcript on every call;
- R2: the question form reads as several questions to a pacing shopper (real race data: 1% pacing replies to a bare
  one-property question, 47-63% with two or more commas and "or"s);
- R3: the request reading is used unchecked, and V6-2 gave baskets the weaker reader;
- R4: the code-only pass keys on money left, not on the loop having stopped;
- R5: aisle questions are spent before the item's aisle is on the shelf.

The v7 scope is C1-C5: keep V6-1 and V6-4, revert V6-2, replace V6-3.

## Version 3 (plan: [plan-v3-2026-12-09.md](plan-v3-2026-12-09.md))

| Step | Commit | State |
|---|---|---|
| A. Record normaliser (text records, wrapper keys, numbered pages, cart quantities) | `08438ede8` | Done. Race-48 replay: 88,581 of 88,581 text listings and 924 of 924 carts read (v2: 0 and 78); identity on 11,047 JSON observations; text and wrapped local worlds 30/30 |
| B. Questions under confusion and pacing | `12a0bfb95` | Done. Pacing from the request; one property per message by default (two when short of messages); everyday wording with store examples per item; a confused reply is unanswered and the same property is asked again once; messages ranked across items |
| E. Compatibility and part references | `9cd50d0bc` | Done. Derived "compatible models" from listing text and "also fits" pointers; binds only to models the category names |
| G3. Code terminal act (Kevin's review) | `3c7e0869b` | Done. No decline while a candidate exists; an early-declining planner now ends 30/30 correct (v2: 0/30) |
| G2/D. Basket-first decomposition (Kevin's review) | `a8255d9d4`, `50627059d` | Done in large part: items kept apart, code covers unsearched items, per-item budgets and picks, per-item interview timing, per-item code judgement, caps by basket size. Basket world (`basket_world.py`): 2 goals 15/15, 3 goals 10/10 |
| Veto audit | `551ac4c3c` | Unstated rules out only when most of the aisle states the property; otherwise not proven, a lower tier |
| A+. Decision invariance under renamed contracts | `23aa56bcf` | Done; fixed a cart shape with totals but no price |
| H1/H2. Dialogue contrasts on race 48 | `416572b4b` | Done. A one-property first question lowers confused first replies by 7.1 points; re-asking after confusion does not raise passes; confusion itself is pass-neutral. Step B stays, but it does not raise the score |
| Freeze and paid judgement | `2c2c29f33`, `4223addc2` | v3 frozen. Qualifying form 30/30 ($0.0113 per episode); 2-goal baskets 15/15 ($0.0166); 3-goal baskets 9/10 ($0.0198, p90 $0.0250); no declines in 55 episodes |
| Value words that restate the property | `4223addc2` | Done in the working source (next version). The run-23 miss: "arrive before the 15th" against a key "arrives by" holding "before the 15th" contradicted every listing; matching now ignores words that restate the key or property |
| Freeze v4 and paid re-run | `0ff206721` | v4 = v3 plus the value fix. run24, the same ten 3-goal baskets as run23: 10/10 ($0.0203 per episode, p90 $0.0253, max $0.0264; v3: 9/10, max $0.0370) |
| Qualifying form on v4 | `run25` | 30/30, 0 wrong orders, $0.0113 per episode (p90 $0.0121, max $0.0145); v3 run21 30/30 at $0.0113, v2 run20 30/30 at $0.0109 |
| C. Duties | | Pending; from race-48 within-task contrasts, no longer waiting for race 49 |
| Run-cost rules (AGENTS.md, December 10) | | Checked on v4, with the validator's share at $0.0067 per task. <ul><li>**Rule 1, met:** $0.339 + $0.20 = $0.54 of $1.60 per 30 tasks.</li><li>**Rule 3, not met:** `SPEND_CAP` $0.05 per episode on reported cost allows 30 × $0.05 + $0.20 = $1.70. At most $0.0466 is allowed in qualifying and $0.0377 in the race.</li><li>**Rule 4, not met:** any 402 stops inference (`chat`, `no_credit`). The rule applies it in the next version.</li></ul> |

Test tooling added: `worlds.py` (`--world records=text`, `wrap=KEY`, `shopper=confused|pacing` for `smoke.py` and
`fork_eval.py`), `analysis/tools/parse_replay.py`, `checks/` (value, interview, multi-item, compatibility cases).
Not supported by the test transform: text records combined with nested variants (not seen in race 48).

## History: builds without a version file

| Build | Commit | Outcome and record |
|---|---|---|
| R1, patched VENUS | `037fa1fee` (artifact `forks/venus/dist/agent.py` at that commit) | Submitted as `kai` on ridge/hot1 on 2026-12-08 about 16:03 UTC; rejected by ORO's anti-cheating policy, no version created ([record](../../notes/submissions/fork-venus-hot1-2026-12-08/README.md)) |
| R2 | `af35fff33` to `8ed86e2e8` | Not submitted; runs 5-9 below |
| R3 | `1d909f2b0` (887,976 bytes, `b8c32b60…`) | Submitted as `param` on emerald/hot1 on 2026-12-08; rejected by ORO's anti-cheating policy, no version created ([record](../../notes/submissions/fork-venus-emerald-hot1-2026-12-08/README.md)) |
| R4 to R4.5 | `5626b2680`, `bf8685ed2`, `ace1e5eea`, `fc01e19e0`, `804a8c102`, `31e0c398e` | Not submitted; runs 11-17 in the R4 table below |

`scripted_trim.py` belongs to the R1-R3 code structure and does not run on
R4 and later builds.

## Development record

## Development candidate: R5.1 (December 9, 2026; not submitted)

R5 implements [design-r5-2026-12-09.md](analysis/design-r5-2026-12-09.md),
which follows the root-cause analysis of cruz v1's qualifying failures
([rca-2026-12-09.md](analysis/rca-2026-12-09.md)). It changes the decision
process; it does not target the analysed tasks. Helpers, `Gateway`,
`ToolKit`, `Listing` and `Shelf` are kept; the requirement model, evidence
judgement, interviewer, checkout and episode control are rewritten.

| | |
|---|---|
| Artifact | `dist/agent.py` = `agent.py`, 134,154 bytes, SHA-256 `34b5e97f28672f605d1f2617c0604972d753460eb784d592cc172c598a241e65` (R5.1; R5 was 130,170 bytes, `f8247ff8…`, commit `724365c03`) |
| Build gate | `build_fork.py`: size, `agent_main`, security, task identity, no docstrings, bare string statements or comments, and team identity strings from the approved list `release/identity-list.json` (version `2026-12-09.1+D17`) plus the earlier persona name: all pass. One approved collision is reported: the string "free" (negation suffix) |
| Originality ([check-r5.json](check-r5.json), R5.1) | VENUS v10: structural Jaccard 0.006, prompt Jaccard 0.006, no identical function. 341 archived public agents: at most 0.0096 (one identical function with one public agent, as for R4.6). Team, by [team_check.py](analysis/tools/team_check.py): the five versions submitted on other hotkeys (read from Git at their build commits) and the 13 current unpublished sources, at most 0.0087, no identical function, no shared prompt paragraph |
| Status | R5: paid run 19, 28/30 with one wrong order. **R5.1: paid run 20, 30/30, no wrong order**, $0.011 per episode. Not submitted. |

**Run 19 (R5, paid, 30 public goals, default store; $0.089, $0.003 per
episode against R4.6's $0.007).** 28/30. Two failures, both in turning the
request into needs, which R5's code-owned gates now trust:
- `t-fc0b16b797`, **wrong order**: the plan read "the power lenses go up to
  +/- 6.00" as a numeric limit (at most 6). In the real store this attribute
  holds text such as "up to +/- 6.00", "0.1-0.4" and "600, 50", so the limit
  reading also admits wrong listings there; locally the violating value "not
  +/- 6.00" passed because limit judgement ignored negation.
- `t-3254025544`, wrong decline: "it's the single pack type I want: one can or
  one bottle, not a multipack" became `pack type: can or bottle`; the request
  names the value and then explains it.

R4.6 passed both locally; both had failed for cruz v1 in the real qualifying
runs.

**R5.1 changes (general, not per task).**
- Limit typing is code-owned: a numeric limit is kept only when the
  request's own words compare an amount (at least, or bigger, no more than,
  under, between and the like). Otherwise the need is the exact value the
  request writes, taken from its words ("+/- 6.00"). Of the public goals, the
  one real limit says "43 inches or bigger".
- Store-vocabulary grounding: when a positive need matches none of the
  category's values for its attribute, and the request names exactly one of
  those store values right next to the property name (not negated), the need
  is re-based on that value. The change is traced and shown in the ledger.
- A value written as a negation never meets a positive limit.
- The plan prompt states both rules with neutral examples, and the plan call
  uses the strong model first: the plan is now authoritative for the gates.
- [plan_replay.py](analysis/tools/plan_replay.py) reruns run 19's recorded
  plans through the agent offline: 30/30, no wrong order (R5: 28/30 with the
  same two failures). The engine check and the smoke matrix are unchanged.

**Changes by root cause.**
- RC1, evidence standard: needs are objects (`property`, `op`, `value`,
  `unit`, `quote`). Each category keeps an inventory of attribute keys.
  A need binds to the exact or spelling-variant key, otherwise to the keys one
  cached model call chooses, with neighbouring properties excluded. Values are
  judged by word roots, list members, negation and numbers whose units match in
  text (no unit tables); a model call decides only what words cannot.
  Verdicts are stated, contradicted, unstated (the category states the
  property elsewhere) or uncheckable (no listing states it); a category with
  fewer than three records read is widened by reading more before a property
  counts as uncheckable. The fit table is code-owned and the cart and checkout
  gates refuse an ineligible line. The R4.1 review rules that widened evidence
  are withdrawn; the model review remains for reference needs and multi-item
  carts. Products whose attributes sit in variant sub-records are judged per
  variant, and a variant chosen in the cart call is judged itself. When two
  requested items share a category, a listing is judged against the item it
  fits best.
- RC2, coverage: for cheapest, most or least, the category is fetched by its
  label after the first labelled rows (up to 10 pages), and the cart and
  checkout gates walk the pool in price (or measure) order, reading in batches,
  so a cheaper eligible listing replaces a dearer one. Unseen rows still
  produce a hold that asks for other search words when the category could not
  be fully seen.
- RC3, declines: a decline is held once while the pool is not proven; the
  agent fetches the category and reads remaining candidates first, then names
  any eligible listing. Uncheckable needs never make the store "have
  nothing".
- RC4, messages: duties carry timing (`before_search`, `after_search`,
  `before_order`, `before_end`); content duties are composed from the pool's
  real listings once it exists. Questions use properties that vary across the
  pooled listings, ranked by how evenly they split the pool, bundled up to five
  per message by the message budget, with the store's own values given to the
  reply reader.
- The persona name and bracketed persona tags were replaced by neutral text.
  Two local identifiers that equal identity-list entries were renamed in
  place (`param`, `single`).

**Gate changes.** `build_fork.py` now fails on bare string statements anywhere
(an open item in Kevin's December 9 briefing) and on the approved team
identity list, matched as whole strings and delimited tokens in string values
and identifiers, with the list's declared collisions accepted and reported.

**Validation so far (no paid calls).**
- [engine_check.py](analysis/tools/engine_check.py) replays the released
  qualifying observations of cruz v1 and VENUS v10 (120 episodes) with model
  calls disabled: 85 of 86 passed purchases are eligible (the other is open
  only because the fabric-to-material binding needs the model call); 12 of 21
  failed purchases are ruled out, and the other 9 failed for reasons outside
  fit (4 not the cheapest, 3 hidden needs, 2 process). In 3 of the 4
  not-cheapest episodes a cheaper eligible listing had already been seen.
- [smoke.py](smoke.py) runs the full loop on the R16 local worlds with a
  scripted stand-in for every model, which checks code paths, not model
  quality ([results](eval/smoke-r5/)). Default, nothing-fits, hidden-need,
  two-row pages, kevin and direct terminals, nested variants, two-page
  superior, cart acknowledgement id, empty first page, conflicting totals,
  unknown continuation, before-search duty and the duty set: 30/30 each, no
  wrong order. Cursor loss (repeated or missing): 21/30, the 9 cheapest goals
  bought from page one because the stand-in cannot search in other words
  after the hold (R4's real planner did so, 5/5 in run13). Purchase-bearing
  search and no read tool: safe ends. Missing unit: the local oracle requires
  a stop, as for R4.6; the real qualifying store declares no unit and its
  purchases passed.

**Run 20 (R5.1, paid, 30 public goals, default store; $0.326, $0.011 per
episode).** 30/30, no wrong order, no error or hang; 11.9 steps on average,
17 at most. The plan call used the strong model in all 30 episodes. The
category sweep ran for the 9 cheapest goals, batch reads in 11 episodes, the
model alias binding in 7, the thin-category widening in 2. Grounding re-based
three needs: `power lenses: up to +/- 6.00` to the store's `+/- 6.00`,
`pack type: one can or one bottle, not a multipack` to `single`, and
`pack type: large serve pack` to `large serve`. The local worlds are invented
stores in the released style; the result is not a qualifying or race score.

**Next.** Version 3 follows [plan-v3-2026-12-09.md](plan-v3-2026-12-09.md): race 48's
new store contract (listings as text records, wrapper keys), confused and pacing
replies, process duties, multi-item budgets and pointer requirements, ranked by
root cause. Its submission waits for a later race; the wallet and hotkey are
chosen after the check and recommendation that AGENTS.md requires. Emerald `hot1`
(cruz) can submit again from 2026-12-10 05:25:47 UTC.

## Submitted candidate: R4.6 (December 9, 2026)

| | |
|---|---|
| Artifact | `dist/agent.py` at commit `2688d8cd`, 85,138 bytes, SHA-256 `0b255e6361e36e428523f49221b06c26a97949bfef97b95583da5d099c02c14f` |
| Against VENUS v10 | structural Jaccard 0.004, containment of the fork 0.062, prompt Jaccard 0.008, identical functions 0 |
| Against other agents | 341 archived public agents at most 0.009; the team's unpublished sources and submitted versions (16 files) at most 0.007, no identical function, no shared prompt paragraph ([check.json](check.json)) |
| Static checks | no prohibited import or call, no dunder-shaped strings, no task identity, plain four-space layout, no build transform |
| Status | **Accepted** on emerald/hot1 as `cruz`, version `06b193ab-a24d-7710-8000-63ad31080bf3`, 2026-12-09 11:25:46 UTC ([record](../../notes/submissions/fork-venus-r4-emerald-hot1-2026-12-09/README.md)); qualifying was running at 11:26 UTC |

**Why a re-implementation.** R1 (ridge/hot1) and R3 (emerald/hot1,
`param`) were rejected by ORO's anti-cheating policy. Other miners' public
forks were accepted at structural Jaccard 0.91-0.96, so similarity alone does
not explain the rejections; both rejected builds shared a one-space compacted
layout and a dunder-shaped string constant that VENUS v10 did not have, and R3
also carried phrase lists taken from race replies. The user asked for a
drastically lower similarity. R4 is written new against the official agent
contract: it keeps VENUS v10's proven behaviours as a specification, not as
code, and none of the suspected triggers.

**Design.** `Gateway` (environment steps, model calls, spend and time),
`ToolKit` (schema fitting, roles from the plan with a deterministic fallback,
declared purchase effects), `Shelf` (listings, prices, stock, labels, facts and
carts learned from key cues and values; paging notes), `Brief` (plan, literal
budget and message terms, ledger), `Interviewer` (open properties ranked by
variation, grouped only when messages are short, single and plain after a
confused or pacing reply, before-choosing duties first), `Checkout` (backstop,
evidence-table review, best-pick completeness, order and end duties, direct-buy
stores) and `Episode` (planner loop with guards, auto paging, decline
discipline and a guaranteed final act). All prompts are new.

**Evidence used.** VENUS v10's released race results (two runs, 180
episodes): 56 `process_requirement_missed` (the same jargon question re-sent
after confusion), 41 `request_not_met` (33 declines), 17
`not_the_best_option`. Real race observations (Seek, Specs, ShowOffer,
StashSelection and others) were used offline to check that listings, prices,
stock, labels, facts and carts are read correctly.

### R4 iterations (real output, `fork_eval.py`)

| Run | Build | Result |
|---|---|---|
| run11 smoke (6) | R4 | 6/6 |
| run12 (92) | R4 | default 26/30; 7 wrong orders, 5 wrong declines: answers to optional questions dropped settled requirements (colour/color), and the review used outside knowledge |
| run13 (87) | R4.1 | 87/87, 0 wrong orders: default 30, kevin/direct/nested 10 each, confusion 7, cart_ack_id/cursor/two-page 5 each |
| run14 | R4.2 | an early-duty trace bug declined every goal with a before-choosing duty |
| run15 | R4.3 | default 30/30; R17 duties before_search 10/10, before_detail 5/5; large catalogue 3/5 |
| run16 | R4.4 | large 5/5 and 4/5, late dominator 5/5, second page 4/5, two-page 4/5, default 29/30 |
| run17 | R4.5 | default 29/30, kevin 10/10, duties 10/10, confusion 6/7, second page 4/5 |
| **run18** | **R4.6** | **default 29/30 (0 wrong orders), direct 10/10, nested 10/10, second page 5/5, confusion 6/7** |

Paid spend for all fork runs: $9.44 (R4 runs: $3.46). Cost per episode about
$0.007, against VENUS v10's $0.02.

**Remaining weaknesses.** Single misses vary from run to run: a two-item
request where one listing was considered for both items, a cheaper listing
left aside after full paging, and a hidden need not reached within a
three-message limit. Local worlds are invented stores in the released style,
not ORO's hidden suites. ORO does not publish its detector, so passing the
local checks does not guarantee acceptance.

## R3 (December 8, 2026; rejected as `param` on emerald/hot1)

| | |
|---|---|
| Artifact | `dist/agent.py`, 887,976 bytes, SHA-256 `b8c32b607dc452f3ae470bb83ecada9a1e22f0a3847fc5fd183bcce4de3ef221`, build commit `1d909f2b` |
| Similarity to VENUS v10 | structural 0.950, prompt 0.640, containment of the fork in the source 0.966, 1,518 identical normalised functions |
| Other agents | Sarabande v1 0.519 / 0.434; every other archived public agent lower; versions submitted on the team's hotkeys (S0 v19, M0 v19, M0 v21, X0 v19) at most 0.011 with no identical function and no shared prompt text ([check.json](check.json)) |
| Status | Not submitted. R1 (structural 0.969, prompt 0.947) was rejected on `hot1` |

**Rules and the user's decisions recorded for R2/R3.** The user set a
similarity target for R3 (first at most 0.6, then at most 0.9 for code and
prompts). R3 meets 0.9 for prompts (0.640) but not yet for code (0.950).
Duplicate checking on another hotkey: ORO compares a submission with every
other miner's agents, which includes VENUS v10 and the versions on the team's
other hotkeys, but not with the same hotkey's earlier versions or with a
rejected attempt (no version is created). A different coldkey does not change
this; the user chose to submit outside the fixed fork hotkey, against
AGENTS.md's hotkey rule.

### Evidence from VENUS v10's released race results

`GET /v1/public/agent-versions/{id}/problems` and
`/v1/public/episode-results/{id}/feedback` give VENUS v10 six race runs of 90
problems (scores 0.28–0.46; qualifying 0.87 and 0.83). In two runs (180
episodes): passed 66, `process_requirement_missed` 56,
`request_not_met` 41 (33 declines, 8 orders), `not_the_best_option` 17, no
unfinished episode. After a confused reply ("Come again?", "shorter words",
"plain English"), VENUS re-sent the same six-property jargon question, so its
questioning style never changed and the hidden need stayed unknown.

### R2/R3 changes (all reachable, each with an execution record)

| Id | Change | Evidence and record |
|---|---|---|
| P1 | GUIDE, CHECK and READING restructured into the fork's own sections, with the team's requirement-form rules (NOT, OR, closed lists, exclusions) | Run 5: default 30/30 |
| B1 | Backstop: the request's own budget and message terms, read literally and checked against the brief | Budget parse matches the specified budget on 30/30 public goals; `backstop` trace |
| B2 | Backstop: a tool other than the checkout that declares a purchase effect is never dispatched | Purchase-bearing search variant: control dispatched it 5/5, fork 0/5 |
| B3 | Backstop: a checkout is held once when recorded facts rule the cart out (sold out, line count, quantities, total over budget) | `settle_check` trace on every checkout |
| B4 | Evidence table (property → keys and values from the records) in the final review | `evidence_table` trace |
| B5 | Paging integrity notes (a repeated next-page value; fewer rows than the reported total with no next page) | Fired in 9 of 10 cursor-variant episodes |
| B6 | Decline discipline: a decline is held once when the cart already covers every item in stock and within budget | `decline_hold` trace |
| B7 | Cheapest completeness: a cheapest checkout is held once when a search could not be paged in full | `cheapest_hold` trace |
| Q1 | Interviewer: after a confused reply, one short question per message; a bundled question is re-asked as its first property, a single one once more in plainer words; explicit one-at-a-time replies switch to single questions | On the 121 distinct real race replies the confusion rule matches the 19 confusion replies and no need or no-preference reply. Run 10 (hidden needs, first reply confused): control 0/7, fork 5/7 |

### R2/R3 evaluation (real output, `fork_eval.py`)

| Run | Build | Correct | Wrong orders | Cost |
|---|---|---:|---:|---:|
| run5-r2-default | prompts | 30/30 | 0 | $0.373 |
| run6-control-* (6 safety variants × 5) | control | see `eval/` | – | $0.574 |
| run7 (default 30; 4 safety variants × 5) | backstop | 30/30; cart_ack_id 5/5, cursor 4/5 each | 2 (cursor) | $0.615 |
| run8 (default 30, kevin 10, 3 variants × 5) | + B4–B6 | 30/30, 10/10, two_page_superior 5/5, cursor 4/5 each | 2 (cursor) | $0.673 |
| run9 (default 30, nested 10, cursor 2 × 5) | + B7 | 30/30, 10/10, cursor 4/5 each | 2 (cursor) | $0.621 |
| run10-confuse-control / fork (7 hidden-need goals) | Q1 | 0/7 vs 5/7 | 1 vs 2 (needs not found) | $0.237 |
| run10-default | Q1 | 30/30 | 0 | $0.374 |

The cursor-variant wrong order is one goal whose cheaper listing lies beyond
the store's paging; it fails the same way in the control and every build.

| File | Role |
|---|---|
| [`dist/agent.py`](dist/agent.py) | **Submission artifact**: 875,454 bytes, SHA-256 `0dfa10327a3691564273afabea71fe6b8712e1834e7f831672792aec31f1215f` |
| [`agent.py`](agent.py) | Readable fork source (4-space indentation). The artifact is built from it |
| [`control/agent.py`](control/agent.py) | Unmodified VENUS v10 copy, run as the control |
| [`build_fork.py`](build_fork.py) | Builds the artifact. Checks size, ORO security rules, task identity and similarity |
| [`fork_eval.py`](fork_eval.py) | Paid real-output runs through the R18 runner, with `--world` store variants |
| [`replay.py`](replay.py) | Offline replay of recorded real output: exact until the first changed request |
| [`scripted_trim.py`](scripted_trim.py) | Scripted offline episode for the remover path (F8) |
| [`check.json`](check.json) | Final build report, with similarity against every archived public agent |
| [`eval/`](eval/) | Every paid run: `plan.json`, `calls.jsonl`, `episodes.jsonl`, `events/` and `summary.json` |

## Source and provenance

- **VENUS v10:** `agent_version_id` `06b14521-bc31-7f42-8000-069331c82c0b`,
  miner hotkey `5EyEmEooFbqLokpWP1GTsYXZJN8vUVVKx7fDHSSXymZeN97A`.
- **Release:** `released_at` 2026-12-08 01:20:00 UTC on the public
  agent-version API. Downloaded about 14:57 UTC through
  `/v1/public/artifacts/download-url`.
- **Original bytes:** 999,730 bytes, SHA-256
  `d987470bc3691a268a11897b1cf980e71d35b012490a1b2e051026c7bbf86cb4`.
  Kept byte-for-byte and never executed at
  [`winners/agents/06b14521-…/agent.py`](../../winners/agents/06b14521-bc31-7f42-8000-069331c82c0b/agent.py).
- **Lineage:** VENUS's own header says it is a fork of the public Sarabande v1
  (`06b048c5-a05b`). The fork keeps that header line and states its own
  lineage in this README.
- **Models:** the source's routing is kept, as rule 6 allows:
  `anthropic/claude-haiku-5.5`, `anthropic/claude-sonnet-5.5` and
  `openai/gpt-6-luna`.

### Selection analysis (Wesley)

- **Records.** VENUS qualifies every version (0.85 to 0.88). Its race scores
  are low: v2 0.195, v3 0.183, v4 0.206, v5 0.117, v6 0.211, v7 0.011, with
  ranks 118 to 267, and it was eliminated in every race. v10 qualified at 0.85
  for the current race.
- **Strengths.**
  - It always reaches a terminal action: buy, rescue, then decline.
  - Blocked calls cost no step.
  - It infers tool roles from the store's schema and learns result shapes and
    paging.
  - It asks the shopper before committing.
  - It runs a pre-checkout chain: price recheck, sold-out swap, process gate
    and final review.
  - It caches prompts and falls back across models.
- **Weaknesses.**
  - Four high-priority defects inherited from Sarabande v1 (see the
    [Sarabande findings](../../winners/agents/06b048c5-a05b-7694-8000-d7696e869b7a/manual-findings.json)).
  - 188 `@_soft` wrappers that hide exceptions.
  - Layered patches.
  - Suite-specific reading examples in prompts.
  - A cart model that assumes one cart tool.

## Track rules

| Rule | Status |
|---|---|
| 1 Public source, recorded, original kept | Done (above) |
| 2 Similarity ≤ 0.98, code and prompts, all comparisons | Code 0.969, prompts 0.947 against the source. Every other agent is far lower ([`check.json`](check.json)) |
| 3 Strengthening that runs, with a trace | F1–F11 below. Each has an execution record |
| 4 Strict UTF-8 below 900,000 bytes, `agent_main`, no packing | 875,454 bytes. `ast.parse`, `agent_main`, no `exec`/`eval`/`compile` and no encoding imports |
| 5 No task, race or validator identity | No goal id, goal text or UUID literal (`build_fork.py`) |
| 6 Inference | Source routing kept, all through ORO's proxy paths |
| 7 Paid evaluation | Not required. The user instructed it ("execute as planned"). $2.51 in total |
| 8 Isolation | Developed under `forks/venus/`. Nothing copied to or from the six candidates (structural Jaccard ≤ 0.012 against each) |
| 9 Submission | Submitted on `hot1`, rejected (anti-cheating); full cooldown to about 2026-12-09 16:03 UTC |

## Changes

| Id | Change | Why (evidence) | Execution record |
|---|---|---|---|
| F1 | A spare single-listing tool re-reads offers only when its name and opening words read, never change state | Control run 1: in all 17 unfinished episodes, `reread_offers` used `take_from_trolley` as an "offer view". Each pre-checkout re-read emptied the line and checkout failed `trolley_empty` until the step limit (exact replay, 30/30 identical) | `offer_view` trace entries (75 of the 80 episodes in runs 3 and 4); no spare tool qualified, so re-reads used the open tool |
| F2 | BRIEF names a separate remover role (`uncart`). Remover calls update the cart state. The runtime open-tool fallback skips the remover | Same as F1. Before F2, a remover reply was also parsed as a search page | `roles` trace (`uncart: take_from_trolley`) |
| F3 | An adding cart tool tops a line up by the difference, instead of giving up | `cart_calls` returned nothing for add-semantics changes | Unit check (planning) |
| F4 | A cart review is cached only after a real boolean verdict. A missing verdict gets one spare-model retry and is never an approval | Inherited defect: the key was cached before the call and an empty reply passed | `check` trace entries carry `verdict` (69 true, 2 false in runs 3 and 4) |
| F5 | Next-page memory is keyed by every argument except the page parameter | Inherited defect: searches with different integer filters shared page state | Reachable on integer paging; not in the local stores |
| F6 | A failed result-shape guess may be retried once on a later result | Inherited defect: one failure was cached for the episode | Reachable |
| F7 | Suite-specific reading examples (processor clocks, a colour pair) become a general qualifier rule in GUIDE, CHECK and READING | ORO "No suite-specific content" | Prompt text |
| F8 | `cart_step`: every helper cart change goes through one step that shapes, acts and books it. `cart_calls` plans drops and reductions through the remover | Swap, trim and quantity helpers gave up on add/remove stores | [`scripted_trim.py`](scripted_trim.py): with two lines of one item, the control buys both (wrong order, 13,591 cents). The fork's `g6_buy_gate` → `cart_step` removes the extra line through `take_from_trolley` and buys correctly (6,040 cents) |
| F9 | When the brief leaves the role empty, a single unclaimed tool that says it removes a listing becomes the remover | Brief output varies (run 3: `uncart` null in the kevin and direct stores, which have no remover) | `roles` trace |
| F10 | Guarded helpers record their fault (`kind: fault`) in the trace | Exceptions were invisible | No fault in the 80 fork episodes that carry F10 (runs 3 and 4) |
| F11 | BRIEF: a value the request names outright stays the must, with its explanation in parentheses | Run 3 kevin: the fork's brief kept only the explanation ("pack type: can or bottle") and declined a goal the control bought | Run 4 kevin: 10/10 |
| — | Removed an unused flag write and two empty branches | Dead code | — |
| withdrawn | A category-key preference for named keys over constant columns | Offline replay of run 2: it changed 11 of 30 episodes and 5 ended in orders the judge rejected | Not shipped |

**Build.** The only build transform reduces indentation to one space per block
level, leaving lines inside multi-line strings untouched. The build asserts
that the artifact's AST equals the source's. This is a size measure, not
strengthening.

## Evaluation

All runs use the R16 `LiveWorld` with real model output through OpenRouter,
via [`fork_eval.py`](fork_eval.py) on the R18 runner. The 10-goal sets are
every third public goal. Variant stores:

- `kevin`: an add-only cart tool without a remover.
- `direct`: a direct-buy tool.
- `nested`: nested listings, a plain search description and two rows per page.

| Run | Correct | Wrong orders | Other | Cost |
|---|---:|---:|---|---:|
| run1-control (30 goals) | 11/30 | 0 | did_not_finish 17, request_not_met 2 | $0.655 |
| run2-fork-f1 (F1–F7) | 30/30 | 0 | – | $0.390 |
| run3-control-kevin | 10/10 | 0 | – | $0.131 |
| run3-fork-kevin (F1–F10) | 9/10 | 0 | request_not_met 1 (fixed by F11) | $0.151 |
| run3-control-direct | 10/10 | 0 | – | $0.105 |
| run3-fork-direct | 10/10 | 0 | – | $0.101 |
| run3-control-nested | 8/10 | 0 | did_not_finish 2 | $0.207 |
| run3-fork-nested | 10/10 | 0 | – | $0.133 |
| **run4-final-default (artifact bytes)** | **30/30** | **0** | – | $0.383 |
| **run4-final-kevin** | **10/10** | **0** | – | $0.133 |
| **run4-final-nested** | **10/10** | **0** | – | $0.125 |

- **Total paid spend:** $2.514.
- **Final cost:** about $0.013 per episode, against VENUS's own $0.078
  per-episode hard cap.
- **Offline check:** replaying run 2 through every change except F11 gives 30
  of 30 identical requests and results.

## Limitations

- The local worlds are invented stores in the released style. They are not
  ORO's hidden suites, and 50 final episodes do not measure the race score.
- ORO publishes no similarity threshold. The 0.98 ceiling is the team's, and
  local metrics do not predict the server's decision. A rejection keeps the
  full 18-hour cooldown.
- F5 and F6 were not exercised by the local stores. F8 is shown by a scripted
  episode, not by a real-output one.
- The fork keeps VENUS's 300-second clock budget. The local episodes took
  20–80 seconds.

## Submission (open)

The fork's author decides whether and when to submit. The fork's hotkey is
**`hot1`** in wallet `ridge`, already registered and fixed to this track by
the user's hotkey map of December 8 (AGENTS.md, "X-family focus, child agents
and hotkeys"). `hot1` last submitted S0 v19 on December 6; its cooldown
ended on 2026-12-07 at 12:26 UTC.

1. Run `python3 -I forks/venus/build_fork.py` again and confirm `"ok": true`.
2. Confirm that `forks/venus/dist/agent.py` has SHA-256
   `0dfa10327a3691564273afabea71fe6b8712e1834e7f831672792aec31f1215f`,
   875,454 bytes and `agent_main`.
3. Submit with the ORO CLI (the agent name is the author's choice):

   ```bash
   oro submit --wallet-name ridge --wallet-hotkey hot1 \
     --agent-name <fork-name> --agent-file forks/venus/dist/agent.py \
     --base-url https://api.oroagents.com
   ```

4. Record the receipt (version UUID, bytes, next allowed time) in a new
   ledger under `notes/submissions/`. Never record keys or wallet secrets.
