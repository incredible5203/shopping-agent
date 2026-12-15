# Request to the fork_2 v20 session: review and fix the "heard" count of the repaired basket cells (I3)

**For.** The fork_2 v20 builder session (Anthony's), which wrote I3 in `cbb01439d` and owns the repaired cells.
**From.** Anthony's fork_3 builder session, on the user's instruction (December 15, 2026, translated): "Write a
concrete document so that the fork_2 v20 session reviews it once more and fixes it."
**Status.** A request. This session changed nothing in `tests/r20_replica_world.py` or `forks/fork_1/replica_basket.py`.
The findings come from [the check of I3](replica-i3-check-anthony.md) (`2b19b6522`); everything below was re-run on
HEAD `2b19b6522`.

**What is asked, in order** (section 6 is the checklist):
1. Review F1 independently, as AGENTS.md's "Review assessment" asks for any finding: it is a claim to verify.
2. If it holds, apply fix 1 (a three-line change, patch in section 3) or an equivalent.
3. Recompute the P1 hearing figures from the saved worlds (free; no paid rerun), and correct the P1 record.
4. Decide F2 and F3 (sections 4 and 5); neither is required for fix 1.
5. Record the outcome and tell the fork_3 builder, which reads hearing from reply texts until then.

## 1. The finding (F1)

**`ReplicaBasket.hearing(k)` counts a held-back point heard only when the reply's kind is `hidden_need`**
(`forks/fork_1/replica_basket.py`, in `hearing`: `if kinds.get(i) == "hidden_need": heard.add(n)`).

**But a reveal often has the kind `recorded`.** `SubjectShopper.reply` (`tests/r20_replica_world.py`) first looks
the question up among the recorded qualifying questions. When it is found (three or more recorded replies), it
returns one of their replies with the kind `recorded`, whatever that reply says, so a reveal drawn that way is
`recorded`. Only reveals produced by the subject model's own path (after the lookup misses) carry `hidden_need`.

**Example** (fork_3 v3, cell K4, basket `t-38edeb49f9+t-4818b794cc+t-4c419a2ae3+…`, seed 0, replayed on HEAD):

| Message | Routed to | Kind | Reply |
|---|---|---|---|
| "What style would you like for the shirt?" | `t-4c419a2ae3` (held-back point: style) | `recorded` | "I'm holding firm that style should be basic, so don't show me anything else." |

`hearing()` for `t-4c419a2ae3` gives `{"points": 1, "asked": 1, "led": 1, "heard": 0}`. The reply is one of the
point's recorded reveal texts.

**Size, on your P1 runs** (`local-runs/anthony-2026-12-15/p1/K[LP]*`, 176 worlds, 244 points; replayed through
HEAD, whose "heard" equals the saved verdicts' field, 10 and 10):

| | asked | heard as reported | heard with fix 1 |
|---|---|---|---|
| All repaired cells | 42 | **10** | **28** |

- The 18 added are replies of kind `recorded` that equal a reveal text of the point the message was routed to and
  named. Each was read; every one is a verbatim reveal, for example "On pack type, I'll only accept single, the same
  way I only accept balanced books."
- A reveal text, not `_is_reveal`, is the test: `_is_reveal` also accepts any reply that contains the field's name,
  which a no-preference reply can.

**What it touches.**
- **Verdicts: nothing.** `ask_rule` fails a goal on `asked`, not on `heard`. With fix 1, 0 of the parts of the 176
  worlds change category, and complete baskets stay 29.
- **Reports: the "heard" column and the reading built on it.**
  [`v20-prep/p1/README.md`](../../forks/fork_2/analysis/v20-prep/p1/README.md) (table "Points of the goals: asked,
  heard" and the line "Points are rarely asked by either arm (2 to 8 of 24 to 28), and almost never heard"), its
  [`baselines_summary.out`](../../forks/fork_2/analysis/v20-prep/p1/baselines_summary.out), and any later judge of G
  (g1, g3) or P2 that would quote `heard`.

## 2. The corrected P1 hearing figures

From [`scripts/replica-i3-fix-check-anthony.out`](scripts/replica-i3-fix-check-anthony.out) (fix 1 applied to a copy
of HEAD; the saved worlds replayed with their own variants and seeds):

| Cell | v19: asked, heard (reported → fix 1) | `ctl`: asked, heard (reported → fix 1) |
|---|---|---|
| `KL4` | 5, 2 → **5, 4** of 28 | 8, 5 → **8, 8** of 24 |
| `KL6` | 6, 0 → **6, 5** of 28 | 2, 1 → 2, 1 of 24 |
| `KP4` | 3, 1 → 3, 1 of 28 | 8, 1 → **8, 4** of 28 |
| `KP6` | 2, 0 → **2, 2** of 28 | 5, 0 → **5, 1** of 28 |
| `KP6`, v19f | 3, 0 → **3, 2** of 28 | — |

**What changes in the reading.** Points are still rarely *asked* (2 to 8 of 24 to 28). But once asked they are
mostly *heard*: 28 of 42 asked points, where the report implies 10 of 42.
- Where the shopper answers lists (`KL`): 18 of 21 asked points heard (v19 9 of 11, `ctl` 9 of 10).
- Where a pair is refused half the time (`KP`): 10 of 21 (v19 and v19f 5 of 8, `ctl` 5 of 13).

"Almost never heard" should become "rarely asked; when asked, mostly heard where lists are answered, and about half
the time where pairs are refused".

## 3. Fix 1 (proposed)

Patch: [`scripts/replica-i3-fix1-hearing.diff`](scripts/replica-i3-fix1-hearing.diff) (against HEAD).

```diff
+def _reveal_text(reply, need):
+    """Whether a reply is one of a held-back point's recorded reveal texts (its ``reveal`` or a key of ``reveals``)."""
+    return str(reply) in (set(need.get("reveals") or {}) | {need.get("reveal") or ""}) - {""}
+
+
 class ReplicaBasket(RW.ReplicaWorld):
@@ def hearing(self, k):
-                    if kinds.get(i) == "hidden_need":
+                    if kinds.get(i) == "hidden_need" or (i < len(self.replies) and _reveal_text(self.replies[i], need)):
                         heard.add(n)
```

- **Scope.** Only `hearing()` changes, so only the `heard` field under `ask_rule`. The test stays inside the "asked"
  branch: a point counts as heard only when a routed message named it, as now. In P1 no reveal followed a message
  that did not name its point, so moving it out would change nothing there.
- **Indices.** `self.replies[i]` and `self.messages[i]` are aligned: every accepted message appends one reply (pacing,
  confused and not-followed replies included), and a refused fourth message appends neither.
- **Checked on a copy of HEAD** ([out](scripts/replica-i3-fix-check-anthony.out)):
  - default cells: 306 recorded episodes of fork_3 v3's and v4's J3 + J4 replayed, **306 identical digests**;
  - P1 cells: heard 10 → 28; asked 42 and complete baskets 29 unchanged; **0 part categories changed**.

## 4. F2: `not_followed`'s rate (a calibration choice for you)

- **What the code does.** Every routed reply of kind `generic` or `subject_decoy`, and every `recorded` reply that is
  not a reveal, becomes a did-not-follow reply: 100% of them (410 replies in P1).
- **What the variant's description cites.** "89% of such one-name questions on tasks of several items" (Wesley's F4).
- **The options.**
  - Keep 100% and state in the variant's description that it is an upper bound.
  - Or draw at 0.89, as `pacing_half` draws (per task, message text, index and `REPLICA_SHOPPER_SEED`). That changes
    the `KL`/`KP` cells, so P1's baselines would be paid again.
- No recommendation from this session: it is a question of what the repaired cells should model, which is yours and
  the user's.

## 5. F3: `not_followed`'s reveal test (optional consistency)

- **What the code does.** A `recorded` reply escapes the replacement when `SubjectShopper._is_reveal` accepts it, and
  `_is_reveal` also accepts any reply containing the field's name.
- **Fix 2** ([`scripts/replica-i3-fix2-not-followed.diff`](scripts/replica-i3-fix2-not-followed.diff), on top of fix
  1) uses the same `_reveal_text` there.
- **Measured effect: none so far.** In the 176 P1 worlds no reply's kind changes with fix 2 (all 20 `recorded`
  replies kept are reveal texts), so P1's baselines stand either way. It only makes the two places agree for later
  runs.

## 6. Checklist for the fork_2 v20 session

1. **Verify F1** on your own reading (for example `hearing()` on the example world of section 1, and the
   `recorded` branch of `SubjectShopper.reply`). Record confirmed, partially supported, rejected or unresolved.
2. **Apply fix 1** or an equivalent in `forks/fork_1/replica_basket.py`.
3. **Default digests:** run your `v20-prep/i3/default_digest.py` (expect the nine digests unchanged), and optionally
   [`scripts/replica-i3-default-replay-anthony.py`](scripts/replica-i3-default-replay-anthony.py) on the fork_3 runs
   (expect 306 identical).
4. **Variant cases:** add to `v20-prep/i3/variants_check.py` a case where a `recorded` reveal is counted heard
   (the example of section 1 serves), and keep the six existing cases passing.
5. **Recompute P1** from the saved worlds with
   [`scripts/replica-i3-p1-verdicts-anthony.py`](scripts/replica-i3-p1-verdicts-anthony.py) (or by re-reading
   `baselines_summary.py` on replayed verdicts): expect heard 28, asked 42, complete baskets 29, the per-cell figures
   of section 2. No paid run is needed: hearing is a function of the saved dialogue.
6. **Correct the records** as dated corrections, leaving the original sentences: the P1 README's table and the line
   "almost never heard", `baselines_summary.out` (re-run), and any mention in `g-analysis.md` or the v20 plan that
   rests on `heard`.
7. **Decide F2 and F3** and record the decisions with the I3 record.
8. **Commit** (only your files and the two shared replica files), and leave a line in
   [the I3 check](replica-i3-check-anthony.md)'s folder or tell the fork_3 builder that hearing can be read from
   `hearing()` again.

## Files

| | |
|---|---|
| [`replica-i3-check-anthony.md`](replica-i3-check-anthony.md) | the check of I3: default behaviour unchanged, the variants exercised, F1-F3 |
| [`scripts/replica-i3-fix1-hearing.diff`](scripts/replica-i3-fix1-hearing.diff) | fix 1 against HEAD |
| [`scripts/replica-i3-fix2-not-followed.diff`](scripts/replica-i3-fix2-not-followed.diff) | fix 2, on top of fix 1 |
| [`scripts/replica-i3-p1-verdicts-anthony.py`](scripts/replica-i3-p1-verdicts-anthony.py) | replays saved basket worlds through a checkout and prints each part's category, points, asked, led and heard |
| [`scripts/replica-i3-fix-check-anthony.out`](scripts/replica-i3-fix-check-anthony.out) | HEAD, fix 1 and fix 1 + 2 on the P1 worlds and the default cells |
| [`scripts/replica-i3-heard-recount-anthony.py`](scripts/replica-i3-heard-recount-anthony.py), [out](scripts/replica-i3-heard-recount-anthony.out) | the recount of heard from saved worlds, without replay |
| [`scripts/replica-i3-default-replay-anthony.py`](scripts/replica-i3-default-replay-anthony.py), [out](scripts/replica-i3-default-replay-anthony.out) | the default-behaviour replay (old and new code) |
