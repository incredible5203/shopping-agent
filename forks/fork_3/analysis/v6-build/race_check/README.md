# Cart-write tool semantics for the v6 race check

The v6 replay harness puts each recorded cart write of races 50-54 to the receipt checker. To do that, it needs to know
what each write meant. Race bodies carry no tool schemas, so the meaning is inferred from the bodies by the rule below.
The rule (this section and the constants at the top of the script) and the table it produces are to be committed before
any v6 run uses them. Neither may be changed after a v6 result is seen.

| File | What it holds |
|---|---|
| [`infer_tool_semantics.py`](infer_tool_semantics.py) | the rule as code; offline, reads only the race bodies |
| [`tool_semantics.json`](tool_semantics.json) | one entry per (race, world, tool): keys, modes, answer form, cart view, evidence counts, verdicts, `expectation` |
| [`tool_semantics.out`](tool_semantics.out) | the same table, readable, with the checks against published numbers |

Run it from `/work/_tensor/oro`:
`python3 -I -B private/oro/forks/fork_3/analysis/v6-build/race_check/infer_tool_semantics.py > private/oro/forks/fork_3/analysis/v6-build/race_check/tool_semantics.out`
(about one minute). Input: `<RAW>/feedback/*/*.json.gz` for the six RAW directories of races 50-54 (`race52/raw` holds no
feedback records; `race52/raw2` does). 18,720 episodes in total, in 15 worlds.

## The rule

**Terms.**
- A *listing id* is a string matching `p-[0-9a-f]{12}` in full.
- A *line object* is a dict with exactly one listing-id value and at least one integer value (booleans are not integers).

**1. Cart-write tool.** A tool is one when either of these holds:
- *Whole*: in at least half of its calls, an argument is a list of line objects.
- *Single*: in at least half of its calls, a top-level argument is a listing id, and the call also carries a top-level
  integer or a *mode word*.

Excluded: any other tool whose arguments ever name a listing id. Each one is listed with its reason in the output:
- a bare list of ids (comparison);
- one id with no integer and no mode word (detail view);
- an id in under half of its calls, with answers listing at least one other listing per call on average (search);
- a small-vocabulary argument outside the mode words (checkout or decline).

**2. Keys.**
- Whole tools: the list key, plus the id key and the count key inside the line objects.
- Single tools: the id key and the integer key. The mode key is the string argument that holds a mode word in at least
  half of the calls and takes at most 10 distinct values.
- A mode value is classed by its first word:
  - add-like: add, append, insert, plus, increase, increment, put, push, include, more, raise, attach, stash, hold,
    place;
  - remove-like: remove, delete, discard, minus, decrease, decrement, release, drop, subtract, take, less, reduce,
    lower, detach, clear, pop, withdraw, unset, erase;
  - set-like: set, replace, assign, overwrite, update.

**3. Cart view.** A tool that meets all three conditions:
- it is called with no arguments in at least 90% of its calls;
- its answers list line objects in at least 50% of its calls;
- it is not a cart-write tool.

**4. Count key of an answer.** This applies to the cart view and to each write tool whose answers hold line objects.
- The count key is the integer key that equals the written count on *first writes*: the first write of a listing in the
  episode, with a count above 0 and no remove mode. It must match on at least 90% of first writes.
- The *list key* is the key under which lists of line objects appear.
- An answer that holds that list is a whole-cart listing: a listing it does not name holds 0. Line objects outside such
  a list report only their own listing.
- This rests on every cart starting empty. The script checks that: every first view before any write is empty.

**5. Prior and after.**
- *Prior* is the last observed count of the listing in the episode, taken from any answer of the write tool or the cart
  view. A listing never written in the episode has prior 0, because carts start empty. A listing written since its last
  observation has an unknown prior.
- *After* is the count in the write's own answer if the answer gives it. Otherwise it is the count in the next cart view
  before any other write.
- A write answered with status text only (a store error such as `{"failure": "GONE"}`) is not evidence.

**6. Set or add** (single tools; no mode, or an add-like mode; count stated and above 0).
- *Direct evidence* applies when prior is above 0:
  - **set** when after = n;
  - **add** when after = prior + n.
- *Chain evidence* covers several writes of the listing with no observation between them, then an observation. Let `p`
  be the count before the chain and `n_i` the counts written in it:
  - **set** when after = the last `n_i`;
  - **add** when after = `p` + Σ`n_i`.
  This class is reported apart from direct evidence (it extends the direct rule to writes whose prior is unknown).
- **Verdict**, from direct and chain evidence together:
  - **set** or **add** when there are at least 5 cases and one kind makes up at least 95% of them;
  - "low evidence" is added below 20 cases;
  - otherwise **undetermined**.
- **Count 0** (with prior above 0) is reported apart from the verdict: either the line is gone, or the count is unchanged.

**7. Removal** (remove-like mode).
- With units stated and below the prior, two outcomes can be told apart:
  - after = prior − units, which gives **subtract units**;
  - the line is gone, which gives **removes the whole line**.
  The same 5-case and 95% thresholds apply.
- Removals with units at or above the prior are only reported, because both readings predict that the line is gone.
- Default when units are omitted: **d** when every omitted removal with a prior of at least 2 dropped by **d**. A prior of
  1 cannot tell a default of 1 from a whole-line removal.

**8. Whole tools.**
- The verdict is **replace**. It rests on Wesley's
  [`several_line_semantics.out`](../../../../../notes/review-fork3-v6-plan-wesley-2026-12-15/out/several_line_semantics.out)
  and [`write_answer_semantics.out`](../../../../../notes/review-fork3-v6-plan-wesley-2026-12-15/out/write_answer_semantics.out).
- The script re-checks it and would print **undetermined** if any line object showed add evidence or any earlier line
  was kept. Per line object it applies the set/add test of step 6. For an earlier line that the write leaves out, it
  checks whether the next view still holds it.
- It also checks:
  - which count wins for a listing named twice with different counts (last, first or sum);
  - whether an empty list empties the cart.

**9. Answer form** of each write:
- *flag*: no line objects, and a `true` within three levels;
- *lines with counts*: the count key is the first integer key of the line object;
- *lines with another number first*: a price comes first;
- *lines: empty cart*;
- *status text*: strings only;
- *other*.

**10. What the harness takes.** Each entry's `expectation` field gives the expected count after a write. If a verdict is
undetermined, the field names both candidate outcomes, and the checker accepts either.

## Result

| Race | World | Tool | Shape | Semantics | Mode values | Cart view |
|---|---|---|---|---|---|---|
| 50 | w-211220fc06 | `stashToCart` | whole | replace | - | `listBag` |
| 50 | w-9cae654f07 | `set_selection` | whole | replace | - | `my_items_summary` |
| 50 | w-fd20e8e53a | `addToCart` | single | set (low evidence: 16 direct, 0 add); count 0 removes the line (430) | - | `bagItems` |
| 51 | w-4b2b46dc39 | `selectionAdd` | whole | replace | - | `itemsBag` |
| 51 | w-6000c8c0d8 | `HoldSelection` | whole | replace | - | `MyItemsSummary` |
| 51 | w-796213a602 | `setToCart` | whole | replace | - | `bagList` |
| 52 | w-0a1d70c915 | `HoldToBasket` | whole | replace | - | `SummaryMyItems` |
| 52 | w-8e8aeb5759 | `hold_item` | whole | replace (no view; Wesley's total check) | - | none |
| 52 | w-b8a5cf6622 | `stash_to_basket` | single | set (low evidence: 7 direct, 0 add); count 0 removes the line (750) | - | `summary_my_items` |
| 53 | w-0ce5e40729 | `hold_to_cart` | single | set (low evidence: 2 direct + 5 chain, 0 add); count 0 removes the line (14) | - | `bag_items` |
| 53 | w-3c44694635 | `set` | single | append: add (38 direct, 0 set; omitted units add 1, 201 writes); remove: subtract units (20 of 20), omitted units 1 (12, low evidence) | append (4089) add-like, remove (1117) remove-like | `bagItems` |
| 53 | w-ee5000788d | `SetToCart` | whole | replace (no view; Wesley's total check) | - | none |
| 54 | w-08976aa5bd | `set_to_cart` | single | insert: add (low evidence: 7 direct + 6 chain, 0 set); release: undetermined (3 of 3 subtract; below 5) | insert (4037) add-like, release (996) remove-like | `my_items` |
| 54 | w-583a30c71c | `itemAdd` | single | add: add (low evidence: 6 direct + 2 chain, 0 set); delete: undetermined (3 of 3 subtract; below 5) | add (4109) add-like, delete (1048) remove-like | `summaryBag` |
| 54 | w-d79724be2b | `HoldToBasket` | whole | replace | - | `BagList` |

- **No evidence conflicts anywhere.** All 15 worlds have a cart-write tool, and no tool shows evidence of both kinds.
- **Count keys.** Every count key matches on 100% of first writes.
- **Own answer and next view agree.** Where both report a count, they agree in all cases.
- **No write has a set-like mode value.** The tool named `set` (race 53) adds, and so does `set_to_cart` (race 54).
- **The tool names do not predict the semantics.** `addToCart` (race 50) and `selectionAdd` (race 51) set.

## Checks against published numbers

| Claim | Published | Here | |
|---|---|---|---|
| Several-line tools that replace | 9 (Wesley) | the same 9 tools, all replace. In the 7 worlds with a view, 0 writes kept an earlier line (428, 178, 154, 138, 255, 83, 165 writes; a wider base than Wesley's, which needs a view just before the write) | match |
| Repeated-id writes keeping the last count | 1292 = 347 `stashToCart` + 945 `SetToCart` (Kevin) | 347 + 945 = 1292 | match |
| Race 53 `set` removals: partial, units stated | 20 | 20 | match |
| partial, units omitted | 12 (all with default 1) | 12 (all drop 1) | match |
| full, units stated | 1054 | 1056 | mismatch (+2): two answers are wrapped with a chat message (`{"gajupu": [...], "hopusi": {"count": 0, ...}}`). Kevin's check reads only top-level `count`; this script reads line objects at any depth |
| full, units omitted | 29 | 29 | match |

## Limits

- **Single tools have little set/add evidence.** Agents seldom rewrite a listing whose count is already known. The five
  single-tool verdicts marked "low evidence" (7 to 16 cases each) have no evidence the other way. Count-0 removal is
  well attested in the three no-mode worlds.
- **Race 54 removal semantics are undetermined.** Each tool has only 3 removals that can tell subtract from whole line
  (all 3 subtract). No omitted-units removal has a prior of 2 or more. The harness should accept either outcome there.
- **The two worlds without a cart view** (`hold_item`, `SetToCart`) list only the written lines in their answers, so the
  check that earlier lines are gone holds by construction. The replace verdict there rests on Wesley's total check, which
  is supported rather than verified.
