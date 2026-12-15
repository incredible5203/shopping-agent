# Race readout for fork_3 v5: definitions and readings, registered before the upload

**Registered.** December 15, 2026, by Anthony's builder session, before v5 is uploaded and before any race result of
it exists. It applies to the first race v5 runs in: race 55 if it qualifies before race 55's qualifying closes (19:00
UTC), otherwise the next.

**The user's instruction** (translated): "When v5 is complete, submit v5 to race 55."

**The candidate.** v5 as frozen (`agent_v5.py`; its bytes and hash are recorded in the build log and the ledger). It
is v4 with B′, A1′ and A2′ and with unreachable interview code removed; C enters only if JC2 passes
([build log](../../build-log-agent-v5.md)).

**What is predicted, and what is not.**
- **No level is predicted.** On the replica v5 reproduces v4's 153 recorded episodes exactly, and v4 is level with v3,
  v0 and XING v2 there.
- **What the changes can do in a race:** B′ stops code-made orders of excluded or unverified listings on uncommon
  wordings; A1′ stops orders after a refusal; A2′ stops orders of carts whose last write the store did not take, and
  double adds. None was seen in v4's runs; how often a race offers them is unknown.

## The controls inside the race

XING v2 (`06b1adc2-…`, race 55's incumbent): every paired measure is v5 against it. fork_2 v18 (`train` v5) and
`sasu_v8` are reported beside it. If XING v2 is not in v5's race, `sasu_v8` and the harvested median stand in and the
paired readings are marked weaker.

## Measures and readings

The measures R1-R11 of [v4's registration](preregistration-race55-v4.md), with its addendum, apply with v5 in v4's
place: R1 carried; R2 against the anchor (the carry line for a new version is the anchor less one run); **R3 passes
against XING v2** (−6 or lower: trace the losing runs first; −5 to +5: not decided by one race); **R4 runs the
validator stopped: 0** (any one stops further submissions until traced); R5 worst world; R6 by budget; R7 by items;
R8 declines that hold lines; **R9 orders after a refused cart write: 0**, read from carts rebuilt from the calls'
arguments; R10 held-back properties heard; R11 tasks of four items or more.

**Added for v5's changes:**

| Measure | How it is computed | Reading |
|---|---|---|
| R12. Orders after a standing refusal | a shopper reply that refuses the order (or asks to change the cart), then an order of the same cart with no later approving reply | **0.** Any one is A1′'s defect in a race shape; traced before anything else |
| R13. Cart writes the store took that v5 treated as not taken | a cart write whose line a later cart answer holds, after which v5 wrote the same line again or declined a complete cart | reported; any double add is traced (A2′) |
| R14. Code-made orders on tasks whose bodies show an exclusion was asked or stated | from the dialogue only (requests are not public) | reported |

**The noise.** One 180-run total varies by 2 to 4 runs; a difference between two agents in one race has a standard
deviation of about 3 to 5. The readings say what each outcome leads to, not what v5 is worth.

## How to run it

After the race's bodies are public: harvest v5, XING v2, fork_2 v18 and `sasu_v8` with the public routes; rebuild carts
from the calls' arguments (the method of the fork_2 v21 notice, section 3); then v4's registered scripts and the
readings above. The readings go into fork_3's README and the submission ledger.
