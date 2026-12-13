# fork_2 update plan: agent v16 (December 13, 2026)

Kevin's session.

**Status: built and frozen** as `agent_v16.py` (`18a691d7…`, December 13; [build log](build-log-agent-v16.md)), on the
user's instruction (translated): "Keep v15 as a submission candidate, build v16, then run the paid check."
- **The scope** is option B of this session's reply on whether to submit a version with the reviews' fixes: v16 = v15
  plus D1-out, nothing else.
- **v15** (`agent_v15.py`, `55c7c4ab…`) stays the reviewed submission candidate.

**Where it comes from.**
- **Wesley's v15 review,** R2 and section 7.
- **The v15 review assessment,** sections 1, 2 and 4.

## 1. D1-out: `pick_swap`'s executed checkout-time swap returns to the source

**What the fork does.**
- `pick_swap` (D1, fork-only since v4) runs on the model's checkout call whenever more than `tail()` + 1 steps are
  left.
- Under a cheapest pick, it swaps a cart line for the cheapest proven listing, keeping only `tail()` steps.
- The source has no such action. It leaves the cheapest-pick rule to the ledger and the model. **Corrected December
  13, after the v16 reviews:** the source does have a disciplined late cheapest swap (`check_swaps`, `late_swap`,
  `swap_checkout`). It swaps only after the store refused a checkout, with an independent check verdict, and checks
  out in the same handling, so the model has no window to revert. v16 keeps it, AST-identical. What the source lacks
  is a code swap on the model's first checkout call.

**The defect** (confirmed in the code; the race attribution is by signature).
- **The fixture.** When the model reverts the swap, the first executed checkout lands on the last step, and a store
  note refusing it leaves nothing. Wesley's fixture reproduces this in v8, v13, v14 and v15, and not in v0 or v3.
- **The races.** In race 52, both runs of `t-2a1f5b1683` show the swap-and-revert signature and ended with no order.
- **Reverts.** The model reverted 15 of 27 recorded swaps. (Corrected December 13, Wesley's v16 review: over
  run40-run73, 41 swaps, 25 ending with the old line. 16 of those are one basket artefact, in which the brief gave
  the sneakers item the router goal's cheapest rule. In the 5 judged disputes over the kind of item, the labels side
  with the code.)
- **The basket case.** In v14's run69, basket 2 swung between the jogger and the pullover until the step limit, the
  cart review and `pick_swap` deciding one line.

**The change** ([`make_d1.py`](analysis/v16-build/make_d1.py)).
- **Removed:**
  - the checkout path's call to `pick_swap()`, so it calls `silent_hold()` alone;
  - `pick_swap` itself, with its decorator;
  - the `pick_swaps` state, which nothing else reads.
- **Kept:** `proven_candidates`, `others_cost` and `swap_line`, because `silent_hold` and `proven_basket` use them.
- **The script** refuses any source but v15.

**What it may cost.**
- D1's replica rescues on cheapest-pick tasks: 6 counted, an upper bound (`t-b47de9595e`, `t-32cbbe307e`), plus 5
  unjudged on `t-a9bf915ffc`.
- In races, D1 has no demonstrated gain.
- The qualifying margin (26-29 of 30 against 17 needed) covers the replica cost.

## 2. Gates

1. **The build gate, team originality and the originality check.** Nothing may be added or changed that never runs.
2. **Every offline check against v15, line by line** (`full_suite.sh`). A changed output must be a `pick_swap`
   decision. Checks that call `pick_swap` itself change role: `d123_replay`'s D1 rows, `pick_code`,
   `review_v4_cases` and `review_v5_cases`.
3. **The cross-replay of v15's smoke** (run72, run73) on the v16 bytes. Every divergence must start at a `pick_swap`
   event of v15.
4. **The paid smoke on the exact bytes,** with v13's caps ($0.60 and $0.22).
   - **The record.** Record every goal v15 bought right that v16 loses, and trace each to its cause.
   - **The predicted cost.** A loss on a cheapest-pick task through a missing swap is D1-out's predicted cost: it is
     recorded and does not stop the freeze by itself.
   - **Any other loss** stops the freeze until traced.
5. **Freeze.**
   - **Submission.** Whether v15 or v16 is submitted is the user's decision.
   - **If v16 is submitted,** the race-53 pre-registration gets a dated v16 addendum before the submission, with
     E-1 to E-3 predictions.
6. **Reviews,** if time allows.

## 3. Spend

- **The ledger.** D-F2-1 is at $14.4016 of $14.75.
- **The raise.** The smoke's caps ($0.82) need it raised to $15.25. The user's instruction approves the paid check
  (translated above), and the raise is recorded with the run. The expected spend is about $0.50.
- **No race overlap.** None of our agents is in race 53.
