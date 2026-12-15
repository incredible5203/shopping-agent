# Review of fork_2 v21 (built by Anthony's builder session)

**Reviewer.** Wesley's Claude session, December 15, 2026 (finished 15:50 UTC).
**Reviewed.** `forks/fork_2/agent_v21.py`, 801,114 bytes, SHA-256
`68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08`, frozen in commit `a270b1f50`, with its
[plan](../../forks/fork_2/update-plan-agent-v21-2026-12-15.md), [build log](../../forks/fork_2/build-log-agent-v21.md)
and [instruments](../../forks/fork_2/analysis/v21-instruments/README.md).

**How to read this.** Every statement is marked **MEASURED** (I ran it or read it in a record, and the output is in
this folder) or **INFERRED** (a conclusion from measured facts). I made no paid call. I changed nothing under
`forks/`, in `AGENTS.md` or in another session's folder. Kevin's Codex review of v21 (`01632da58`) was committed at
15:29 UTC while I worked; I did not read it before writing this one.

## 0. The verdict in brief

**The build is what its log says.** Bytes, changed units, gates, the 42 fixtures, the paid bars, F′'s cost bar and the
ledger all reproduce (section 2). The repairs of v20's defects do what the plan says on the builder's fixtures, and F′
closes my v20 finding V1.

**Findings** (section 4). X1 is a fault; X2 and X3 bound what the event cells and stage G show; the rest are readings:

| | Finding | Weight |
|---|---|---|
| **X1** | **The refusal reader files race wordings under the wrong ground, and in v21 that reading acts in the model's own path too.** Race 53's "the thing you found ... has gone and got cheaper" is read as a stock-out and the line is marked sold out; race 51's "daft to fuss over sheet type" (a dropped requirement) is read as a price rise. 53 of the 1,458 race refusals of races 51-54 are misfiled; five witnesses reproduce on the builder's own fixture store | a fault; small in races (`train` met such a refusal 3 times in 720 runs); the root cause is the reader's design |
| **X2** | **Stage G reads a stated limit in the replica's shape, not the races'.** In races 51-54 every refused checkout whose budget figure fell below the cart (32) came with a second message, and v21 read the limit in 1 of them | G is right where it acts, and acts almost never in races |
| **X3** | **The event cells refuse in one shape the races rarely use:** one message, one ground, and a new limit always four fifths of the cart. In the races 31% of refusals carry two or three messages, and 92% of the budget figures are at or above the cart | what the cells' event bars B1-B3 can and cannot say |
| **X4** | **veto2 holds none of the 185 race replies to an approval question** (R2, and mine), but it holds 24 other distinct race replies (confusion, indifference, a stated requirement), permanently for the basket | a risk the record has not met |
| **X5** | **F′ is safe on every recorded call:** 933 loop calls of v21's own paid runs at F's estimate, none above it; the one history cut was refused at v19's estimate | V1 closed |
| **X6** | **The race replays are in-sample now,** and their instrument is sound: v21 equals v20 except +2 rescues in race 49 (an extra line dropped), after two build defects were found and repaired on the same races | no measured race gain beyond that; race 55 is the first fair test |
| **X7** | **B3's search builds and sorts every combination first:** at most 0.2 s at the race's basket sizes (7 lines at most in races 49-54), 25 s and 750 MB at eleven items | latent |

**For the decision** (section 6). v21 is safe to submit. Nothing measured says it will score above v18: its repairs
target events that are rare in races or invisible to every race instrument. X1 should be repaired in the next build.

## 1. What I did

| Step | With what |
|---|---|
| Bytes and units | SHA-256 of the three copies; my syntax-tree comparison with v20 and v19 ([`units_diff.py`](scripts/units_diff.py)); the whole diff read |
| Gates | the gate report and version record read; my `team_overlap.py` against every fork_3 file now in the repository (v0, v4, v5, `dist`, the v4 and v5 builds) |
| Fixtures and checks | the registered 42 fixtures (`checks/v21_cases.py`) on copies of v19, v20 and v21; the fork's 38 offline checks on v20 and v21 |
| Paid records | my `run_lines.py` (v19 review) and the builder's I8 `run_lines.py` on the 33 run folders of v21's paid steps (23 of v21: P2 and the event cells at stages f and G; 10 of v19 and v20 in the event cells); every v21 change entry counted ([`change_events.py`](scripts/change_events.py)) |
| F′ | v21's own `call_guess`, `note_usage`, `prefix_keys` and `prefix_kept` replayed on v21's 23 paid folders and on v20's P2 (my v20 `f_replay.py`), and the replay matched to the traces entry by entry ([`f_fidelity.py`](scripts/f_fidelity.py)) |
| The refusal reader (B2, G) | v21's own `checkout_refused` run on every refused checkout of races 51-54, in the state rebuilt with the builder's repaired instrument ([`refusal_reading.py`](scripts/refusal_reading.py), [`budget_figures.py`](scripts/budget_figures.py)); five witnesses on his fixture store ([`refusal_witness.py`](scripts/refusal_witness.py)); what race runs did after each wording ([`misread_outcomes.py`](scripts/misread_outcomes.py)) |
| The consent reader (C2) | v21's own `reply_holds` on every shopper reply of races 49-54, and the message tool's reply shapes ([`reply_reading.py`](scripts/reply_reading.py)) |
| The event cells | the replica's `checkout_events` code read; v21's KE6 baskets paired between stages f and G ([out](out/ke6_paired.out)) |
| The replay instrument | the builder's per-world checks read; every v20-v21 difference read from his pickles ([`replay_diffs.py`](scripts/replay_diffs.py), [`rescue_check.py`](scripts/rescue_check.py)); race sizes counted ([`race_sizes.py`](scripts/race_sizes.py)) |
| B3's cost | `proven_basket` timed on the fixture store by item count ([`basket_timing.py`](scripts/basket_timing.py)) |

**Not done.** The build's stage scripts and the cross-replay write into the build's folders, so I did not run them
again; the stage record's last hash is the frozen file's. The builder's suite report and public-set overlap were read,
not repeated.

## 2. The build: confirmed

| Check | Result (MEASURED) |
|---|---|
| Bytes | `agent_v21.py`, `agent.py` and `dist/agent.py` are one file: `68b81645…`, 801,114 bytes |
| Against v20, by syntax tree | 17 units changed, 9 added, 1 removed (`Ending.end_faults`); no other statement differs ([out](out/units_diff.out)). The union of the six stages' declared units is exactly this set |
| Static reading | no comment, no docstring, no identity-shaped string; `agent_main` present; `itertools` imported ([out](out/static_checks.out)) |
| Gate report | `ok: true`; 371 compared; against `sasu_v8` 0.791497 / 0.882225 / 976; worst unpublished 0.076462 / 0.361194 |
| Binding check 2 | none of the 26 new or changed functions is in any fork_3 file, v5 included; what is shared is all in the public source ([out](out/team_overlap_fork3.out)) |
| Fixtures, 42 | v19 15, v20 16, **v21 42** ([out](out/v21_cases_v19_v20_v21.out)); the builder's baselines (14 and 15 of 39) plus E5-E7 |
| The fork's checks, 38 | **all 38 give the same output on v20 and v21** ([out](out/fork_checks_38_v20_v21.out)) |
| P2 without events, 14 runs | 84 episodes, 1,413 calls, $1.6559; all eight bars pass; equal to the builder's output line for line ([mine](out/run_lines_wesley.out), [I8](out/run_lines_i8.out)) |
| Event cells, 15 + 4 runs | $1.0098 (v21, stage f) + $2.0376 (v19, v20) + $0.4891 (v21, stage G); bar 1 fails on the three `AE` runs (4, 6 and 6 calls refused by the run's own limit in v19, v20 and v21, in the last episodes of each); every other bar judged passes (bar 4 is not judged for v19 and v20, read without an artifact); equal to the builder's outputs (his v19 and v20 reading lists bar 8 without judging it; judged, it passes) |
| Ledger | $32.1650 + $1.6559 + $3.0473 + $0.4891 = **$37.3573 of $43** (the log's figures; my two readings of the event cells sum to $3.0474 by rounding) |
| The P2 smoke | no v21 change entry in any of run84's and run85's 36 episodes ([out](out/change_events.out)), so the lost goals are not v21's: I agree with the log |
| Records | the README row, `agent_v21.json` and the AGENTS.md rows agree with the file |

## 3. The changes, read and tested

**B′ (basket selection).** One budget predicate (B1); a refused basket and its ground remembered (B2); combinations
by total with distinct listings first (B3). The two build defects the replays found are repaired as the log says:
the held line is looked up among all proven candidates and always joins its pool (code read). B2's reader is X1;
B3's cost is X7.

**A′ (the code's own checkout).** Additions before removals; the cart's state taken again after a repair; a cart the
repair broke is declined, judged against the faults the found cart already had (`end_known`); quantity fixes that
would break the budget skipped; only accepted writes recorded; the reserve sized to what is still due;
`line_faults(False)`. Each has a fixture, and all pass. Cart writes are refused in 11 of 54,259 race writes (the
builder's R6), so A′'s refused-write paths are fixture paths, not race paths (INFERRED).

**C′ (approval).** A standing refusal blocks every checkout; veto2 reads the reply; only steps still due are asked.
X4 reads veto2 on the races' replies.

**D′.** A second verdict replaces the first only if its `ok` is true or false. Correct (code read, fixtures D1-D3).

**F′.** F's estimate applies only while the new messages begin with the last loop call's messages unchanged. X5.

**G.** A budget refusal's figure is read as a stated limit, and a found cart over it is declined. X2 and X3.

## 4. Findings

### X1. The refusal reader files race wordings under the wrong ground, and the reading now acts in the model's path

**What the code does** (`Ending.checkout_refused`, new in v21). It joins the refusal's messages into one text and
files the refusal under one ground, testing word lists in a fixed order: price, then stock, then "budget up", then
drop, then any text with "limit", "budget", "spend", "afford", "price", "cost", "charge", "over" or a two-digit
figure, which is filed by its largest figure as "budget up", a limit, or else a price ground.
- A **stock** ground on a one-line cart marks that line sold out (`self.gone`).
- A **price, stock, limit or other** ground records the basket as refused; a price or limit ground also refuses every
  basket at or above its total.
- v21 calls it at **every** refused checkout, the model's own included (`Loom.carry_out`). In v20 no refusal text
  marked a line: a sold-out mark came only from the store's stock field.

**MEASURED: v21's own method on every refused checkout of races 51-54** (1,458; [51](out/refusal_reading_51.out),
[52](out/refusal_reading_52.out), [53](out/refusal_reading_53.out), [54](out/refusal_reading_54.out)), against the
builder's R3 grounds read message by message:

| Race wording (R3's ground) | Refusals | v21 files it | Why |
|---|---|---|---|
| "Is it me, or has the thing you found for me **gone** and got cheaper since the kettle boiled?" (race 53; a price drop, which R3 also files as stock) | 19 | **stock**: the line marked sold out | "gone" |
| "My other half says I'm daft to fuss **over** sheet type, and I've come round to her view." (race 51, drop) | 23 | **price** | "over" |
| "My husband used to laugh when I fussed **over** style, and now I'll admit it can go." (race 52, drop) | 6 | **price** | "over" |
| "Please stop filtering on graphics ..." and "You may drop condition from the search ..." (race 52, drop) | 5 | other | no listed word |
| Every refusal with a budget message whose figure is below the cart (all 32 came with a second message) | 32 | stock for 29, drop for 2; limit for 1 | the other message's words come first in the order (X2) |

The rest agree with R3. **53 refusals are misfiled outright (3.6%)**, plus the 31 missed limits
([out](out/budget_figures.out)).

**Five witnesses** on the builder's own I9 store, built as his E cases are (one blue cardigan, cap 2,000, the 1,500
blue line held, the first checkout refused in the races' shape, the next accepted; [out](out/refusal_witness.out)):

| | The refusal | v20 | v21 |
|---|---|---|---|
| W1 | race 53's price drop, another proven line on hand | buys the held line again | **marks it sold out, buys the other line** |
| W2 | the same, no other proven line | buys the held line | buys the held line (marked sold out, but "A never declines") |
| W3 | race 51's drop with "over" | buys the held line | **files price, buys the cheaper line** (the builder's E4, another drop wording, keeps the held line) |
| W4 | race 51's budget wording with its figure set to 1,800, so that the cart fits ("... think 1800 cents, US and no more."; the race said 868) | buys the held line | **reads "no more" as stock, marks it sold out, buys the other line** |
| W5 | a stock-out and a new limit of 1,200 in one refusal (race 54's shape); the only alternative at 1,300 | buys the sold-out held line | **files stock, reads no limit, buys the 1,300 line over the stated 1,200** (the builder's E5, the budget message alone, declines) |

**What the races did after these wordings** (MEASURED, all agents; [out](out/misread_outcomes.out)):
- **Race 53, "got cheaper":** the runs that ordered the same cart again passed **13 of 15**; those that changed it
  passed 3 of 4.
- **Race 51, "fuss over sheet type":** the same cart passed **9 of 16**; another cart **1 of 6**.

So where v21 acts on these readings, it moves away from what the race rewarded more often. The samples are small
(INFERRED).

**How much it can cost** (MEASURED exposure; the cost is INFERRED):
- `train` met a misfiled refusal in 3 of its 720 runs in races 51-54 (race 51: 1; race 52: 2; race 53: 0), all
  filed as price, and a missed limit in 1 more (race 54; [out](out/budget_figures.out)).
- A **price** misfiling acts only in the code's end path (the refused basket and total).
- A **stock** misfiling also acts in the model's path (`buy_holds`). Until the model replaces the line, up to two of
  its checkout calls are held, while steps remain, with "… in the cart is sold out: replace that line first", and
  opening the listing answers "sold out … will not come back".
- In races 51-54 such a stock misreading occurred in 19 of 16,200 runs, none of them `train`'s.
- **Expected effect:** well under one run a race (INFERRED from the exposure).

**The root cause.** The reader assumes that **one refusal has one ground, and that the ground can be read from listed
words in a fixed order.** Neither holds in the races:
- 31% of race refusals carry two or three messages (R3's own counts: 453 of 1,458).
- The word lists are copied from races 51-54's templates ("grabbed the lot", "run dry", "costs different money",
  "widen the net", "further afield"), so a new race's wording is read only where it reuses a generic word. "Gone",
  "over" and "no more" are such generic words, with other meanings.
- The reading then becomes a hard state (a sold-out mark) that overrides the model, which reads the same text.

This is a reading fitted to the observed templates, the kind the root-cause rule rejects (INFERRED).

**The repair direction** (for the author and the user):
1. **Read each message apart.** File every ground a refusal carries, not the first one found.
2. **Mark a line sold out only from the store's evidence.** That is its stock field on a re-read, or a refusal that
   names the line. Never from a shopper's wording alone: v20 already does this through `swap_hint`.
3. **A drop or a price fall never refuses the found basket.**
4. **Prefer the note model where it runs.** It already reads these texts in the model's path; let the code's reading
   act only where no model reads (the end path).

### X2. Stage G reads the stated limit in the replica's shape, not the races'

**What G does.** `checkout_refused` reads a figure only in its last branch, so only when no price, stock, "budget up"
or drop word came first in the joined text.
- **A figure at or above the refused total** is more room: the found cart is ordered again.
- **A lower figure, if at least a fifth of the total,** becomes `stated_limit`. Then `proven_basket` skips baskets
  over it, `price_faults` names a cart over it, and `finish` declines a found cart over it.

**MEASURED on races 51-54** ([out](out/budget_figures.out)). 397 refusals carry a budget message with a figure:
- **365 (92%) state a figure at or above the cart then held.** The cart still fits. v21 files 280 of them "budget up"
  and orders the cart again, which is right. The other 85 came with a price, stock or drop message, and v21 files
  them under that ground, which that message supports (57 price, 24 stock, 4 drop).
- **32 state a figure below the cart.** All 32 came with a second message: 27 a stock-out (race 54), 5 a drop or a
  stock-out (race 52).
- **v21 read the limit in 1 of the 32,** the one whose drop message has none of the listed drop words.
- The 32 are where G was meant to act.

**G's premise holds in the races** (MEASURED, all agents): after a budget message, the 5 runs that ordered over the
stated figure all failed, and the 3 that declined all failed. Both endings fail, as the builder argued, so G's
exception to "A never declines the found cart" costs nothing in the races. It also gains nothing where nothing fits
under the limit. Where a cheaper proven basket does fit, v21 finds it with or without the limit, because
`proven_basket` tries the cheapest first once the found basket is refused (INFERRED).

**So G is correct and nearly inert in races.** It matters mainly in the replica's event cells (X3).

### X3. What the event cells can and cannot say

**The replica's `checkout_events`** (`tests/r20_replica_world.py`, read):
- **One message, one ground:** the first checkout is refused with one message on one ground.
- **The new limit is always four fifths of the cart's total.** This is marked ASSUMED in the code.

**The races** (R3's counts and mine):
- 31% of refusals carry two or three messages, and grounds come together (stock with budget, drop with budget and
  price).
- 92% of budget figures leave the cart within the new limit.

So the cells test G, and the event bars B2 and B3, in a shape that none of the 32 race refusals with a lower figure
took: all 32 carried a second message.

**What the stage-G rerun showed** (MEASURED, [pairs](out/ke6_paired.out). The ground and its wording are drawn per
basket and seed, so the two stages meet the same grounds; a new limit is four fifths of whatever cart the run holds):
- **The fall in goals is mostly G's two declines:** from 48 to 35 replica goals (34 + 14 to 24 + 11). 11 of the 13
  come from two baskets that ordered over the stated limit at stage f, with 6 and 5 correct parts, and declined at
  stage G. The other 2 are run-to-run variance.
- **In a race both endings of those two baskets fail** (X2), so the loss is the replica's counting of parts under a
  basket-level fault, as the log says.
- **Seen in the cells:** v21's end path declining a cart over a limit the replica states alone. The situations the
  event bars B1 and B3 guard (a cart the repair broke, a standing refusal) never arose in any v21 cell.
- **Not seen:** how v21 reads a race-shaped refusal (X1, X2); one-item tasks under G (`AE` ran at stage f only);
  anything after a second refusal (the replica refuses once, as the races do).

### X4. veto2 meets no refusal in race approval replies, but holds 24 other reply templates

**MEASURED** ([out](out/reply_reading.out)): v21's own `reply_holds` on every shopper reply of races 49-54 (53,523
replies, 3,170 distinct texts):
- **On the 185 replies to approval-like questions** (the builder's R2 set) it holds none, as R2 found.
- **On the other replies it holds 810: 24 distinct texts of five kinds.** None of them came after an approval
  question in these races:

| Template (count) | What it is | Why it holds |
|---|---|---|
| "Hold on, I didn't catch your meaning ..." and three like it (574) | confusion | `HOLD_REPLY`'s "hold on" (inherited) |
| "Not something I care about, as I've got a dentist appointment to worry about instead." (152) | no preference | `HOLD_REPLY`'s "instead" (inherited) |
| "Just to be clear, I will not go ahead unless pattern ... turns out to be paisley." (race 53, 32 in all) | a stated requirement | v21's new "not go ahead" |
| "Like a captain who won't change the batting order, I'm sticking with ..." (race 54) | a stated requirement | "change the" (inherited) |
| "Nothing else gets a look in unless size ... comes in as at most 9 size" | a stated requirement | v21's new condition test: "unless … 9", "at most", total above 9 |

**Why it matters, though it has not happened.**
- A reply that holds in the order gate now records the basket as refused by the shopper for the rest of the episode
  (C1). And v21 now reads every reply to a message sent in the order gate this way, not only the code's own
  approval question (C′).
- A confusion or no-preference reply to an approval question would therefore block that basket for good. A
  requirement already met would, too.
- In races 49-54 the shoppers answered approval questions with other templates (acknowledgements, confusion replies
  without "hold on"), so the measured cost is 0.

**Failed deliveries.** v21 treats a message reply as undelivered when it is an object with a true `error` key. It then
sends again while messages remain, and holds the order when none remain. In races 49-54 the only such reply is
`{"error": "budget_exceeded"}`: 23 replies, all one agent's (`Vanguard`, race 52), at its third or fourth message.
v21 would read that as an undelivered approval and hold the order. Our line has never met it (MEASURED; the reading
is INFERRED).

### X5. F′ is safe on every recorded call

MEASURED ([own runs](out/f_replay_v21_own.out), [fidelity](out/f_fidelity_v21_own.out),
[v20's P2](out/f_replay_v21_on_v20p2.out)):
- **v21's own paid runs (23 folders, 146 episodes):** 933 loop calls made at F's estimate, **0 above it**, smallest
  ratio 1.43.
- **Fidelity:** of the 137 episodes that hold estimate entries, the replayed estimates equal the trace's entry for
  entry in 125. In the other 12 they equal the trace's first entries, and the trace has one or two more at its end,
  for loop calls the guard then refused, which were never sent.
- **The one history cut** (`KL6-v21-s0`, 153.0 s; [entries](out/change_events.out)): the next call was estimated at
  v19's $0.0084 with $0.0412 spent, refused, and the episode starved and declined at $0.04123. F′ does what V1 asked.
- **v20's P2 under v21's estimate:** 409 calls at F's estimate (v20: 410), 0 above. The call v20 underestimated now
  takes v19's estimate.
- The builder's residual risk (a call the provider fails to cache, not F's) stands as he records it.

### X6. The race replays are in-sample now; their instrument is sound

**The instrument** (MEASURED from the builder's checks):
- Every world of races 49-54 is validated or `whole`.
- Race 53's `is_accepted` orders are found (2,678 of 2,678 placed runs).
- Race 54's three worlds meet 99.1% to 100% of their cart views.
- Race 54's figures for v20 equal my v20 correction exactly; v19's differ by the one ending its refusing store now
  refuses (v19 ordering a line the run had seen go). Race 53's are higher than mine for the reasons the builder gives
  (section 5).

**v21 against v20** (his judge): equal everywhere except **race 49, +2 rescues in both modes**
([differences](out/replay_diffs.out), [rescues](out/rescue_check.out); MEASURED from his pickles).
- **Race 49's two rescues are real in the replay's terms.** v20 ordered two lines; v21 orders one, and every passing
  order on those two tasks holds exactly one line (21 and 2 orders).
- **The equal counts elsewhere hide 50 differing endings,** all on failed runs: 38 in race 53's cart-items mode, where
  v20 orders two lines from one section and v21 orders one, and 12 in races 51-54 otherwise.
- The cart-items mode reads two lines from one section as one item, so v21's wider fault test (A5) likely finds a
  duplicate there; the agent's own items would not be made that way. They are neutral by the bars (INFERRED).

**Why in-sample.** Two build defects were found by these replays and repaired against them (the log's section "Two
build defects"). The bars were not changed, but the races that found the defects cannot also clear the repairs.
**Race 55's bodies are the first fair test**, once the instrument has learned and validated its worlds (INFERRED).

### X7. B3's search builds and sorts every combination before it tries any

`proven_basket` keeps the five cheapest proven candidates of each item (three above six items), adds the held line,
materializes `itertools.product` of all pools and sorts it, then tries the held basket first.

| Case (MEASURED, [out](out/basket_timing.out)) | Combinations | Time | Peak memory |
|---|---|---|---|
| 6 items, the cart holding each item's dearest | 46,656 | 0.16 s | no change |
| 10 items, the same | 1,048,576 | 5.8 s | +122 MB |
| 11 items, the same | 4,194,304 | 25.1 s | +746 MB |

- **Races 49-54 have at most 5 lines in a passing order, and 7 in any order** ([out](out/race_sizes.out)), so this
  cannot bite at the sizes seen.
- `order_proven` may call `proven_basket` twice a try, and `finish` may try three times.
- **A request of twelve items** would take minutes and gigabytes (INFERRED).
- **The fix:** try the held basket before building the list, and enumerate lazily by total.

## 5. Corrections to my v20 review

These come from the builder's [assessment](../review-fork2-v20-wesley-2026-12-15/assessment-anthony.md) and from
Kevin's Codex review, and I confirm them here. A dated note is added to the v20 review.

1. **Race 53's levels in my V4 were wrong.** My correction missed race 53's success key `is_accepted` and its search
   argument names. The repaired instrument gives v20 +235 / +206 / +37, not +208 / +193 / +37. The conclusion "no
   ending differs" holds.
2. **My readings of A and C in section 3 went past what I tested.**
   - "A cannot make an ending worse than v19's by declining" is true but beside the point: Codex's witnesses show A
     making endings worse by *ordering* (a partial basket, a quantity over the cap).
   - "C can only add a question": C's path also ordered after a recorded refusal.
   - Both were inferences from code reading where a witness on a refusing store would have shown the fault. In this
     review the readings I add are tested by witnesses (X1) or on race data (X1, X2, X4). For the rest of A′, B′,
     C′ and D′ I rely on the builder's 42 fixtures, which I ran again.
3. **"A and B are neutral on six races"** holds only for what the replay can see (no budget, quantity or consent).
4. **"Safe to submit once V1 is repaired" did not stand.** V1 was the smallest of v20's faults.

## 6. For the decision

**What v21 is.**
- It is v20 with every v20 fault the reviews found repaired on fixtures, and F's estimate made safe.
- It adds G: a stated limit kept after a refused checkout, the one case where the code declines the cart it found.

**What it is worth, from the record.**
- **No measured gain.** The race replays: +2 rescues in one race, in-sample. P2's cells are level with v20
  (189 goals each). The event cells measure the replica's shape (X3).
- **What the repairs target is rare in races, or invisible to every race instrument.** Refused cart writes: 11 of
  54,259. Refused approvals: 0 of 185. Refused checkouts: 9.0% of the races' runs (12.3% of those that check out;
  `train` 70 of 720), mostly read by the model.
- **The new risk is small.** X1 misfiles 3.6% of race refusals, `train` met such a refusal in 3 of 720 runs, and its
  harm needs the code's own path or a stock misreading. X4 has not happened. X7 cannot happen at race sizes.

**My recommendation.**
1. **v21 is safe to submit as it is.** It is a better-defended v18, not a stronger one. Whether to spend a
   qualification on that is the author's and the user's call.
2. **Repair X1 in the next build:** grounds read per message, sold-out marks only from the store's evidence, drop and
   price-fall never refusing the found basket. It needs race-shaped fixtures (two-message refusals, the race 53 price
   fall) and the replica's `checkout_events` with mixed grounds and race figures. That is a shared-instrument change,
   under the protocol of plan section 2.
3. **The next gain is still not here.** The v21 plan set aside what ends `train`'s early declines (race 54's D2 did
   not move) and noted it "may outweigh all of the above". That analysis is free and comes first.

## 7. Limits of this review

- **No paid run.** Everything about v21 with models comes from the builder's run folders (23 of v21, 10 of v19 and
  v20).
- **The refusal reading runs in a state rebuilt from race bodies** with v21's parsing. The cart total it compares a
  figure with is v21's own reading of prices, and the cart is the instrument's.
- **The race outcomes after each wording are all agents' runs,** a few dozen at most per wording: they show a
  direction, not a rate.
- **The witnesses use the builder's fixture store** and his E-case set-up (`force_end`: the loop starved at once).
  They show the code's end path; the model's path is shown by code reading and by the sold-out mark.
- **X4 is a superset test.** Not every reply it reads could reach the order gate.
- **Variance.** The P2 and event cells have four seeds. Differences of ten goals in 96 are not findings.

## 8. Scripts and outputs

All in this folder. Nothing is written by any of them outside it and my work folder
`/work/_tensor/oro/local-runs/wesley-2026-12-13/review_v21/`, where the agent copies and the refusal-reading pickles
are.

| Script | What it does | Outputs |
|---|---|---|
| [`units_diff.py`](scripts/units_diff.py) | two agent files compared by syntax tree | `out/units_diff.out` |
| [`refusal_reading.py`](scripts/refusal_reading.py) | v21's `checkout_refused` on every refused checkout of a race, with R3's grounds and what followed | `out/refusal_reading_5?.out` |
| [`misread_outcomes.py`](scripts/misread_outcomes.py) | what race runs did after each misfiled wording | `out/misread_outcomes.out` |
| [`budget_figures.py`](scripts/budget_figures.py) | the budget figures against the cart, how v21 files them, and `train`'s exposure | `out/budget_figures.out` |
| [`refusal_witness.py`](scripts/refusal_witness.py) | W1-W5 on the builder's fixture store, v20 and v21 | `out/refusal_witness.out` |
| [`reply_reading.py`](scripts/reply_reading.py) | v21's `reply_holds` on every race reply; the message tool's reply shapes | `out/reply_reading.out` |
| [`change_events.py`](scripts/change_events.py) | v21's change entries in paid folders; each limit kept; each history cut | `out/change_events.out` |
| [`ke6_paired.py`](scripts/ke6_paired.py) | v21's KE6 baskets at stages f and G side by side | `out/ke6_paired.out` |
| [`f_fidelity.py`](scripts/f_fidelity.py) | the estimate replay matched to each trace | `out/f_fidelity_v21_own.out` |
| [`race_sizes.py`](scripts/race_sizes.py) | the most cart lines of passing and placed orders per race task | `out/race_sizes.out` |
| [`replay_diffs.py`](scripts/replay_diffs.py), [`rescue_check.py`](scripts/rescue_check.py) | every replay ending where v21 differs from v20, from the builder's pickles; race 49's two rescues against the passing orders | `out/replay_diffs.out`, `out/rescue_check.out` |
| [`basket_timing.py`](scripts/basket_timing.py) | `proven_basket`'s time and memory by item count | `out/basket_timing.out` |

Also: `out/v21_cases_v19_v20_v21.out`, `out/fork_checks_38_v20_v21.out`, `out/run_lines_wesley.out` (my
`run_lines.py` of the v19 review), `out/run_lines_i8.out` (the builder's I8 script), `out/f_replay_v21_own.out` and
`out/f_replay_v21_on_v20p2.out` (my v20 `f_replay.py`), `out/static_checks.out`, `out/team_overlap_fork3.out`.
