# fork_2 update plan: agent v22 (draft, December 15, 2026)

**Superseded by the [December 16 revision](update-plan-agent-v22-2026-12-16.md).** The user chose follow-up
questions and the smaller checkout fixes, and set D-F2-1 to $55. This page preserves the reviewed proposal.
- **Reviewed** by Kevin's Codex session (`0a38c74ca`) and Wesley's session (`00a152fd7`). Both accept the diagnosis
  and the principles, and both asked for phase R first.
- **The user's decisions, in Wesley's session** (December 15, about 18:27 UTC; translated):
  - "I approve running phase R first." Phase R ran before phase I ([results](../../notes/fork2-v22-phase-r-wesley-2026-12-15/phase-r-results.md),
    `3d40ba448`).
  - "I also approve raising the paid spend limit." This is decision 7.7. The user set the amount at $55 on December 16.
- **Since then:** the analyses of declines (`b4b60504f`) and failed orders after hearing (`e1fae0683`).
- **The builder's [assessment of the reviews](../../notes/review-fork2-v22-plan-wesley-2026-12-15/assessment-anthony.md).**
  It proposes rewriting v22 around the hearing gap (question allocation after a pacing reply), with a small
  consolidation (P with evidence-only blocking on all six routes, R′ as a store re-read, L), and holding W, V and M.
  Sections 0–6 preserve the reviewed draft. Section 7 records the decisions since review.

**The instruction** (translated): "Write the v22 plan draft."

**Where it comes from.**
- The [v21 review assessment](../../notes/review-fork2-v21-wesley-2026-12-15/assessment-anthony.md) (`35413a875`),
  section 5, "For the next version", and its approved record corrections (`f39e5b8d2`).
- [Kevin's Codex review of v21](../../notes/review-fork2-v21-codex-2026-12-15/review-Codex.md) (`01632da58`) and
  [Wesley's](../../notes/review-fork2-v21-wesley-2026-12-15/review_AnthonyClaude.md) (`72512801f`).
- The [early-decline root-cause analysis](analysis/early-decline/early-decline-root-cause-2026-12-15.md), which the
  assessment put first (`e7b92cce0`, `da5c274cc`, `7e3301b33`, `afafc4476`).

**What v21 is.**
- **The version:** v20 + B′, A′, C′, D′, F′ and G (`68b81645…`). It is frozen and reviewed, and not submitted; v18
  stays the submitted version.
- **No measured gain:** the race replays are in-sample and level, and P2 is level with v20.
- **Better defended:** it holds on every v20 witness, and passes 42 fixtures.
- **Its own faults:** rare or unobserved in races. Wesley measures `train` meeting a misfiled refusal in 3 of 720 runs.

**What v22 is for, in short: one consolidation, and one question.**
- **The consolidation.** The reviews found the same pattern in four places: a decision taken on some routes and not
  others, or from a reading of words rather than the store's state. v22 makes:
  - one final purchase check on every route;
  - one refusal reader that reads every message by its structure;
  - cart writes reconciled with the store's reply;
  - approval kept as state, tied to the basket it approved.
- **The question.** Where `train` loses its passes is still unmeasured, and the early-decline analysis showed that one
  candidate is worth about one pass a race at most. A free analysis (R7) asks it before the fixtures.
- **The honest expectation.** Like v19-v21, v22 is unlikely to show a race gain. Its value is fewer wrong orders on
  rare paths. Any gain would come from what R7 finds.

## 0. Principles

v21's four principles stand:
- instruments before the agent;
- a bar must be able to see the defect it guards;
- past records must still reproduce;
- the shared replica changes only by new opt-in names, after the fork_3 session has been told.

Three are added, each the root cause of a v21 defect:
1. **No reader fitted to race templates** (the root cause of Wesley's X1).
   - **The rule:** a reader of shopper messages parses structure: clauses, figures with the words that relate them,
     and negation. It is not a list of phrases taken from the races it is judged on.
   - **Development and judging:** it is developed on races 49-51 and judged on races 52-54, held out, with labels
     committed before the reader is written. It is judged again on race 55 when that race is harvested.
2. **Hard state only from the store's evidence** (X1: a word reading marked lines sold out).
   - **What a reading may do:** a reading of the shopper's words may inform the model.
   - **What it may not do on its own:** mark a line sold out, set a cap, or release a refusal. That needs the store's
     data to agree: a stock field, a refusal that names the line, or a figure in the request.
3. **One decision per action** (Codex 1: G guarded one route of five).
   - **The rule:** whether a buy is sent is decided in one function, at the store boundary, on every route.
   - **The guards elsewhere:** each becomes an input to that function or is removed.

## 1. The defects and their root causes

For each defect: the witness, since when it exists, the design assumption that does not hold, and the direction of
its repair. **"New"** means v21 brought it. **"Some routes"** means v21 repaired it on some routes only.
**"Inherited"** means v20 has it too. Line numbers are [`agent_v21.py`](agent_v21.py)'s.

### 1.1 The purchase decision is spread over five routes (P)

**The witness.** Codex 1: with a stated limit of 1,200, a model that checks out again pays 1,500. That takes 2 actions
at once, or 35 after two line holds. v20 pays 1,500 too, knowing no limit. **Some routes.**

**The routes that send a buy in v21:**
- the model's checkout: `carry_out` ([line 13874](agent_v21.py#L13874));
- `finish`'s forced buy ([12917](agent_v21.py#L12917));
- `order_proven` ([13234](agent_v21.py#L13234));
- `carry_plan` ([12489](agent_v21.py#L12489));
- `swap_checkout` ([13582](agent_v21.py#L13582)).

**The root cause.** Each route carries its own subset of the guards.
- **G's stated limit** stops a buy only in `finish` (`over_stated_limit`, [12967](agent_v21.py#L12967)).
- **On the model's route** the same limit is a line fault (`price_faults`, [11604](agent_v21.py#L11604)). `buy_holds`
  ([13759](agent_v21.py#L13759)) holds that fault at most twice, and skips it near the end.
- **C′'s refusal veto** sits at the gate's exit and in `finish` and `order_proven`.

**The direction: one `purchase_check(route)`.**
- **When:** immediately before every buy action, on all five routes.
- **What it reads:** the cart as the store last showed it, or as reconciled (1.3).
- **What it checks:**
  - the quantities against the request;
  - the total against every known cap: the request's budget, and a stated limit (1.2);
  - a required approval, delivered and positive, for this basket (1.4);
  - no standing refusal of this basket.
- **On failure:**
  - the model's route gets the reason as a message;
  - the code's routes repair, if a proven repair fits the steps left, or end by A's principle (decision 7.3).
- **What it replaces:** G's stop in `finish` only, and the cap holds that lapse after two.

### 1.2 The refusal reader (R′)

**The witnesses.** **New.** v20 had no ground reader.
- **Wesley X1.**
  - 53 of 1,458 race refusals are misfiled: "gone and got cheaper" is read as stock and the line is marked sold out;
    "daft to fuss over sheet type" as price; "no more" as stock.
  - The reading acts in the model's path too: `carry_out` → a sold-out mark → `buy_holds`.
- **Wesley X2.** In races 51-54, all 32 refusals with a figure below the cart came with a second message, and v21 read
  the limit in 1 of them.
- **Codex 2.**
  - "no more than 1200" is read as stock; "cannot spend more than 1200" as budget up; "cannot afford the previous
    1500. My new budget is 1200." as budget up; a ceiling under a fifth as price.
  - On race wordings, 116 of 198 compound budget-decrease messages led to an over-limit purchase, and 0 of 199 single
    ones did.
- **Codex 3.** A price rise turns the refused total into a ceiling. Replacements at 1,500 or 1,600 under a 1,700 cap
  are excluded, and v21 pays 1,800.

**The root cause.** `checkout_refused` ([13112](agent_v21.py#L13112)):
- **One ground:** it gives each refusal a single ground, from word lists tried in a fixed order (price, stock, budget
  up, drop, figures), fitted to races 51-54's templates.
- **One figure:** it takes the largest figure as the limit.
- **Hard state from a reading:** a stock reading on a one-line cart marks the line sold out (`self.gone`), and the
  model's path obeys that mark.
- **A ceiling from a price change:** a price or limit reading sets `refused_total`, and `proven_basket` then excludes
  every later basket that costs as much ([13168](agent_v21.py#L13168)).

**The direction.**
- **Every ground:** read each message, and each clause, for every ground it carries.
- **Figures with their relations:** read each figure with its relation words ("my new budget is", "cannot afford the
  previous", "no more than", "over") and its negation. Keep the old amount and the new one apart.
- **A sold-out mark only from the store** (principle 2): a stock field re-read, or a refusal that names the line,
  confirmed by the stock field.
- **No refusal of the found basket** for a drop or a price fall.
- **A price rise re-reads prices** instead of setting a refused-total ceiling.
- **A stated limit feeds the one purchase check** (1.1).
- **The fixtures and the bar:** fixtures from race wordings, compound refusals first (Codex's four, Wesley's five),
  and principle 1's held-out bar.

### 1.3 Cart writes (W)

**The witnesses.** Mostly **inherited**: local cart updates are applied unless a refusal is recognised, as in v20.
- **Codex 4, the cases.**
  - A refused addition answered with unchanged lines, an issue code or nothing is taken as done; the old line is
    removed, and the hoodie is bought alone (900).
  - A refused removal answered with lines: 3,400 for three items.
  - A store with two slots: v21 declines where v20 buys 1,900.
  - Two quantity raises that fit apart but not together: v21 declines after 4 actions, or buys 3 of 4 units at a
    3,500 cap.
- **R6, corrected:** 53 failure signals in 46 race runs, of which v21's predicate recognises 20. They include
  `GONE`, `BEYOND_CAP`, `LIMIT`, `MISSING_ITEM`, `NO_SUCH_ID`, `E77` and other codes.
- **New in v21:** the two-slot trade-off of add-before-remove, and the quantity test made one increment at a time
  (`planned_fits`, [12952](agent_v21.py#L12952)).

**The root cause.**
- `_cart_refused` ([279](agent_v21.py#L279)) recognises a refusal only as a small dict with a failure key.
- Local cart state is committed on any other reply.
- The write plan assumes each write succeeds as sent.

**The direction.**
- **Recognise** the race failure shapes: lists, codes, and unchanged lines.
- **Reconcile** the cart lines a write returns with the intended state before committing it, and read the cart back
  when the reply is ambiguous.
- **Plan quantity changes as one batch** against the cap.
- **Order the edits by the store's capacity** when it is known. Otherwise add before remove, with a read-back.

### 1.4 Approval state (V)

**The witnesses.** Codex 5 has 21 controls, and v21 holds 5 more of them than v20.
- **Inherited, still open as in v20:**
  - a read-only call after "no" releases the refusal (`gate` pops it when `said` holds any activity);
  - a failed delivery on the model's branch;
  - a write inside the gate after "yes";
  - "below 1500" passes at 1,500.
- **New in v21:**
  - "unless over 2000" holds and "unless over 1000" buys: `reply_holds` reads "unless" as "only if"
    ([10724](agent_v21.py#L10724)), and mixes strict and inclusive bounds;
  - "yes" then a gate 503 asks twice: the failure fallback uses the stale verdict.
- **Wesley X4.**
  - `veto2` holds none of the 185 race approval replies, but 24 other race templates would hold: confusion with "hold
    on", no preference with "instead", and stated requirements.
  - `{"error": "budget_exceeded"}` would read as an undelivered approval.

**The root cause.**
- **No state:** the decision is read from the conversation log wherever it is needed, not kept as state tied to the
  basket it approved, so any later activity counts as a release.
- **One reading for every condition:** the condition reader treats every conditional alike.
- **No recomputing:** the fallback does not recompute what is still due.

**The direction** (the assessment's item 4).
- **State:** keep the delivered decision apart from the tool log, tied to the basket.
- **Release:** only a delivered reply about this basket releases a refusal.
- **Delivery:** check it on the model's branch too.
- **Gate writes:** gate tools are read-only, or any write cancels the approval.
- **Conditions:** "unless" read the right way, and strict and inclusive bounds kept apart.
- **The fallback:** recompute what is due from confirmed evidence.
- **`budget_exceeded`:** not read as a failed delivery.
- **Fixtures:** the race templates X4 lists.

### 1.5 The money route (M)

**What the early-decline analysis left to do.**
- **Already built:** the starved state (v19's change F; lines [2228](agent_v21.py#L2228) and
  [14100](agent_v21.py#L14100)), and F′, the loop's estimate from an unchanged cached prefix (v21).
- **Not built:** the estimate's rate is still the highest prompt cost per character the episode has seen
  (`call_guess`, [2141](agent_v21.py#L2141)). Uncached calls set that rate. F′ corrects it for the loop, and only on an
  unchanged prefix.

**The direction.** The estimate's rate per kind of call: each kind's own observed rate, its cached share included, with
the uncached rate as the prior for its first call. It is judged by F′'s cost bar: no recorded call above its estimate.

**Not changed: the light plan.** At its line the fork plans every basket on the light model, because
`heavy_plan_fits` sets aside $0.00015 for every step left. It is a measured difference, with no loss on the replica
(the analysis, section 9).

### 1.6 Latent: B3 builds every combination first (L)

**The witness.** Wesley X7: `itertools.product` is materialised and sorted. That takes 0.16 seconds at 6 items, and 25
seconds and 750 MB at 11. Races 49-54 have at most 7 lines. **New.**

**The direction.** Enumerate lazily, in order of total, with a bound. A fixture at 11 items has its own time and
memory bar.

### 1.7 The instruments (phase I)

The new numbers follow v21's I1-I13. Its fourteenth fault, `searches.py`, was repaired without a number.

| Item | What | Rule |
|---|---|---|
| **I14** | `event_bars.py` with budgets per line (Codex's recount) | a versioned copy; v21's record keeps the old one |
| **I15** | R6 re-counted with Codex's failure shapes; the counts feed 1.3's fixtures | a versioned script |
| **I16** | The fixture file `checks/v22_cases.py`: v21's 42, with A3 tightened (a completed correct order or an explicit decline), and the new cases | `v21_cases.py` stays as it is |
| **I17** | The race refusal corpus: every checkout refusal of races 49-54, with its messages, and the split (develop on 49-51, hold out 52-54). Labels for the held-out races are committed before the reader. A harness reports, per reader: the grounds per message, misfiles, and sold-out marks without store evidence | new files |
| **I18** | The purchase-route harness: I9's fixture store driven through each of the five routes, against each condition (over the request's budget, over a stated limit, approval missing or negative, a standing refusal, wrong quantities) | new files |
| **I19** | I9's fixture store with Codex's failure shapes as new options | fork_2's own file, versioned |
| **I20** | The shared replica: a new opt-in variant, `checkout_events_mixed`, with two or three messages, mixed grounds and race-like figures (Wesley X3: 31% of race refusals carry two or three messages, and 92% of budget figures leave the cart within them) | section 2's protocol |
| **I21** | The approval reply corpus (the 185 race replies, Codex's 21 controls, X4's 24 templates) and a harness | new files |

### 1.8 The analyses (phase R, free)

- **R7: where `train` loses its passes.**
  - **What:** by failure category (`process_requirement_missed`, `request_not_met`, `not_the_best_option`,
    `changes_missed`, early decline) and by size, against the source and the field, in races 50-54.
  - **For each category:** the share of runs lost, and what the field does on those tasks.
  - **What it decides:** the work after v22 (H in v21's plan). It may also change v22's priorities.
- **R8: how often races meet each defect class of 1.1-1.4** (compound refusals, failure shapes, kinds of approval
  reply). It states each change's reach in races before it is built.

## 2. The shared instruments and the fork_3 session

The table and the protocol of [v21's plan, section 2](update-plan-agent-v21-2026-12-15.md#2-the-shared-instruments-and-the-fork_3-session)
stand.

**v22's only shared change is I20**, a new opt-in name:
- **A notice first:** a file in `notes/fork-diagnostics-2026-12-15/` names the variant, its grounds and its checks,
  before the code.
- **The checks:**
  - the default digests are unchanged;
  - the fork_3 session's recorded episodes replay identically;
  - fork_2's recorded episodes replay identically;
  - the new variant has its own self-test.
- **Before use:** no paid run uses it before the fork_3 session's check, or the user's waiver.

**The early-decline paid test changed no shared file.** It used the existing variant `page_size_8`.

## 3. v22's changes (from v21's bytes, decision 7.2)

| Change | Repairs | Replaces | Keeps from v21 |
|---|---|---|---|
| **P** | 1.1 | G's stop in `finish` only, and the cap holds that lapse after two | A′'s proven basket first, and B′'s memory of refused baskets, as inputs to the check |
| **R′** | 1.2 | `checkout_refused`'s word lists and its refused-total ceiling | B′'s memory of refused baskets, now with every ground |
| **W** | 1.3 | `_cart_refused`, and the per-increment quantity test | add-before-remove where the store's capacity is unknown, now with a read-back |
| **V** | 1.4 | the log reading in `gate`, `refusal_stands` and `reply_holds` | `veto2`'s coverage of wordings |
| **M** | 1.5 | the episode's highest rate in the estimate | F′, and the starved state |
| **L** | 1.6 | B3's materialised product | B3's order |

**Why v21's bytes.**
- v21's defences hold on every v20 witness and pass 42 fixtures.
- v22's changes mostly replace v21's faulty readers and gather its scattered guards into one check.
- Starting from v18 would reopen the v19 and v20 witnesses that v19-v21 closed.

The alternative is in section 7.

## 4. The judge (pre-registered; scripts committed before the build)

**Offline:**
1. **The standard gates:** the build gate, binding check 2, and originality.
2. **The suite** against v21 and v18. Every changed output is listed and explained.
3. **The fixtures (X).** They are registered before the build and run on v18 and v21 first, as the baseline. Every
   case is expected right on v22. They are:
   - v21's 42, with A3 tightened;
   - the route matrix (I18);
   - race-wording refusals, compound first;
   - the cart failure shapes;
   - the approval controls (Codex's 21, and X4's templates);
   - B3 at 11 items.
4. **The reader's held-out bar** (I17), on the refusals of races 52-54:
   - no sold-out mark without the store's evidence;
   - fewer misfiles than v21 on the same set;
   - on Codex's compound wordings, no over-limit purchase.
5. **The race replays** on the repaired instrument (I1-I6), races 49-54:
   - no order turned into a decline;
   - declines not above v21's;
   - net at least v21's, at both step counts.
6. **F′'s cost bar, with the per-kind rate:** no recorded call above its estimate.
7. **The cross-replay of v21's P2 recordings:** every divergence starts at a P, R′, W, V, M or L event.

**Paid, in two phases** (each only on the user's word):
- **P1, after phase I and before the build: the new variant's baselines.**
  - **Arms:** v18 and v21, on `checkout_events_mixed` (I20), `K6`, seeds 0-3.
  - **The cost:** about $1.50, with limits of $3.75.
- **P2, on v22's bytes.**
  - **Cells:** the smoke; `K6`, `KL6` and `KP6`, seeds 0-3; P1's event cells; and v21's event cells.
  - **The bars:** the eight; no order above a known cap on any route; no order after a standing refusal; no order of a
    broken cart; and F′'s bar.
  - **Reported:** goals and whole baskets, against v21 and v18.
  - **The cost:** about $3.00, with limits of $7.50.
- **The run caps.** Each run's cap is set from its arm's measured spend. In the early-decline test, a cap too low for
  the source refused its calls.

## 5. Not in v22

| Item | Why not | When |
|---|---|---|
| The cause of the early declines | The search stops. It can win about one pass a race, and no source separates the two remaining causes ([analysis](analysis/early-decline/early-decline-root-cause-2026-12-15.md), sections 6 and 9) | — |
| The light plan | A measured difference, with no loss on the replica | a trial with its own bars, if R7 points to planning |
| E (a positive contradiction at the code's checkout) | It failed its trial in v20's preparation | as in v21's plan |
| G (question allocation on baskets) and H (`process_requirement_missed`) | They need R7 first | after R7 |

## 6. Order and spend

1. **The user decides this draft** (section 7).
2. **Phase I** (free): I14-I19 and I21 in fork_2's own folders; I20 by the protocol of section 2. Each has its check,
   and is committed.
3. **Phase R** (free): R7 and R8. Their findings may change section 3's priorities, and are reported before the
   fixtures.
4. **Phase X** (free): the fixtures, registered and run on v18 and v21.
5. **P1** (the user's word).
6. **The build:** P, R′, W, V, M and L, each by its own script, each checked by the suite and the fixtures.
7. **The offline judge, then P2** (the user's word), the freeze and the reviews.

**Spend.**
- **The ledger:** D-F2-1 is at **$40.0311 of $43**, so $2.97 is left.
- **P1 + P2:** about $4.50, with limits of $11.25. That is above what is left. Either the line is raised to about $55,
  or the limits are set at 2 times the estimate and the line raised to about $50. The user decides.
- **The key:** the account's headroom is read before each paid step, since another session uses the same account.

## 7. Decisions for the user

| Item | Proposal |
|---|---|
| **7.1** This draft: instruments first (I), then the analyses (R) and the fixtures (X), then the build | Superseded for phase R, which ran first. See the December 16 revision for the selected scope. |
| **7.2** The base | **v21's bytes** (section 3). The alternative is **v18's bytes with P, W and M only**: smaller, but it reopens the v19 and v20 witnesses and drops v21's defences |
| **7.3** A's principle at the one purchase check | **Proposed: "never order over a known cap".** A found cart over a known cap is repaired if a proven repair fits the steps left, and declined otherwise. **Why:** an order over the request's budget cannot pass, and a decline passes the tasks no valid basket can meet. **A known cap:** the request's budget, or a stated limit read by R′ with no conflicting reading. **The alternative,** v21's "never decline the found cart", orders over the cap (Codex 4's permissive A3 case) |
| **7.4** The readers' principles (section 0: no template fitting; hard state only from the store's evidence) | proposed |
| **7.5** The shared replica: `checkout_events_mixed`, a new opt-in name, with the notice to the fork_3 session | proposed |
| **7.6** R7 (where passes are lost): free, before the fixtures | Approved and completed with R8 in `3d40ba448`. |
| **7.7** P1, P2 and the spend line | The user approved $55 cumulative on December 16. Both paid phases still need separate approval. |
| **7.8** Who carries out phase I and the build | the user decides (this session proposes itself, as for v21) |
| **7.9** The submission of any version | Kevin, as the fork's author, and the user |
