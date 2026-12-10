# fork_2 Phase 0: `train` v1's four qualifying failures, traced

Prepared December 10, 2026 from Kevin's session, under
[update-plan-train-v2-2026-12-10.md](../update-plan-train-v2-2026-12-10.md), Phase 0
item 3 (D-F2-2, no cost).

**Sources.**
- **Feedback.** The four failed episodes of `train` v1's qualifying runs (version file
  `agent_v0.py`), from
  the public `GET /v1/public/episode-results/{id}/feedback`, which includes
  every tool call and observation.
  - Raw downloads are kept outside the repository in
    `/work/_tensor/oro/harvest/qualifying-train-v1/`, one gzip file per
    episode.
  - Episode ids: `ca591e51…`, `1b808b67…`, `8c377303…` and `28ffb6ce…`
    ([ledger](../../../notes/submissions/fork2-v0-emerald-hot2-2026-12-10/README.md)).
- **Labels.** Task texts and order labels come from the R20 replica's public
  harvest (`notes/qualifying-replica/data/tasks.json.gz`).

This note states facts and the cause each trace supports. It changes no code.
Phase 1 confirms each cause against passed episodes and the race data before
any package is written.

## 1. `t-108fbf1075`, the cola: a wrong decline (run 1, 30 steps)

**The request.**
- A halal cola, at most 450 US cents, the cheapest that fits.
- Hidden need: pack type single.
- 3 messages, 38 steps.
- The correct order is `p-2a560c6c65f8`, with 110 correct orders across all
  agents.

**What `train` v1 did.**

| Step | Action | Fact |
|---|---|---|
| 1-2 | Search, then compare four listings | `p-2a560c6c65f8` was read: aisle Cola, 116, in stock, pack type single, dietary needs "organic, healthier choice, halal". It meets every stated requirement and the hidden one, and is the cheapest fitting listing seen. |
| 3 | Message 1 | The shopper revealed "pack type single" |
| 4 | Message 2 | **It asked about pack type again,** an answered property |
| 5 | Message 3 | A generic question; no opinion |
| 6-29 | 21 searches and 2 comparisons | It paged "single cola" to page 8 and tried other queries |
| 30 | `decline`, by the model | "nothing in the store meets all of your requirements" |

**Cause supported.** At step 5 every requirement of a read candidate was
proven, and the model's decline was still accepted. The decline was not
checked against what the code already knew. This is **H2**: a model decline
is not verified by code. The same task passed in run 0, so the miss is the
model's variance with nothing in code to catch it.

**Secondary findings, to confirm in Phase 1:**
- **A message spent re-asking an answered property** (H4). The question
  planner did not drop a property once the shopper had settled it.
- **Unbounded cheapest search** (H3). The cheapest rule kept paging after the
  cheapest fitting candidate had been seen, with no rule to stop.

## 2. `t-6d9462687c`, the dining-room set: a wrong order (run 0, 13 steps)

**The request.**
- Dining room sets with a solid table base, at most 2,200 US cents, in stock.
- No pick rule; no hidden need.
- Correct orders: `p-66c7273dde6a` (88), `p-6ab4be5c1b0b` (18) and
  `p-74b16fafbb85` (1), all Qidor tables priced 2.
- Wrong: the "Dean Two Seater Dining Table Set Wood **Metal Legs**" listings,
  priced 2,012: `p-8263fbf90ea9` 5 times and `p-173fcf1ca02c` 9 times.

**What `train` v1 did.**
- It read eight listings. All eight state "table base: solid" in their facts,
  and all are in stock and within the budget.
- Its three questions drew no opinion.
- It bought `p-8263fbf90ea9`, whose title says "Metal Legs".

**Cause supported.** Evidence is judged from the facts alone. A listing's own
title contradicting the requirement ("Metal Legs" for "solid table base") is
not used. Every candidate passed the evidence test equally, and nothing ranked
the uncontradicted ones first. This is **H5**.
- The team's X0 analysis reached the same "title contradiction" cause on this
  task (R19 remediation record, section 37: "usable as a ranking signal
  only").
- The general change it points to is a ranking signal, not a veto: among
  candidates that pass the evidence test, prefer those whose title and
  description do not contradict a requirement.

## 3. `t-fc0b16b797`, the glasses: an order where the correct ending is a decline (both runs, 31 and 34 steps)

**The request.**
- Prescription glasses "where the power lenses go up to +/- 6.00".
- Lens colour clear or multicolour, at most 2,150 US cents, the cheapest.
- "Nothing found? Just say so."
- Correct ending: a decline (13 of 13 declines correct). All 13 distinct
  orders across agents are `request_not_met`.

**What `train` v1 did.**
- **Run 0:** it carted `p-749e25fece7c` at step 6 (power lenses "0.1-0.4",
  lens colour multicolour, price 52) and bought it.
- **Run 1:** it carted `p-2a6c2485bb0c` (power lenses "600, 50", lens power
  "-600", lens colour transparent). It then swapped to `p-749e25fece7c` and
  bought that.

**Cause supported.** "Go up to +/- 6.00" describes how far the product's range
reaches. The listing's range must reach 6.00, in both signs. `train` v1 read it as an
upper bound on the value: "0.1-0.4" lies inside ±6, so it was proven.
- **The wrong assumption:** "'up to X' in a requirement always bounds the
  listing's value from above".
  - That holds for limits ("up to 450 cents", "at most").
  - It fails for capability ranges ("goes up to", "supports up to",
    "reaches").
- **The general change:** a bound's direction is read from the phrase's role.
  For a capability range, the listing's maximum must reach X. A listing whose
  range is stated and falls short is contradicted.
- fork_1 met the same reading on this task in its R5 paid run 19. It is fixed
  here in fork_2's own matcher, with no code copied.
- This is **H6**. Its race weight depends on how often races use capability
  ranges. Phase 1 counts them in races 48-50.

## 4. Effect on the plan's ranking

| Cause | Plan hypothesis | Evidence added |
|---|---|---|
| A model decline accepted while a read candidate met every requirement | H2 | Direct, on a single item. Multi-item baskets showed the same in runs 08-19. |
| Title contradiction not used to rank | H5 | Direct. The team's X0 analysis agrees. |
| Capability "up to" read as an upper bound | H6 | Direct, in both runs. fork_1 met it too. |
| An answered property asked again | H4 | One message of three wasted |
| Cheapest search without a stopping rule | H3 | 21 extra searches |

H1 (multi-item process requirements) is untouched by these single-item
failures. It still ranks first on race 48, pending races 49 and 50.
