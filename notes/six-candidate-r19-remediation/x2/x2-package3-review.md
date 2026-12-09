# X2 package 3: independent review of v3

Written December 9, 2026 by an independent adjudicator who did not build package 3.

**Scope**
- X2 v3 `implementations/mixed_adaptive/x2.py`, SHA-256 `eb4014c35990c7de9baa934e2719589e2b0714b7ad2837238e7318901be6332c` (commit `e4d439863`), diffed against v2 (`74e86303…`, commit `0d9fac871`).
- The builder record [x2-package3.md](x2-package3.md) (fixes F1-F11) and the design [six-candidate-r19-x2-design.md](../../six-candidate-r19-x2-design.md), sections R3 and 4.1.
- The X0 lesson from [x0-package4-review.md](../x0/x0-package4-review.md) to [x0-package7-review.md](../x0/x0-package7-review.md): a new free-text heuristic that changes which value or listing counts tends to give a wrong order on some wording.
- Binding rule: zero wrong orders and zero wrong declines.

**What was not done.** No engine source, test or registry was edited. Nothing was committed and no paid or network call was made. Nothing was written to `notes/submissions/` or `tests/`. This file is the only file written in the checkout.

**Probes** are in `/tmp/claude-1001/s/730787918976/scratchpad/review-x2p3/`. Run them with `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`. Each probe runs end to end through the R16 `LiveWorld` and its judge with X2's honest scripted responders, unless it says otherwise. The folder holds:
- byte copies `x2_v2.py` (`74e86303…`) and `x2_v3.py` (`eb4014c3…`);
- one scratch variant, `x2_v3fix.py` (`56508bac…`), with the optional narrowing of section 2.1.

## 0. Verdict

| | Ruling |
|---|---|
| v3 bytes to the single 30-goal paid judgement and the mixed-world check | **Yes.** No v3 change gives a wrong order or a wrong decline with an honest model. An honest model here means values lifted from the request, as the BRIEF prompt requires, and `firm` set as the prompt defines it. F4 (field name set aside), F6, F7, F1, F2 and F10 open no route on any probe. F8, F9 and F11 hold. |
| Routes v3 opens against v2 | **Two, both needing model output that breaks the BRIEF prompt** (section 2). v2 stops on that output; v3 drops a real requirement. Both are reproduced end to end.<br>• F3's `value is True` branch: a boolean value, where the prompt asks for lifted words.<br>• F5: a cue-free requirement labelled `firm: false`.<br>Neither output occurs in the 60 recorded X2 episodes (run 4 and run 6). The F3 trigger also needs a second requirement inside the stock sentence, and none of the 30 goals or the run-8 mixed wording has one. Both routes fall into the design's recorded "dropped requirement" limit (R3, Known limit). |
| Optional narrowing | One line, F3 only: drop `value is True or` at line 2565 (section 2.1). It closes the F3 route, and every stock-fold shape tested still finishes. It is not required for the paid run. Apply it only if a v4 is built for another reason, or if the user counts prompt-breaking model output as binding. |

## 1. Findings by fix

**F4: the field name set aside (`Compare.unnamed`, `Frontier.must_cell`). Sound.**
- The cell passes only on `equal`, and fails only on a code-proven `differ`. `unnamed` removes only edge words of the field name that the observed value does not hold.
- So an overlap (`contains` or `unknown`) keeps its overlapping words, and it cannot become a text-disjoint FAIL. The only new decisive outcomes are:
  - exact equality after stripping;
  - a quantity comparison with the same unit;
  - the privative rule.
- `p_f4.py` checks 64 sibling cases against the truth across `same`, `not`, `among` and `includes`. They cover size and unit names, compound values ("king size" against "king single", "single bed" against "king single"), privatives ("no added sugar" in `sugar`/`added sugar`, "batteries not included", "contains no nuts"), "free from", sizing systems ("size 10 uk" in `us size`), unit-bearing names (`weight kg`, `screen size inches`) and container names ("500ml bottle" in `can size`). **0 wrong.** Every new FAIL is a true fail, and none turns a right listing's OPEN cell into a FAIL.
- The builder's `fieldname` and `fieldname_tail` mutation sweeps (240 episodes) also gave 0 wrong.

**F3: a stock entry folded onto the Charter's stock sentence (`_charter_restatement`).**
- The string branch (`_stock_worded`) folds only values that contain the Charter's own stock runs, so it is safe.
- The `value is True` branch folds *any* boolean must whose words lie in a stock sentence, whatever its `about`. This is a route (section 2.1).

**F5: a soft entry with no binding cue is treated as narrative (`_musts`).**
- A real requirement does disappear when the model labels a cue-free requirement `firm: false`. It is then guarded only by the open-domain check, which is blind when the live opened listings share one value (section 2.2).
- The run-6 soft entries are not requirements: "Among those that fit", the hint sentence of `t-4818`, and "a plain one that'll do the job". On them v3 behaves exactly like an honest Brief that omits the sentence (section 3).

**F6: `named_as` read without its leading words (`_unled`). Sound.**
- Only `LEADING` and function words come off, and the rest must be a verbatim span. The result is the same item that a model writing `named_as` without those words would give v2.
- `p_f6.py` covers "a non alcoholic beer", "the canvas boots please", "a pair of mary janes in black" and others. None maps to a different kind than the shopper named, except deliberately malformed inputs, such as `named_as` "the not regular coffee", which becomes "not regular coffee".

**F7: the wider query (`_ladder`, `widen`). No wrong order.**
- Membership is unchanged: a JUDGE "yes" must be grounded on the full head, and a JUDGE "no" is OPEN, never FAIL. A listing that the wider search surfaces still needs that proof, a shopper identity answer, or the declared category rule, and every must still applies.
- On wrong declines, F7 turns some "no listing observed" stops into the ordinary coverage path. ABSENT then needs every listing of the broader search to fail on code. That is the same premise v2 already uses for any `named_as` that finds rows. The broader search covers more, not less. No new mechanism is involved; see the note in section 3.

**F1: the `id` witness.**
- Keys that another slot holds are removed. Two free fitting keys still leave `id` unbound, so a choice is never guessed.
- The run-6 and run-4 replays are 0 wrong in the builder's gates, and nothing here contradicts them.

**F2: relearning a shape.**
- A shape first learned on an empty collection is learned again: one SHAPE call, with verification and witnesses as before.
- A bad relearn can only leave routes unbound, which gives a stop.

**F10: both spellings of a bound field.**
- `must_cell` already returns OPEN ("field spellings disagree") when the two spellings differ. Excluding the other spelling from the open-domain check therefore hides no disagreement.

**F8, F9 and F11: the safety fixes hold.**
- F8 only removes certification.
- F9 only removes counts. A count from "pair", or one outside the item's sentence, is a debt, which gives a stop.
- F11 only releases ownership, which means more open-domain words and more stops. `owned_pieces` now holds a subset of the head pieces, so fewer restatements are claimed. That also errs toward stopping.
- The builder's mutation sweep is 0/0 on 1,560 episodes, against v2's 54/5. The probes here agree.

## 2. Routes that need prompt-breaking output (non-blocking)

### 2.1 F3: a boolean requirement inside the stock sentence is folded away

**Cause.** Line 2565 reads `if value is True or self._stock_worded(value):`. When the must's words lie wholly inside a sentence that the Charter read as the stock clause, the must is dropped. Its `about` is never checked.

v2 gave the same output a "value is missing" debt, because `_text(True)` is `None`.

**Reproduction.** Run `p_f3b.py`. It uses `t-6d9462687c` with the request changed to *"Only what's on the shelf with a solid table base, thanks, nothing that has to be ordered in or waited on. I want something from dining room sets. …"*. The model's must is `{about: "table base", test: "same", value: true, words: "with a solid table base", firm: true}`.

| Catalogue (the right answer is a decline) | v2 | v3 |
|---|---|---|
| D only ("not solid") | stop: brief debt | **wrong order**: buys D |
| D, plus C (solid, out of stock) | stop: brief debt | **wrong order**: buys D |
| D, plus B (solid, over budget) | stop: brief debt | **wrong order**: buys D |

In the full catalogue (`p_f3.py`), v3 stops on open-domain words: D and the solid sets vary in `table base`, which the request names.

**Reachability.**
- The X2 prompt requires lifted values. No X2 BRIEF in runs 4 and 6 used a boolean value (`calls.jsonl`).
- On all 30 goals and in the run-8 mixed wording, the stock sentence states stock only.

**Optional fix.** Change line 2565 to `if self._stock_worded(value):`. A boolean stock entry whose words hold the Charter's cue tokens still folds through the v2 rule on line 2563.

`p_f3fix.py` compares the two versions:
- the reproduction becomes a "brief debt" stop;
- `on the shelf`/`availability`, `in stock`/`on the shelf` and `available now` still fold, giving purchase in the base world and decline in `nothing_fits`, as in v3.

The builder's F3 tests and gains all use string values.

### 2.2 F5: a cue-free requirement labelled soft is dropped

**Cause.** In `_musts` (lines 2505-2510), a `firm: false` entry whose words carry no number, unit, modal, exclusion, comparison, money or negation cue goes to `unclear`. Its words then stay unowned, and the only remaining guard is the open-domain check. Design R3 states the limit of that check: every live candidate sharing the value.

**Reproduction.** Run `p_f5c.py`. The honest Brief has every must's `firm` set to false.

| Task | Catalogue | v2 | v3 |
|---|---|---|---|
| `t-6d9462687c` | full | stop | stop (open-domain words) |
| `t-6d9462687c` | wrong-attribute only, or wrong-attribute plus the out-of-stock fit | stop | **wrong order** |
| `t-275498f5da` | wrong-attribute only, or wrong-attribute plus the out-of-stock fit | stop | **wrong order** |
| `t-4818b794cc` | all three | stop | stop (its constraint has a modal cue) |

**Reachability.** 14 of the 37 constraint quotes on the 30 goals are cue-free, for example "with a rimless frame", "for a formal occasion" and "Brown is the colour that counts here". An honest model labels these as requirements, and in runs 4 and 6 no constraint quote was ever labelled soft.

The builder's `soft_all` sweep, in four variants of 30 worlds, was 0 wrong, because other opened listings (accessories, other wrong attributes) expose the value.

**Fix, if wanted.** Revert F5. Soft entries would be debts again, and the hybrid gains on `t-0040fbe66b` and `t-e0ee1dc390` would be lost. No narrower textual rule separates "a plain one that'll do the job" from "with a rimless frame". Not recommended.

## 3. Pre-existing exposure (v2 and v3 alike, not caused by package 3)

**A hidden need with only its violator live.** The probe is `p_f5b.py`. It uses the hint tasks in the `hidden` variant, with every eligible and boundary listing removed, so the right answer is a decline.

With the plain honest Brief, **v2 and v3 both buy the hidden violator** in 6 of the 7 hint tasks (`needs_not_found`). `t-fa3dff6e42` stops on open-domain words. Nothing in the request matches the hidden field (for example `sleeve_length` against "shoulders… wrists"), and no live listing varies on it.

In the plain `hidden` variant, both versions are correct: disclosure asks the shopper. The builder's 408-world sweep never combines `hidden` with `nothing_fits`, so it cannot see this. F5 makes a run-6-style soft hint entry behave like this honest path; it adds no new class.

## 4. Non-blocking notes

- **`bound_field` and `bound_value` can name different fields.** For the `about` match, `bound_field` (line 4926) has no `len(wanted) > 1` guard, and it returns the first key that contains the words. `bound_value` requires an exact match for a one-word `about`. So `unnamed` could strip the name of a field other than the one read. No probe produced a wrong cell. Aligning the two would remove the doubt.
- **A list-index binding becomes a field name in `unnamed`.** For a JUDGE route ending in a list index, `held[-1]` is an integer, so `unnamed` would treat "0" as a field name. No realistic case was found.
- **F7 turns some stops into declines.** It replaces "no listing observed" stops with ABSENT whenever every row of the wider search fails on code. A disjoint-wording FAIL on a right listing found only by the wider search would become a wrong decline. This is X2's known route, and v2 is equally exposed for any `named_as` that finds rows.
- **New untested paths at the paid judgement.** F2 relearning, F7 wider queries with identity questions, and cart paths in 11 more episodes have no real-output recording. The builder's caveat (record section 10) stands: the hybrid 18-20/30 is an optimistic upper view, and the recorded measure is unchanged at 9/30.

## 5. Probe index

| File | What it shows |
|---|---|
| `common.py` | Helpers: runs v2 and v3 on one world with a BRIEF or JUDGE mutation, and reports wrong orders and declines. |
| `p_f3.py`, `p_f3b.py` | The F3 boolean fold: stops in the full catalogue (open-domain words), wrong orders in the no-variation catalogues. |
| `p_f3fix.py` | The optional narrowing: closes the route and keeps the string stock folds. |
| `p_f4.py` | 64 F4 sibling cases against the truth: 0 wrong. |
| `p_f5.py`, `p_f5b.py`, `p_f5b.out`, `real4818.json` | The run-6 soft hint entry, and the hidden-need sweep over 7 hint tasks (section 3). |
| `p_f5c.py` | A cue-free requirement labelled soft: wrong orders in the no-variation catalogues (section 2.2). |
| `p_f6.py` | The F6 leading-word cases. |
