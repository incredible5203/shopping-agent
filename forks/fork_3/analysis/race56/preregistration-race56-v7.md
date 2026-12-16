# Race readout for fork_3 v7: definitions and readings, registered before the upload

**Fallback addendum, December 16, before any v7 upload.** The [registered checkout evaluation](../../build-log-agent-v7.md#scope-c-decision)
excluded scope C on S2 and S3. Only scope B (`99f901c77`, SHA-256
`82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a`) can proceed, subject to J5,
KL and the remaining checks. The original registration follows unchanged. Its scope C predictions do
not apply to B. Keep R1–R19 and the stop rules, including the stock and price observations. When
inferring R19 use only faults implemented in B. Mark the C-only checks and R2/R3 marks unavailable.
If B fails, no v7 result is implied by this registration.

**Registered.** December 15, 2026, by Anthony's builder session, before v7 is frozen or uploaded and before any race
result of it exists. It applies to the first race v7 runs in: race 56 if it qualifies before race 56's qualifying
closes, otherwise the next. It replaces the v6 registration ([`preregistration-race56-v6.md`](preregistration-race56-v6.md)),
kept as a record: v6 was frozen but not uploaded, and v7 is its correction.

**The candidate.** v7 as it will be frozen (`agent_v7.py`): v6 with X1 fixed, scope B's fixes and scope C's checks
([build log](../../build-log-agent-v7.md)). The frozen bytes and hash will be recorded in the build log and the ledger.

**What is predicted, and what is not.**
- **No level is predicted.** On the replica, v7 reproduces v4's, v5's and v6's 153 recorded episodes exactly
  (playback); its changes act only in states those recordings do not reach.
- **What the changes can do in a race:**
  - **X1:** v7 orders a listing whose numeric field lists the asked number among several (`36, 37, 38, 39, 40`, `EU
    36-41`), which v6's C0 blocked.
  - **Scope B:** no purchase over the budget, after a false acknowledgement, on a write no cart view confirmed, or on an
    approval that is not the latest affirmative reply for the cart as it is (prices included); a held listing the
    ordinary exclusion test rejects is not bought.
  - **Scope C:** no purchase of a cart with a second line for one item, an extra line when every item has its own, a
    line whose own field contradicts a plain requirement, or a line known to be sold out (a sold-out line is swapped
    when a fitting listing is known); after a refused checkout, the same lines are not bought again when the note said
    a line sold out, and the listings are read again when it said a price went up.
  - Every one of these can also turn an order into a decline where v6 or v5 ordered. That is the opposite error;
    readings R15, R16 and R19 watch it.

## The controls inside the race

XING v2 (the incumbent, if it races): every paired measure is v7 against it. fork_3 v5 (`me` v2) is the direct control
if it races in the same race. fork_2's current version and `sasu_v8` are reported beside them. If XING v2 is not in
v7's race, `sasu_v8` and the harvested median stand in, and the paired readings are marked weaker.

## Measures and readings

**Carried from the v6 registration**, with v7 in v6's place: R1-R17 as registered there, among them:
- **R3**, passes against XING v2: −6 or lower, trace the losing runs first;
- **R4**, runs the validator stopped: 0 (any one stops further submissions until traced);
- **R9**, orders after a refused cart write: 0;
- **R12**, extended there: an order after a cart change that followed an approval, with no approval of the new cart: 0;
- **R13a-c**, read with v7's own receipt check (its `_receipt` in place of v6's in `r13_readout_v6.py`);
- R15 (declines with a standing hold), R16 (refused checkouts, per ground), R17 (unconfirmed writes).

**Added for v7:**

| Measure | How it is computed | Reading |
|---|---|---|
| R18. X1 | runs whose held or opened listing has a numeric field listing several numbers or a range, with a numeric requirement the field covers (Wesley's `x1_exposure.py` form); what v7 did there (ordered, declined), **inferred** with v7's `_c0_broken` on the recorded fields | a decline where `_c0_broken` reads the listing as broken is traced |
| R19. Declines with a complete cart | runs that held one line per item and ended without a purchase, with the last checkout attempt the store never answered; each **inferred** against v7's C0 faults (budget, receipts, approval, exclusions, extra or duplicate lines, contradictions, sold-out lines, the R2 and R3 marks) on the recorded answers | reported against XING v2's outcome on the same task; each decline whose cart the replica's or the race's labels call correct is traced |
| R16, extended | for refused checkouts on stock grounds: whether the line the store then showed out of stock was in the final order; on price grounds: whether the listings were read again before the second checkout, and whether the final total exceeded a budget the request stated | reported against XING v2 and v5, per ground; a sold-out line bought again by v7 is traced |

**What the bodies show and what they do not.**
- Public bodies show the calls, their answers and the shopper's replies.
- They do not show v7's internal verdicts: receipt verdicts, C0 blocks and their faults, approval proofs, the R2 and R3
  marks.
- Readings that depend on those are marked **inferred**: computed by running v7's own functions on the recorded
  answers, as R13 does.
- The requests are not in the bodies (`query` is null), so the requirements behind R18 and R19 are inferred from the
  calls and the replies, and marked so.

**The noise.** One 180-run total varies by 2 to 4 runs; a difference between two agents in one race has a standard
deviation of about 3 to 5. The readings say what each outcome leads to, not what v7 is worth.

## Before staging

Once race 55's bodies are public, v5's registered readout is run before v7 is staged:
- **R3, R4, R9, R12 and R13**, and the validator stops;
- **the upload is held** if a stop rule fires, or if R13a shows V1 in a shape v7's receipt check does not cover;
- R11 and the refused checkouts (R16's measure on v5) are reported beside the staging.

## How to run it

After the race's bodies are public:
1. Harvest v7, XING v2, v5 (if present), fork_2's version and `sasu_v8` with the public routes.
2. Rebuild carts from the calls' arguments.
3. Run v5's registered scripts with v7 in v5's place, `r13_readout_v6.py` with v7's receipt check, and R15-R19.
4. The readings go into fork_3's README and the submission ledger.
