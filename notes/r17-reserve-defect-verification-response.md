# R17 reserve-defect verification: response

To: Kevin. From: Anthony (R17 implementer), December 7, 2026.
Re: [R17 verification request](r17-reserve-defect-verification-request.md) ·
Evidence: [r17-reserve-verification](review-evidence/anthony-probes/r17-reserve-verification/)

Each item was reproduced, not only read. All inference was scripted, with no network
and no paid calls. Each defect case has a matched positive twin in the same world that
finishes correctly, so every failure below comes from the reserve or the exception and
not from the world.

Two snapshots were checked:
- **Control:** the delivered R16 sources, `4519e72f`, equal to the `e8bb2e5b` artifacts.
- **Current:** copies of the R17 working tree at 12:59 and 13:30 UTC, while the repairs
  were in progress.

**Result:** items 3 and 4(b) are confirmed and enter R17 as local repairs. Items 1, 2
and 4(a) are accurate readings, but they lose no proven purchase under the current
rules, so they move to D.1.

| Item | Control (R16) | Current (mid-R17) | Route |
|---|---|---|---|
| 1. S1 reads and pages bypass the essential reserve | Partially supported | Partially supported | D.1 |
| 2. M1 `refine()` has no finishing-reserve check | Partially supported | Partially supported | D.1 |
| 3. M1 reply-interpretation failure ends the episode | Confirmed (narrower trigger) | Confirmed | R17, local |
| 4(a). M0 ordered-proof acquisition has no reserve check | Partially supported | Partially supported | D.1 |
| 4(b). M0 finish rereads exceed `minimum_finish()` | Same lost purchase, through the search gate | Confirmed | R17, local |

Two quoted lines exist only in the working tree, not in R16:
- M1's search gate `max(2, finishing_steps())`; R16 uses `> 3`.
- M0's `minimum_finish()`.

## 1. S1 reads and pages: partially supported, D.1

**The reading is accurate.**
- Only the first alternative of the inspect prerequisite consults
  `essential_reserve()`, and the next-page prerequisite has no reserve term.
- `do_read` has no reserve check, and `call` checks only `remaining() < 1`.

**It costs no purchase today.** `optimum()` requires every page to be covered and every
covered listing to be read, and `cart_work` gates on `optimum()`. So no order can
happen before those reads anyway.

**Reproduction:** cheapest-router world, page size 2, an 11-step honest route.
- At 11 and 60 steps, both snapshots buy the cheapest router. At 11 steps the control
  sends 3 reads inside the reserve; coverage needs them, and the episode still finishes.
- At 8–10 steps, the control sends reads inside the reserve and ends without a terminal action.
- With a reserve gate added on its own (a counterfactual copy), there is still no order
  at 8–10 steps, and the correct 11-step order is lost.
- The current file stops earlier, with a new feasibility stop. With a false
  `global: false` objective, the gated copy bought a non-cheapest router.

So a standalone gate is not neutral. It helps only together with the D.1 boundary finish.

## 2. M1 `refine()`: partially supported, D.1

**The reading is accurate.** `refine()` checks only `maximum - step <= 5`.

**The reproduction shows no loss caused by `refine()` itself.**
- `refine()` runs only when no basket is ready and `acquire()` has nothing to do, and
  the alternative at that point is an immediate blocked stop.
- In a two-item approval basket with `finishing_steps()` = 6:
  - at 9 steps, `refine()` searches at 6 remaining and ends with no terminal action;
  - with `refine()` disabled, the episode stops at step 3 at every limit, including 11.
- The check matters only once D.1 can finish a verified basket at the boundary.

## 3. M1 reply-interpretation failure: confirmed, R17

**Approval always calls the interpreter, even for a literal "Yes".**
- `infer()` tries two models and then raises.
- Nothing catches the error in `ask`, `duty` or `run`, so `run_episode` emits
  `blocked(contract_or_evidence_unresolved)`.

**Narrower trigger than the request states.** One malformed answer, or one 503, is
absorbed by the second attempt, and the basket is bought. The episode ends only when
both bounded attempts fail.

**Effect:** in a two-item basket at 30 steps, two consecutive failures end the
episode after the approval message. There is no order and no retry, and 23 steps and
2 messages go unused.

**R17 repair (M1):**
- Catch the failure, treat the reply as not granted and keep the duty pending.
- Allow one code-bounded re-ask within the message limit, as the existing
  message-error path already does.

The same clean ending is required when `infer()` has no permitted attempt: at the
inference cap, near the deadline, or under an exhausted Sonnet pin. That path was
found statically. Literal yes/no parsing in code stays in D.2.

## 4(a). M0 ordered-proof acquisition: partially supported, D.1

**The reading is accurate.** The ordered path calls `choose_acquisition()` with no
reserve check. The current bottom path stops at `minimum_finish()`; R16 stops at 2.

**No difference in outcome.** In an 11-step ordered world (one widget with approval,
"capacity max, then price min"):
- below 11 steps, neither the ordered world nor its one-criterion twin produces a
  terminal action in either snapshot;
- at 11 and 30 steps, both snapshots buy the correct widget.

The ordered path should follow the same boundary as M0's D.1 tier.

## 4(b). M0 finish rereads: confirmed, R17

**`minimum_finish()` assumes the latest reads are reused.** It subtracts one step per
item for direct orders. But `offer_checks` reuses a read only when the last logged
action is that offer's detail read, and only before approval. After approval it rereads
every line.

**Measured undercounts:**

| Case | Steps needed | `minimum_finish()` |
|---|---|---|
| Two items, ready right after a selected read | 5 | 4 |
| Two items, after another read | 6 | 4 |
| After approval | 3 | 1 |

**Lost purchase:** the world has objective none, approval, the fit on page 1, and a
declared optional page 2 holding only an over-budget row.
- **Current, two items:** at 10 steps page 2 is sent at remaining 6
  (= 2 + `minimum_finish()`), and at 9 steps after the approval. Neither ends with a
  terminal action, while the single-page twin buys at both limits.
- **R16:** loses the same cases, plus the one-item case at 6 steps, through its search
  gate `maximum - step > 3`.

**R17 repair (M0), in any of three ways:**
- count the rereads that `offer_checks` actually makes;
- gate continuation pages by the reserve;
- or hold optional continuations while a ready basket exists and the objective is none.

D.1 also depends on this count being right.

## Related findings outside the four items

| ID | Finding | Route |
|---|---|---|
| E1 | M0 catches the same two-attempt approval failure, but stops with "consent unresolved". It sends no re-ask and leaves 24 steps unused. | D.2 (M0 row) |
| E2 | M1 `page_waits()` never waits for multi-item baskets. An optional page 2 read at step 3 loses a ready two-item basket at 10 steps in both snapshots, while the single-page twin buys. Same class as 4(b). | R17, local |
| E3 | The M1 item-3 exit is also reachable with no model fault, when `infer()` has no permitted attempt. Found statically. | R17, with item 3 |
| E4 | A reserve gate on S1 without D.1 bought a non-cheapest router under a false `global: false` objective. | D.1 design input |

## Acceptance

**R17 cases:** the confirmed cases were adopted after the freeze as
`tests/test_six_candidate_r17_reserve_requests.py`. It has 16 nodes, covering items 3
and 4(b) with their positive twins.
- On the R16 control, 4 nodes fail and 12 pass.
- On the 13:30 working tree, 3 fail: the one-item 4(b) case is already fixed there.
- The record is `six-candidate-r17-remediation/post-freeze-acceptance-additions.json`.
- The M1 and M0 repair agents must make the file pass without editing it.
- E2 gets its own M1 test.

**D.1 cases:** the candidate cases for items 1, 2 and 4(a) are kept with the evidence
for the D.1 work. They are not adopted, because none of them changes an outcome without
the D.1 boundary finish.
