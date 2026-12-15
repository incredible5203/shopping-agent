# Race readout for fork_3 v6: definitions and readings, registered before the upload

**Registered.** December 15, 2026, by Anthony's builder session, before v6 is frozen or uploaded and before any race
result of it exists. It applies to the first race v6 runs in: race 56 if it qualifies before race 56's qualifying
closes, otherwise the next.

**The candidate.** v6 as it will be frozen (`agent_v6.py`): v5 with C0, C1, C2 and C3 of the approved
[plan](../../update-plan-agent-v6-2026-12-15.md). C enters only if JC3 passes ([build log](../../build-log-agent-v6.md)).
The frozen bytes and hash will be recorded in the build log and the ledger.

**What is predicted, and what is not.**
- **No level is predicted.** On the replica, v6 reproduces v5's and v4's 153 recorded episodes exactly (playback).
- **What the changes can do in a race:**
  - C1 removes v5's refusal of correct several-line writes. In race 53, XING v2's 11 runs with such writes are all
    taken by v6's check ([dry run](r13_readout_v6.py)), against 11 refused by v5's.
  - C0, C2 and C3 stop purchases on unverified state, without approval, or of a held listing that holds an excluded
    value exactly.
  - C0 and C2 can also turn an order into a decline where v5 ordered. That is the opposite error; readings R15 and
    R16 watch it.

## The controls inside the race

XING v2 (the incumbent, if it races): every paired measure is v6 against it. fork_3 v5 (`me` v2) is the direct control
if it races in the same race. fork_2's current version and `sasu_v8` are reported beside them. If XING v2 is not in
v6's race, `sasu_v8` and the harvested median stand in, and the paired readings are marked weaker.

## Measures and readings

**Carried from v5's registration** ([race 55](../race55/preregistration-race55-v5.md), with its addendum), with v6 in
v5's place:
- R1-R11, as registered there;
- **R3**, passes against XING v2: −6 or lower, trace the losing runs first;
- **R4**, runs the validator stopped: 0 (any one stops further submissions until traced);
- **R9**, orders after a refused cart write: 0;
- R12 and R14;
- **R13a-c, read with v6's check** ([`r13_readout_v6.py`](r13_readout_v6.py), the four verdicts counted). A trigger
  is a several-line write the store took exactly that v6 does not call taken. **Any triggered decline that held a
  complete cart is traced first.**

**Extended:**

| Measure | Change | Reading |
|---|---|---|
| R12 | also an order after a **cart change** that followed an approval, with no approval of the new cart (C2's cart signature) | 0; any one is traced |

**Added for v6:**

| Measure | How it is computed | Reading |
|---|---|---|
| R15. Declines with a standing hold (Wesley M4) | a run that asked an approval-like question, got a reply, and ended without a purchase with no refusal in the reply; with the shopper's last reply | reported against XING v2's orders on the same tasks; a decline after a plain "yes" is traced |
| R16. Refused checkouts (Wesley M1) | the first checkout answered with a `refusal` list; by ground (R3's classifier of the fork_2 v21 plan); what followed (checked out again, accepted, ordered, passed) | reported against XING v2, per ground |
| R17. Unconfirmed writes | cart writes whose answer gives no flag, no lines and no echo, and whether a cart view or a decline followed | reported (C1's pending path) |

**What the bodies show and what they do not.**
- Public bodies show the calls, their answers and the shopper's replies.
- They do not show v6's internal verdicts: receipt verdicts, C0 blocks, approval proofs.
- Readings that depend on those are marked **inferred**: computed by running v6's own functions on the recorded
  answers, as R13 does.
- v5's R13 triggers (race 55) are kept apart from v6's observed outcomes (race 56).

**The noise.** One 180-run total varies by 2 to 4 runs; a difference between two agents in one race has a standard
deviation of about 3 to 5. The readings say what each outcome leads to, not what v6 is worth.

## Before staging (the plan, section 4)

Once race 55's bodies are public, v5's registered readout is run before v6 is staged:
- **R3, R4, R9, R12 and R13**, and the validator stops;
- **the upload is held** if a stop rule fires, or if R13a shows V1 in a shape C1's acceptance does not cover;
- R11 and the refused checkouts (R16's measure on v5) are reported beside the staging.

## How to run it

After the race's bodies are public:
1. Harvest v6, XING v2, v5 (if present), fork_2's version and `sasu_v8` with the public routes.
2. Rebuild carts from the calls' arguments.
3. Run v5's registered scripts with v6 in v5's place, `r13_readout_v6.py`, and R15-R17.
4. The readings go into fork_3's README and the submission ledger.
