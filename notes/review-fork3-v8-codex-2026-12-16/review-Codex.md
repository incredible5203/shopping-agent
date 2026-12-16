# fork_3 v8 checkout review

December 16, 2026 · [Candidate](../../forks/fork_3/agent.py) · [Approved plan](../../forks/fork_3/update-plan-agent-v8-2026-12-16.md) · [Build record](../../forks/fork_3/build-log-agent-v8.md) · [Reproduction](reproduce-Codex.md)

**Keep v8 on hold.** The candidate prevented the recorded duplicate sweater checkout.
It can also turn a correct cart into an overpurchase. Fix the two sources of excess
units first, then verify every accepted order against current prices and the shopper's
actual requirements. Do not rely on a repeat KL run to exercise these paths.

I reviewed build `24dbb11bd6dc8a48a3a9aee8c2e3c2d0e3d0e31d` and the evaluation record
in `10ed70c34`. The rebuilt 899,217-byte candidate matched the working and distribution
copies. The controls use [frozen v7 B](../../forks/fork_3/agent_v7.py). All candidate
line references below refer to the reviewed build.

## New evidence

The [new cases](scripts/verify.py) use the existing independent store ledger, scripted
model briefs and store replies. Each case ran on both versions in both input orders,
with and without diagnostics, for 240 trials. Each combination reproduced the same
actions and outcome for its version. The [ledger](out/checkout.json) gives the targets,
effective goals, edits, accepted quantities, charges and declines.

| Paired outcome | Cases | Interpretation |
|---|---:|---|
| v7 passed, v8 failed | 10 | Six excess orders, two orders missing an item and two valid orders declined |
| v7 failed, v8 passed | 3 | Affirmative demand for two identical cups, a real change to another line and an explicit split prohibition |
| Both failed | 12 | Eleven incorrect orders and one repeated pending edit followed by a decline |
| Both passed | 5 | Positive and negative controls |

These cases deliberately target boundaries. Several share a cause. The counts measure
reproducibility within this set and cannot estimate race incidence.

## Findings in priority order

### P1. The count correction can increase a valid order without permission

[Count recovery](../../forks/fork_3/agent.py#L9316) searches the entire request whenever
a goal has repeated source entries. A matching phrase can describe a prohibition, a
past purchase or a different variant. The [automatic edit](../../forks/fork_3/agent.py#L9368)
then treats that number as a confirmed target.

- [Negation](out/checkout.json#L1390) and past purchase. Start with one red bowl and
  one blue cup. The brief mentions the cup twice. “Do not buy two identical blue cups”
  or “I used to buy two identical blue cups” changes the checkout from $21 to $32.
  B retains one cup. The affirmative control still needs two.
- [Wrong variant](out/checkout.json#L3744). The parsed goals correctly specify two blue
  cups and one green cup. A repeated reference to the green cup makes the generic
  name “cup” match “two identical blue cups” again. V8 changes the green quantity
  from one to two. B preserves the correct order.
- [Wrong product](out/checkout.json#L4871). With a request for two cups and a bowl
  alone in the cart, [the single-line fallback](../../forks/fork_3/agent.py#L9344)
  increases the bowl quantity to two. B already bought the wrong product. V8 doubles it.

**Correction.** Require positive evidence for the quantity of this particular goal and
listing before increasing it. Keep the requested variant, source span and active shopper
corrections together. A repeated reference supplies no independent units. Unresolved
ownership must prevent an increase. Preserve the correct TV control with an unfamiliar
category.

### P1. Rejected and historical rows can replace confirmed quantities

[The receipt reader](../../forks/fork_3/agent.py#L1253) registers failed IDs but retains
their counts. [Receipt classification](../../forks/fork_3/agent.py#L1304) checks failures
only on edited IDs. [The new state update](../../forks/fork_3/agent.py#L9076) imports
counts on the other IDs. This creates a difference between the store and agent.

| Incoming evidence after adding a cup | Actual result on v8 |
|---|---|
| [One bowl held, rejected bowl count of zero](out/checkout.json#L3584) | Adds a second bowl, receives an affirmative receipt and buys both bowls |
| [One bowl held, rejected bowl count of two](out/checkout.json#L3418) | Removes the only bowl and buys just the cup |
| [Two bowls held, rejected count of one](out/checkout.json#L3235) or [a previous cart with one](out/checkout.json#L2396) | Buys both bowls, while the agent believes it holds one |

B buys the required one bowl and one cup in all four cases. A separate positive control
shows why discarding every change to another line would also be wrong.

**Correction.** Establish whether a row describes the current cart and whether its
change succeeded before committing each ID. Preserve earlier confirmed quantities on
rejected changes. Keep conflicting evidence pending until a reliable read resolves it.

### P1. Complete and partial reads require different reconciliation

- **New regression.** In [the full-view case](out/checkout.json#L624), an external
  change removes the cup. A fresh, explicitly complete cart contains just the bowl.
  [The update loop](../../forks/fork_3/agent.py#L9114) visits only returned IDs.
  [Cart enumeration](../../forks/fork_3/agent.py#L8683) retains the stale cup.
  V8 buys the bowl alone. B restores the cup and buys both.
- **Shared failures.** A [partial first page](out/checkout.json#L1596) shows one of two
  cup lines. The agent buys both. A [partially applied replacement](out/checkout.json#L1762)
  accepts two bowls and rejects the cup change. Both versions buy two bowls. The
  [receipt checks](../../forks/fork_3/agent.py#L1304) treat a mixed result as a
  rejection and consider pagination only when an expected ID is absent.
- **Shared repeated edit.** [Reversing the add and remove enum](out/checkout.json#L2248)
  causes a second unconfirmed addition. Both agents then decline. The
  [operation reader](../../forks/fork_3/agent.py#L1196) infers removal from array
  position. The [direct guard](../../forks/fork_3/agent.py#L5616) and
  [model guard](../../forks/fork_3/agent.py#L11825) both rely on that result.

**Correction.** Replace state only on a verified complete snapshot. A partial page
cannot settle the total for a product spanning multiple rows. Track the result of
each edited ID, resolve verbs from the tool contract and recheck all required lines
after any repair.

### P1. A price refresh can leave stale approval and budget evidence

[An acknowledged cart read](out/checkout.json#L2749) after an inconclusive quantity
write reports the cup at $11.01. The [refresh path](../../forks/fork_3/agent.py#L9065)
uses its counts and leaves the cached price at $11.00. The [approval signature](../../forks/fork_3/agent.py#L1182)
and [budget check](../../forks/fork_3/agent.py#L9162) both see $21.00. Both agents
pay $21.01. Removing either the cap or the approval requirement independently still
reproduces the other violation. An unchanged price passes.

The same budget check also ignores prices greater than ten times a cap. Both agents
decline a $21 cart at a $2.10 cap, then pay $21 at a $2 cap and at zero in the same
dollar-denominated store.

**Correction.** Use current, trusted line prices and the payable total together.
Invalidate approval on a price change. Resolve currency units before comparing
limits. Hold the order when current payable cost cannot be established.

### P1. Conflicting attributes and split restrictions can be missed

The [ownership check](../../forks/fork_3/agent.py#L9303) can leave a line tied even
when known facts rule out every goal. [The final attribute check](../../forks/fork_3/agent.py#L9155)
skips a line with multiple possible owners. Both versions buy a medium blue cup and
a large blue cup when the requested large cup must be green. The [mismatch](out/checkout.json#L1180) and [valid control](out/checkout.json#L962)
differ by one attribute.

[Split permission](../../forks/fork_3/agent.py#L9326) accepts “Do not assume you may
split” even when followed by a requirement for one listing. It also ignores a condition
that both listings cost under $1 when the prices are $9 and $11. These failures persist
from B. The [plain affirmative request](out/checkout.json#L4695) “Please split the two
units across different listings” succeeds on B and is declined by v8.

**Correction.** Exclude assignments that contradict known facts. Verify each unit
against one compatible goal. Bind split permission to its goal and any active
conditions. Keep the explicit denial and affirmative controls.

### P2. Distinct same-category goals can collapse into one

[The merge](../../forks/fork_3/agent.py#L5775) combines a blue cup of any material and
a separate steel cup of any color when both entries are named “cup.” The properties
do not share a key. B still buys the correct three lines including the bowl. V8
[declines](out/checkout.json#L766) the valid cart as a duplicate. Preserve explicit
separation before merging and require a positive test for each valid multi-line order.

## Evaluation and disposition

The [original checks](../../forks/fork_3/analysis/v8-build/README.md) still pass all 133
checkout cases, 24 row checks and 36 refusal comparisons. The last group checks for
regressions. Both versions already have 14 incorrect purchases and nine missing endings
in that group. The approved examples cover incidental numbers, explicit split language
and a cached price change. They miss the interactions above.

I reproduced the [KL hold](../../forks/fork_3/analysis/v8-build/out/paid/kl.json)
offline. The saved trace, decision audit and held report reproduced byte for byte.
[Independent counts](scripts/check_records.py) confirm 11/22 against a minimum of 12,
249 billed calls, two locally refused attempts in a winning episode and $0.785624 in
previous charges. All 53 goals received exactly the 64 requested units. Only 39 goals
passed all requirements. B reproduced both losses with the same model replies. The
single run gives no evidence that the new check caused the one-basket score drop.

There were **zero conflicts and zero proposed changes across 94 demand checks** in
the new paid run. The old sweater playback demonstrates one successful block. The
[paired reader](../../forks/fork_3/analysis/v8-build/paid_read.py#L74) requires distinct
aisles, so it cannot test the same-category assignment cases. The
[automated safety checks](../../forks/fork_3/analysis/v8-build/paid_read.py#L121)
do not flag every missing unit or initial goal budget overrun. Require an explicit
per-goal audit and a check of the actual approval state before any later phase.
These limitations do not change the recorded decision.

**Recommended sequence.** First prevent unsupported increases, reconcile the receipt
and snapshot cases, and invalidate stale price approvals. Then resolve conflicting
assignments and split permission while keeping all valid controls. Add these cases
to the existing checkout matrix with independent expectations for attempts, charges
and accepted contents. Recheck the old sweater, valid TV, historical passes, refusal
cases and artifact size before considering another paid run. Keep the existing KL
minimum and compare with B using one worker per cell. J5 and CE remain pending.
No agent, paid record, threshold or frozen version was changed by this review.
