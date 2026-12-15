# Review of the fork_2 v22 plan draft (Anthony's builder session)

**Reviewer.** Wesley's Claude session, December 15, 2026 (finished 18:25 UTC).
**Reviewed.** [`forks/fork_2/update-plan-agent-v22-2026-12-15.md`](../../forks/fork_2/update-plan-agent-v22-2026-12-15.md),
the draft committed in `59442ee73`, with its inputs: the [v21 review assessment](../review-fork2-v21-wesley-2026-12-15/assessment-anthony.md),
[Kevin's Codex review of v21](../review-fork2-v21-codex-2026-12-15/review-Codex.md), my
[v21 review](../review-fork2-v21-wesley-2026-12-15/review_AnthonyClaude.md) and the
[early-decline analysis](../../forks/fork_2/analysis/early-decline/early-decline-root-cause-2026-12-15.md).

**How to read this.** Statements are marked **MEASURED** or **INFERRED**. The figures I computed come, read only,
from race bodies and recorded replica runs already on this machine; their scripts and outputs are in this folder.
Other figures are quoted from the records named beside them. I made no paid call and no request to any outside
service, and I changed nothing under `forks/`, in `AGENTS.md` or in another session's folder. A context-free reader
checked a first draft against its sources; its corrections are in this text.

## 0. The verdict in brief

**The plan's diagnosis is right, and so are its three new principles.** The defects of v21 it lists are the
reviews' findings, and its line numbers in `agent_v21.py` are correct. The principles are the right lessons:
- readers not fitted to race templates;
- hard state only from the store's evidence;
- one purchase decision per action.

**But the plan fixes its scope before the question that should set it, and the record already answers much of that
question.** The plan expects no race gain from v22 ("Any gain would come from what R7 finds") and yet puts R7 after
the instrument phase.

| | Finding | What it asks of the plan |
|---|---|---|
| **Y1** | **Where `train` loses passes is measurable now, and it is not where v22 works.** Over races 50-54, `train` passed 62 runs fewer than the mean of each race's five best agents. On the tasks they passed, it lost 102 passes: process misses on orders 47, declines 26, wrong orders 25. It won 40 back on tasks they failed. v22's changes act on events `train` met in a few percent of its runs at most, mostly in the end path | run R7 (and R8) first, and set v22's scope from them |
| **Y2** | **Principle 2 works without a word reader, and the words cannot be trusted with what the plan reads from them.** After a stock message, a later re-read showed the line unavailable in 162 of 175 cases; after any other message, in none of 413. Price wordings do not carry the direction: in race 51 even "asks more money", "marked higher" and "crept upward" came with a lower price, 10 times of 10 | R′: re-read the store first; words only for a budget figure |
| **Y3** | **Two contradictions.** Principle 2 forbids a word reading to set a cap, but decision 7.3 counts "a stated limit read by R′" as a known cap, and no store data ever confirms a stated limit. And P checks an approval "delivered and positive", while R2 measured that a positive reader blocks 38 of 56 passing race orders | resolve both before phase X |
| **Y4** | **P makes every reader error final on the main route, for little to catch.** v21's holds on the model's checkout lapse after two; P never lapses. In 17,936 recorded orders, fork_2 never paid above its own reading of the request's budget | only store evidence and the request's own figures may block; readings advise |
| **Y5** | **M is safe only with one reading of "observed rate", and nothing measured asks for it.** At the loop's highest rate so far, V1's call would have been priced above its bill; at a rate with the cached share in it, at a third to a quarter of it | name the rate; keep F′'s uncached fallback; wait for a defect |
| **Y6** | **The held-out bar is held out in name only.** Races 52-54's refusal texts are in the repository, and R3's own word lists misread races 49 and 50 | race 55 and later as the binding test; labels made by reading |
| **Y7** | **Races 49 and 50 were left out of R3**, and with them a race whose store refused 30% of the runs that checked out | I20's rates from races 49-54 |
| **Y8** | **Every race refusal but one came on a one-line cart** (2,225 of 2,226 in races 49-54). The six-goal event cells, and P1 as drafted (`K6` only), test a shape the races never served | P1 and I20 on one-item carts |

**My recommendation** (section 4): approve phase R now and run it first. Decide v22's scope after it. If the
consolidation stays, keep it small: P with evidence-only blocking, R′ as store re-read first, L. Hold M, W, V and the
paid phases until R7 and R8 show they reach races, and run any event cells on one-item carts.

## 1. What I did

| Check | With what |
|---|---|
| The plan's references | its line numbers in `agent_v21.py`; its figures against the reviews, the assessment and the early-decline record; the ledger |
| Where `train` loses passes (Y1) | race bodies of races 50-54, the builder's v21 replay folders: failure categories by agent ([`loss_categories.py`](scripts/loss_categories.py)); `train`'s runs paired with the best five's and the source's on the same tasks ([`gap_pairs.py`](scripts/gap_pairs.py)); its declines paired the same way ([`decline_pairs.py`](scripts/decline_pairs.py)) |
| Store evidence after a refused checkout (Y2) | every refused checkout of races 51-54, later reads of the line parsed by v20's `absorb` (no refusal reader) ([`stock_reread.py`](scripts/stock_reread.py)); each price wording against the price on the next read ([`price_words.py`](scripts/price_words.py), raw fields in [`price_check.py`](scripts/price_check.py)); what the runs did next ([`price_outcomes.py`](scripts/price_outcomes.py)) |
| Decision 7.3's premise (Y4) | 31,349 recorded replica episodes with a budget the agent read and an order, attributed to their agent by each run's plan ([`budget_premise.py`](scripts/budget_premise.py)) |
| M against V1 (Y5) | V1's call and the 21 loop calls before it, from v20's logged run ([`m_estimate.py`](scripts/m_estimate.py)) |
| The held-out split and the races' refusal shape (Y6-Y8) | refused checkouts, distinct messages and cart lines per race, 49-54 ([`refusal_split.py`](scripts/refusal_split.py)); races 49 and 50 read with R3's own ground reader ([`refusals_49_50.py`](scripts/refusals_49_50.py)) |

## 2. The plan's references: checked

| What | Result (MEASURED) |
|---|---|
| Line numbers in `agent_v21.py` (the five buy routes, `over_stated_limit`, `buy_holds`, `checkout_refused`, the refused-total exclusion, `planned_fits`, `_cart_refused`, `reply_holds`' condition, `call_guess`, the starved state) | all correct |
| The defects' witnesses and counts (Codex 1-5, Wesley X1-X4 and X7, R6's 53 signals in 46 runs) | as in the reviews and the approved corrections |
| The ledger | $40.0311 of $43: v21's $37.3573 and $2.6738 since, the early-decline test ($2.67 in its record) |
| Codex 2's "116 of 198 compound budget-decrease messages led to an over-limit purchase" | quoted without its caveat. Codex put each race message into a synthetic basket where every option exceeds the new limit, and wrote that "the figures cannot estimate a v21 race failure rate". In races 51-54, 365 of 397 budget figures left the cart within them ([v21 review's out](../review-fork2-v21-wesley-2026-12-15/out/budget_figures.out)) |

## 3. Findings

### Y1. Where `train` loses passes, sized from race bodies

**The measure.** For every run of `train` in races 50-54, the five agents with the most passes in that race ran the
same task twice each. Their pass rate there is what an agent like them would score on it. Summed over `train`'s failed
runs, that gives what it lost where they passed; summed over its passes, what it won where they failed
([out](out/gap_pairs.out)).

| Against | Lost where they passed | Won where they failed | Net (the pass gap) |
|---|---|---|---|
| The best five (an upper bound: they are chosen by their passes) | 102.0 | 39.8 | **−62.2** |
| The source, `sasu_v8` ([out](out/gap_pairs_source.out)) | 76.0 | 45.0 | **−31.0** |

**The passes lost on tasks they passed,** by how `train`'s run ended and the grader's category (MEASURED):

| Loss | Against the best five | Against the source | Race 54 alone (v18), against the best five ([out](out/gap_pairs_53_54.out)) |
|---|---|---|---|
| Ordered; `process_requirement_missed` | **47.0** | **37.0** | 2.7 |
| Declined; `request_not_met` | **26.4** | 16.5 | 4.8 |
| Ordered; `not_the_best_option` | 12.5 | 7.5 | 0.9 |
| Ordered; `request_not_met` | 12.3 | 11.0 | 3.8 |
| Other (`needs_not_found`, `did_not_finish`) | 3.8 | 4.0 | 0 |

**What it says** (INFERRED):
- **Gross and net differ.** Counted without pairing ([out](out/loss_categories_by_ending.out)), `train`'s process
  misses on orders are level with the best five's (+0.8 runs over five races). It misses process steps on other tasks
  than they do. Its extra declines are +54.8, mostly on tasks no one passed. So the net gap looks like declines, while
  the passes within reach are spread over process misses, declines and wrong orders.
- **The declines.** Of `train`'s 257 declines that the grader called `request_not_met`, 183 were on tasks no agent
  passed ([out](out/decline_pairs.out)). On the rest the best five would have passed 26.4:
  - 17.1 of them late (70% or more of the step limit used);
  - 9.3 early, about two a race on tasks of every size.

  The early-decline analysis, on tasks of three items and more, put its subject at "about one pass a race at most".
- **By race the order changes.**
  - Over races 50-54 together the process misses are the largest loss.
  - In race 53, declines were larger (9.9 against 8.3).
  - In race 54 (v18) the three are of a size: 4.8, 4.7 and 2.7.
  - The races were run by different versions (v0, v8, v13, v17, v18); only race 54 describes the current line.

**v22's changes against this** (MEASURED from the outputs named, and the plan's own records):

| Change | Its race reach |
|---|---|
| R′ | in races 51-54 `train` met 70 refused checkouts in 720 runs. v21 misfiled 3 outright, and filed 20 as price, which refuses the found basket in the end path ([out](out/price_outcomes.out)) |
| P (stated limits) | refusals with a figure below the cart: 32 of 1,458 race refusals, `train` 1. After a budget message, orders over the stated figure failed 5 times of 5 and declines 3 times of 3 (my v21 review, X2) |
| P (the request's budget) | nothing to catch on the replica (Y4) |
| W | 53 failure signals in 46 race runs of 21,060 (races 49-54) |
| V | no refusal in the 185 race approval replies |
| L | none: at most 7 lines in any race order |
| M | no measured defect (Y5) |

So v22 as drafted works where the race loses well under one pass a race (INFERRED); the plan says as much. The
consequence I draw is the order: R7 should come before phase I, because its answer decides whether phase I's
instruments (the route harness, the refusal and approval corpora, the mixed replica variant) are the right ones to
build.

### Y2. The store's own data answers what the words cannot

**MEASURED** ([out](out/stock_reread.out)). Every refused checkout in races 51-54 (all but one held a single line,
Y8). Where the run read that line again later, the reads were parsed by v20's `absorb` (no refusal reader, so no word
reading enters):

| R3's ground of the refusal's messages | Refusals | Line read again | Shown unavailable by the store's data | Price on the re-read |
|---|---|---|---|---|
| Stock, alone or with another ground | 710 | 175 | **162** | the same (higher in 17, where a price message came too) |
| Price, without stock: race 51 | 72 | 48 | 0 | **lower in 48** |
| Price, without stock: race 52 | 44 | 16 | 0 | **lower in 16** |
| Price, without stock: race 53 | 55 | 39 | 0 | **higher in 39** |
| Price, without stock: race 54 | 46 | 46 | 0 | **higher in 46** |
| Race 53's "… gone and got cheaper …" (R3 and v21: stock) | 19 | 15 | **0** | lower in 15 |
| Every other ground (drop, budget, "other") | 511 | 249 | 0 | the same |

**What it shows.**
- **A sold-out mark from the store gave no false mark.** After any message without a stock-out, a re-read showed the
  line unavailable in none of 413 cases. After a stock-out it showed it in 162 of 175 (93%); the other 13 did not show
  it. Only 175 of the 710 stock refusals were followed by a re-read at all, so the agent would have to make one, a
  step. A re-read would also have kept v21 from marking race 53's price fall as a stock-out (X1).
- **The words cannot be trusted with a price change's direction** ([out](out/price_words.out); the raw fields in
  [out](out/price_check.out)):
  - races 51 and 52 used vague wordings ("marked differently now", "is not the same as it was"), and the price had
    fallen;
  - in race 51 the wordings that say it rose ("asks more money", "marked higher than before", "crept upward") came
    with a lower price too, 10 times of 10;
  - in races 53 and 54 every message said it rose, and it had.

  The plan's "a price rise re-reads prices" presumes a reader can tell a rise from the words. Race 51 shows it cannot.
- **What passed after a price message differed by race** ([out](out/price_outcomes.out)):

| Race | Ordered the same cart again | Ordered another cart | Declined, or no order |
|---|---|---|---|
| 51 (the price had fallen) | **26 passed**, 39 failed | 0 passed, 4 failed | 3 failed |
| 52 (with a budget and a drop message) | 9 failed | 12 passed, 23 failed | 0 |
| 53 (the price had risen) | 36 failed | 3 failed | 17 failed |
| 54 (the price had risen) | **33 passed**, 1 failed | 12 passed | 0 |

  - **v21's price ground refuses the found basket and anything at or above its total.** In races 51 and 54 that basket
    passed 59 times, and in race 54 another cart passed too.
  - No rule read from the words fits all four races; the new price against the budget is what a rule can use.

**The direction I propose for R′** (INFERRED from the above):
1. After a refused checkout, re-read the cart's lines before deciding.
2. Take stock and price from the re-read, never from the wording.
3. Order the found basket again when the re-read shows it available and within the budget, and look for another
   when it does not.
4. Read words only for a stated budget figure, the one thing the store does not show.

This is smaller than a structural parser of shopper messages, and it is not tied to any race's templates. It costs a
read, a step, in the runs that meet a refusal: 9% of race runs (1,458 of 16,200 in races 51-54).

### Y3. Two contradictions to resolve before phase X

**(a) Principle 2 against decision 7.3.**
- **The conflict.** Principle 2 says a reading of the shopper's words may not "set a cap" without the store's data
  agreeing. Decision 7.3 counts "a stated limit read by R′ with no conflicting reading" as a known cap.
- **The store never agrees.** No race store confirms a stated limit: the race accepts the second checkout over it. In
  race 52, 5 runs paid over a stated figure and the store took all five orders; all five failed.
- **The choice for the user.** Either the shopper's stated figure counts as evidence (a named exception to principle
  2), or stated limits stay advisory. The race data cannot settle which is better: after a budget message, orders over
  the stated figure and declines both failed (my v21 review, X2).

**(b) P's approval condition against R2.**
- **The conflict.** P checks "a required approval, delivered and positive". The builder's R2 measured that race
  shoppers do not say yes: a positive reader blocks 38 of the 56 passing race orders that followed an approval reply.
  That is why the user approved `veto2` (v20's reading, "go unless a veto is seen", with its gaps closed).
- **What P must use:** `veto2`'s reading (delivered, and no veto), not "positive". Written as it stands, P would block
  most approval tasks in races.

### Y4. P makes a reader's error final on the main route, for little to catch

**Why it matters.** In v21 the stated limit and other line faults hold the model's checkout at most twice, and then
lapse. P never lapses, so on the main route (the model's own checkout, which ends most episodes) an input that is
wrong blocks the order for the rest of the episode.
- **The inputs from words:** approval replies (my v21 review, X4: 24 distinct race replies that `veto2` reads as a
  hold) and stated limits.
- **What they become:** a misreading turns into a lost order wherever P acts.

**Decision 7.3's premise, tested** (MEASURED, [out](out/budget_premise.out)). 31,349 recorded replica episodes with a
budget the agent read and an order, attributed to their agent by each run's `plan.json`:

| Agent | Kind | Orders | Above the total budget the agent read | Of those, judged correct |
|---|---|---|---|---|
| fork_2 (its versions and trial arms) | one item | 17,692 | **0** | 0 |
| fork_2 | basket | 244 | **0** | 0 |
| The source (`sasu_v8` and its control arms) | one item | 12,738 | 0 | 0 |
| The source | basket | 482 | 1 | 1 |

193 more episodes had a per-item budget ("each"), where an order's total cannot be compared with the budget; R1 found
no race request with "each".

- **fork_2's model already keeps to its own reading of the request's budget** (0 of 17,936 orders above it). P's
  request-budget check would have caught nothing on the model's route in these records.
- **The only order above a reading** in all records was the source's, under a misread budget (it read 396 where the
  basket cost 12,716), and the replica judged it correct. fork_2 read that task's budget as 15,500 "each" and ordered
  the same 12,716 basket, also judged correct (`run04`, slots X0 and X1). That is the
  v20 plan's own reason for "A never declines" (F2: "the budget reading can be wrong on baskets"). One case, from the
  source, is thin evidence either way.

**What I propose.**
- **Inputs that may block:** the store's data and the request's own figures, as read at the start.
- **Inputs that advise:** readings of the shopper's later words go to the model, and lapse as in v21.
- **Or measure first:** show, on every race reply and refusal text, that a reading's false-hold rate is nil before it
  may block.

### Y5. M is safe only with one reading of "observed rate", and nothing measured asks for it

**What M says.** "Each kind's own observed rate, its cached share included, with the uncached rate as the prior for
its first call." Which observed rate is not said.

**V1's call priced three ways** (MEASURED, [out](out/m_estimate.out); the call is my v20 review's V1, logged in
`KL6-v20-s0`: 58,406 prompt tokens, 3,786 cached, 53,795 written, billed $0.00726). The 21 loop calls before it were
92% cached.

| M's "observed rate" for the loop | Rate (a million tokens) | Estimate, with the 1.25 margin | Bill ÷ estimate |
|---|---|---|---|
| The kind's highest so far (its first, uncached call) | $0.1102 | $0.0086 to $0.0094 | 0.77 to 0.85 |
| The kind's mean so far, cached share included | $0.0186 | $0.0019 to $0.0027 | **2.7 to 3.9** |
| The last call's | $0.0156 | $0.0017 to $0.0025 | **2.9 to 4.4** |

- **With the kind's highest rate,** M prices V1's call above its bill. It is then close to v19's estimate for the
  loop, and gains little there.
- **With a rate that carries the cached share,** M prices it at a quarter to a third of its bill. That is worse than
  F's own $0.00614, which V1 found too low.
- **The plan should name the rate,** keep F′'s fallback to the uncached rate wherever a prefix changed, and read M's
  bar on every kind and every recorded call.

**No defect asks for M.** The money explanation of the early declines was weakened, not refuted. The early-decline
paid test starved one basket in 28 for v18 and for v21, short of its registered expectation. Race 54's D2 did not move
when v18 had $0.0112 more. The root-cause rule asks for a measured defect behind a change, so M waits until R7 or R8
shows one.

### Y6. The held-out bar is held out in name only

**The plan's rule.** "Developed on races 49-51 and judged on races 52-54, held out, with labels committed before the
reader."

**Why 52-54 are not held out.**
- **Their texts are public in the repository:** 58 distinct refusal texts ([out](out/refusal_split.out)), all in R3's
  message files for races 51-54.
- **The reviews use them:** my v21 review quotes some of them, and three of my five witnesses (W1, W2, W5) use race
  53 and 54 texts.
- **The developer has read them.** A held-out set is held out from the developer, not only from the code.

**R3's lists show the cost of fitting** (MEASURED, [out](out/refusals_49_50.out)). R3's ground reader was written for
races 51-54. On races 49 and 50 it files 98 of 163 and 422 of 1,014 messages as "other", among them plain ones:
- "your suggestion appears to have none remaining" (stock);
- "the pricing on your pick has wobbled" (price);
- "I'll let pattern go" (drop).

**What I propose.**
- **The binding held-out set:** race 55 and later races, whose texts no one has read yet.
- **Races 49-54:** all development.
- **The labels:** made by reading each distinct text (127 in races 49-54), not by any word list, and checked by a
  second reader.

### Y7. Races 49 and 50 were left out of R3

R3 measured races 51-54 only ([out](out/refusals_49_50.out), MEASURED):
- **Race 49:** 126 runs with a refused checkout, 7.0% of the runs that checked out.
- **Race 50:** 642 runs, **30.3%**.

So the races' refusal rates range from 7% to 30%, not the 8.5-15.6% that I10 drew on. I20, the new mixed variant,
should draw its grounds and rates from races 49-54 (INFERRED).

### Y8. The races refuse one-line carts only

**MEASURED** ([out](out/refusal_split.out)). Of the 2,226 refused checkouts in races 49-54, 2,225 were of a cart
holding one line, and one of two lines (race 53).

**What it changes** (INFERRED):
- **The event cells.** v21's six-goal event cells (`KE6`) refuse six-line baskets, a shape the races did not serve.
  The race's shape is the one-item cell (`AE`), which ran only at stage f.
- **P1 as drafted** runs `K6` only. It should run the one-item cells, where the races' refusals are.
- **I20,** the mixed variant, should refuse one-line carts as the races do. Its two- and three-message refusals are
  the race shape; six-line baskets under them are not.
- **B′'s search over combinations** after a refusal has nothing to combine in a one-line cart. Its memory of a
  refused basket does act there: that is the price ground of Y2.

## 4. Recommendations, in order

1. **Approve phase R now and run it first** (free): R7 and R8, before phase I. The scripts here are a start: they
   give R7's shape in a few minutes. R7 should add the source's and the best agents' tasks, the race-55 bodies when
   harvested, and a reading of what the process misses were.
2. **Then decide v22's scope from them.** If the consolidation stays:
   - **P:** one purchase check, but only the store's data and the request's own figures may block; readings advise.
     The approval input is `veto2`'s.
   - **R′:** re-read the store after a refused checkout; words only for a stated budget figure (Y2).
   - **L:** as planned (cheap, no race reach).
   - **Hold M, W and V** until R8 shows race reach. If M is built, name its rate and keep F′'s uncached fallback for
     any changed prefix (Y5).
3. **Resolve Y3's two contradictions** in the plan before phase X: whether a stated figure counts as evidence, and
   `veto2` as P's approval reading.
4. **The held-out test:** race 55 and later; labels by reading (Y6).
5. **The event cells:** P1 and any later event cells on one-item carts, with I20's mixed messages (Y8).
6. **Spend:** hold P1 and P2, and the line's raise to about $55, until R7 has set the scope. The plan itself expects
   no race gain from v22 as drafted.

## 5. Limits

- **Y1's comparison groups.** The best five are chosen by their passes in the race, so their rates on any task are
  biased upward. The source is the plainer comparison. Races 50-54 were raced by different versions of `train`; only
  race 54 is v18's.
- **Y1 is not R7.** It sizes by the grader's category. What a "process requirement" was in each run is not read here.
- **Y2 counts only the runs that read the line again.** Whether a re-read is always possible (a step, the tool's
  shape) is an R8 question.
- **Y4's records** are fork_2's lines, the source's and its control arms, on the replica's requests. Race requests are
  not public, so the reading error rate in races is not known.
- **Y5 prices one call.** It shows what each reading of M's rate would do to the call V1 found; M's bar is still
  needed on every recorded call.

## 6. Scripts and outputs

All in this folder; nothing is written outside it. They read the builder's replay folders
(`/work/_tensor/oro/local-runs/anthony-2026-12-15/v21-replay<RACE>/`), recorded replica runs, and the v21 review's
refusal-reading pickles (`/work/_tensor/oro/local-runs/wesley-2026-12-13/review_v21/`), all read only.

| Script | What it does | Outputs |
|---|---|---|
| [`loss_categories.py`](scripts/loss_categories.py) | runs by the grader's failure category for `train`, the source and the best five; `--by-ending` splits declines from orders | `out/loss_categories.out`, `out/loss_categories_by_ending.out` |
| [`gap_pairs.py`](scripts/gap_pairs.py) | `train`'s pass gap decomposed task by task, against the best five or one agent | `out/gap_pairs.out`, `out/gap_pairs_source.out`, `out/gap_pairs_53_54.out` |
| [`decline_pairs.py`](scripts/decline_pairs.py) | `train`'s wrong declines paired with the best five's passes, by size and stage | `out/decline_pairs.out` |
| [`stock_reread.py`](scripts/stock_reread.py) | after a refused checkout: the line's stock and price on a later re-read | `out/stock_reread.out` |
| [`price_words.py`](scripts/price_words.py), [`price_check.py`](scripts/price_check.py) | each price wording against the price on the next read; the raw price fields | `out/price_words.out`, `out/price_check.out` |
| [`price_outcomes.py`](scripts/price_outcomes.py) | what race runs did after a price message; how v21 files every refusal, all agents and `train` | `out/price_outcomes.out` |
| [`budget_premise.py`](scripts/budget_premise.py) | orders above the budget the agent read, on recorded replica runs, by agent line | `out/budget_premise.out` |
| [`m_estimate.py`](scripts/m_estimate.py) | V1's call priced under three readings of M's rate | `out/m_estimate.out` |
| [`refusal_split.py`](scripts/refusal_split.py) | refused checkouts, distinct texts and the refused carts' lines per race, and texts shared between races | `out/refusal_split.out` |
| [`refusals_49_50.py`](scripts/refusals_49_50.py) | races 49 and 50 read with R3's own ground reader | `out/refusals_49_50.out` |
