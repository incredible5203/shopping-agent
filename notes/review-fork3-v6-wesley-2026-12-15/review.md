# fork_3 v6 (frozen) and the v7 plan draft: review (Wesley, December 15, 2026)

**Reviewed:**
- **v6.** [`forks/fork_3/agent_v6.py`](../../forks/fork_3/agent_v6.py), 896,882 bytes, sha256 `a08512e5…`, frozen in
  `e0be5a85a`. `agent.py` and `dist/agent.py` are identical to it. It was read with its
  [build log](../../forks/fork_3/build-log-agent-v6.md), the revised
  [v6 plan](../../forks/fork_3/update-plan-agent-v6-2026-12-15.md), the
  [assessment of the v6-plan reviews](../fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v6-plan-reviews.md)
  and the [race-56 registration](../../forks/fork_3/analysis/race56/preregistration-race56-v6.md).
- **The v7 plan draft.** [`update-plan-agent-v7-draft-2026-12-15.md`](../../forks/fork_3/update-plan-agent-v7-draft-2026-12-15.md)
  (`671ba2742`).

**Status.**
- v6 is not staged. Its staging waits for race 55's readout, and the next upload on ridge/hot1 is allowed from about
  05:46 UTC on December 16. Race 56's qualifying closes at 19:00 UTC that day.
- The v7 draft waits for race 55's readout, race 56's, and this review.

**Labels:**
- **verified**: measured here; the output is linked.
- **supported**: by reading or in direction, not measured.

**How it was checked.** Offline: no paid call and no model call. A context-free cold read checked every claim before
hand-over; what it changed is listed at the end.

## In brief

**Part A, v6.**
1. **Identity: verified.** Against v5: 7 units changed, 9 added, 22 removed. The 22 removed KmAsk methods are now
   Cairn's identical methods, assigned after the class. That cannot change behaviour (section A1): none of them uses
   - a name-mangled attribute;
   - a zero-argument `super()` or `__class__`;
   - a default argument;
   - a decorator other than `twins`' `staticmethod`, which is kept.
2. **J5 reproduces (verified): 108 of 153** (v5 107). JC3 and CE1 were read, not re-run.
3. **C1's race check reproduces exactly on the frozen bytes (verified).**
   - v5 refuses 1,542 store-taken additions; v6 takes all 40,805.
   - Every exact whole-cart write is taken with the exact map.
4. **My v6-plan review was taken up, M1 in part.**
   - **M1:** CE1 on `checkout_events` with B2 and B3, and R16. Its offline refusal fixtures were not built, and B1 is
     not read (build log).
   - **M2:** race 55's stop rules before staging.
   - **M3:** a semantics table for the race check.
   - **M4:** R15.
   - **M5:** a scope note.
   - **M6:** the `several_lines` and `unit_counts` variants.
5. **X1, new: C0 blocks a purchase whose listing states the asked number among several.** Verified end to end on
   v6's own code (section A3).
   - **The trigger.** A requirement such as "size: 38", against a field of the same name holding "36, 37, 38, 39, 40"
     or "EU 36-41". v6's final purchase check reads only the field's first number, so it calls the listing broken.
   - **The outcome.** Its repair cannot change that. At the wrap-up, v6 declines. At the model's own checkout, it tells
     the model the listing "does not meet" the requirement: "Fix that, or end without a purchase".
   - **v5 orders in the same cases.** v5 used the same reading only in its own completion path.
   - **The replica never offered the case.** No listing labelled correct has such a field for a numeric requirement.
     So J5 and the playback could not see it.
   - **On race listings it would bite often.** An equality requirement naming the second listed option, written as
     the listing writes it, is judged broken for 23.5% (race 54) and 20.3% (race 53) of the listings with a numeric
     field. How often a race requirement takes that form is not measured.
6. **Staging.** X1 is a new path to a wrong decline or a misled swap. A narrow fix inside C0 is small and testable
   offline. I recommend it before staging if it fits before race 56's qualifying closes. Otherwise, stage v6 with a
   race-56 reading for X1. The user decides (section A3).

**Part B, the v7 draft.**
1. **The direction follows the data:**
   - the interview first, as the question rule (Q) before the allocation (A);
   - long baskets measured before any change;
   - R4 last, with its control first.
2. **Four gaps and a recommendation:**
   - **Y1. QX's race check can measure Q0, but not the rules it compares with Q0.** Race bodies carry neither the
     request nor fork_3's plan. So Q0's own questions are visible, but what Q1 or Q2 would have asked is not.
   - **Y2. QX and JI need per-task reading and enough seeds.** The recorded plans repeat a few tasks, and C swung from
     +3.20 (JC2) to −6.40 (JC3) between seed sets.
   - **Y3. X1 is not in the draft.**
   - **Y4. Refused checkouts are not a candidate.** R16 is registered, but nothing in v7 acts on it. In race 54, v0
     passed 4 of 10 stock-refused runs, against XING v2's 7.
   - **The recommendation:** run KL (about $1) before v6's upload. It is the first live reach of C1's several-line
     path. The draft offers it as optional.

## Part A. v6

### A1. Identity (verified)

([`out/unit_diff_v5_v6.out`](out/unit_diff_v5_v6.out), the v4 review's `unit_diff.py`)

| Change | Units |
|---|---|
| C0, the final purchase check | `Cairn.buy_faults`, `Cairn.buy_repair` (new); called in `Cairn.act` (line 5540) and at the model's checkout in `Cairn.run_calls` (line 11638) |
| C1, receipts by value on the agent's own write model | `_cart_after`, `_receipt`, `_receipt_read`, `Cairn.note_stated`, `Cairn.settle_pending` (new); `Cairn.cart_took`, `Cairn.note_cart`, `Cairn.cart_calls`, `Cairn.run_calls` |
| C2, approval from the shopper | `Cairn.approval_due`, `Cairn.approval_proof` (new); `Cairn.gate` |
| C3, exclusions | `_shuns_ok` |
| Room | 22 KmAsk methods removed; six module statements added: five constants and the loop `setattr(KmAsk, name, Cairn.__dict__[name])` |

**The aliasing** ([`scripts/alias_check.py`](scripts/alias_check.py), [`out/alias_check.out`](out/alias_check.out)).
Each of the 22 Cairn methods has the same syntax tree as the KmAsk method it replaces. None of them has:
- a `self.__x` attribute (name mangling compiles it per class);
- a zero-argument `super()` or `__class__`;
- a default argument;
- a decorator other than `twins`' `staticmethod`, kept by taking the class attribute.

Their `self.x` calls dispatch at run time, so they reach KmAsk's own methods as before; 10 of them differ between the
classes. The build's playback (v6 identical on v4's and v5's 153 recordings) agrees.

### A2. J5 and the race check (verified)

**J5** ([`out/replica_arms_s0_v6.out`](out/replica_arms_s0_v6.out)):

| Arm | One-item passed of 120 (judged) | Baskets complete (K2 / K3 / K4 / K5) | Goals | Total of 153 |
|---|---|---|---|---|
| v4 | 94 (111) | 14 (6 / 4 / 2 / 2) | 76 | 108 |
| v5 | 91 (111) | 16 (7 / 5 / 3 / 1) | 80 | 107 |
| **v6** | **93 (113)** | **15 (9 / 4 / 1 / 1)** | **76** | **108** |

**C1's race check.** The build's `receipt_race_check.py` was re-run on `agent_v6.py` and v5
([`out/receipt_race_check_rerun.out`](out/receipt_race_check_rerun.out)). Its output is identical to the build's, but
for the path label of the same bytes:
- v5 refuses 1,542 store-taken additions; v6 takes all 40,805;
- all 12,345 exact unique whole-cart writes are taken with the exact map;
- 1,307 repeated-id writes are taken on their last rows.

Its semantics table infers each world's cart tool as a schema the agent would read (my M3).

**Read, not re-run:** JC3 (C out), CE1 (B2, B3 pass), and the C2 and C3 offline checks. They agree with the build
log.

### A3. X1: C0 blocks a listing that states the asked number among several (verified)

**The code.**
- `buy_faults` (line 9036) runs before every purchase:
  - in `act` (line 5540);
  - at the model's checkout in `run_calls` (line 11638).
- For a held listing with one owner item, it faults each requirement for which `_v16_limit_state(block, need)` is
  `'broken'` (line 9056).
- `_v16_limit_state` reads every field whose name has the requirement's property stem. For each, `_v16_number` takes
  **the field's first number** and the letters joined right after it as its unit.
  - A field whose unit differs from the requirement's is skipped. That includes "no unit" against "a unit".
  - Otherwise the first number decides.
- `buy_repair` (line 9062) settles pending writes and fixes counts. It does nothing for a requirement fault.
  - **In `act`, at the wrap-up:** no purchase, and the episode declines.
  - **At the model's checkout** (lines 11638-11645): the model is told "Before any purchase: … does not meet "size:
    38". Fix that, or end without a purchase if it cannot be fixed." Since `act` checks again, the model cannot
    override it. It can only swap the listing or end.

**The trigger, then**, has three parts:
- the requirement names the field by its stem;
- the requirement's number has the same unit, or none, as the field's first number;
- the field holds several numbers whose first does not satisfy the requirement.

**Direct calls** ([`scripts/c0_direct.py`](scripts/c0_direct.py), [`out/c0_direct_v6.out`](out/c0_direct_v6.out); v5's
function gives the same, [`out/c0_direct_v5.out`](out/c0_direct_v5.out)):

| Requirement | Field | `_v16_limit_state` |
|---|---|---|
| size: 38 | size: `36, 37, 38, 39, 40` | **broken** |
| shoe size: 38 | shoe size: `EU 36-41` | **broken** |
| capacity: 2TB | capacity: `1TB / 2TB / 4TB` | **broken** |
| pack size: 4 | pack size: `2, 4, 6 pieces` | **broken** |
| size: 38 | size: `38` | kept |
| screen size: 15.6 inch | screen size: `15.6 inch` | kept |

**End to end** ([`scripts/x1_probe.py`](scripts/x1_probe.py), [`out/x1_probe.out`](out/x1_probe.out); the fork's own
fixture, a bowl and a cup in the cart, `finish` called):

| The cup's requirement | The cup's `size` field | v5 | v6 |
|---|---|---|---|
| size: 38 | `36, 37, 38, 39, 40` | orders | **declines** |
| size: 38 | `EU 36-41` | orders | **declines** |
| size: 38 | `38` | orders | orders |
| size: 38 EU | `36, 37, 38, 39, 40` | orders | orders (units differ: unknown) |

**What is new in v6.** The reading is unchanged from v5. v5 used its `'broken'` verdict in `_v18_broken`, only within
`_v18_complete`, the code's own completion path: there it made the code not complete a cart, and the model's checkout
went through. v6's C0 applies it to every purchase.

**Exposure** ([`scripts/x1_exposure.py`](scripts/x1_exposure.py), [`out/x1_exposure.out`](out/x1_exposure.out)):
- **The replica never offered it.** v6's J5 readings hold few numeric requirements ("input voltage: 5V", "lens power:
  up to +/- 6.00", "screen size: 43 inches or bigger", …). The labelled listings with a field of several numbers named
  for one of them are 4, and none is labelled correct.
  - So the replica, J5 and the playback had no opportunity to show X1. The 0 blocked correct listings of
    [`out/c0_on_labels.out`](out/c0_on_labels.out) say nothing about it.
  - The one listing C0 blocks there for lens power ("150, 250, …" against "up to +/- 6.00") is a scale mismatch, not
    X1: every listed number breaks the limit.
- **Race listings.** In races 53-54, 32% of the listings with a numeric-property field hold several numbers in one
  such field ([`out/multi_number_fields.out`](out/multi_number_fields.out); its example counts are observations, not
  listings): ranges such as `100-240 v` and `1-500`, and lists such as `50w, 25w, 60w`.
  - **A hypothetical test.** Put an equality requirement that names the field's second listed number, written as the
    listing writes it, to v6's function. The listing is judged broken for **965 of 4,108 listings (23.5%) in race 54**
    and **586 of 2,886 (20.3%) in race 53**.
  - **What that does not measure.** How often a race requirement takes that form is not counted.
    - Requests are not public.
    - A requirement written with a unit, such as "220v" against "100-240 v", is skipped as unknown and not blocked.
    - Shopper replies in the bodies sometimes state such numbers ("size 38"), which would allow a partial count. That
      count is not done here.

**Not read in race 56.**
- R15 (declines with a standing hold), R16 (refused checkouts) and R17 (unconfirmed writes) do not cover it.
- R8 (declines that hold lines) would show a decline, but not its cause, and not a swap.

**Root cause.** A field that states several numbers is read as if it stated one. A requirement is broken only if no
listed number, or no range, satisfies it.

**Fix, and its scope.**
- `_v16_limit_state` also feeds `_v16_fit` (the end plan, the rescue plan, the cart nudge, the budget rows) and
  `_v18_broken`. Changing the function changes those picks too.
- **The narrow fix:** give C0 its own test. A held listing is faulted only when no number of the field, and no range
  in it, satisfies the requirement. Everything else is left as is.
  - It is testable offline: X1's probe, the direct calls, playback (expected identical on the replica), and the race
    listings above (expected 0 broken for a listed option).
  - J5's bars apply if it is rebuilt.

**The decision.**
- **Recommended, if it fits before race 56's qualifying closes** (19:00 UTC on December 16): the narrow fix, its
  offline checks, then J5 on the rebuilt bytes.
- **Otherwise: stage v6 as frozen.** Add a race-56 reading, dated before any race-56 result: runs whose last cart
  answer holds a listing with a several-number field named like a requirement's property, which then declined or
  swapped that listing before ordering.

*Decided, December 15, about 18:30 UTC: the user chose the recommendation.* A candidate fix, checked offline, is in
[`patch/`](patch/), and the note to the builder session is
[`decision-fork3-v6-x1-fix-wesley.md`](../fork-diagnostics-2026-12-15/decision-fork3-v6-x1-fix-wesley.md). Its results:
- the X1 cases are released;
- the controls are unchanged;
- 0 listings are blocked beyond v6's;
- v3's fixtures pass 42 of 42 and v4's 23 of 24, as v6.

## Part B. The v7 plan draft

### B1. What the draft gets right (supported)

- **The interview first.** It is the largest lever by the race data (56% against 3%). The K4-K5 analysis finds every
  loss before a question is asked. C is out after JC3, so the next lever is which property is asked (Q) before how the
  messages are spread (A).
- **Long baskets measured first (MX).** The money and the early declines are measured before any change, and race
  55's R11 decides whether a change is worth a build.
- **R4 last**, with the control first and the bar read against it, as my v5 review (V3) asked.
- **The carried gates**: the freeze checklist, outcome assertions, playback, C1's race check, opportunity counts and
  the size limit, with 3,118 bytes left.

### B2. What is missing or under-specified

**Y1. QX's race check can measure Q0, but not Q1 or Q2 (supported).**
- **The rules.** Q1 is the plan's rank-1 pick. Q2 is the first hinted pick "unless its hint sentence explains or
  restates a requirement the request already states".
- **What the bodies show.**
  - They show fork_3's own race questions (Q0's picks), and their replies.
  - They carry neither the request (`query` is null) nor fork_3's plan. So what Q1 or Q2 would have asked on a race
    task cannot be recovered, and the bar "its questions draw firm preferences at a rate not lower than Q0's" cannot be
    read for them.
- **A measurable guard against fitting the replica.** Per race task, the held-back properties are the specific answers
  heard by two or more runs of any agent (my post-v3 analysis). From them:
  - how early the race agents' first questions name a held-back property;
  - whether a firm reply follows;
  - Q0's own rate beside them.

  That measures the premise of Q1 and Q2 without their picks. Define it, and its pass line, before QX is read.

**Y2. Per-task reading and enough seeds (supported).**
- **QX.** It uses "every recorded plan" of several judges, but the hidden needs belong to a few tasks: 7 one-item tasks
  and the baskets. Pooled counts let one task decide.
  - Report per task.
  - Require the gain on most tasks, not only in the pool.
- **JI.** C's heard gain went from +3.20 on seeds 0-3 (JC2) to −6.40 on seeds 4-7 (JC3).
  - A four-seed JI cannot separate a rule's effect of that size from the seed set.
  - Size it from the JC2-JC3 spread, for example eight seeds; or bar each seed set, as JC3 did.

**Y3. X1 belongs in the draft (supported).** If v6 is staged as frozen, C0's narrow fix (section A3) is a v7 item, with
its own fixture: option lists, ranges, and units.

**Y4. Refused checkouts are not a candidate (measured in my v6-plan review).**
- **The incidence.** Refused checkouts are 8.5-15.6% of the runs that check out (races 51-54).
- **fork_3's recovery** after one was weaker than its source in race 54
  ([output](../review-fork3-v6-plan-wesley-2026-12-15/out/checkout_refusals_race54.out)):
  - v0 passed 8 of 16 refused runs, against XING v2's 11 of 16;
  - on stock grounds, v0 passed 4 of 10, against XING v2's 7.
- **The gap.** R16 reads this for v6 in race 56, but the draft names no candidate and no trigger for it.
- **What to add.** A line in section 2, with race 55's R16 measure on v5 and race 56's R16 on v6 as the trigger to
  trace the losing runs.

**The recommendation: KL before v6's upload.**
- KL is the K2 and K3 tasks with `several_lines` and `unit_counts`, about $1. It is the first paid run in which the
  model writes several-line carts through C1, and C1 is v6's main change.
- The draft offers it as optional before race 56. Running it before the upload (after race 55's runs, as the account
  allows) would show C1 live before the race does.

## Corrections before hand-over

A context-free cold read re-ran the outputs and checked the claims. It confirmed:
- the race-check figures and the unit counts;
- the J5 table;
- that the 22 aliased methods have the same syntax trees in v5's KmAsk and v6's Cairn;
- the line numbers;
- the quotes;
- that `query` is null in race bodies.

It also confirmed X1 end to end. What it found, each checked and corrected above:

| | What it found | Now |
|---|---|---|
| a | "0 of 113 correct blocked" could not fire: the replica offers no correct listing with a several-number field for a numeric requirement | section A3: no opportunity, measured ([`x1_exposure.out`](out/x1_exposure.out)); the staging argument rewritten |
| b | which fields trigger was misstated; what decides is the unit after the field's first number, and the name stem | the three-part trigger, with "size: 38 EU" in the probe |
| c | the 32% counted any field with two numbers | the field shape kept; the hypothetical-broken share added (23.5%, 20.3%) |
| d | the lens-power block is a scale mismatch, not X1 | corrected |
| e | at the model's checkout, C0 tells the model to fix the listing or end, so a swap is possible | the outcome and the proposed reading include swaps |
| f | "not measurable from bodies" was too strong: replies state some numbers | a partial count is possible, not done |
| g | "the paid judges reproduce": only J5 was re-run; Y4's incidence was measured in the v6-plan review | relabelled, with the link |
| h | M1 was taken up only in part | stated |
| i | the fix's scope: the function also feeds `_v16_fit` and `_v18_broken` | a narrow fix inside C0 |
| j | Y1 overstated; Q2's quote incomplete; Y5 was a recommendation, not a gap | reworded |

## Files

| Script (`scripts/`) | Output (`out/`) | What it shows |
|---|---|---|
| (v4 review) `unit_diff.py` | `unit_diff_v5_v6.out` | v5 against v6, unit by unit |
| `alias_check.py` | `alias_check.out` | the 22 aliased methods: mangling, `super()`, defaults, decorators |
| (v3 analysis) `replica_arms.py` | `replica_arms_s0_v6.out` | J5 counted as a race counts |
| (v6 build) `receipt_race_check.py` | `receipt_race_check_rerun.out` | C1's race check re-run on the frozen bytes |
| `c0_direct.py` | `c0_direct_v6.out`, `c0_direct_v5.out` | `_v16_limit_state` on several-number fields |
| `x1_probe.py` | `x1_probe.out` | X1 end to end, v5 against v6, through the fork's fixture |
| `x1_exposure.py` | `x1_exposure.out` | the replica's opportunities (none) and the race listings' hypothetical reach |
| `c0_on_labels.py` | `c0_on_labels.out` | C0's requirement test on the replica's labelled orders |
| `multi_number_fields.py` | `multi_number_fields.out` | race listings with several numbers in a numeric-property field |
