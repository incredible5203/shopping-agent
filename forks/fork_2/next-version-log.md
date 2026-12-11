# fork_2 next version (`agent_v1.py`, `train` v2 if submitted): build log

Kept by Kevin's session under the
[confirmed plan](update-plan-train-v2-2026-12-10.md). Each entry gives the
cause it removes, the general change, the evidence, and the checks and gate
it passed. The working source is `agent.py`. Nothing is frozen until the
gates and paid guards pass.

**Paid runs.** On December 10, 2026 the user approved the paid evaluations
the update needs and allowed them without asking each time ("The paid
evaluations the update needs are approved. They may proceed without asking
for permission. Keep an exact record of their progress.", translated). Every paid run is recorded in the table below with its
command, cost and result. The D-F2-1 figure of $5 remains the planned budget.

| Run | When (UTC) | What | Bytes measured | Cost | Result |
|---|---|---|---|---|---|
| run23 | 2026-12-10 18:40-18:45 | R20 replica, 30 goals (`replica_eval.py --workers 4 --limit-usd 1.2 --per-episode-calls 120`) | packages 1-3, `150cda09…` (build `edc40b0a7`) | $0.4214 | 28/30. One not-best (`t-b47de9595e`); the glasses task bought another contradicted listing at step 36 of 38 (package 4). |
| run24 | 2026-12-10 18:40-18:45, in parallel | Six four-goal replica baskets (`fork_eval.py --replica-basket 4 --workers 3 --limit-usd 0.9 --per-episode-calls 120`) | same | $0.1348 | 13/24 goals, 2 complete, 2 incomplete, 2 declined |
| run25 | 2026-12-10, finished 19:13 | R20 replica, 30 goals (`replica_eval.py --workers 4 --limit-usd 1.2 --per-episode-calls 120`) | packages 1-5, `24d6effd…` (build `6450a2d69`) | $0.3414 | 26/30: two request-not-met, one not-best, one needs-not-found. The account's credit ran low during the run: 184 model calls were refused with HTTP 402 ("would exceed your available credits given your current in-flight requests"), 88 of them planner calls, in 24 of 30 episodes. |
| run26 | 2026-12-10, finished 19:09, in parallel | Six four-goal replica baskets (`fork_eval.py --replica-basket 4 --workers 3 --limit-usd 0.9 --per-episode-calls 120`) | same | $0.1211 | 20/24 goals, 4 complete, 2 incomplete, no decline. No 402. |
| run27 | 2026-12-10 23:46-23:51, new key | R20 replica, 30 goals (`replica_eval.py --workers 4 --limit-usd 1.2 --per-episode-calls 120`) | packages 1-7, `a98e7064…` (build `cda1bd9c2`), frozen as version 1 | $0.4143 | **28/30**: one needs-not-found (`t-6fd2a792df`), one request-not-met decline (`t-a9bf915ffc`). No 402. |
| run28 | 2026-12-10 23:46-23:51, in parallel | Six four-goal replica baskets (`fork_eval.py --replica-basket 4 --workers 3 --limit-usd 0.9 --per-episode-calls 120`) | same | $0.1264 | **20/24 goals, 4 complete**, 2 incomplete, no decline. No 402. |

Spend watch caps: $1.10 for run23 and run24, $2.10 for each later pair (the
runs' own limits). Total spend $1.5525 ($0.5493 + $0.4625 + $0.5407), against
$5 (D-F2-1). The runs are committed under `eval/` with gzip-compressed call logs;
the staged copies are left out because they equal the committed source by
hash (`24d6effd…` equals `agent.py` at `6450a2d69`).

**Account credit.** Checked after run25 (the key read from its file, never
printed): the OpenRouter account had about $0.21 left (credits $233.00, usage
$232.79). The key's own limit is not the constraint ($240.81 of $250 left).
The key's usage today was $9.19, of which these runs are about $1.01, so the
account is shared. No further paid run is started until credit is added: a
run cut off by refusals measures the refusals, not the agent.
- The user reported a top-up at about 19:40 UTC. The key's account still read
  $0.2051 left from 19:42 to 20:22 UTC (a balance watcher, one reading a
  minute), so nothing was started.
- The user then replaced the key in `/root/.oro-openrouter-key` (the
  replacement commands were given to the user; the key never passed through
  the session). The new key's account read $110.41 left before run27 and
  run28, and $109.53 after them.

## Baseline before any change

All 15 offline checks passed on `train` v1's bytes (`agent_v0.py` = `agent.py`
at the start, `7c605e8d…`):

| Checks | Result |
|---|---|
| `budgets` | 7/7 |
| `caps` | 5/5 |
| `ceiling` | 6/6 |
| `decline_tasks` (with the catalogue) | 3/3 |
| `evidence` | 13/13 |
| `finish` | 13/13 |
| `finish_rule` | 6/6 |
| `interview` | 4/4 |
| `items` | 5/5 |
| `order_gate` | 6/6 |
| `picks` | 8/8 |
| `plan_room` | 5/5 |
| `refusals` | 5/5 |
| `value_match`, `hidden_needs` (with run25's plans, the tasks and the catalogue) | Outputs recorded |

The logs were kept and compared byte for byte after each change.

## Package 1: H2, a model decline is checked against what the code has proven

- **Root cause.** At `sound_end`, the code a model decline call reaches, the
  decline was overturned only when the *cart* was sound. Listings already
  read but not carted were not looked at, so a decline ran even when a proven
  candidate for every item had been read.
- **Wrong assumption.** "A decline the model calls is final unless the cart
  already holds the basket."
- **Evidence.**
  - Race 49: on tasks with a passing order, the declining agent had already
    seen every line of a correct order in 3 of 6 `sasu_v8` declines and 10 of
    21 `cruz` declines.
  - Qualifying `t-108fbf1075`: the correct listing was proven by step 5 and
    declined at step 30.
- **General change.** `proven_picks()` picks, for every item, the best-ranked
  proven candidate among the listings read: every requirement stated and met,
  not ruled out, buyable and priced. It keeps the basket only if the whole
  basket is affordable.
  - At `sound_end`, if the cart is not sound but such a basket exists, that
    basket is carted and the existing checkout path runs.
  - With no proven candidate for some item, the model's decline stands. An
    uncontradicted but unproven listing does not overturn it, so the change
    acts only where the evidence is strong.
- **New check.** `checks/decline_verify.py`, 9 cases:
  - the qualifying cola, with an empty cart and a proven listing: bought;
  - a basket with one item carted and the other proven: both bought;
  - a silent listing, a contradicting listing, a multipack only, or proven
    listings over the budget: the decline stands;
  - the three decline-correct qualifying tasks rebuilt from the catalogue:
    the decline stands.

  New source: 9/9. `train` v1: 7/9, failing exactly the two H2 cases.
- **Regression.** All 15 existing checks give output identical to the
  baseline.
- **Gate.** `build_fork.py --line fork_2`: `ok`. Artifact 748,010 bytes,
  SHA-256 `056cc5e889bb29cee2bc4c3162f142756f1df4f045f606cc1d694f1b2dbeed0d`.
  No security fault, identity finding, team identity string or explanatory
  text.
- **Not yet measured with real models.** It will be measured in the paid
  guard runs.

## H1 probe (no change yet)

[`analysis/tools/process_probe.py`](analysis/tools/process_probe.py), with
output [`analysis/process_probe_train_v1.out`](analysis/process_probe_train_v1.out).
`train` v1's code, with no model answering:

| Stated procedure | What the code did |
|---|---|
| Tell the total before checking out | It sent the total, then checked out. The code does this itself (`tell_total`). |
| Confirm the basket and wait for a yes before checking out | **It checked out with no message** |
| Ask which brand the shopper prefers before choosing | **It carted and checked out with no question** |
| Before ending without a purchase, say what was missing | **It ended with no message** |
| "If the price changes, check with me" | Timed as `order`; there is no event timing |

**Cause found in code.** Every stated procedure except telling the total is
carried out only through the gate's model call.
- When that call returns nothing, the gate lets the order or ending go ahead
  with the procedure undone. That happens when the budget ceiling, credit or
  time is spent.
- `gate('choose')` is never called.
- An event-conditional procedure has no timing.

Race 49 is consistent with this: process misses rise to 71-84% in episodes of
50 or more steps. But a confirmation message after the last cart change does
not separate passed orders from process-missed ones. So this defect is
confirmed in code, and its share of the race misses is not yet known. Race 50
will show it for `train` v1, whose ceiling is tighter than `sasu_v8`'s.

## Package 2: H1, stated procedures carried out by code when the gate's model gives no answer

- **Root cause.** It was found by the probe and is confirmed in code. Every
  stated procedure except telling the total was carried out only through the
  gate's model call.
  - When the call returned nothing, the gate let the order or ending go ahead
    with the procedure undone. That happens when the budget ceiling, credit or
    time is spent.
  - `gate('choose')` was never called, so procedures due before choosing were
    prompt text only.
  - An event-conditional procedure was timed `order` and had no condition.
- **Wrong assumption.** "The gate's model call always answers, so a procedure
  can be left to the model."
- **General change:**
  - **Code fallback** (`code_gate`). If the gate's model call gives no answer,
    the code sends the procedure's message itself, using the stage's reserved
    messages:
    - before the order: the basket's line count and total, with "Shall I go
      ahead?" for an approval step;
    - before choosing: the step's question;
    - before ending: which item could not be found.

    A reply that asks to hold or change (`HOLD_REPLY`, for example "No, don't
    order yet" or "instead"; non-committal replies such as "no opinion" are
    not holds) stops the order so that the agent acts on it.
  - **The gate before choosing** runs once, before the first item goes in the
    cart, on the model's path (the cart call) and on both code paths
    (`run_cart`, `set_cart`).
  - **Conditional steps** ("if the price changes …", `CONDITIONAL_STEP`) are
    tagged when read and carried out only after an event: a store note or a
    refused checkout.
  - **The message reserve** now keeps one choose-stage message plus the larger
    of the order and end needs (before, only the order's).
  - The model path is unchanged when the model answers.
- **New check.** `checks/process_steps.py`, 7 cases, all with no model
  answering:
  - total before checkout;
  - confirm before checkout;
  - a hold reply, which leaves the order not placed;
  - ask before choosing;
  - say what was missing at the end;
  - a conditional step without an event, which sends no message;
  - a conditional step after a price note, which sends the message.

  New source: 7/7. `train` v1: 2/7.
- **Regression.** All 15 earlier checks give output identical to the baseline.
  `decline_verify` stays 9/9.
- **Gate.** `ok`. Artifact 753,578 bytes, SHA-256
  `99d3ad57a5a048bf95c83293a3e02acab586d4b64ad430d0aea3d9e855130a32`.
- **Open.**
  - The race share of this defect is not known; race 50 will show `train`
    v1's.
  - The real-model path is measured in the paid guard runs.
  - The wording was tuned offline, to read naturally to a shopper.

## Package 3: H6, a capability range is read as a range the listing must reach

- **Root cause.** Qualifying `t-fc0b16b797` failed in both runs. "Power lenses
  go up to +/- 6.00" says how far the product's range reaches, but the code had
  no rule for capability ranges:
  - "0.1-0.4" was neither ruled out nor proven, the model carted it, and the
    checkout gate let it through;
  - the same gap read "80 kg" as **proven** for "supports up to 100 kg"
    (`train` v1, `checks/reading.py`).
- **Wrong assumption.** "'Up to X' in a requirement always bounds the value
  from above."
- **General change** (`REACH`, `_reach_bound`, `_reach_state`, used in
  `ruled_out` and `states_needs`):
  - A requirement that states a capability range ("up to +/- X", "±X", or
    "go/reach/support/handle/cover/extend/accommodate up to X") is met only
    when a value the listing states under that property reaches X.
  - A symmetric range must be reached on both sides: a "±" value, or a
    negative and a positive value.
  - A stated range that falls short, or covers one side only, contradicts the
    requirement. One that reaches it proves it.
  - Unsigned values leave the case to the older rules.
  - Plain limits ("up to 30 mm", prices) keep their old reading.
- **New check.** `checks/reading.py`, 9 cases:
  - "0.1-0.4" ruled out;
  - "-6.00 to +6.00" and "+/- 8.00" proven;
  - minus-only "-50~-600" ruled out;
  - unsigned "150, 250, 400" not proven;
  - "80 kg" against "supports up to 100 kg" ruled out, "120 kg" proven;
  - the plain limit "25 mm" against "up to 30 mm" unchanged;
  - the real glasses shelf with the model's "0.1-0.4" line carted: no listing
    bought.

  New source: 9/9. `train` v1: 3/9.
- **An error caught during the work.** A first draft let any value of
  magnitude at least X prove a symmetric range, and skipped the older rules
  for range needs. On the real glasses shelf it then swapped in
  `p-157ef9be5f9a` ("150, …, 400", unsigned), which the judge rejected 6 times
  out of 6. The rule above, with the sign condition and the older rules kept
  for unsigned values, fixes it. The check now holds the shelf case.
- **Regression.** All 15 earlier checks are identical to the baseline.
  `decline_verify` stays 9/9 and `process_steps` 7/7.
- **Gate.** `ok`. Artifact 755,691 bytes, SHA-256
  `150cda09d44d113b141c0f0ab4e01e2f2e230b46e30275fcaa8eeb6f149d9593`.

## H5, title contradiction: deferred, no general mechanism found

- **The case.** Qualifying `t-6d9462687c`. All eight candidates state "table
  base: solid", and the one bought says "Metal Legs" in its title.
- **Why no rule.** Reading "Metal Legs" as contradicting "solid table base"
  needs word meaning. No other listing on the shelf offers a different
  table-base value, so a shelf-based word rule would not have caught it.
  A rule written to catch this one title would fit the case, which the
  root-cause method forbids.
- **What happens next.** H5 is left out of this version. If race 50 shows the
  pattern again, a general mechanism will be sought, for example the final
  check model reading titles against the requirements.

## Paid guards on packages 1-3 (run23, run24) and their adjudication

**Comparison with `train` v1 on the same goals.**

| | `train` v1 | Packages 1-3 |
|---|---|---|
| R20 replica, 30 goals | run22: 28/30 plus 1 unjudged; $0.0142 per episode | run23: **28/30**; $0.0140 per episode |
| Four-goal baskets: goals, complete | run20: 15/24, 2 | run24: 13/24, 2 |

**Basket by basket (run20 → run24).**

| Basket | run20 | run24 | Note |
|---|---|---|---|
| 1 | 1/4 | **2/4** | The cola goal now right |
| 2 | 3/4 | **4/4, complete** | |
| 3 | 3/4 | 3/4 | |
| 4 | 4/4, complete | 4/4, complete | |
| 5 | 4/4, complete | **declined** | See below |
| 6 | declined | declined | |

**Adjudication of the losses.** The losses are not caused by the packages.
- **Basket 5's decline.**
  - **No package code ran.** Its trace has no `code_gate`, `gate` or
    `decline_proven_basket` event, and its needs carry no capability range,
    so `_reach_state` never applied.
  - **The brief changed.** run20's brief wrote the shirt as "material:
    polyester", the store's attribute name. run24's wrote "fabric:
    polyester". The forced finish's strict reading then ruled the shirt out
    (`ruled_decline`), and with no partial basket allowed the whole basket
    ended.
  - **This is a known cause.** It is fork_1's open cause 2 (a requirement
    written under a property name the store does not use), and the same
    shirt blocked a basket in run17.
  - **Root cause still to pin down.** Offline, with the catalogue's records,
    "fabric: polyester" does not rule the shirt out. The run's basket world
    uses race-48 forms, so the exact ruled reason needs a replay of the run.
    The fork_1 replay tool cannot load Sasu-line agents, which import their
    proxy clients at import time.
- **run23's not-best (`t-b47de9595e`).** No package code ran in that episode
  (no gate events). The model picked a dearer cardigan. This is model
  variance.

**Guard verdict.**
- **Replica:** met. 28/30 against the threshold of 27, with no new
  contradicted order from the packages.
- **Baskets:** below `train` v1 on the raw count (13 against 15 goals). Pair
  by pair, both losses trace to the model's brief, not to packages 1-3, and
  two goals were gained.
- **Final paid guards** run on the final candidate before the freeze.

## Package 4: a contradicted cart line is not ordered when too few steps are left for the holds

- **Root cause** (found by run23):
  - On the glasses task the checkout gate refused the model's contradicted
    line `p-749e25fece7c` twice; package 3 worked.
  - The model then checked out `p-f19f3add8927` (lens power "0.1", "0.1-0.4")
    at step 36 of 38.
  - With two steps or fewer left, `call_reply` skipped the holds, so a cart
    line its own record contradicts was ordered unchecked.
- **Wrong assumption.** "Near the step limit, any checkout beats running out
  of steps." Under all-or-nothing scoring a contradicted order scores 0,
  while ending without a purchase in the same one step can be right.
- **General change.** When the model calls the checkout with too few steps
  left for the holds, the code still reads the cart with the checkout gate's
  reading (`ruled_lines(read=True)`). If a line is contradicted, it ends
  without a purchase instead (`late_ruled_decline`). A cart with no
  contradicted line is checked out as before.
- **New check.** `checks/late_buy.py`, 2 cases:
  - the real glasses shelf with "lens power 0.1" carted and two steps left:
    declined;
  - a sound cola cart with two steps left: bought.

  New source: 2/2. `train` v1: 1/2, buying the contradicted glasses.
- **Regression.** All 15 earlier checks are identical to the baseline. The
  new checks hold: `decline_verify` 9/9, `process_steps` 7/7, `reading` 9/9.
- **Gate.** `ok`. Artifact 756,388 bytes, SHA-256
  `a9f18c3a733c2e7c1b279e180308633f100f9f0565578a206d1262648173c1f8`.

## Open, found during the guards (resolved below as package 5)

**Property names the store does not use.** The cases are basket 5
("fabric" for "material") and fork_1's "style: formal" and "type: large
serve pack". The cause is shared by both forks.
- **Needed first:** a replay tool for Sasu-line agents, so the run's exact
  ruled reason can be read.
- **Then:** a general binding of a requirement's property name to the store's
  attribute.
- **Evidence:** run17, run24 basket 5 and fork_1 run29.

## Tool: exact replay of paid basket runs for Sasu-line agents

[`analysis/tools/basket_replay.py`](analysis/tools/basket_replay.py) serves a paid long-basket run's recorded model
output back in call order against a fresh replica basket world, at no cost. It reuses fork_1's replay machinery and adds
three things the paid runner does for Sasu-line sources: it stubs `src.agent.proxy_client` before import, answers
batched actions with HTTP 422, and clears `_llm_short`.

**Check of the tool.** Run24's basket 5 replayed on the measured bytes (`150cda09…`) reproduces the run exactly: 16 of 16
calls match, no divergence, and the basket ends declined.

## Package 5: a value stated under a twin key stops the silence rule

- **Root cause.** It was read from the exact replay of run24's basket 5:
  - The brief wrote the shirt's requirement as "fabric: polyester".
  - In the race-48-form basket world, some listings carry the key "fabric",
    so `shelf_states('fabric')` is true. The shirt states "60% polyester fiber
    …" under "material" and has no "fabric" key.
  - The silence rule (a listing silent on a property its shelf states is
    unmet) ruled the shirt out (`why: "fabric: polyester"`, read mode). The
    forced finish then ended the whole basket.
  - fork_1 met the same cause with "style: formal" and "type: large serve
    pack".
- **Wrong assumption.** "A property is identified by its key spelling alone."
- **General change** (`held_under_twin`, `twin_keys`, `short_pairs`):
  - Before the silence rule rules a listing out, it checks whether the
    listing states the requested value under a twin key.
  - A **twin key** is a key that never appears on the same read listing as
    the property's own key. A key that co-occurs with the property's key is a
    different property.
  - Only the attribute block and short fields count, not the title or
    description. Numeric and negated values are excluded.
  - The change never makes a listing proven, and contradictions are
    unchanged.
- **An error caught during the work.** A first draft let a value under any
  other key stop the silence rule. `value_match` on the real records then
  showed 2 judge-rejected listings moving from "ruled out" to "open":
  - "occasion: formal" against a listing stating "style: formal";
  - "colour: brown" against "options: brown / 35".

  The judge treats those as different properties. The co-occurrence condition
  separates them, and `value_match` is identical to the baseline again.
- **New check.** `checks/twin_keys.py`, 4 cases:
  - the value under a twin key: not ruled out;
  - another value under the twin: ruled out as silent;
  - another value under the property's own key: ruled out;
  - the value under the property's own key: not ruled out.

  New source: 4/4. `train` v1: 3/4.
- **Replay evidence** (approximate after the divergence point):
  - On run24's recorded output: basket 5 now completes (4/4). Baskets 1-4 do
    not diverge and keep their outcomes. Total 17/24 goals, 3 complete,
    against run24's measured 13/24, 2 complete.
  - On run20's (`train` v1's) recorded output: 18/24, 3 complete, against
    15/24, 2 complete.
  - Basket 6, declined by the model in runs 08-19, completes through package
    1 (`decline_proven_basket`).
  - Basket 4 drops from 3 to 2. It diverges at call 6, where the new choose
    gate makes a model call the recording does not have. The replay then
    served nothing usable, and the code fallback sent the message. This needs
    the paid measurement.

## Package 2 follow-up: the choose-stage fallback shows the item's options

The run20 replay showed a real choose-stage procedure: "Show the shopper what
the shelf offers for the cola and wait for their cue". The fallback worded it
as "could you tell me Show you …".
- **Change.** A choose-stage step that asks to show, list or present the
  options (`SHOW_STEP`) now gets a message listing the named item's top
  candidates with prices (`shelf_offer_text`), ending "Which would you like?".
- **Check.** `checks/process_steps.py` gains that case: 8/8. `train` v1 gets
  2/8.

**Gate after packages 1-5.** `ok`. Artifact 759,342 bytes, SHA-256
`24d6effde90019d266b78759ca688396062da636912e7b9ef0698a9c9d3295fb`. All 15
earlier checks are identical to the baseline, and the new checks pass:

| Check | Result |
|---|---|
| `decline_verify` | 9/9 |
| `process_steps` | 8/8 |
| `reading` | 9/9 |
| `late_buy` | 2/2 |
| `twin_keys` | 4/4 |

## Paid guards on packages 1-5 (run25, run26) and their adjudication

**Comparison on the same goals.**

| | `train` v1 | Packages 1-3 | Packages 1-5 |
|---|---|---|---|
| R20 replica, 30 goals | run22: 28/30 | run23: 28/30 | run25: **26/30** |
| Four-goal baskets: goals, complete | run20: 15/24, 2 | run24: 13/24, 2 | run26: **20/24, 4** |

**Basket by basket** (numbering as in the package 1-3 table).

| Basket | run20 | run24 | run26 | Note |
|---|---|---|---|---|
| 1 (`t-0040fbe66b+…`) | 1/4 | 2/4 | 1/4 | Three hidden needs not drawn out; 7 model calls in 27 steps |
| 2 (`t-38edeb49f9+…`) | 3/4 | 4/4, complete | 4/4, complete | |
| 3 (`t-56b3551396+…`) | 3/4 | 3/4 | 3/4 | The cola goal (`t-6fd2a792df`), see below |
| 4 (`t-2f74bb051d+…`) | 4/4, complete | 4/4, complete | 4/4, complete | |
| 5 (`t-9bcd8e8a37+…`) | 4/4, complete | declined | **4/4, complete** | Package 5 |
| 6 (`t-b47de9595e+…`) | declined | declined | **4/4, complete** | Package 1 |

**The replica run is not a clean measurement.** 184 model calls were refused
for credit, 88 of them the planner's, in 24 of 30 episodes; run23 had 10
refusals and run24 none. The planner chooses the interview questions that draw
out hidden needs, so the refusals bear on needs-not-found and request-not-met
outcomes. The 27/30 guard cannot be read as met or missed from this run.

**Adjudication of the four replica losses.**
- **`t-3254025544` (request not met, 2 refusals) and `t-32cbbe307e` (not the
  best, 10 refusals).** No package event in either trace. Model variance,
  with the refusals as a possible factor.
- **`t-fc0b16b797` (glasses, request not met).** A code cause, removed by
  package 6:
  - the model correctly tried to end without a purchase after two refused
    checkouts;
  - the late review's model audit named `p-115ec17d0fa9` (lens power "-600",
    stated as "up to +/- 6.00") as a fit, so the decline was held;
  - the model then checked out that listing at step 36 of 38, when the
    ruled-out hold no longer runs (`tail() + 2` steps or fewer) and package 4
    covered only two steps or fewer;
  - offline, the code's own reading rules `p-115ec17d0fa9` out.
- **`t-6fd2a792df` (cola, needs not found).** A code cause, removed by
  package 7. `train` v1 passed it in run22, where the interview drew out the
  hidden need "pack type: single":
  - in run25 the interview's pack-size question drew "no opinion" (the
    shopper's answers vary between runs);
  - the choose gate's message drew the need; that part worked;
  - the reply to the model's cart call said "Fix the cart for it, then check
    out again", order-stage wording for a cart call that had not run. The
    model set the need aside as a note "that didn't come from you" and carted
    the single can `p-49ac068a9d5b`;
  - the four listings read state "pack size", never "pack type". The search
    for listings stating a newly told value ran only at the order stage, so
    the checkout gate had no evidence to rule out a listing that states no
    pack type. The empirical label of that order, from 28 real episodes, is
    needs not found;
  - the choose gate stayed due and ran its model call again, which could have
    spent another of the task's three messages.
- **run26 basket 3** bought the same can, but there the choose gate's message
  drew no need ("I'm open on that"). Package 7 does not change that case. The
  hidden need was never stated, which is the interview's open cause.

## Package 6: a late review cannot hold a decline on a listing the code rules out

- **Root cause.** See `t-fc0b16b797` above. Two gaps:
  - the late review trusted its model audit's list of fits, even for a
    listing the code's own reading rules out;
  - the late check of package 4 covered two steps or fewer, while the
    ruled-out hold stops at `tail() + 2` steps.
- **Wrong assumptions.**
  - "The audit model reads a capability range as well as the code does."
    run25 shows it reading "-600" as within "+/- 6.00".
  - "The holds still run at three steps left." They do not.
- **General change.**
  - The late review drops a named fit that `ruled_out` rules out
    (`code_rules_out`, trace `audit_fit_dropped`).
  - The late check runs whenever the model checks out with between one step
    and `max(hold_steps, tail() + 2)` steps left.
- **Check.** `checks/late_buy.py` gains two cases:
  - the glasses with three steps left: declined;
  - a stubbed audit naming `p-115ec17d0fa9` and `p-f19f3add8927`: the late
    review no longer holds.

  New source: 4/4. `train` v1: 1/4.
- **Replay.** Not possible for this run: the fork_1 replica replay diverges at
  call 2 even on the measured bytes, so the run cannot be reproduced offline.
  The offline cases stand as the evidence.

## Package 7: a requirement stated in reply to the choose-stage procedure

- **Root cause.** See `t-6fd2a792df` above.
- **Wrong assumption.** "A requirement stated at the choose stage needs no
  search of its own, because the model will search before it orders." The
  model had already read four listings and carted from them.
- **General change.** In `gate`:
  - a requirement stated in reply to a gate's message, at the choose or the
    order stage, is followed by the search for listings that state it
    (`late_value_search`);
  - at the choose stage the reply asks for a choice before anything goes in
    the cart;
  - the choose procedure counts as done once its message has gone out.

  The order stage's wording and behaviour are unchanged.
- **New check.** `checks/choose_told.py`, 6 cases on the replica's real cola
  shelf with the four listings run25 read, the gate's model stubbed with
  run25's two answers:
  - the cart call is held and the reply names the requirement;
  - the reply does not ask for a second checkout;
  - a search follows the message;
  - a listing stating "pack type: single" is read;
  - no second gate run and no second message;
  - the checkout reading rules out `p-49ac068a9d5b`.

  New source: 6/6. Packages 1-5 (`24d6effd…`): 1/6, reproducing run25 (four
  gate model calls, the checkout wording, no search, the can not ruled out).
  `train` v1: 1/6; it has no choose gate.

**Gate after packages 1-7.** `ok`. Artifact 760,060 bytes, SHA-256
`a98e7064b554081faa8537d55f0c3301585aece1647fa9e14d76b1f605384f2d`. All 15
earlier checks are identical to the baseline, and the new checks pass:

| Check | Result |
|---|---|
| `decline_verify` | 9/9 |
| `process_steps` | 8/8 |
| `reading` | 9/9 |
| `late_buy` | 4/4 |
| `twin_keys` | 4/4 |
| `choose_told` | 6/6 |

## Final paid guards on packages 1-7 (run27, run28) and the freeze

Both runs measured `a98e7064…` with no credit refusal, so they are clean
measurements.

| | `train` v1 | Packages 1-7 | Guard |
|---|---|---|---|
| R20 replica, 30 goals | run22: 28/30; $0.0142 per episode | run27: **28/30**; $0.0138 per episode | 27/30: **met** |
| Four-goal baskets: goals, complete | run20: 15/24, 2 | run28: **20/24, 4** | Not below `train` v1: **met** |

**Basket by basket.** run28 matches run26 on every basket: baskets 2, 4, 5
and 6 complete, basket 1 at 1/4 and basket 3 at 3/4 (the cola goal).

**Adjudication of the two replica losses.** Neither is caused by packages
1-7.
- **`t-6fd2a792df` (cola, needs not found).**
  - This time the interview drew out "pack type: single" (as in run22), and
    the value search ran: "single sugar free" and "single" gave no cola row.
  - The model then carted the single can `p-49ac068a9d5b`, as it did in
    run25. In run22 the same model output searched again ("single cola sugar
    free can"), opened `p-06d9cce41aa6` and bought it. run22's value search
    gave the same empty result.
  - The choose gate ran after the model's choice and drew no requirement.
  - So the difference from run22 is the model's own search, not the code.
  - A shared weakness, also in `train` v1, is recorded below as H7.
- **`t-a9bf915ffc` (sweatshirt, ended without a purchase).**
  - The path matches run22, run23 and run25: the checkout gate ruled out
    `p-eb4d46dfb609` on "sleeve length: not short" and swapped in
    `p-6a8a72d6e843`, the order labelled correct in 61 real episodes.
  - This time the checkout check's model refused it: "the cart line is the
    Black / Small (S) variant". It read the listing's "options" value as the
    cart line's size. In the three earlier runs the same check passed it.
  - The model swapped back to `p-eb4d46dfb609`. With one step left, package
    4's late check ended without a purchase (`late_ruled_decline`).
  - Buying `p-eb4d46dfb609` is labelled request not met in 36 real episodes,
    so the decline lost nothing. The loss came from the check model's
    refusal, recorded below as H8.

**Freeze.** `python3 -I forks/fork_1/build_fork.py --line fork_2 --freeze
--label "U1 (packages 1-7)"`, on build commit `cda1bd9c2`:
- version file [`agent_v1.py`](agent_v1.py) with record
  [`agent_v1.json`](agent_v1.json);
- 760,060 bytes, SHA-256
  `a98e7064b554081faa8537d55f0c3301585aece1647fa9e14d76b1f605384f2d`;
- all gates pass, with the same accepted collisions as version 0 (the common
  words "free" and "single");
- structural Jaccard 0.864 against `sasu_v8` (version 0: 0.890).

The staged copies of run27 and run28 equal `agent_v1.py` byte for byte, and
are left out of the commit. Submitting version 1 (`train` v2) is the author's
decision, after the wallet and hotkey check.

## Open causes for the next version

- **H7: value-search queries omit the item's name when several values are
  searched.**
  - `word_tries` adds the item's name only when one value is searched.
  - With "pack type: single" and "dietary need: sugar free" it searched
    "single sugar free" and "single", and found no cola row in run22, run23
    and run27.
  - In run22 the model's own query, "single cola sugar free can", found the
    right listing.
  - Not yet tested against the replica's search or real race searches.
- **H8: the checkout check's model reads a listing's variant label as the
  cart line's attribute.**
  - run27, `t-a9bf915ffc`: "options: Black / Small (S)" refused a listing
    whose "size" lists Large and whose order is labelled correct.
  - The code's own reading proves the line states every need.
  - A general change would weigh a check refusal against `states_needs`, as
    package 1 does for a model decline and package 6 for the late review.
    That needs evidence beyond one episode.
- **H5** (title contradiction) stays deferred. The interview not drawing out
  a hidden need (run26 and run28 basket 1, run25's cola) is the main
  remaining source of needs-not-found. Race 50's data will rank it.
