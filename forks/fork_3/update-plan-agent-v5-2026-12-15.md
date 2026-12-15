# fork_3 update plan: agent v5 (December 15, 2026)

Anthony's builder session. **Status: approved** (the user, December 15, translated: "I approve the v5 plan. Proceed with the build. I also approve the paid tests."). The build is under way. It supersedes the
[draft](update-plan-agent-v5-draft-2026-12-15.md) (`6762cccd2`).

**The instruction** (translated): "Put the re-test of C on cells closer to a race into the next version's plan draft,
and once both reviews are done, check their results and then complete the update plan."

**The starting point.** v4, [`agent_v4.py`](agent_v4.py) (898,325 bytes, `cc58443e…`), frozen, not uploaded (race 55's
qualifying closes today at 19:00 UTC; the upload is the user's).

**Inputs.**
- [The assessment of both reviews](../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v4-reviews.md)
  (`46cb63113`): Kevin's Codex review (`ca8b9fef5`) and Wesley's review (uncommitted, W1-W6). No finding rejected.
- v4's [build log](build-log-agent-v4.md), including "After the freeze" and "After the reviews".
- Race 54's bodies: v0 0 of 180 runs stopped by the validator, XING v2 49; v0 level with XING v2 on the tasks both
  finished; 51% of race 54's tasks had four items or more (Wesley W4).
- [Wesley's post-v3 analysis](../../notes/review-fork3-v3-wesley-2026-12-15/analysis.md): the interview's reach is
  the largest lever.
- The fork_2 v21 [instrument notice](../../notes/fork-diagnostics-2026-12-15/instrument-notice-fork2-v21.md): a
  checkout-refusing replica variant is coming, to be checked by this session before any paid use.

## 1. Root causes, ranked

Ranked by expected race effect, with correctness defects of v4 first because they can turn a right decline into a
wrong order and are cheap to remove.

| | Root cause | Decision point | Evidence | Expected effect |
|---|---|---|---|---|
| **RC1** | **B accepts an exclusion when the phrase is absent, so any difference in wording becomes an accept.** The test asks that no field contain every word of the excluded phrase as written | finishing (wrap-up fill, strict rescue, end replan) and **mid-loop** (the "[cart now]" nudge through `_v16_fit`) | Kevin P1-B and Wesley W1, W2, confirmed by direct calls: "not cotton or wool", "Not specified", "not to exceed 200 cm", "2pin", "not a multipack", "not plug type 2 pin", "no laces", "heel: no heel" all accept; v3 declined them | wrong orders on uncommon wordings (none in fork_3's 1,145 readings; race requests unknown); keeps the K4 gain |
| **RC2** | **A refusal is not kept as state.** `gate` reads the shopper only through its own question in the same call; a later call reads "no call" as done, and the last-action path skips the gate | finishing (every checkout path) | Kevin P1-A1, confirmed: orders after a refusal with 2 or 10 actions left, after the spend runs out, after a changed requirement; through `agent_main` via `_v18_complete` → `place_lines` | process duties (approval) and changed requirements at the order; race incidence unknown |
| **RC3** | **A cart write is judged by failure words and by any known id anywhere in the answer**; the model's own writes are not judged at all | cart writes (code and model) | Kevin P1-A2 (double add on a success whose note names another listing; one of two acknowledged; failed removal; model writes), Wesley W3 (4 refusals in 40,814 race writes outside `FAIL_KEY`), confirmed | small in races (4 in 40,814); removes the double add |
| **RC4** | **Long-task loop turns go out with no reasoning field**, so the provider thinks at its default and money runs out on long baskets | money on long tasks | Wesley §5 and W4: a long-task turn costs three to four times a short one; race 54 was 51% long tasks; v0's failed declines there cost about 3 passes (an upper bound) | up to about 3 runs in a race like 54, about 1 in races like 51-53 |
| **RC5** | **The interview reaches too few of the plan's properties** | dialogue | Wesley: runs that heard every held-back property passed 56%, none 3%; v4's JC (+3 heard) was run on pacing cells that refuse every list | the largest lever; C's size unknown until JC2 |
| (later) | The heavy cart judge on listings that leave a required property unstated, and on ranges (the glasses: a value inside a range is not a range reaching the endpoints) | judging evidence | Kevin's analysis; Wesley §4 of the post-v3 analysis | unknown; race bodies first |
| (later) | Per-item budgets of a basket | reading the request | 11 of 11 long-basket briefs without a budget | unknown |

## 2. v5 = v4 + B′ + A1′ + A2′, with R4 and C each only through its judge

### B′: an exclusion is accepted only when it is resolved (RC1)

One test replaces `_shuns_ok`, used by `states_needs` and `_v16_fit` as now.
1. **Recognise** a must whose value starts with an exclusion word ("not", "no", "without", "anything but", "anything
   except", "other than", "except", "excluding"); "non" stays out (a wanted value, "non-stick").
2. **Send limits to the numeric test**: an excluded part that starts with a limit word, extended to "to exceed",
   "exceeding", "beyond", "greater", "larger", "longer" and the like, gets None; so does any must whose numeric test
   reads `broken`.
3. **Resolve the excluded thing** into alternatives (split on "or", "nor", "and", commas), and each alternative into
   its content words: drop articles ("a", "an", "the", "any") and the property's own name; singular by the fork's own
   `_spelled`; a number joined to its unit or not ("2 pin" and "2pin") read alike.
4. **Unknown when unresolved**: an alternative with no content word left (an absence such as "heel: no heel") gives
   None, as v3 behaved.
5. **Evidence**: a field named for the property must state a value that is not a placeholder ("not specified",
   "unspecified", "unknown", "n/a", "-"); otherwise None.
6. **Accept** only when that evidence exists and no named field holds every content word of any alternative; **reject**
   when one does.

**Fixtures** (regression guards, never the acceptance target):
- Kevin's sixteen exclusion cases, with v3's outcome (decline) where the listing has the excluded thing or the
  evidence is a placeholder, and polyester kept for "not cotton";
- Wesley's eleven wordings and four absences, on catalogue listings;
- the qualifying labels: v4's fills (11 correct, 3 not correct) kept;
- the K4 replay: the knit listing still filled and ordered;
- the plain controls: knits accepted, PU refused for "not leather".

### A1′: a refusal holds until the shopper approves the current cart (RC2)

- **State.** When the order gate's own question draws a hold or a changed requirement, the agent records the refusal
  with the cart's key (`check_key` of the cart ids and counts).
- **One choke point.** The store call of the buy tool (`act_now`) is not sent while a refusal stands for the cart as
  it is. Every path then sees a failed checkout: the model's checkout, the wrap-up, the decline review's and the
  strict rescue's orders, `_v18_complete`, `place_lines`, `last_chance`.
- **Cleared only by an affirmative answer for the current cart**: a later gate question whose reply approves it. A
  missing model reply, an exhausted action or spend budget, and "no call" never clear it.
- **A changed requirement** keeps the refusal until the cart changes and the gate approves the new cart.
- **With one action left and a refusal standing,** the episode ends without a purchase.

**Fixtures:** Kevin's `gate-native` and `gate` cases through `agent_main` and through `finish`, yes and no, with one
action left and with room for a retry; expected: an order only after a yes for the current cart; the yes controls
unchanged.

### A2′: one receipt check for every cart write (RC3)

- **Taken** when the answer holds a true flag (to three levels) or a cart listing (lines with ids) that holds the
  written listing at the expected count.
- **Refused** on a failure key with a value, a lone false, or a cart listing that lacks the written line.
- **Notes are commentary**: ids inside free text are not cart lines.
- **Unknown otherwise**: the agent reads the cart once (its cart view, where the store has one) before noting the line.
  If the state still cannot be established, the code paths do not check out.
- **The same check for the model's own cart writes** (`run_calls`), before they are noted.
- **An interrupted swap** (`cheaper_set`, an HTTP 422 or a refused last write) returns "not done", not success.

**Fixtures:** Kevin's eighteen cart cases and three swap cases (expected: no double add, no purchase of an incomplete
cart, refusals in race wording refused); Wesley's race check re-run on v5's `cart_took` (expected: refuses the 9
refusals, calls every one of the other 40,805 writes taken, asks for no cart read on them).

### R4: cheaper long-task turns, only if the turns decide alike (RC4)

- **The replay first** (paid, about $0.20): the logged long-task loop turns of v3's and v4's judges, sent again at
  effort "low" and with thinking off, beside the recorded turn.
- **Enters v5** if the tool calls chosen (name and arguments) agree with the recorded ones in at least 90% of turns,
  and no setting produces an invalid call that the recorded turn did not. The bar is fixed before the replay.
- **Otherwise** it is recorded and left out.

### C: re-tested on cells closer to a race (RC5, JC2)

As in the draft (section 1 there), on v5's base: cells P½ (`list_names`, `pacing_half`), N (`no_pacing`), D′ (P½ with
the confused shopper), A (control); seven tasks; seeds 0-3; heard read from the reply texts. **C enters** if the
race-weighted heard (0.6 on P½ + D′, 0.4 on N) rises by 4 or more of 112, race-weighted passes are not lower at
z ≤ −2, and no repaired cell is lower at z ≤ −2.

## 3. Gates and judges

**Offline, before any paid call:**
- size below 900,000 bytes (v4 leaves 1,675 bytes; B′, A1′, A2′ subtract dead code first if needed), the build gate,
  originality (every change reachable, with a trace), binding check 2 against fork_2 (v20 and later) and the six;
- v3's 42 checks, v4's 24 fixtures, the fixtures above;
- **playback** (Kevin's method): v5 on v4's 153 and v3's 153 recordings; every difference listed with its cause;
- **coverage**: for each changed branch, the number of episodes that reach it, with "no opportunity" reported apart
  from "no failure" (Kevin P2);
- the fork_2 v21 fixture store (I9) may serve as test code for A1′ and A2′ fixtures, imported unedited.

**Paid, on the user's instruction only:**

| Judge | What | Cost | Bars (fixed before the run) |
|---|---|---|---|
| R4 replay | logged long-task turns | about $0.20 | section 2 |
| J3 + J4 | v4's cells, seed 0 | about $3.7 (limits $6.40) | one-item passes and complete baskets **at least 103 of 153** (v4's 108 less the paired noise of 5); no error, hang or 300-second episode; no episode above the ceiling by more than its last call's **estimate**; branch coverage reported |
| JC2 | section 2 | about $4 (limits $12.80) | section 2 |

About $8 expected, $19.40 in limits. A cell with the replica's `checkout_events` follows once fork_2 adds it and this
session has checked it; it is not a bar of v5.

**Race reading.** v5's readout is registered before any upload, with v4's R1-R11 and a reading per change (B′, A1′,
A2′): branch reached and outcome, from the bodies where they can show it.

## 4. Order of work

1. Build B′, A1′ and A2′ offline with their fixtures, playback and coverage (about three to four hours).
2. The R4 replay (paid, minutes); R4 built if it passes.
3. J3 + J4 on v5, and JC2 on v5 with and without C (paid, about 45 minutes).
4. Freeze v5 as `agent_v5.py` when the binding bars pass, with R4 and C in or out by their judges.
5. Readout registration, hotkey checks and staging. The target is race 56 (its qualifying closes December 16 at 19:00
   UTC), or race 55's result first if v4 races there.

## 5. What the user decides

1. **The plan and its paid steps**: about $8 expected, $19.40 in limits.
2. **v4 and race 55**: upload before 19:00 UTC or not. No review finding blocks it by itself (assessment, "In brief").
3. Still open from v4's plan: the dated corrections of the v2 and v3 build logs' "declined with an empty cart".
