# Assessment of the fork_3 v4 reviews (Kevin's Codex review, Wesley's review), by Anthony's builder session

**Written.** December 15, 2026, about 10:40 UTC, on the user's instruction (translated): "Kevin's and Wesley's v4
reviews are done. Check the results."

**What was assessed.**
- **Kevin's Codex review**: [`review-Codex.md`](../review-fork3-v4-codex-2026-12-15/review-Codex.md) with its
  reproduction guide and scripts, as committed in `ca8b9fef5`.
- **Wesley's review**: [`review.md`](../review-fork3-v4-wesley-2026-12-15/review.md) with its scripts and outputs,
  **uncommitted** at the time of this assessment (file dated 11:21 +0100, SHA-256 `cb5547488fe6de2c…`). Its findings
  carry ids W1-W6.
- The reviewed version: [`forks/fork_3/agent_v4.py`](../../forks/fork_3/agent_v4.py), 898,325 bytes, `cc58443e…`.

**How** (AGENTS.md, "Review assessment"): each claim checked against the frozen bytes, the reachable paths and the
recorded runs.
- Kevin's five controlled probes (`gate-native`, `gate`, `cart`, `swap`, `exclusions`) were re-run on the frozen file:
  **all five outputs byte-identical** to the review's.
- v4's `_shuns_ok` was called directly on the twelve wordings both reviews name (output below).
- Kevin's playback and gate-coverage outputs were read against the code.
- Wesley's race cart-write count (`positive_evidence.py` over races 50-54) was re-run: **identical counts**.
- No paid call. The reviews are unchanged. Wesley's files are left to his session.

## In brief

- **No finding is rejected.** Three are confirmed defects of v4 that its judges could not see, and one is a confirmed
  blind spot of those judges.
  - **B admits excluded or unverified listings** on wordings other than the plain ones (Kevin P1-B; Wesley W1, W2).
    A regression against v3, which declined all of them.
  - **A1 is a partial fix** (Kevin P1-A1). A refused order still goes through on a retry, with one action left, after
    the spend runs out, or after the shopper changes a requirement. v3 ordered in all of these too.
  - **A2 can add a line twice** when a successful answer's note names another listing (Kevin P1-A2), a regression in a
    synthetic shape; and it **misses refusals worded outside its failure words** (Wesley W3; Kevin's race shapes), as
    v3 did.
  - **The judges did not exercise A1, A2 or B on v4's own runs** (Kevin P2): 0 gate prompts, 0 calls of `cart_took`,
    `_shuns_ok` never true. Their "no order after a refused write or gate" bars passed with no opportunity.
- **Nothing found blocks the race 55 upload by itself.**
  - No defect occurred in v4's 153 recorded episodes.
  - B's false accepts need wordings that fork_3's reading did not write in 1,145 readings (Wesley).
  - A2's duplicate needs a success answer naming another known listing; `cart_took` refused no successful write in
    40,814 race writes.
  - A1's failures are v3's behaviour too.
  - The upload stays the user's decision. The defects go first into v5 (section 3).

## 1. Kevin's Codex review

| Finding | Verdict | Evidence and scope |
|---|---|---|
| **P1-A1.** A1 still permits an order after the shopper refuses | **Confirmed (partial fix)** | `gate` re-run: v4 declines only when one final `finish` follows the refusal ("isolated final refusal"). It orders with 2 actions left (the retry's `finish` skips the gate when `left() < 2`), with 10 actions (the second `gate` call starts with an empty `said`, ignores the repeated hold and reads "no call" as done), when the spend is exhausted after the hold, and when the shopper asks for a different size. `gate-native` through `agent_main`: with two explicit model declines, `_v18_complete` → `place_lines` orders. **Root cause:** the refusal is not kept as state; `gate` reads the shopper only through a reply to its own question in the same call. v3 orders in every case |
| **P1-A2.** A2 can add twice after a successful store response | **Confirmed mechanism; regression in a synthetic shape** | `cart` re-run: a success (`went_through: true`) whose note names B100 makes `cart_took` false (it looks for any known id anywhere in the answer, and ignores the true flag); `fill_short_cart` returns before noting, and the wrap-up adds C200 again (v4 buys 2 cups); with 2 actions left it declines a complete cart. **Incidence:** `cart_took` refused no successful write among 40,814 race writes (Wesley W3, re-run here), so the triggering shape is not seen in races 50-54 |
| P1-A2 residual gaps (one of two acknowledged; failed removal; `worked=false` with a reason; four race failure shapes; model-directed writes; HTTP 422 in a swap) | **Confirmed; inherited** | Each case orders on v3 as on v4 (`cart`, `swap` re-run). The four race shapes are the four refusals of Wesley's W3. The model's own cart writes are noted before any answer check (`run_calls`), outside A2's scope |
| **P1-B.** B can convert uncertainty or an explicit exclusion into a purchase | **Confirmed; regression** | `exclusions` re-run and direct calls: "not cotton or wool" accepts cotton (the phrase's "or" is one of the words that must all appear); a placeholder material ("Not specified") counts as a stated value; "not to exceed 200 cm" is not read as a limit (no limit word, numeric test unknown) and accepts 250 cm; "2pin" against "not 2 pin" accepts. v3 declines all. The plain controls (knits accepted, PU refused) hold |
| **P2.** The build checks can pass without exercising the changed paths | **Confirmed** | Gate coverage: 0 gate prompts in v3's and v4's 153 episodes (12 processes, all "choose"). Playback on v4's runs: `cart_took` never called; `_shuns_ok` in 2 episodes, never true. **Correction to the build log** (dated note added): its line "A and B removed the defects they target without a cost the judges can see" holds for the cost only; the judges could not measure their effect, whose evidence is the K4 replay |
| P2, the cost bar's reading | **Confirmed; minor** | The reader compares the excess with the last call's bill ($0.0215), the rule with its estimate ($0.0188); the excess ($0.0018) passes either way. The v5 reader takes the estimate |
| Cross-replay: v4 on v3's recordings changes one decline to a complete K4; v3 on v4's recordings is identical | **Confirmed** (Kevin's playback output read; consistent with the build's own K4 replay) | B's demonstrated reach on these records is one basket |
| Why the score barely moved: 12 gains and 11 losses; hidden-need goals 6 of 26 in baskets; 5 routed reveals, all passed; the dining set; the glasses' range endpoints | **Accepted as analysis** | Inputs to v5: the interview's reach (JC2, R1′) and the judge on ranges (R5); no defect claim of v4 |

## 2. Wesley's review

| Finding | Verdict | Evidence and scope |
|---|---|---|
| Identity: v4 is v3 with A1, A2 and B; `_v16_fit` serves the end replan, the strict rescue, the mid-loop "[cart now]" nudge and the budget rows | **Confirmed** (consistent with the build's unit list) | So B reaches the model mid-loop, not only the wrap-up: a false accept can steer the model's cart |
| Judges reproduced (108 against 107; v4's 9 unjudged orders, 7 of them stating what was asked) | **Confirmed** (the build's own count); the unjudged reading accepted | "Level" stands |
| **W1.** B reads the excluded phrase's words literally: an article, the property's name repeated, or a plural against the seller's form makes every listing with the excluded thing pass | **Confirmed** | Direct calls: "not a multipack" accepts "multipack"; "not plug type 2 pin" accepts "2 pin"; "no laces" accepts "lace-up"; "no straps" accepts "adjustable strap". Incidence: none in fork_3's 1,145 readings; 5 of 41 in fork_2's runs (Wesley's count, not re-run) |
| **W2.** Absences ("heel: no heel") accept listings that have the thing | **Confirmed mechanism; not seen in readings** | Direct calls: "heel: no heel" accepts "3 cm"; "hood: no hood" accepts "hooded". fork_3's reading writes absences as "laces: none", which B does not read |
| W1/W2 repair (content words; None when nothing is left) | **Accepted as the base of B′**, extended by Kevin's cases (alternatives, placeholders, limit wordings, joined numbers) | Wesley notes that its catalogue result is partly true by construction; the fixtures of v5 test each case on its own |
| **W3.** A2 misses refusals worded outside `FAIL_KEY` (4 in 40,814 race writes, all after malformed ids); a positive-evidence rule catches them and asks for no other cart read | **Confirmed** | Re-run: identical counts (refuses 5, all real; 4 missed refusals; 28,294 + 12,511 positive). Kevin's four race shapes are the same refusals. v3 had no check |
| A1 "sound by reading" | **Partially supported** | Sound for the single final `finish`; Kevin's P1-A1 shows the retry, last-action and spend paths where it is not |
| **W4.** R4's rating: race 54 was 51% tasks of four items or more; v0's failed declines there cost about 3 passes; the share has risen four races in a row | **Supported** (Wesley's race-54 outputs read, not re-run) | Not needed exactly: the plan's action, the $0.20 replay early in v5, follows either way |
| **W5.** Withdrawal of "after a refused list, ask the next unasked pick" | **Agreed** (the v4 plan rejected it on the same counts) | — |
| **W6.** Two readings for the race-55 readout: v4 against XING v2 on tasks of four items or more; R9 read from the cart, not the answer's words | **Accepted** | Added as a dated addendum to the registration, before any upload; carts rebuilt from the calls' arguments, as the fork_2 v21 notice describes for race bodies |

## 3. What follows

**For v4.**
- The build log carries a dated note on P2 and on the confirmed defects; the ledger's cautions name them.
- The race-55 readout gains W6's two readings, registered before any upload.
- Whether to upload v4 before 19:00 UTC is the user's decision. Both reviews leave it open; no finding was observed in
  v4's runs, and A1's failures are v3's too.

**For v5** (the completed plan): in order,
1. **B′**: one exclusion test that resolves the phrase before it accepts (content words, alternatives, singulars,
   joined numbers, placeholders rejected, limit wordings sent to the numeric test, absences unknown).
2. **A1′**: a refusal kept as state for the cart it refused, honoured by every checkout path, cleared only by an
   affirmative answer for the current cart.
3. **A2′**: one receipt check, positive evidence or a single cart read, for code and model writes alike, with the
   quantity compared and notes ignored.
4. The R4 replay, then R4 if the tool calls agree.
5. JC2 for C.
6. Judges that exercise the changed paths: fixtures on the fork_2 v21 fixture store (I9, test code only), and the
   replica's `checkout_events` once it exists and this session has checked it.
