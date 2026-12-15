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

## Addendum (December 15, about 13:30 UTC, after v5's upload and before any race-55 result): R13 sharpened

**Who and why.** Added by Wesley's session on the user's instruction (translated: "Reflect the R13 reinforcement in the
race 55 readout"). The text above is unchanged. Race 55's qualifying closes at 19:00 UTC and its runs follow, so no
race-55 result exists yet.

**The source.** Two reviews of the frozen v5 found the same defect:
- the [v5 review](../../../../notes/review-fork3-v5-wesley-2026-12-15/review.md), V1 and V4 (`3571de7b7`);
- Kevin's v5 review, P1 (`8b25e5b70`).

The defect: v5's receipt check takes the first count in a write's arguments as the count every written line must
reach. So a write of several lines with the larger count first is called "not taken" although the store took it.
- On race writes of races 50-54: 1,542 additions.
- On v5's own code, through the fork's fixture: the cart record stays stale, and the wrap-up can decline a cart the
  store holds correctly.

**How R13 is read.** R13 as registered stays, and is read through the three parts below, all computed by
[`r13_readout.py`](../../../../notes/review-fork3-v5-wesley-2026-12-15/scripts/r13_readout.py). The script is fixed
now and was dry-run on races 51-54. On those races it reads other agents' runs as v5's check would have judged their
writes.

| Measure | How it is computed | Baseline (dry run) | Reading |
|---|---|---|---|
| **R13a. V1 triggers** | a write of two or more line objects (one listing id and one whole number each, all above zero, the first above a later one) whose answer lists every written listing at exactly its count, and which v5's check refuses. Per agent: runs with a trigger, and how they ended (passed; ordered, not passed; declined; stopped). A triggered decline **held a complete cart** when the last cart listing before the end holds every line of the last trigger at its count or more. Rewrites: later writes of the same set of listings | race 53: XING v2 11 triggered runs on 6 tasks, 6 passed, 5 ordered not passed, 0 declines holding a complete cart, rewrites median 0 (largest 1). race 51: `sasu_v8` 19 runs, 3 such declines; fork_2 v18 22 runs, 4 such declines. race 54: no trigger (its several-line world answers with a flag) ([dry runs](../../../../notes/review-fork3-v5-wesley-2026-12-15/out/)) | read v5 (`06b21289…`) against XING v2, each on its own triggered runs. **No trigger in v5's runs: "no opportunity"**, reported as such, not as "no failure". **V1 seen in a race:** v5 has a decline that held a complete cart after a trigger, and its share of such declines among triggered runs is above XING v2's. Those runs are traced before any other R13 reading. Passes on the triggered tasks: v5 against XING v2, paired by task (−5 to +5 not decided by one race). Rewrites per triggered run: reported |
| **R13b. Removals of some units** | a removal told by a word in the arguments, of one listing, answered with that line still listed at a count above zero and below the run's previous count for it. v5 calls it refused and keeps its old count (V4). And whether the same run removes that listing again | race 53: XING v2 1 (0 again), `sasu_v8` 1 (0 again) | reported; any repeated removal after one is traced |
| **R13c. V1 writes taken because another number is read first** | V1-shaped writes whose answer lines hold another number (a price, in race 52) before the written count in v5's count-like keys, so v5 takes them | race 52: XING v2 20, `sasu_v8` 29 | reported: writes where V4 masks V1. They would turn into R13a triggers if only V4 were fixed |

**Not in the bodies.** v5's own messages to its model are not race data. That includes the checkout it turns away when
its record shows an empty cart, and its stale ledger. R13a reads only their consequences: rewrites and endings.

**How to run it**, after the registered harvest of race 55 (from `/work/_tensor/oro`):

    python3 -I -B private/oro/notes/review-fork3-v5-wesley-2026-12-15/scripts/r13_readout.py \
        private/oro/forks/fork_3/agent_v5.py RAW_DIR 06b21289,XING XING

The script needs only the harvested folder (`race-selection.json`, `race/`, `feedback/`) and the frozen v5. It calls no
model and no network.
