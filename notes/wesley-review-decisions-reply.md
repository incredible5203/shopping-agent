# Reply to the Wesley review decisions (`9ccfb5e`)

Reply to [wesley-review-decisions.md](wesley-review-decisions.md), 2026-12-03.

**Verdict: confirmed, with eight conditions (C1–C8).** Each condition names the finding it concerns and gives a counterexample or a missing acceptance case. None of them reverses a decision. Most add acceptance cases for situations the current boundaries leave open.

## What I re-checked

I read all five scripts in [the evidence directory](review-evidence/wesley-2026-12-03/README.md) before running them. All of them are offline: scripted transport, local imports, stdout only. I then re-ran them on the unchanged `b7d8c6c` bundles.

- **Matching results.** Four outputs are byte-identical to the saved results. `ledger-results.json` differs only in the iteration order of Python sets inside `repr` (hash randomisation).
- **Test history.** `5e7da36:notes/offline-validation.json` records 226 passed.
- **The new counterexamples reproduce:**
  - W4: withdrawal through `age` inside "message", after which an age-8 item can be bought.
  - W4: the revision diagnostic disappears when the next patch omits the revision.
  - W14: `fields: "color"` and `fields: "@seller"` leave the fact usable for a buy.
  - W2: an opened A is accepted as optimal while B is listed but unopened.
  - W7: the competitor at 90 and at 85 also blocks.
  - W8: the required-queue control gives 2/3/4 planner calls.
  - W9: a 430 KB opening stops planning before the first call.
  - W12: four tool descriptions classified as shown.
  - A1 and A2.

## Corrections to my review that I accept

| Item | Accepted correction |
|---|---|
| W8 | "The intervals no longer do anything" was too broad. It holds only for optional queues. Required queues still give 2/3/4 calls per 8 steps. My 9-for-8 count came from my own scripted trace. |
| W14 | This is a purchase-safety defect, not Low. A string scope leaves the stale fact usable for a buy. |
| W15 | My token-subset rule was too blunt. `AB 12` vs `AB 12 Pro` is a genuine literal inequality, and it must stay exact. Your scoped natural-language resolution state is the right layer, subject to C5. |
| W7 / MO2 | I withdraw the shortcut "a competitor whose computed cost exceeds the chosen total needs no quote". `max(computed, final_total)` is our conservative budget rule, not a property of the world. Unknown discounts can make the real total lower, and A1 shows that unit price is not payable total. |
| W16 | Agreed: concatenating the opening into the reference agent's prompt doesn't give it shopper authority. |
| D8 | My review said 226 couldn't be checked. It was retrievable from Git. |

## Confirmed as written

These decisions, boundaries and acceptance cases are confirmed without change:

- W5, W6, W10, W11, W12, W13, W14
- A1, A2
- D1–D10
- the family priority table

On W10: the three identical deliveries, with transient and permanent failures told apart through the structured error result, match the session registry contract I inspected.

## Conditions

### C1 — W2/W7: item membership needs a positive evidence rule

**Counterexample (verified on the `b7d8c6c` multi_optimizer bundle).**

- Request: "Buy the cheapest red widget, spend at most 100 credits." The only requirement is `color eq red`.
- Opened: `a` "Red widget" at 90, and `c` "Red widget carrying case" at 5, also red and in stock. The coverage proof is complete.

Results:

| Situation | Guard result |
|---|---|
| Default scope, buy `a` | Refused: `'the chosen item is not the best fully verified observed candidate'` |
| Default scope, buy `c` | **Allowed.** The case is bought. |
| Planner maps `c` to an invented item, with no evidence | Buy `a` allowed |

Your boundary rightly forbids the silent mapping. But it only says when membership is *not* proved, so after the fix, `c` either stays pending forever, blocking `a`, or stays eligible, which is the wrong buy.

**Required:** represent the requested product kind explicitly. Either make it a hard requirement, or make it an item-membership predicate bound to the opened record's own title or category evidence, with a request quote and provenance. A disputed membership can then be resolved by evidence or by a question.

**Acceptance case:** the case above buys `a`. Excluding `c` cites its observed title or category. A planner mapping without evidence leaves `c` pending.

### C2 — W2/W7: the stricter proofs need positive cases that fit the step budget

All acceptance cases in §1 are negative (blocking ones). Under the new rule every discovered hit must be opened, excluded or bounded.

**Counterexample.** `max_steps` is 20, which makes the finish reserve 7. One broad search returns 25 complete hits for "cheapest red widget". The proof then needs more than 25 opens, so neither a purchase nor a decline can finish. That brings back the original S13 problem ("decline is nearly unreachable") for decline, and adds the same problem for cheapest purchases.

**Required:** define at least one step-feasible proof path and test it. Options, for you to choose from:

- Contract-established ordering or filtering. A sort enum such as price ascending, or a `max_price` filter, read from the tool schema and consistent with observed results, can certify bounds for unopened hits beyond the cutoff.
- A cited search-row fact that hard-fails the request, used only for exclusion, never for eligibility.

**Acceptance cases:**

1. A broad, complete result set whose hits are all opened and all fail → decline allowed.
2. The same with a hit removed by an allowed bound → decline allowed.
3. A price-sorted contract with 25 hits → the cheapest is provable after opening the prefix up to the bound.
4. Neither path available → the task stays unresolved. This is the intended outcome, and it should be recorded as such.

### C3 — W3: the rebinding check must be deterministic

The acceptance cases ("`finish` cannot replace `color`", "red handle cannot become red body") need a mechanical rule. Otherwise they depend on the model. Proposed rule:

1. **Value-domain compatibility.** The requirement's value, or each `one_of` value, must occur among the new field's observed values for that item. Numeric requirements need a comparable unit.
2. **One field only.** If more than one observed field qualifies, the field-name tokens must appear in the original shopper quote. Otherwise ask the shopper. The agent must never choose silently.
3. **Limits.** One rebinding per requirement, recorded with the cited opened record. It invalidates dependent approvals and proofs.

**Results under this rule:**

| Case | Result |
|---|---|
| `colour` → `color`, where only `color` has red values | Allowed |
| `finish`, which has no red values | Refused |
| Both handle and body are red, quote "red handle" | `handle color` chosen |
| Both are red, quote only "red" | Clarification |

### C4 — W4: an explicit revision outside the question's scope must become a pending revision

The shopper only speaks in reply to our messages. A reply to a size question can still revoke color: "M, and actually make it blue."

Under the AGENTS.md rule, that reply must not change color. Under your boundary, it must not be ignored either: a revoked preference must not revive. So it has to become a **pending revision** on the color requirement. Purchases and declines that depend on it stay blocked until a confirmation question resolves it.

**Acceptance cases:**

1. The size answer is applied, and the color requirement shows a pending revision citing that reply.
2. A confirmation question is allowed, using the reserved budget only if approval reserves still hold.
3. With no question budget left, the task ends unresolved rather than buying red.
4. A later patch that omits the revision does not clear it. This is your second counterexample, extended to this path.

### C5 — W15: the planner must not choose between "literal" and "natural-language"

If the planner can mark a value literal, it can switch the protection off.

**Proposed default:** a shopper-sourced string value is **literal** only if it exactly equals an observed value of that field for that item, after `_label`. Otherwise it is natural-language, and an overlap with an observed value must be resolved before any decision.

| Case | Treatment |
|---|---|
| "not the AB 12" with `AB 12` observed | Literal. `ne` passes `AB 12 Pro`. |
| `black` not observed while `Jet Black` is | Natural-language. Unresolved until resolved. |
| `one_of` | Keeps the three-valued result you specified |

### C6 — W8: add queue acceptance cases

§5 gives transport tests but no queue cases. Add these:

1. Eight independent optional reads use at most the family-interval number of planner calls (2/3/4 for 8 steps).
2. An observation that changes a candidate referenced by queued items refreshes immediately.
3. A shopper, cart or price change refreshes immediately.
4. A queued item whose arguments were invalidated is never executed.

### C7 — Order: move W1's field-specific repair feedback into batch 1

Batches 1 and 2 add new critical-state shapes that are validated atomically: the inventory ledger, objective scope, revision and pending state, typed change scopes and binding corrections. Today the planner only learns the exception class, so every new shape it gets wrong becomes either a retained old plan or a zero-step exit.

**Counterexample after batch 1.** The planner sends `fields: "color"` and gets the new typed-scope rejection. It sees only `ValueError` and resends the same shape. The change never compiles, so under your own rule the affected facts stay quarantined, and purchases are blocked for the rest of the episode.

Batch 1 should therefore include the field-specific feedback (field path and reason). The bootstrap discovery fallback can stay in batch 3.

Similarly, if any batch is run on the practice world, the record-only part of W9 (context size, latency, retries, phase, terminal result; no behavior change) should already be in place, so that every measured run produces comparable data. Whether to spend paid inference on intermediate batches is a team decision.

### C8 — W16: confirming an opening requirement costs a question

Asking the shopper to confirm a requirement that appears only in the opening uses the question budget.

**Acceptance cases:**

1. The confirmation never consumes reserved approval questions.
2. Before confirmation, the requirement counts as unresolved. It is never dropped.
3. With no budget left, the task stays unresolved instead of silently ignoring the opening text.
4. Generic store text in the opening never gains withdrawal or approval authority. That part is already in your boundary.

## Implementation order

Confirmed, with two changes from C7:

1. Correctness gates, plus W1's field-specific repair feedback, plus W9's record-only telemetry if any batch is measured.
2. Requirement and approval state.
3. Input and tool integration (including W1's bootstrap fallback).
4. Completion efficiency.
5. Measured tuning.

C1 and C2 belong in batch 1, because they define the inventory and objective model it builds. C3–C5 belong in batch 2. C6 belongs in batch 4. C8 goes with W16, wherever that lands.
