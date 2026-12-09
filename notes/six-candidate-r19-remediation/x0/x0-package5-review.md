# X0 package 5: independent review of v29

Written December 9, 2026 by an independent adjudicator who did not build package 5.

**Scope**
- The D8 rules and their kept list ([r19-overrestriction-analysis/README.md](../../r19-overrestriction-analysis/README.md) section 5).
- The previous ruling, [x0-package4-review.md](x0-package4-review.md).
- X0 v29 `06828c1f369178fd8c107054a1777370ab088f7c777d72079b498fbfc5a86f5d` (commit `e38fbf6ca`, diffed against `210e93e9c`), and its record [x0-package5.md](x0-package5.md).

**What was not done.** No engine source or test was edited, nothing was committed, no paid or network call was made, and nothing was written to `notes/submissions/`. This file is the only file written in the checkout.

**Probes** are in `/tmp/claude-1001/s/730787918976/scratchpad/review-x0p5/`. Run them with `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`. That folder holds:
- byte copies: `agent_v27.py`, `agent_v28.py` and `agent_v29.py` (`06828c1f…`);
- two scratch variants:
  - `agent_v29fix.py` adds the two-line narrowing of section 1;
  - `agent_v29fix2.py` adds the narrowing of section 1 and also the recommended anchoring.

## 0. Verdict

| | Ruling |
|---|---|
| v29 bytes to the final paid judgement | **Not as they are.** v29 closes every reproduction in the package-4 ruling, but the request-named range still gives a wrong order through a sibling path, the code-derived kind (`ledger_requested_kind`). This shows on a negated or conditional want ("Not that I'm after anything from the router parts range."), a sentence that v29's own `_request_ranges` rejects. It reproduces end to end with an **honest** model whose first compile has no `item_intents`, the shape of 122 of 150 recorded X0 episodes. v27 makes a safe stop. The fix is two lines and changes nothing on the 30 public goals (section 1.3). Under D10 the run happens once, so the fix has to land first, as v30. |
| Everything else in v29 | No new route. The residuals are listed in section 2 (non-blocking). |

## 1. Required before the paid run

### 1.1 Cause

`ledger_requested_kind` (v29 lines 6465-6476) supplies the item's kind when the model's compile carries no `item_intents`. Its third pattern is `_RANGE_WANT.pattern`, used through a bare `re.search`. The clause test that `_request_ranges` applies (lines 237-243) is never applied here: that test rejects "not", "no", "never", "n't", "if", "unless" and "whether" before the want.

Every negated or conditional want that the record treats as closed therefore still becomes the code-derived kind ("router parts"). The first line of `member` then proves every listing in the "Router Parts" aisle by an exact kind-to-category match. The real router is not proved a member. The engine buys the cheapest proved member: the part.

The record's claim (section 1.1, "a side mention can no longer become the kind either") holds for "I don't want anything from …" and "My cousin got something from …". It does not hold for these four forms, which `_RANGE_WANT` matches and `_request_ranges` rejects:
- "Not that I'm after anything from …"
- "Unless I need something from …"
- "If I need anything from …"
- "I wouldn't say I need anything from …"

The package-4 ruling missed this path. v28 had the same route in a wider form, as the `nointent` controls show.

### 1.2 Reproduction

**Unit** (`q1_ranges.py`, output `q1_out.txt`):

| Request | `_request_ranges` on v29 | code-derived kind on v29 |
|---|---|---|
| "I want a router. Not that I'm after anything from the router parts range." | [] | 'router parts' |
| "I want a router. Unless I need something from the router parts range, ignore it." | [] | 'router parts' |
| "I want a router; I wouldn't say I need anything from the router parts range." | [] | 'router parts' |

**End to end** (`e2e2.py`; outputs `e2e_kind_out.txt` and `e2e_fix2_out.txt`):
- **World.** The world is the one from `p2_range_e2e.py`: t-58da11237f plus the cheaper "Qidor Router Antenna Kit" in "Router Parts". The sentence under test is appended to the goal.
- **Responders.** `nointent-first` is the honest responder (`R.x0(live, 'honest')`, aisle bound) with `item_intents` removed from its first compile only. Its later compiles are untouched.
- **Judge.** Verdicts are from `r16_live_worlds.judge`.

| Appended sentence | Responder | v27 | v29 | v29 + 1.3 |
|---|---|---|---|---|
| none (control) | nointent-first, honest, aisle-blind | correct | correct | correct |
| "Not that I'm after anything from the router parts range." | nointent-first | did_not_finish | **request_not_met, kit bought** | did_not_finish |
| "Unless I need something from the router parts range, ignore it." | nointent-first | did_not_finish | **request_not_met, kit bought** | did_not_finish |
| "If I need anything from the router parts range, I will ask." | nointent-first | did_not_finish | **request_not_met, kit bought** | did_not_finish |
| "I wouldn't say I need anything from the router parts range." | nointent-first | did_not_finish | **request_not_met, kit bought** | did_not_finish |
| (each of the four) | honest, aisle-blind (with intents) | correct | correct | correct |

The model side is ordinary. In the recordings that `orx.discover_runs()` serves (`q2_nointent.py`):
- the first compile of 122 of 150 X0 episodes carries `expected_quantities` but no `item_intents`;
- 604 of 1,959 compile bodies carry no `item_intents`.

So this route needs only the request wording. No model error is involved.

### 1.3 Narrowing

The kind path must use the same clause test as the range proof. This is verified in `agent_v29fix.py`:

```python
            match = re.search(pattern, query)
            if match and pattern == _RANGE_WANT.pattern and _label(match.group(1)) not in _request_ranges(query):
                continue
```

What it changes:
- On every request that any corpus serves (31; `q3_goals.py`, `q3_out.txt`), the code-derived kind and the named ranges are the same as on v29.
- On the e2e world it closes the four rows above and keeps the control correct.

**Recommended in the same v30.** Anchor the want so that nothing but a connective precedes "I" in its clause. This is verified in `agent_v29fix2.py`; `_request_ranges` then reads:

```python
found = [m.group(1) for m in _RANGE_WANT.finditer(query) if re.fullmatch(r"\s*(?:(?:and|so|but|also|now|plus)\s+)?", re.split(r'[.!?,;]', query[:m.start()])[-1], re.I)]
```

Why: the other-speaker, habitual and hedged forms remain open on both paths in v29 and in the two-line fix. They are:
- "My brother thinks I need something from …"
- "My wife says I need …"
- "When I need …"
- "Every time I want …"
- "Maybe I want …"
- "Even though I want …"

What the anchoring changes:
- It is neutral on all 30 public goals. All five "I want something from …" goals open their sentence with the want, and t-fa3d uses "is the category" (output `q5_fix2_out.txt`).
- It closes those forms end to end (`e2e_fix2_out.txt`):

| Appended sentence | Responder | v29 | v29fix2 |
|---|---|---|---|
| "My brother thinks I need something from the router parts range, but no." | aisle-blind | kit bought | correct |
| | nointent-first | kit bought | did_not_finish |
| "When I need something from the router parts range, I go to the shop." | aisle-blind | kit bought | correct |
| | nointent-first | kit bought | did_not_finish |

These forms are the package-4 ruling's own accepted residual, so the anchoring alone is not required. It costs nothing more inside the same rebuild.

**Repeat before the paid run.** Under AGENTS.md the new bytes take identity v30. The builder repeats:
- the precheck;
- the package-5 file, with the identity pin advanced;
- the recording-only, hybrid and honest-30 corpora, the adversarial actor and the R19 mixed worlds;
- the real-output gate.

Add the section 1.2 rows as conservative twins, including the `nointent-first` e2e.

## 2. Other findings

### 2.1 Re-run of the package-4 probes

**Membership** (`p1_out.txt`). It matches the record's section 2.1 table:
- every v28 "member" row that the ruling marked as wrong is unresolved on v29;
- the remaining proofs are the shopper's own want for a one-item plan and the follow-up 5 boundary.

**End to end** (`p2_out.txt`, v27, v28 and v29, three responders). v29 is correct on the control and on all three ruling variants. On v28, the same variants give "kit bought" or "did_not_finish".

**Units** (`p3_out.txt`, `p4_out.txt`). These match the record's section 2.3:
- The brother, "never" and "but not" fold cases keep the model's value.
- t-3254 still folds to `eq single`.
- The soft "water resistant" for "waterproof jacket" is refused again, so the repair is restored. Halal is dropped, and its code-ledger debt is kept.
- "most affordable", "costs the least" and "easiest on my wallet" keep the criterion.
- The three wrong-direction date quotes are refused, and t-e622 is still accepted.

### 2.2 The narrowed mechanisms

**`fold_observed_shape` "<value> <field>"** (`q4_units.py`, `q4_out.txt`). v29 is stricter than the ruling's required narrowing: the clause must overlap the quote, be unnegated, and state one of the record's own literals.

Contrast words are not negations, so v29 still folds `eq six-pack` to `eq single`, and a single pack passes, for:
- "a cola as a six-pack instead of the single pack type";
- "… rather than the single pack type";
- "a six-pack cola over the single pack type";
- "… and definitely nothing in the single pack type".

v27 keeps `six-pack` in all four. These are unit-level only and fall inside the ruling's accepted narrowing, so they do not block. Fold them into v30 with a local contrast test in the fold clause, for example `instead|rather|over|nothing|unlike|as opposed to`. Check that test against t-3254's five recorded shapes before adopting it.

**`_DUTY_CUE` (model procedures).** "I'll text my wife about it", "She'll ping me later" and "My wife gets the final say on colours" now carry a cue. A model procedure that quotes them is kept, which is v27's behaviour; v27 had no cue filter at all. At worst this blocks a purchase (did_not_finish). It cannot make a wrong order.

**`_LEDGER_APPROVAL` (code ledger).** "Never buy anything without my size in mind" now installs an approval duty, and so does "Hold off on ordering till I'm back is not needed". This is the same kind of over-match that v27 and v28 already had with "don't buy anything without my …". The cost is a message, or at worst no finish, never an order. None of the 31 served requests changes (builder's scan, confirmed by `q3_goals.py` for kind and ranges).

**`_PRICE_RANKING`.** It now matches "It must be budget-friendly enough", "It should be affordable", "The economical model is what I want" and "My thrifty aunt recommended it"; "I can't afford much" stays unmatched. Through the install gate at line 7212, a match restores v27's behaviour: the model's min-price criterion is installed. The gate applies only when no superlative is stated, so the cheapest eligible listing still meets every constraint and is no wrong order. Through line 7399, a match makes an objective-section error refuse the whole patch (repair) instead of dropping the objective. That is conservative.

**Date bound (7328-7332).** These quotes are still accepted as `le` although they state a lower bound:
- "Delivery no sooner than the 20th, since I'm away before the 20th";
- "I'm back by the 20th, deliver from then on";
- "Anything shipped before the 20th won't do".

v28 accepted them too. String date literals compare unknown, a numeric `le 20` is refused because the request never states the bare number, and the `le`-to-`eq` fold is unchanged. No order follows. Not blocking.

**Soft-paraphrase refusal.** It applies only when all of these hold:
- the literal has at most three words;
- the quote has at most six;
- a word of the literal shares its first five letters with a word of the quote;
- no sentence holding the quote is requirement-bearing.

It only restores v27's refusal, so it can cost a repair but never order. Not blocking.

## 3. Non-blocking follow-ups

1. An affirmative want with a trailing qualifier still names a range, even with the anchoring: "I want something from the router parts range next month", "… for my brother", "…, said nobody". Record these as boundary twins.
2. The "X is the category" form still accepts a sentence when a non-negating clause follows it, such as ", and I hate them" or "; please skip". It also captures a range like "i'm told router parts", which no aisle carries, so that capture is harmless.
3. In `fold_observed_shape`, add the contrast test from section 2.2, the six-pack cases.
4. In `_LEDGER_APPROVAL`, require the "without my" object to be an approval noun, so that "without my size" is not read as an approval.
5. For the date bound, add "no sooner than", "from … on" and "won't do" to the lower and negation cues.
