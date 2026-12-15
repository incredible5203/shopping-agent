# Check of the shared replica changes made for fork_2 v20 (I3), by Anthony's builder session

**Written.** December 15, 2026, on the user's instruction (translated): "While building fork_2 v20 the shared replica
files (`tests/r20_replica_world.py`, `forks/fork_1/replica_basket.py`) were updated. Check the updated content."

**What was checked.** The one commit that changed them since December 11: `cbb01439d` (December 15, 04:09 UTC,
"fork_2 v20 prep … I3"). No uncommitted change was present. fork_3 v3's judges ran before it (02:04 UTC); fork_3 v4's
J3 + J4 and JC ran after it (07:19 UTC).

## In brief

- **Default behaviour is unchanged, shown by replay.** 306 recorded episodes (fork_3 v3's and v4's J3 + J4 cells:
  240 one-item, 66 baskets) were replayed through the pre-change snapshot (`cbb01439d^`) and HEAD with each world's
  recorded variants and seed: **306 identical digests** of every observation, reply, shopper log, message, request
  and verdict. The replay is faithful: its one-item verdicts equal the recorded ones in 240 of 240. So fork_3 v4's
  comparison with v3 (108 against 107 of 153) stands on the same cells.
- **The six new variants are opt-in and do what they say**, with one defect and two caveats below.
- **Defect: the "heard" count of `ask_rule` misses reveals** that the shopper draws from recorded replies. In fork_2
  v20's P1 runs the field reports 10 points heard; 28 routed replies are reveal texts of their points. The verdict of
  `ask_rule` does not use the field and is unaffected; reports that quote it understate hearing.

**Resolved (December 15, `8d77d1da5`; checked by this session).** The fork_2 v20 session confirmed F1, applied
fix 1 and fix 2, and kept F2 at 100% described as an upper bound ([reply](replica-i3-fix-reply-fork2-v20.md)).
Checked here: `replica_basket.py` is byte-identical to the patched copy verified before the request; the 306
default-cell episodes replay identically through the fixed HEAD; the 176 P1 worlds replay identically to the
verified fix (heard 10 → 28, asked 42, whole 29, 0 categories changed); `variants_check.py` passes 7 of 7, its new
case a recorded reveal counted heard; the P1 README carries the dated correction with the per-cell figures of
the request. `hearing()` can be read again.

**Follow-up.** The fix of F1, the corrected P1 figures and the decisions on F2 and F3 are put to the fork_2 v20
session in [replica-i3-fix-request-fork2-v20.md](replica-i3-fix-request-fork2-v20.md).

## 1. What changed

| Variant (opt-in) | File | Effect |
|---|---|---|
| `list_names` | world | the pacing check removes the item's own names (its kind, and an "x or y" of the goal holding the kind's word) before counting listed properties |
| `pacing_half` | world | with `pacing_shopper`, a question listing several properties is refused for pace half the time (drawn per task, question, message index and `REPLICA_SHOPPER_SEED`) |
| `no_pacing` | world | removes `pacing_shopper` from a preset after expansion |
| `not_followed` | basket | a routed reply of kind `generic` or `subject_decoy`, or `recorded` but not a reveal, becomes a did-not-follow reply (the confused replies' texts) |
| `ask_rule` | basket | a goal with a held-back point that no routed message named fails as `point_not_asked`, whatever was bought; the verdict reports points, asked, led, heard |
| `tied_budgets` | basket | each goal's text is introduced by its item ("For the router: …") |

Helpers added: `item_names_of`, `ReplicaWorld.item_names` and `_paced`, `ReplicaBasket.item_names` and `hearing`.
Every referenced name exists (`os`, `listed_properties`, `SubjectShopper._is_reveal`, `names_property`).

## 2. Default behaviour: unchanged

- **Reading.** Without the new variants, `_paced` is `named_count(asked) > 1`, as before; `expand_variants` drops
  nothing; the basket's request text, `_contact_customer`'s returned value and the verdict's parts are as before.
- **Replay** ([`scripts/replica-i3-default-replay-anthony.py`](scripts/replica-i3-default-replay-anthony.py),
  [out](scripts/replica-i3-default-replay-anthony.out)): the pre-change snapshot was extracted with `git archive`
  (tests, `forks/fork_1`, the replica data); the replica data, `r16_live_worlds.py` and `basket_world.py` are
  unchanged since. 306 of 306 digests are identical. The replays exercised 196 pacing, 115 confused, 141 decoy, 57
  generic, 397 recorded and 12 hidden-need replies.
- The I3 record's own check (nine default digests, `forks/fork_2/analysis/v20-prep/i3/default_digest.py`) agrees.

## 3. The new variants, exercised

On fork_3 v3's recorded K4 and K5 worlds (11 baskets, 33 replies), each variant added to the K cells' preset:

| Added | Replies by kind | Verdicts |
|---|---|---|
| none | recorded 22, pacing 7, decoy 2, generic 2 | complete 1; parts 30 correct, 8 needs not found, 7 request not met |
| `list_names` | recorded 29, decoy 2, generic 2: **all 7 pacing replies were one-name questions on an "or" item name and are now answered** | unchanged |
| `no_pacing` | as `list_names` (these runs asked no real list) | unchanged |
| `not_followed` | not followed 24, pacing 7, recorded 2 (the two recorded replies left are reveals) | unchanged |
| `ask_rule` | unchanged | unchanged here; over every recorded K run of fork_3 v0-v4, **18 goals judged correct whose point no routed message named became `point_not_asked`** |
| `tied_budgets` | unchanged | unchanged; the request reads "I need 4 things this time. For the router: …" |

The I3 record's six cases (`forks/fork_2/analysis/v20-prep/i3/variants_check.out`) also show a real pair still paced
under `list_names`, and 11 of 30 pairs refused under `pacing_half`.

## 4. Findings

**F1 (defect, confirmed). `ReplicaBasket.hearing` counts a point heard only when the reply's kind is `hidden_need`.**
- `SubjectShopper.reply` returns any reply drawn from the recorded qualifying replies with the kind `recorded`
  (`tests/r20_replica_world.py`, the `recorded` branch of `reply`), reveals included. Only reveals made by the
  subject model's own path carry `hidden_need`.
- **Example** (fork_3 v3, K4 `t-38edeb49f9+…`): "What style would you like for the shirt?" drew "I'm holding firm
  that style should be basic, …", a reveal text of `t-4c419a2ae3`'s held-back style, logged `recorded`; `hearing()`
  gives asked 1, heard 0.
- **Size** ([`scripts/replica-i3-heard-recount-anthony.py`](scripts/replica-i3-heard-recount-anthony.py),
  [out](scripts/replica-i3-heard-recount-anthony.out)), on fork_2 v20's P1 runs (210 goals with points, 244 points):
  heard as reported **10**; a routed reply equal to one of the point's reveal texts **28**, of which 18 are labelled
  `recorded`. Each of the 18 was read: every one is a verbatim reveal ("On pack type, I'll only accept single, …").
- **Reach.** `ask_rule`'s verdict uses `asked`, not `heard`, so verdicts are right. The P1 table's "heard" column
  and its line "almost never heard" understate hearing about threefold.
- **The fix proposed** (not applied: the code is the fork_2 v20 session's): count a point heard when a routed reply
  is one of its reveal texts (`reveal` or a key of `reveals`) or carries the kind `hidden_need`. The stricter text
  test is preferred to `_is_reveal`, whose second test (the field's name anywhere in the reply) also accepts a
  no-preference reply that names the field.

**F2 (calibration caveat). `not_followed` replaces every non-reveal reply**, while the race figure its description
cites is 89% of such one-name questions on tasks of several items. Cells with it overstate "did not follow" by
about a tenth of those replies.

**F3 (minor, unmeasured). `not_followed` keeps a `recorded` reply that `_is_reveal` accepts by the field-name test**,
so a no-preference reply that names the field escapes the replacement. Its frequency was not counted.

## 5. For fork_3

- v4's J3 + J4 and JC used the default cells, which are unchanged: their results stand.
- JC's registered measure of hearing reads the held-back value in the replies; the shopper log's `hidden_need`
  count beside it (24 against 67 for v4) undercounts for the reason of F1, and was a cross-check only.
- The next interview judge of fork_3 (the plan's R1) can use the repaired cells (`list_names` with `pacing_half`,
  and `no_pacing`), which are closer to a race than the default pacing shopper, with hearing counted by reveal text
  until F1 is fixed.
