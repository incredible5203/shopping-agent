# fork_2 next version (`agent_v1.py`, `train` v2 if submitted): build log

Kept by Kevin's session under the
[confirmed plan](update-plan-train-v2-2026-12-10.md). Each entry gives the
cause it removes, the general change, the evidence, and the checks and gate
it passed. The working source is `agent.py`. Nothing is frozen until the
gates and paid guards pass.

**Paid runs.** On December 10, 2026 the user approved the paid evaluations
the update needs and allowed them without asking each time ("갱신에 필요한
유료판정은 승인한다. 허가를 받지 않고 유료판정을 진행해도 된다. 진행기록은
정확히 남기시오."). Every paid run is recorded in the table below with its
command, cost and result. The D-F2-1 figure of $5 remains the planned budget.

| Run | When (UTC) | What | Bytes measured | Cost | Result |
|---|---|---|---|---|---|
| none yet | | | | | |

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
