# fork_2 update plan: `agent_v7.py` (R1 and R2)

**Status.** Built on the user's instruction of December 11, about 12:30 UTC: "Keep v6 as the race candidate and
prepare v7 that fixes R1 and R2." (translated). v6 (`2b0bde15…`) stays the race-51 candidate. The user agreed with
R2's scope as stated below, the late review only and not the main checkout ("I agree with the opinion on R2's fix
direction.", translated, about 12:50 UTC). The build is recorded in
[build-log-agent-v7.md](build-log-agent-v7.md).

**Builder and author.** Kevin's session. **Reviewer.** Wesley.

**Baseline.** v6. v7 = v6 plus the two changes below. The findings are from
[Wesley's v6 review](../../notes/review-fork2-v6-2026-12-11/README.md), assessed in
[build-log-agent-v6.md](build-log-agent-v6.md) (the last section).

**Method.** The same as the v4-v6 plans: an invariant defect, its root cause, a general change, and an exact
decision replay. No rule depends on a race's rates, dialect or catalogue.

## R1. A shopper's refusal at the approval step stands

**The defect.** A refusal or a hold at the approval step ends in a purchase:
- when the messages run out, the gate lets the next checkout through (`repeated_no.py`: after three refusals with 3
  messages, after two with 2);
- the episode's final `finish` buys after a "no" when it has no further turn (the v5 review's B5).

**The root cause.** No message left is read as consent:
- `code_gate` returns "go" when `msg_used >= msg_limit` or too few steps are left to ask;
- the gate does not remember the shopper's last answer for the same basket. A hold also bumps `version`, so the
  cart mark alone cannot carry it.

**The change.**
- **Remembering the answer.** A hold or refusal at the approval step is remembered for its basket: the cart's
  contents and the requirements in force (`basket_sig`).
  - It stands until the cart or the requirements change, or a later ask is answered "yes".
- **The gate.** While it stands and no ask can be made (no message left, too few steps, or no ask tool), the gate
  answers "no" with the reason: change the cart, or end without a purchase.
- **The final buy.** `finish` buys only when the gate says "go". When too few steps are left to ask, it also does
  not buy a basket whose refusal stands. Otherwise it goes on to the proven-basket order or ends without a purchase,
  as before.
- **The loop's checkout.** A checkout sent with too few steps to ask is held, without a step, when the basket's
  refusal stands.

**Decision replay.**

| Case | Right outcome |
|---|---|
| `repeated_no.py` with 3 and with 2 messages | No purchase |
| `f1_no_then_buy.py` at every step budget | No purchase after the "no" |
| A "yes" at approval (control) | Purchase |
| "Wait, not yet", then "yes" later (`f1_gate_no.py`, control) | Purchase after the "yes" |

## R2. The late review overrules a decline only with the code's proof

**The defect.** In run44, the decline-correct glasses task (`t-fc0b16b797`) was ordered on a listing whose lens
power does not reach the required "up to +/- 6.00".

**The root cause.**
- The late review (`late_review`, then `complete_cart` on the loop's refuse call) overrules the loop model's own
  decision to end without a purchase on the audit model's opinion alone.
- Two models disagree, and nothing settles which is right.
- The order of authority (v4 plan D2, v5 V2) makes the code's strict proof the judge in that case. D2 already
  orders only a strictly proven basket instead of a decline; the late review does not.

**The change.**
- **The lead.** `late_review` names, for each item, only the audit's fits that strictly prove every requirement in
  force for that item (`line_proven`). If an item has none, there is no lead.
- **The purchase.** `complete_cart` buys a basket only when each of its lines strictly proves every requirement of
  its item. The listing the shopper confirmed is the one exception.
- **Scope.** The main checkout is unchanged. There the loop model has decided to buy, and the check model and the
  code's rulings act as before. Requiring strict proof there would refuse correct orders (v3's audit counted 191).

**Evidence for the scope.** Over every recorded run (replica runs 25-44, baskets 26-45):
- the late review named fits 5 times, all on `t-fc0b16b797` and all labelled wrong;
- 2 of the 5 ended in a wrong order (run25 through the loop, run44 through `complete_cart`);
- the change costs no recorded correct order.

**Decision replay.**

| Case | Right outcome |
|---|---|
| run44's late review rebuilt on the replica's glasses aisle, with the recorded audit reply | No lead, no purchase, the decline stands |
| The same with a fit that strictly states every requirement (control) | It is named and bought |

## Gates

1. **The build gate** and team originality.
2. **The checks.** The new replay check passes. All existing checks pass, including `review_v4_cases`,
   `review_v5_cases`, `d123_replay` and `no_wrong_decline`.
3. **The paid smoke, no regression only.** One replica run and one basket run. They need the user's word on spend:
   D-F2-1 has $0.3986 left.
4. **Freeze** as `agent_v7.py`, then Wesley's review. v6 stays the candidate unless the user chooses otherwise.

## Not in this plan

- B7 (the D2 choose-stage step).
- Shopper answers inside tool results, and D3's value-word search.
- The power-scale reading ("150" for 1.50).
- The confused-reply gap.
